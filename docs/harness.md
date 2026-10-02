---
summary: "지금 무엇이 규칙을 강제하고 있는지, 그리고 아직 강제되지 않는 것은 무엇인지."
read_when:
  - 코드를 넘기기 전에
  - 규칙을 추가하려 할 때
  - 검사가 왜 실패하는지 모를 때
---

# 하네스

문서로 설명한 규칙은 지켜지지 않는다. 길어지면 토큰을 먹고, 읽혀도 끝까지 같은 밀도로
반영되지 않으며, 코드와 어긋나면 읽는 쪽이 임의로 한쪽을 고른다.

그래서 규칙에는 검사가 붙어야 한다. 그리고 **지금 붙어 있지 않은 규칙은 그렇게 적는다.**

검사 수단을 센 것부터 쓴다.

| 수단 | 왜 센가 |
| --- | --- |
| **컴파일 실패** | 도구가 0개다. 어길 수 없다 |
| **resolution 실패** | SPM이 거부한다. 어길 수 없다 |
| 테스트 실패 | 무시할 수 없고, 실패 메시지를 직접 쓸 수 있다 |
| 포매터 | 자동 수정된다. 사람이 신경 쓸 필요가 없다 |

## 지금 강제되는 것

| 규칙 | 어디서 | 수단 | 누가 돌리나 |
| --- | --- | --- | --- |
| 루트 패키지는 `CotejoHost`를 참조하지 않는다 | `CotejoHost` resolve | resolution | CI |
| 와이어 메시지는 다섯 개다 | `CotejoModelTests` / Wire protocol | 테스트 | CI |
| 프로토콜 버전은 하나이고 협상하지 않는다 | `CotejoModelTests` / Wire protocol | 테스트 | CI |
| 핸드셰이크는 버전과 신원을 검사한다 | `CotejoModelTests` / Handshake | 테스트 | CI |
| 페이로드가 왕복해도 보존된다 | `CotejoModelTests` / Envelope | 테스트 | CI |
| `CotejoModel`은 플랫폼을 모른다 | Linux 에서 타입체크 | 컴파일 | CI |
| 리스너는 loopback에만 bind한다 | `ci.yml` | grep | CI |
| Bonjour와 WiFi를 쓰지 않는다 | `ci.yml` | grep | CI |
| `XCTest`를 쓰지 않는다 | `ci.yml` | grep | CI |
| 팀 ID가 레포에 들어가지 않는다 | `ci.yml` | grep | CI |
| 루트 패키지에 외부 의존성이 없다 | `ci.yml` | grep | CI |
| 죽은 `StrictConcurrency` 설정을 복사하지 않는다 | `ci.yml` | grep | CI |
| 들여쓰기, 줄 길이, import 순서, 파일 헤더 | `.swiftformat` | 포매터 | 훅 + CI |
| 기능은 SDK 안에 없다 | `CotejoKitTests` / Bridge | 테스트 | CI |
| 앱이 연결되고, 끊기고, 다시 붙는다 | `CotejoHostServiceTests` / Connection | 테스트 | 사람 |
| 호출은 어떤 경우에도 매달리지 않는다 | 같음 | 테스트 | 사람 |
| 느린 이름 하나가 다른 호출을 막지 않는다 | 같음 | 테스트 | 사람 |
| Mac 앱과 ExampleApp이 빌드된다 | `xcodebuild` | 빌드 | 사람 |

```bash
swift test                                             # 와이어, 프레이밍, 루프백, 다리
swift test --package-path CotejoHost                   # 실제 연결. CI 에 없다
swiftformat . --lint
xcodebuild -scheme Cotejo -configuration Debug build    # CI 에 없다
xcodebuild -scheme ExampleApp -destination 'generic/platform=iOS Simulator' build
```

## CI 는 싼 것만 돌린다

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml). **잡 하나, Linux 하나, 컨테이너는
`swift:6.4-noble`.**

프라이빗 레포라 Actions 분이 과금되고, **macOS 러너는 Linux의 열 배로 청구된다.** 그래서 CI에
들어가는 기준은 "중요한가"가 아니라 **"싸고, 사람이 여전히 틀리는가"**다. Xcode가 필요한 것은
전부 로컬 명령으로 남긴다. 위 표의 "누가 돌리나" 열이 그 선이다.

그래서 **`xcodebuild`는 CI에 없다.** macOS 러너를 켜야 한다. PR 올리기 전에 손으로 돌린다.

포매터는 Linux 바이너리가 있어서 들어간다. 버전을 `0.55.6`으로 **핀한다.** 버전이 다르면
포맷 결과가 달라지고, 그러면 CI가 로컬과 다른 말을 한다.

## 포매터는 CI보다 먼저 훅에서 걸린다

`swiftformat`은 **자동 수정 도구**다. 자동으로 고쳐지는 것을 CI에서 "틀렸다"고 알리는 것은 한
단계 늦다. 그래서 [`.claude/settings.json`](../.claude/settings.json)의 `PostToolUse` 훅이
에이전트가 `.swift` 파일을 쓸 때마다 그 파일 하나에 `swiftformat`을 돌린다. 이 레포의 코드는
대부분 에이전트가 쓰므로, 가장 이른 지점이 git이 아니라 여기다.

git `pre-commit` 훅은 두지 않는다. clone마다 `git config core.hooksPath`를 손으로 해야 하고
`--no-verify`로 우회된다. 훅이 못 잡는 경우(Xcode에서 직접 편집, 훅 우회)는 CI의 `포맷`
단계가 받는다. **훅은 빠르고 우회 가능하고, CI는 느리고 우회 불가다.** 둘은 경쟁이 아니다.

`swift test`를 **Linux에서** 돌리는 이유는 비용만이 아니다. `CotejoModel`이 UIKit이나 소켓을
들이는 순간 컴파일이 멈춘다. 검사 하나가 와이어 불변식과 모듈 포터블성을 같이 본다.

패키지 경계는 `resolve`로 본다. 컴파일이 아니라 resolution이라서 Apple SDK가 필요 없다.

bind 검사는 이제 **긍정형**이다. 소켓 코드가 생겼으므로 금지어를 찾는 대신 올바른 bind를
요구한다. `INADDR_ANY`는 정확히 한 번만 허용한다. 포트를 이미 와일드카드로 쥔 리스너를
탐지하는 프로브인데, 그 프로브는 `listen`하지 않고 바로 닫는다.

`CotejoHost`의 테스트는 CI에 없다. 실제 소켓을 열고 타이밍에 기대는 테스트라서, 러너에서
불안정해지면 그 쪽을 고치는 게 아니라 검사를 지우는 압력이 생긴다. 손으로 돌린다.

첫 실행에서 한 번 넘어졌다. `swift:6.4.0-noble`은 툴체인만 들고 있어서 `curl`도 `unzip`도
없었다. 포맷 단계가 설치하고 쓴다. 그 단계를 **맨 뒤에 둔다.** 네트워크를 타는 유일한
단계라서, 여기서 나는 실패가 위쪽의 진짜 실패를 가리면 안 된다.

## 검사가 달력에 기대면 안 된다

포맷 검사가 **어제는 통과하고 오늘 실패했다.** 바뀐 것은 파일도 포매터 버전도 아니고 날짜
하나였다.

```text
2026-10-01  CI  0/28 files require formatting
2026-10-02  CI  26/28 files require formatting   (fileHeader)
```

`--header` 템플릿의 `{created}`가 파일의 생성 시각을 읽는데, CI 는 매번 새로 clone 하므로
그게 **오늘**이 된다. 헤더에 박힌 날짜는 파일을 쓴 날이다. 즉 **파일을 쓴 그날에만 통과하는
검사**였고, 그래서 로컬에서 통과하고 같은 날 CI 에서 통과하고 다음 날 전부 실패했다.

헤더에서 날짜를 뺐다. 파일이 언제 쓰였는지는 git 이 알고, 그건 어느 기계에서도 같다.

**검사의 결과가 언제 돌렸는지에 달려 있으면 그것은 검사가 아니다.** 그런 검사는 통과해도
무엇이 참인지 말해주지 않고, 실패하면 사람이 코드를 의심한다.

## 포터블성 검사는 빌드하지 않는다

한 번 더 넘어졌는데 이번엔 우리 코드가 아니었다. SwiftPM의 새 빌드 엔진이 링커 정보를 찾다
런타임 디맹글링에서 `SIGSEGV`로 죽었다.

```text
closure #1 in discoveredLinkerToolsInfo(_:_:at:)
  at swift-build/Sources/SWBCore/SpecImplementations/Tools/LinkerTools.swift
→ swift_getTypeByMangledName → Demangler → Signal 11
```

고친 방식은 재시도가 아니다. **이 검사에 빌드가 필요 없다는 것을 알아챘다.** 규칙은 import에
관한 것이라 링크해도 더 증명되는 것이 없다. `swiftc -typecheck`로 바꾸니 20초가 0.5초가 되고,
크래시가 났던 코드 경로를 아예 지나지 않는다. **검사를 지우지 않고 범위를 맞춘 것이다.**

`--build-system native`로 피할 수도 있었지만 그건 deprecated다. 플레이크를 미래의 고장과
맞바꾸는 셈이고, CI가 사람이 로컬에서 쓰는 엔진과 달라진다.

백트레이서는 끄지 않는다. 20초를 먹고 로그를 더럽히지만, **원인을 찾아준 것이 그 스택이다.**

이미지는 `swift:6.4.0-noble`로 패치까지 핀한다. 툴체인이 밑에서 움직이면 새 실패가 날 때마다
무엇이 움직였는지부터 물어야 한다.

## 아직 강제되지 않는 것

대상이 없거나, 검사를 둘 자리가 아직 없다. **없는 것을 있다고 적지 않는다.**

| 규칙 | 언제 가능해지는가 | 수단 |
| --- | --- | --- |
| `CotejoCore`는 소켓을 모른다 | `CotejoCore`가 생기면. Linux 잡에 추가 | 컴파일 |
| SDK 호출은 Release에서 빠진다 | 검사를 쓰면. `ExampleApp`은 생겼다 | 수동 |
| 플러그인 프로토콜을 만들지 않는다 | 지금도 가능. 안 했다 | 미정 |
| 라이브러리는 SPM, 앱 타겟만 xcodeproj | 지금도 가능. 안 했다 | grep |
| 문서가 코드와 어긋나지 않는다 | 미정 | 없음 |

아래 세 줄은 **검사를 둘 자리가 없어서가 아니라 아직 안 써서** 비어 있다. 위쪽 세 줄과
구분한다. 섞어두면 "아직 못 한다"와 "안 했다"가 같은 칸에 앉는다.

마지막 줄이 가장 아프다. 이 표 자체에 검사가 없다. `CotejoHost`가 생긴 날 "루트 패키지는
`CotejoHost`를 참조하지 않는다" 줄이 강제로 넘어갔는데, 표는 그대로였고 아무것도 실패하지
않았다. 사람이 읽다가 알아챘다.

## 컴파일로 강제하는 것이 가장 세다

**모듈 포터블성.** `CotejoModel`과 `CotejoCore`만 의존하고 Linux에서 빌드되는 테스트 타겟을
두면, 누가 소켓이나 UI를 들이는 순간 컴파일이 멈춘다. grep 네 개가 하는 일을 컴파일 하나가
한다.

**패키지 경계.** `CotejoHost`가 루트를 의존하므로 루트는 `CotejoHost`를 참조할 수 없다. SPM이
순환을 거부한다. 테스트를 쓸 필요가 없다. 이것 때문에 패키지를 둘로 나눈다. 근거는
[packages.md](packages.md#패키지는-둘이다)에.

## 실패 메시지가 규칙을 설명한다

테스트가 실패했을 때 읽히는 문장이 그 규칙의 유일한 설명이다. 그래서 `#expect`의 메시지에
무엇이 틀렸는지와 왜 그게 규칙인지를 넣는다.

```swift
#expect(
  Envelope.Kind.allCases.count == 5,
  """
  A feature does not get its own wire message. Adding a sixth kind means a feature \
  leaked into the protocol; it belongs in the name carried by `invoke` instead.
  """
)
```

이것들은 드리프트 감시 장치이고 완전한 분석기가 아니다. 성실한 실수를 잡는 것이 목적이다.

## 변경 종류별로 무엇을 돌리는가

| 바꾼 것 | 돌릴 것 |
| --- | --- |
| Swift 소스 아무거나 | `swift test` 와 `swiftformat .` |
| 패키지 구성 | `swift build` 와 `swift test`. 그리고 `CotejoHost` 쪽도 |
| Mac 앱 UI | `xcodebuild -scheme Cotejo` |
| 연결 레이어 | `swift test`. 그리고 ExampleApp과 실제 연결 |

CI는 이 중 일부만 본다. 포매터와 Mac 앱 빌드는 **CI에 없으므로** 손으로 돌리지 않으면
아무도 돌리지 않는다.

빌드와 테스트는 자동 실행하지 않는다. 사용자가 직접 돌린다.

## 남길 증거

연결 레이어 변경은 실제 연결로 검증해야 한다. 돌리지 못한 검사는 그렇게 말한다.

- 앱이 2초 내 연결 목록에 등장했는지
- 앱 강제 종료 시 사라졌는지
- 재실행 시 Mac 앱 재시작 없이 다시 등장했는지
- 예제 핸들러 호출에 응답이 돌아왔는지
- 끊긴 상태의 호출이 매달리지 않고 즉시 실패했는지
- (2차) 시뮬레이터가 아니라 실기기에서 USB로 연결했는지

`lsof -nP -iTCP:9989`가 가장 빠른 증거다. LISTEN 한 줄은 SDK가 떴다는 뜻이고, ESTABLISHED
두 줄은 붙었다는 뜻이다. 둘을 구분하면 "SDK가 안 떴다"와 "Mac이 못 찾는다"가 갈린다.
