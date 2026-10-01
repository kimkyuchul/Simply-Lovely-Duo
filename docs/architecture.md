---
summary: "시스템의 모양, 모듈 경계, 와이어 메시지. 1차 범위 정의."
read_when:
  - 시스템 전체 구조를 처음 파악할 때
  - 기능을 어디에 둬야 할지 판단할 때
  - 와이어 메시지를 추가하려 할 때
---

# 아키텍처

**1차 범위는 연결이다.** 앱에 Cotejo SDK를 심고, Mac 앱이 포트로 찾아 연결해 세션을
유지하는 것까지다.

뷰 수집도, Figma 조회도, diff도, 리포트도 1차가 아니다. **1차의 산출물은 "연결되고
아무 기능도 없는 SDK"다.** 기능이 없는 것은 결함이 아니라 1차의 정의다.

## SDK는 다리다

이 문서에서 하나만 가져간다면 이것이다.

> **어떤 기능도 SDK 안에 존재하지 않는다. 어떤 기능도 별도의 와이어 메시지를 갖지
> 않는다.**

`CotejoKit`이 하는 일은 듣고, 핸드셰이크하고, 이름으로 핸들러를 찾아 호출하고, 답을
돌려보내는 것이다. 그게 전부다. `CotejoKit`은 "화면"이나 "폰트"나 "Figma"라는 단어를
모른다.

공개 API 전부:

```swift
public enum Cotejo {
  /// 이름 하나에 핸들러 하나를 등록한다. 이름의 뜻은 SDK가 모른다.
  public static func handle(
    _ name: String,
    _ body: @escaping @Sendable (JSONValue) async throws -> JSONValue
  )
  public static func start(port: UInt16 = 9989) throws
  public static func stop()

  /// 실제로 bind된 포트. 듣고 있지 않으면 nil
  public static var port: UInt16? { get }
  /// 등록된 이름들. 이 SDK가 비어 있다는 것이 가장 중요한 불변식이라 공개한다
  public static var registeredNames: [String] { get }
}
```

기능은 앱이 선택적으로 링크하는 별도 제품이 핸들러를 등록하는 방식으로만 붙는다.

```swift
#if DEBUG
import CotejoKit
import CotejoViewTree          // 1차에 없다. 별도 제품이고 앱이 Debug에만 링크한다

Cotejo.handle("screen.dump") { _ in try await ViewTree.dump() }
try Cotejo.start()
#endif
```

플러그인 프로토콜은 쓰지 않는다. 그런 프로토콜이 필요한 이유는 기능 묶음에 신원을 줘서
권한 스코프와 스토리지 네임스페이스를 가르고, 자기 화면을 들고 다니게 하는 것이다. Cotejo엔
셋 다 없다. 남는 멤버가 핸들러 등록 하나뿐이고, 멤버 하나짜리 프로토콜은 함수다.

## 시스템의 모양

```text
Mac 앱 (SwiftUI, Cotejo.xcodeproj)
   │
CotejoHostService                 연결 센터. 폴링과 세션 유지
   │ 2초마다 127.0.0.1:9989 connect 시도
CotejoTransport                   소켓 I/O + 4바이트 길이 프레이밍
   │
   ├── Hello 수신                 연결 목록에 앱이 등장
   └── Invoke(name:) 전송         이름만 보낸다. 뜻은 모른다
         ↕ loopback (1차) · usbmuxd (2차)
      CotejoKit                   앱 안의 리스너
         │ 이름으로 핸들러 조회
         ▼
      앱이 등록한 핸들러           별도 제품. 1차에는 아무것도 없다
```

연결 레이어의 세부는 [connection.md](connection.md)에.

## 모듈 경계

모듈은 **포함해선 안 되는 것**으로 정의한다.

| 모듈 | 소유 | 포함해선 안 되는 것 |
| --- | --- | --- |
| `CotejoModel` | 핸드셰이크, 엔벨로프, `JSONValue` | UIKit, SwiftUI, CoreGraphics, 소켓, 기능 타입 |
| `CotejoTransport` | 소켓 I/O, accept와 connect, 길이 프레이밍 | 기기 발견 정책, 메시지의 의미 |
| `CotejoKit` | 리스너, 핸드셰이크, 이름 라우팅 | **모든 기능** |
| `CotejoHostService` | 폴링, 연결 목록, 세션 유지 | UI, 기능 구현 |
| `Cotejo/` | SwiftUI Mac 앱 | 연결 정책, 기능 구현 |
| `ExampleApp/` | 연결 검증 데모 + 예제 핸들러 1개 | 제품 기능 |

패키지와 제품 구성, 의존성 방향은 [packages.md](packages.md)에.

`CotejoModel`이 CoreGraphics를 쓰지 않는 이유: `CGRect`는 와이어 타입이 아니다. 좌표가
필요해지면 Model이 가진 숫자 구조체로 표현한다.

## 와이어 프로토콜

메시지는 다섯 개다. **기능 이름이 하나도 등장하지 않는다.**

| 메시지 | 방향 | 언제 |
| --- | --- | --- |
| `Hello` | 앱 → Mac | 연결 직후 1회. 앱이 먼저 말한다 |
| `Ack` | Mac → 앱 | 수락 또는 거절 |
| `Register` | 앱 → Mac | 이 앱이 답할 수 있는 이름 목록 |
| `Invoke` | Mac → 앱 | 이름 하나를 호출. `requestID`로 짝짓는다 |
| `Result` | 앱 → Mac | 응답 또는 오류 |

```swift
struct Invoke: Codable, Sendable {
  let requestID: String
  let name: String        // 핸들러가 등록한 이름. 뜻은 아무도 모른다
  let input: JSONValue
}

struct InvokeResult: Codable, Sendable {
  let requestID: String
  let output: JSONValue?
  let failure: Failure?
}
```

타입명이 `Result` 가 아닌 이유는 Swift 표준 `Result` 와 겹치기 때문이다. 필드명이 `error` 가
아닌 이유도 같다. `Error` 프로토콜과 혼동된다. 봉투의 종류는 `.result` 그대로다.

`Cancel`은 넣지 않는다. 스트림이 없다. `version`과 `kind`도 넣지 않는다. 종류가 하나이고
프로토콜 버전이 전체를 덮는다.

**이 다섯 개는 기능이 늘어도 늘지 않는다.** 여섯 번째 메시지를 추가하려는 변경은 설계가
틀렸다는 신호다. 검사는 [harness.md](harness.md)에.

페이로드가 Swift 타입이 아니라 `JSONValue`인 이유는 앱과 Mac 앱이 함께 릴리스되지 않기
때문이다. 타입을 공유하면 둘을 같이 버전업해야 하고, 그건 SDK 재배포 회피라는 목표와
충돌한다.

## 1차에 없는 것

경계만 적어둔다. 구현하지 않는다.

| 항목 | 어디로 가는가 |
| --- | --- |
| 뷰 트리 수집 | `CotejoViewTree`. 별도 제품, 앱이 Debug에만 링크 |
| Figma API, 지문 매칭, diff, HTML 리포트 | `CotejoCore`. `CotejoHost` 패키지, SDK 제품에 불포함 |
| 실기기 연결 | usbmuxd. `CotejoTransport`에 추가 |
| 스트림 응답 | `Cancel` 메시지와 함께 |

`CotejoCore`는 **`CotejoModel`만 의존한다.** 소켓을 모른다. 코어가 소켓을 모르면 소켓
없이 테스트되고, 수집 소스가 바뀌어도 코어는 그대로다.
