# Cotejo Agent Guide

구현된 iOS 화면을 Figma 시안과 값 단위로 대조하는 Mac 앱과 iOS SDK. **1차 범위는 연결이다.**
앱에 SDK를 심고 Mac 앱이 포트로 찾아 붙는 것까지. 뷰 수집도, Figma 조회도, diff도 1차가
아니다.

**코드, 주석, 테스트 이름, 커밋 메시지는 영어로 쓴다. 문서는 한국어로 쓴다.** 주석 방식과
파일 헤더는 [docs/conventions.md](docs/conventions.md)가 정하고 포매터가 붙인다.

## Commands

| Task | Command |
| --- | --- |
| 빌드 | `swift build` |
| 테스트 | `swift test` |
| 포맷 | `swiftformat .` |
| 포맷 검사 | `swiftformat . --lint` |
| Mac 앱 빌드 | `xcodebuild -scheme Cotejo -configuration Debug build` |

**빌드와 테스트는 자동으로 실행하지 않는다.** 사용자가 직접 돌린다.

CI(`.github/workflows/ci.yml`)는 Linux 잡 하나뿐이다. 프라이빗 레포라 분이 과금되고 macOS
러너는 열 배다. 그래서 **`xcodebuild`는 CI에 없다.** 안 돌리면 아무도 안 돌린다.

포맷은 신경 쓰지 않아도 된다. `.swift` 파일을 쓸 때마다 `.claude/settings.json`의 훅이
`swiftformat`을 돌린다. 무엇이 자동이고 무엇이 아닌지는 [docs/harness.md](docs/harness.md)의
표에.

## Layout

```text
Sources/CotejoModel        와이어 타입. 의존성 0
Sources/CotejoTransport    소켓 I/O 와 길이 프레이밍. 의존성 0
Sources/CotejoKit          SDK. 리스너, 핸드셰이크, 이름 라우팅
ExampleApp/                연결 검증용 iOS 데모
Tests/                     와이어 불변식, 프레이밍, 루프백, 다리 불변식
CotejoHost/                호스트 측 패키지. macOS만. 루트를 경로로 의존
Cotejo.xcodeproj           앱 타겟만. 라이브러리는 전부 SPM
Cotejo/                    SwiftUI Mac 앱. 윈도우 + 사이드바
docs/                      구조와 결정. docs/README.md 가 인덱스
.swiftformat               스타일 규칙의 진실
```

아직 없는 것: `CotejoViewTree`, `CotejoCore`, usbmuxd(실기기).
들어갈 자리는 [docs/packages.md](docs/packages.md)에 있다.

**연결은 동작한다. 기능은 0개다.** 시뮬레이터의 앱이 Mac 앱 목록에 등장하고 이름으로
호출된다. 뷰 수집도 Figma 조회도 diff도 없다. 그게 결함이 아니라 현재 범위의 정의다.

## 틀리기 쉬운 규칙

- **SDK는 다리다.** 어떤 기능도 SDK 안에 존재하지 않는다. `CotejoKit`이 하는 일은 듣고,
  핸드셰이크하고, 이름으로 핸들러를 찾아 호출하고, 답을 돌려보내는 것뿐이다. 기능은 앱이
  선택적으로 링크하는 별도 제품이 `Cotejo.handle(_:_:)`로 등록한다.

- **어떤 기능도 별도의 와이어 메시지를 갖지 않는다.** 메시지는 `hello`, `ack`, `register`,
  `invoke`, `result` 다섯 개이고 기능이 늘어도 늘지 않는다. 여섯 번째를 추가하려는 변경은
  설계가 틀렸다는 신호다. 기능은 `invoke`의 `name` 값으로 붙는다. 테스트가 이걸 지킨다.

- **플러그인 프로토콜을 만들지 않는다.** 이름 딕셔너리 하나면 된다. 그런 프로토콜이 필요한
  이유는 기능 묶음에 신원을 줘서 권한 스코프와 스토리지 네임스페이스를 가르고, 자기 화면을
  들고 다니게 하는 것이다. Cotejo엔 셋 다 없다.

- **페이로드는 `JSONValue`다. Swift 타입을 공유하지 않는다.** 앱과 Mac 앱이 함께
  릴리스되지 않는다. 타입을 공유하면 둘을 같이 버전업해야 하고, 그러면 SDK를 다시 배포해야
  한다. 그게 이 경계가 존재하는 이유다.

- **앱이 listen하고 Mac이 connect한다.** 소켓 역할이 프로토콜 역할과 반대다. usbmuxd가
  기기가 이미 열어둔 포트에만 터널을 뚫기 때문이다. 뒤집으면 2차에 전송 레이어를 다시
  쓴다.

- **리스너는 `INADDR_LOOPBACK`에만 bind한다.** 와일드카드로 bind하면 같은 네트워크의 다른
  기기가 디버그 포트에 닿는다. SDK가 남의 앱에 실려 배포되는 이상 타협 대상이 아니다.

- **Bonjour와 WiFi를 쓰지 않는다.** `Network.framework`, `NWListener`, `NWBrowser`,
  `NetService` 금지. 근거는 [docs/기술스택/01-연결-방식.md](docs/기술스택/01-연결-방식.md)에.

- **`CotejoModel`은 플랫폼을 모른다.** `UIKit`, `SwiftUI`, `AppKit`, `CoreGraphics`,
  `Darwin` import 금지. `CGRect`는 와이어 타입이 아니다. 좌표가 필요하면 숫자 구조체로 쓴다.

- **`CotejoCore`는 소켓을 모른다.** `CotejoModel`만 의존한다. 코어가 소켓을 모르면 소켓 없이
  테스트되고, 수집 소스가 바뀌어도 코어는 그대로다.

- **패키지는 둘이고 방향은 단방향이다.** `CotejoHost`가 루트를 의존한다. 루트는
  `CotejoHost`를 참조할 수 없고, SPM이 순환을 거부한다. 경계는 테스트보다 컴파일러가
  지키는 쪽이 세다.

- **외부 의존성의 기본값은 0이다.** 추가하려면 어느 패키지에 넣는지를 먼저 답한다. 루트에
  넣으면 SDK를 쓰는 모든 앱이 resolve한다. 기본은 `CotejoHost`다.

- **라이브러리는 SPM, 앱 타겟만 `.xcodeproj`.** 목적은 `.xcodeproj`를 안 쓰는 것이 아니라
  `.pbxproj`를 안 건드리는 것이다. 모듈 추가와 의존성 변경은 `Package.swift` 한 줄이어야
  한다.

- **없는 것을 있다고 적지 않는다.** 검사가 구현되지 않았으면 그렇게 쓴다. 숫자를 쓸 때는
  세고 쓴다. 실기기로 확인하지 않았으면 그렇게 말한다. 2차 USB 경로는 **시뮬레이터에서
  검증할 수 없다.**

- **구조의 근거는 1인칭으로 쓴다.** 다른 프로젝트가 그렇게 한다는 사실을 근거로 적지 않는다.
  읽는 쪽에는 판단이 아니라 인용으로 남는다. 조사해서 판단하는 것은 하고, 그 과정을 문서에
  남기는 것은 하지 않는다.

- **공개될 코드만 넣는다.** 특정 회사나 특정 앱의 이름, 사내 사정은 레포에 들어가지 않는다.

## Reference

변경에 맞는 것만 읽는다.

- **시스템 전체 모양, 모듈 경계, 와이어**: [docs/architecture.md](docs/architecture.md)
- **모듈이나 타겟을 추가할 때**: [docs/packages.md](docs/packages.md)
- **연결 레이어를 구현하거나 고칠 때**: [docs/connection.md](docs/connection.md)
- **코드를 넘기기 전에**: [docs/harness.md](docs/harness.md)
- **Mac 앱을 빌드하거나 띄울 때**: [docs/install.md](docs/install.md)
- **스타일, 주석, 명명, 동시성**: [docs/conventions.md](docs/conventions.md)
- **SwiftUI 코드를 쓰거나 고칠 때**: `swiftui-specialist` 스킬. Apple이 쓴 최신 지침이고 모델이
  학습한 것보다 우선한다. 레포에 커밋하지 않으므로 없으면 Xcode 설치본에서 복사한다
  (`~/Downloads/xcode-27.1-skills/swiftui-specialist` → `.claude/skills/`)
- **문서를 쓰거나 추가할 때**: [docs/README.md](docs/README.md)
- **전송 레이어를 구현할 때**: [docs/기술스택/02-소켓과-프레이밍.md](docs/기술스택/02-소켓과-프레이밍.md)
- **기술 선정 근거**: [docs/기술스택/](docs/기술스택/)
