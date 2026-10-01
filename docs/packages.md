---
summary: "패키지 2개, 제품 3개, 타겟 구성과 의존성 규칙. 앱 번들 빌드 방식."
read_when:
  - 모듈이나 타겟을 추가할 때
  - 의존성 방향이 헷갈릴 때
  - 외부 의존성을 추가하려 할 때
  - 앱 번들 빌드나 Xcode 프로젝트를 건드릴 때
---

# 패키지와 제품

## 패키지는 둘이다

```text
Package.swift              SDK 측.  iOS + macOS
CotejoHost/Package.swift   호스트 측. macOS만. 루트를 .package(path: "..")로 의존
```

제품 경계가 아니라 **패키지 경계**로 나누는 이유는 둘이다.

**1. 의존성 격리가 전이적이다.** 호스트 측이 의존성을 하나 추가하면, 한 패키지였을 때는
SDK를 쓰는 앱의 `Package.resolved`가 그걸 받는다. 링크하지 않아도 resolve된다. 의존성
검토가 엄격한 조직에서는 resolve되는 패키지 하나하나가 공급망 검토 대상이다. 두 패키지면 `CotejoHost`의 의존성은 루트
패키지에 보이지 않는다.

**2. 의존성 방향이 resolution 시점 에러가 된다.** `CotejoHost`가 루트를 의존하므로 루트는
`CotejoHost`를 참조할 수 없다. SPM이 순환을 거부한다. 한 패키지면 누가 `CotejoKit`의
의존성에 `CotejoCore`를 넣는 것을 막는 게 테스트뿐이다. **경계는 테스트보다 컴파일러가
지키는 쪽이 강하다.**

## 루트 패키지

```text
platforms: iOS 16, macOS 14

제품
  CotejoKit       → CotejoKit, CotejoModel, CotejoTransport
  CotejoViewTree  → CotejoViewTree                            (2차)

타겟
  CotejoModel      의존성 0
  CotejoTransport  의존성 0
  CotejoKit        CotejoModel, CotejoTransport
  CotejoViewTree   CotejoModel                                (2차)
```

**앱이 링크하는 것은 `CotejoKit` 제품 하나다.** 그 안에 Model과 Transport가 들어간다.
모듈은 분리된 채로 남는다.

`CotejoViewTree`가 **타겟이 아니라 제품**인 이유: 앱 내부 접근성 트리를 읽으려면 private
API가 필요하다. 별도 제품이면 앱이 Release 구성에서 링크하지 않을 수 있고, 그러면 해당
심볼이 **Release 바이너리에 물리적으로 존재하지 않는다.** `#if DEBUG`로는 그 증명이
약하다. Pulse가 `PulseProxy`를 145줄 1파일짜리 독립 제품으로 떼어낸 이유도 같다.

## CotejoHost 패키지

```text
platforms: macOS 14
의존: .package(name: "Cotejo", path: "..")

제품
  CotejoHostService → CotejoHostService, CotejoCore

타겟
  CotejoHostService  CotejoKit 제품           폴링, 연결 목록, 세션 유지
  CotejoCore         CotejoModel만            Figma, diff, 리포트        (2차)
```

`CotejoCore`가 `CotejoTransport`를 의존하지 않는 것이 이 패키지에서 가장 중요한 규칙이다.
코어가 소켓을 모르면 소켓 없이 테스트된다.

## 의존성 규칙

```text
CotejoModel (0)        CotejoTransport (0)
   │   └────────┬───────────┘
   │        CotejoKit                    iOS. 앱이 링크한다
   │            ▲
   │      CotejoHostService               macOS
   │            ▲
   └─ CotejoCore                          macOS. Model만
                ▲
          Cotejo/ (xcodeproj)
```

규칙과 그 검사는 [harness.md](harness.md)에 있다. 요약하면:

- `CotejoModel`에 UI 프레임워크 금지 → Linux 테스트 타겟이 컴파일되지 않으면 위반
- `CotejoCore`에 소켓 금지 → 같은 방식
- 루트가 `CotejoHost`를 참조 금지 → SPM resolution 실패

## 외부 의존성은 0으로 시작한다

1차에 필요한 것은 Swift 6, BSD 소켓, Dispatch, Codable, swift-testing뿐이다.

의존성을 추가하려면 **어느 패키지에 넣는지**를 먼저 답해야 한다. 루트에 넣으면 SDK를 쓰는
모든 앱이 resolve한다. `CotejoHost`에 넣으면 Mac 측만 받는다. 기본값은 `CotejoHost`다.

## 앱 번들은 xcodeproj가 빌드한다

```text
Cotejo.xcodeproj
  ├── Cotejo        macOS 앱. CotejoHostService 제품을 링크
  └── ExampleApp    iOS 데모. CotejoKit 제품을 링크
```

SPM만으로 `.app`을 조립하는 방식도 있다. 하지만 **ExampleApp이 iOS 시뮬레이터에서 돌아야
하므로 `.xcodeproj`는 어차피 하나 생긴다.** 그러면 Mac 앱만 스크립트로 빼는 것은 순손실이
된다. 번들 조립 코드를 직접 쓰고도 `.xcodeproj`는 남는다.

목적은 `.xcodeproj`를 안 쓰는 것이 아니라 **`.pbxproj`를 안 건드리는 것**이다. 그래서
라이브러리는 전부 SPM에 두고 `.xcodeproj`는 앱 타겟만 담는다. 모듈 추가와 의존성 변경이
`Package.swift` 한 줄이 되고, `.pbxproj`는 앱 설정이 바뀔 때만 움직인다.

Tuist는 쓰지 않는다. 의존성이 하나 늘고, `tuist generate` 없이는 Xcode를 열 수 없어서
오픈소스 컨트리뷰터의 진입 장벽이 된다. 타겟이 적어 이득도 나지 않는다.

**Mac 앱은 샌드박스를 끈다.** 2차에 `/var/run/usbmuxd`를 열어야 하고 샌드박스 안에서는
불가능하다. 1차에 켜두면 그 사이에 쌓인 것들이 샌드박스를 전제하게 된다.

## 버전

버전 축은 **프로토콜 하나**다. `CotejoModel`에 상수로 둔다.

저장 포맷(`mapping.json`)이 생기면 축이 둘이 된다. 그때는 포맷이 바뀌면 캐시를 지운다.
`mapping.json`은 지문 매칭으로 재생성되므로 마이그레이션을 쓰지 않는다.
