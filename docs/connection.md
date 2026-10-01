---
summary: "앱이 listen하고 Mac이 connect하는 이유, 포트 노크, 핸드셰이크. 1차의 전부."
read_when:
  - 리스너나 커넥터를 구현하거나 고칠 때
  - 연결이 안 되는 문제를 볼 때
  - 포트나 전송 방식을 바꾸려 할 때
  - 실기기(usbmuxd) 지원을 추가할 때
---

# 연결

1차의 전부다.

| | 1차 | 2차 |
| --- | --- | --- |
| 대상 | iOS 시뮬레이터 | 실기기 |
| 전송 | loopback `127.0.0.1:9989` 1포트 | + usbmuxd |
| 발견 | 2초마다 다이얼 | usbmuxd `Listen` 이벤트 |

## 소켓 역할이 프로토콜 역할과 반대다

| 층 | Mac | 앱 |
| --- | --- | --- |
| 소켓 | client, connect한다 | server, listen한다 |
| 프로토콜 | host, 요청한다 | provider, 응답한다 |

이유는 2차에 있다. usbmuxd는 **기기가 이미 열어둔 포트에만** 도달할 수 있다. 1차는
loopback이라 어느 방향이든 되지만, 1차에 Mac이 listen하게 만들면 2차에 전송 레이어를
뒤집어야 한다. 처음부터 usbmuxd가 강제하는 모양으로 간다.

## 리스너는 loopback만 bind한다

```swift
address.sin_addr.s_addr = INADDR_LOOPBACK.bigEndian   // 와일드카드 아님
```

와일드카드로 bind하면 같은 네트워크의 다른 기기가 디버그 포트에 닿는다. SDK가 남의 앱에
실려 배포되는 이상 타협 대상이 아니다.

Bonjour와 WiFi는 쓰지 않는다. 사내 WiFi가 AP isolation이고, Bonjour는 호스트 앱에
Info.plist 키 두 개와 로컬 네트워크 권한 프롬프트를 요구한다.
근거는 [기술스택/01-연결-방식.md](기술스택/01-연결-방식.md)에.

## Mac이 앱을 찾는 방법

**시뮬레이터를 찾지 않는다. 고정 포트를 노크한다. `simctl`을 호출하지 않는다.**

```text
127.0.0.1:9989 connect 시도
  성공 → Hello 수신 → 연결 목록에 등장
  실패 → 2초 sleep → 재시도
```

닫힌 loopback 포트에 connect하면 `ECONNREFUSED`가 즉시 떨어진다. 비용이 0에 가깝고 기기
열거도 필요 없다.

**발견 단위는 "시뮬레이터"가 아니라 "리스너를 켠 앱"이다.** SDK가 없는 앱은 존재 자체가
보이지 않는다. 앱 선택 UI가 없는 이유도 이것이다. 연결되면 등장한다.

무한 재시도 루프를 쓰는 이유는 앱이 Xcode에서 계속 재시작되기 때문이다. 한 번 실패하고
포기하면 사용자가 Mac 앱을 재시작해야 한다.

### 포트는 하나다

1차 대상이 앱 하나이고, 시뮬레이터는 Mac의 loopback을 공유하므로 포트 하나에 앱 하나가
들어온다.

앱이 둘 이상 필요해지면 포트 범위를 노크하고 실제 bind된 포트를 `getsockname`으로 회수하는
쪽으로 넓힌다. `start(port: 0)`을 허용해두면 테스트가 실제 포트를 점유하지 않는다.

포트 9989를 쓴다. 같은 Mac에서 함께 돌 수 있는 다른 디버깅 도구들과 겹치지 않는 자리를
골랐다.

## 핸드셰이크

연결 직후 **앱이 먼저 말한다.** 앱은 자기 신원을 알고, Mac은 연결이 열릴 때까지 어느 앱에
닿았는지 모른다.

```swift
struct Hello: Codable, Sendable {
  let protocolVersion: Int
  let appBundleID: String
  let appName: String
  let appVersion: String
  let deviceName: String
  let osVersion: String
  let sdkVersion: String
  let appIcon: Data?        // 번들에서 읽은 PNG
  let simulatorID: String?  // SIMULATOR_UDID. 시뮬레이터에서만 존재한다
}
```

`appIcon`은 앱에 요구하지 않는다. `CFBundleIcons` → `CFBundleIconFiles.last` →
`UIImage.pngData()`로 번들에서 직접 읽는다. 앱이 이미 가지고 있는 에셋을 다시 넘기게 할
이유가 없다.

`simulatorID`가 필요한 이유는 시뮬레이터들이 Mac의 loopback을 공유해서, 이것이 없으면 모든
시뮬레이터가 같은 기기로 보이기 때문이다. **기기 ID는 Mac이 부여한다.** 앱은 자기의
안정적인 ID를 알 수 없다.

`appBundleID`가 빈 경우를 위해 환경변수 폴백을 둔다. 테스트 번들에는 번들 식별자가 없다.

프로토콜 버전은 `1` 하나다. **불일치는 협상하지 않고 연결을 실패시킨다.** 구버전 앱이
신버전 호스트에 반쯤 동작하는 상태를 만들지 않는다.

## 프레이밍

4바이트 big-endian 길이 + 페이로드. 그게 전부다.

프레임에 버전이나 타입을 넣지 않는다. 그건 전부 `CotejoModel`의 엔벨로프 안에 있다.
프레임이 알아야 할 것은 어디서 끊는지뿐이다.

길이 상한을 둔다. 잘못된 길이 프리픽스가 메모리를 무한히 할당하는 것을 막는다.

프레이밍이 왜 필요한지, 어떤 소켓 API를 쓰는지는
[기술스택/02-소켓과-프레이밍.md](기술스택/02-소켓과-프레이밍.md)에.

## 끊김을 어떻게 아는가

loopback 경로에는 attach/detach 이벤트가 없다. **read 실패가 유일한 disconnect 신호다.**

세션을 교체할 때는 신원을 확인한다. 재연결이 이전 세션의 정리 코드에 지워지지 않게 하려면
"지금 들고 있는 세션이 내가 읽던 그 세션인지"를 비교해야 한다.

연결이 끊긴 상태의 호출은 **멈추지 않고 즉시 실패해야 한다.** 타임아웃으로 매달리면
사용자가 Mac 앱이 죽은 것으로 본다.

**답이 안 오는 경우도 같다.** 연결은 멀쩡한데 핸들러가 끝나지 않으면 호출에 데드라인을
걸어 `timeout`으로 끝낸다. 다만 **포기하는 것은 호출 하나이고 세션이 아니다.** 느린 핸들러
하나 때문에 세션을 버리면 멀쩡한 나머지 이름까지 같이 날아가고, 앱이 목록에서 사라졌다
다시 나타난다. 느린 것과 죽은 것은 다른 사건이다.

그래서 앱은 **invoke를 읽기 루프 밖에서 답한다.** 핸들러를 읽기 루프 안에서 기다리면 느린
이름 하나가 그 세션의 다른 호출을 전부 막는다. `requestID`로 짝짓는 설계가 있는 이유가
그것이다.

## 2차: usbmuxd

경계만 적어둔다.

유닉스 소켓 `/var/run/usbmuxd`에 plist를 주고받는다. 메시지는 셋이면 된다.
`ListDevices`, `Listen`, `Connect`. 페어링 레코드도 TLS도 `StartSession`도 필요 없다.

프레이밍이 두 번 바뀐다. usbmuxd 제어는 16바이트 little-endian 헤더 + plist, `Connect`
성공 후 같은 소켓이 raw pipe가 되고 그 위에서 4바이트 big-endian 길이 프레이밍을 쓴다.

`Connect`의 포트는 plist 정수 안에서 바이트 스왑한다.

`Listen`은 구독 직후 현재 연결된 기기를 `attached`로 재생하므로 별도의 초기 목록 조회가
불필요하다.

기기 이름은 lockdownd 포트 62078에 `GetValue DeviceName`으로 묻는다. **`StartSession`
전에 답하는 값이라 페어링도 TLS도 불필요하고, 실패하면 앱이 보고한 이름으로 폴백한다.**
iOS가 entitlement 없는 앱에 기기 이름을 주지 않으므로 Mac이 대신 가져온다.

이 경로는 **시뮬레이터에서 검증할 수 없다.** 실기기로 확인하고, 확인하지 않았으면 그렇게
말한다.
