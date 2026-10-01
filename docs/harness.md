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

| 규칙 | 어디서 | 수단 |
| --- | --- | --- |
| 와이어 메시지는 다섯 개다 | `CotejoModelTests` / Wire protocol | 테스트 |
| 프로토콜 버전은 하나이고 협상하지 않는다 | `CotejoModelTests` / Wire protocol | 테스트 |
| 핸드셰이크는 버전과 신원을 검사한다 | `CotejoModelTests` / Handshake | 테스트 |
| 페이로드가 왕복해도 보존된다 | `CotejoModelTests` / Envelope | 테스트 |
| 들여쓰기, 줄 길이, import 순서, 파일 헤더 | `.swiftformat` | 포매터 |

```bash
swift test
swiftformat . --lint
```

## 아직 강제되지 않는 것

대상이 없거나, 검사를 둘 자리가 아직 없다. **없는 것을 있다고 적지 않는다.**

| 규칙 | 언제 가능해지는가 | 수단 |
| --- | --- | --- |
| `CotejoModel`은 UI와 소켓을 모른다 | Linux에서 빌드되는 테스트 타겟을 추가하면 | 컴파일 |
| `CotejoCore`는 소켓을 모른다 | `CotejoCore`가 생기면. 같은 타겟에 추가 | 컴파일 |
| 루트 패키지는 `CotejoHost`를 참조하지 않는다 | `CotejoHost`가 생기면 | resolution |
| 기능은 SDK 안에 없다 | `CotejoKit`이 생기면. 기본 핸들러가 0개인지 | 테스트 |
| 리스너는 loopback만 bind한다 | 소켓 코드가 생기면. CI의 grep 단계 | CI |
| Bonjour와 WiFi를 쓰지 않는다 | 같음 | CI |
| SDK 호출은 Release에서 빠진다 | `ExampleApp`이 생기면 | 수동 |

마지막 두 줄은 한때 SDK 패키지의 테스트 타겟에 있었다. 레포 트리를 문자열로 읽는 테스트를
SDK 패키지에 싣는 것은 범위를 벗어난 선택이었다. 소비자가 `swift test`를 돌릴 때 우리
문서의 링크를 검사할 이유가 없다. CI가 생기면 거기로 간다.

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
| 패키지 구성 | `swift build` 와 `swift test` |
| Mac 앱 UI | `xcodebuild -scheme Cotejo` |
| 연결 레이어 | `swift test`. 그리고 ExampleApp과 실제 연결 |

빌드와 테스트는 자동 실행하지 않는다. 사용자가 직접 돌린다.

## 남길 증거

연결 레이어 변경은 실제 연결로 검증해야 한다. 돌리지 못한 검사는 그렇게 말한다.

- 앱이 2초 내 연결 목록에 등장했는지
- 앱 강제 종료 시 사라졌는지
- 재실행 시 Mac 앱 재시작 없이 다시 등장했는지
- 예제 핸들러 호출에 응답이 돌아왔는지
- 끊긴 상태의 호출이 매달리지 않고 즉시 실패했는지
- (2차) 시뮬레이터가 아니라 실기기에서 USB로 연결했는지
