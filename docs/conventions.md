---
summary: "코드 스타일, 명명, 동시성. 각 규칙을 무엇이 자동으로 강제하는지."
read_when:
  - 코드를 쓸 때
  - .swiftformat 을 바꿀 때
  - 새 파일을 만들 때
---

# 컨벤션

**문서에만 적힌 스타일 규칙은 지켜지지 않는다.** 아래 표의 "강제" 열이 비어 있으면 그
규칙은 아직 희망이다.

| 규칙 | 값 | 강제 |
| --- | --- | --- |
| 들여쓰기 | 2 spaces | `--indent 2` |
| 줄 길이 | 120 | `--maxwidth 120` |
| 개행 | LF | `--linebreaks lf` |
| 파일 헤더 | 파일명, 프로젝트, 작성자 | `--header` |
| import 정렬 | 알파벳, `@testable`은 아래 | `--importgrouping testable-last` |
| `MARK` | 타입 크기와 무관하게 전부 | `--marktypes always` |
| 명시적 `self` | 포매터가 건드리지 않음 | `--disable redundantSelf` |
| em dash | 쓰지 않음 | 없음. 글 쓸 때 지킨다 |

전부 [`.swiftformat`](../.swiftformat)에 있다. `swiftformat .`이 고치고
`swiftformat . --lint`가 검사한다.

손으로 돌릴 일은 거의 없다. 에이전트가 `.swift` 파일을 쓸 때마다
[`.claude/settings.json`](../.claude/settings.json)의 훅이 그 파일을 포맷하고, 빠져나간 것은
CI의 `포맷` 단계가 잡는다. 자세한 것은 [harness.md](harness.md#포매터는-ci보다-먼저-훅에서-걸린다)에.

`--disable redundantSelf`는 양방향 방어다. Swift 6 동시성에서 클로저 캡처에 `self`가
필요한 자리가 있고 포매터가 그걸 지우면 컴파일이 깨진다. 반대로 `--self insert`로 두면
필요 없는 곳까지 `self.`가 붙어 소음이 된다. 제거 금지.

파일 헤더는 이 모양이다. 라이선스 전문은 [LICENSE](../LICENSE)에만 두고 파일마다 복사하지
않는다.

```swift
//
//  Envelope.swift
//  Cotejo
//
//  Created by Kyuchul Kim.
//
```

**날짜를 넣지 않는다.** 포매터의 `{created}`는 파일의 생성 시각을 읽는데, clone 하면 그게
clone 시각이 된다. 그러면 헤더는 파일을 쓴 그날에만 일치하고, 검사는 로컬에서 통과하고 같은
날 CI 에서 통과하고 다음 날 CI 에서 실패한다. 파일이 언제 쓰였는지는 git 이 알고, 그건 어느
기계에서도 같다.

## 언어

코드, 주석, 커밋 메시지는 영어로 쓴다. 문서는 한국어로 쓴다.

영문 문서는 공개 시점에 결정한다. **지금 `docs/en/`을 만들지 않는다.** 복사본은 썩고, 어느
쪽이 진실인지 알 방법이 없어진다. 번역이 필요해지면 한국어를 원본으로 두고 어긋남을 검사가
잡게 한다.

## 주석

애플 오픈소스 방식을 따른다. swift-nio, swift-argument-parser, swift-collections가 기준이다.

**공개 선언에는 `///` 문서 주석을 붙인다.** 평서문 3인칭으로 쓴다. 명령형("Encode the
value")이 아니라 서술형("Encodes the value", "A type that…")이다.

```swift
/// The wrapper every message travels in.
///
/// Every kind here is about the session in general. No feature gets its own kind: a
/// feature is a named handler, and what it sends travels inside `invoke` and `result`.
public struct Envelope: Hashable, Sendable, Codable { }
```

첫 문장은 한 줄 요약이고 마침표로 끝낸다. 빈 `///` 한 줄을 두고 상세를 잇는다. 요약만으로
충분하면 거기서 끝낸다.

`- Parameter`, `- Returns`, `- Throws`는 **자명하지 않을 때만** 쓴다. 이름이 이미 말하는
것을 다시 쓰지 않는다.

```swift
/// Decides whether a hello can start a session.
///
/// - Returns: An ack that refuses rather than negotiates when the versions differ.
public static func evaluate(_ hello: Hello) -> Ack { }
```

**일반 `//` 주석은 "왜"를 쓴다.** 코드가 무엇을 하는지는 코드가 말한다. 그리고 한 줄로
끝낸다. 변경 이력이나 마이그레이션 경위는 서술하지 않는다. 그건 git이 안다.

```swift
// 나쁨: 디스크립터를 논블로킹으로 바꾼다
// 좋음: accept가 블로킹되면 세션 하나가 다른 세션을 막는다
```

**`MARK: -`로 구역을 나눈다.** 포매터가 타입마다 자동으로 붙이고, 확장에는
`MARK: - Type + Protocol` 형태로 붙는다. 직접 쓴 `MARK`는 유지된다.

## 명명

| 대상 | 규약 | 예 |
| --- | --- | --- |
| 확장 파일 | `Type+Concern.swift` | `Cotejo+Handlers.swift` |
| 플랫폼 분기 파일 | `Type-platform.swift` | 쓰지 않는다. 1차는 iOS와 macOS가 코드를 공유하지 않는다 |
| 테스트 | `FeatureTests.swift` | `HandshakeTests.swift` |
| 불변식 테스트 | `*GuardTests.swift` | `BridgeGuardTests.swift` |
| 생성 파일 | `*.generated.swift` | 1차에 없다 |

역할 접미사는 어휘를 고정한다. `*Listener`, `*Connector`, `*Session`, `*Store`,
`*Controller`. 같은 역할에 다른 접미사를 쓰지 않는다.

## 동시성

**모든 타겟이 strict concurrency 아래 있다. 그걸 켜는 것은 `// swift-tools-version: 6.0`
한 줄이다.** 그 줄이 타겟을 Swift 6 언어 모드에 넣고, 거기서는 이미 완전히 켜져 있다.

`swiftSettings: [.enableUpcomingFeature("StrictConcurrency")]`는 **쓰지 않는다.** 그건
Swift 6 이전에 미리 켜보는 스위치라 지금은 아무것도 하지 않는다. 전역 `var`를 심고 그 줄이
있을 때와 없을 때를 빌드하면 같은 에러가 난다. 새 타겟에 복사할 줄은 없다.

Xcode 앱 타겟도 `SWIFT_VERSION = 6.0`으로 같은 자리에 선다. 다만
`SWIFT_DEFAULT_ACTOR_ISOLATION = MainActor`와 `SWIFT_APPROACHABLE_CONCURRENCY = YES`가 켜져
있어 **기본 격리가 SPM 타겟과 다르다.** UI 타겟에는 그게 맞는 기본값이므로 그대로 둔다.

그 결과로 소켓 레이어는 `@unchecked Sendable` + `NSLock`이 된다. `DispatchIO`와 BSD 소켓은
actor로 감싸기 어렵고, 감싸도 이득이 없다. `@unchecked Sendable`을 쓸 때는 **무엇이 그
안전을 보장하는지 한 줄로 적는다.**

```swift
/// Accessed only by callbacks on the stream's serial queue.
private final class ReadBuffer: @unchecked Sendable { }
```

`actor`는 연결 센터처럼 상태가 많고 I/O가 아닌 곳에만 쓴다.

## 테스트

swift-testing을 쓴다. `XCTest`는 쓰지 않는다.

```swift
@Test("Hello 버전이 다르면 연결을 거절한다")
func rejectsVersionMismatch() { }
```

테스트 이름은 **무엇이 깨졌는지 읽히게** 쓴다. 실패 메시지가 다음 사람에게 주는 유일한
정보다.

불변식 테스트와 동작 테스트를 접미사로 구분한다. `*GuardTests`는 구조가 깨졌을 때 실패하고,
`*Tests`는 동작이 틀렸을 때 실패한다.

**`#expect`의 메시지가 그 규칙의 유일한 설명이다.** 무엇이 틀렸는지와 왜 그게 규칙인지를
같이 넣는다. 테스트가 깨졌을 때 다음 사람이 읽는 문장이 그것뿐이다.

```swift
#expect(
  Envelope.Kind.allCases.count == 5,
  """
  A feature does not get its own wire message. Adding a sixth kind means a feature \
  leaked into the protocol; it belongs in the name carried by `invoke` instead.
  """
)
```

이런 테스트는 드리프트 감시 장치이고 완전한 분석기가 아니다. 성실한 실수를 잡는 것이
목적이다. 무엇이 실제로 강제되는지는 [harness.md](harness.md)에.

## 플랫폼 분기

**1차에는 `#if os(...)` 분기를 쓰지 않는다.**

`CotejoModel`은 플랫폼을 모른다. `CotejoTransport`는 Darwin 소켓만 쓴다. `CotejoKit`은
iOS, `CotejoHostService`는 macOS다. 분기 대신 **타겟을 나눈다.**

`#if DEBUG`는 예외다. SDK 연동 지점에 쓴다.

손으로 유지하는 플랫폼 가드는 수백 개가 되면 아무도 검증하지 못한다. Pulse의 `PulseUI`는
`os()` 가드가 314개인데 그중에 `#if os(iOS) && os(macOS) || os(visionOS)` 가 섞여 있다.
앞의 두 조건은 동시에 성립할 수 없다.
