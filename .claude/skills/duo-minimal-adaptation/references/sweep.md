# 쓸어 담기 — 로그인 없이 화면을 자세마다 찍는 법

깨짐을 확인하려면 화면이 듀오에 떠야 한다. 그런데 앱의 안쪽 화면은 로그인과 네비게이션 뒤에
있고, 그걸 자동으로 통과하는 방법은 레포마다 다르다.

**통과하지 않는다. 화면을 직접 만들어 앱 창에 얹는다.**

## 왜 되는가

```
듀오 시뮬레이터
└─ 앱 프로세스
   └─ UIWindowScene            ← 힌지·카메라·바 정보가 여기 붙어 있다
      ├─ 원래 창 (로그인 화면)   ← 쓰지 않는다
      └─ 우리가 만든 창  ★       ← UIWindow(windowScene:)
         └─ 대상 화면(스텁)
```

핵심은 한 줄이다.

```swift
UIWindow(windowScene: scene)   // 씬에 속한다 → 시스템이 앱 UI 로 취급한다
UIWindow(frame: ...)           // 어디에도 속하지 않는다 → 바도 예약 영역도 없다
```

씬에 속한 창이면 시스템이 세로 바를 세우고 힌지를 보고한다. 앱의 화면 흐름을 타지 않으므로
로그인도 탭도 필요 없다.

## 씬 고르기

듀오는 디스플레이가 둘이라 씬이 여럿일 수 있다. `.first` 로 집으면 꺼진 쪽을 잡는다.

```swift
let scene = UIApplication.shared.connectedScenes
  .compactMap { $0 as? UIWindowScene }
  .flatMap(\.windows)
  .first { $0.isKeyWindow }?      // 지금 보이는 창
  .windowScene
```

## 루프

창은 하나만 만들고 `rootViewController` 만 바꾼다.

```swift
let window = UIWindow(windowScene: scene)
window.makeKeyAndVisible()

for screen in screens {
  window.rootViewController = UIHostingController(rootView: screen.make())
  window.layoutIfNeeded()

  try? await Task.sleep(for: .milliseconds(700))   // ← 반드시

  // 측정
  let inset = window.safeAreaInsets
  let edge = window.traitCollection.verticalBarEdge
  let division = window.reservedRegions(kind: .division, options: [.includeInactive])

  // 렌더
  let image = UIGraphicsImageRenderer(bounds: window.bounds).image { _ in
    window.drawHierarchy(in: window.bounds, afterScreenUpdates: true)
  }
}
```

자세는 테스트 밖에서 바꾸고, 자세마다 앱을 한 번 실행한다.

```
fold closed  + portrait   → 실행 → N장
fold closed  + landscape  → 실행 → N장
fold open    + portrait   → 실행 → N장
fold open    + landscape  → 실행 → N장
```

**화면이 300개여도 앱 실행은 4회다.**

## 밟게 되는 함정 다섯

| 증상 | 원인 | 고침 |
| --- | --- | --- |
| `simctl create` 가 `Incompatible device` | 일반 `iOS-27-2` 런타임에는 Duo 가 없다. **전용 런타임이 따로 있다** | `check_env.py` 가 찍어주는 식별자를 쓴다 |
| 모드가 아예 안 돌아감 | `simctl launch APP KEY=VAL` 은 **실행 인자**다 | 환경변수는 `SIMCTL_CHILD_` 접두사 |
| PNG 가 전부 흰 종이 | `drawHierarchy` 는 시스템이 합성하는 창이 필요하다 | 씬에 붙이거나, 떨어진 창이면 `layer.render(in:)` |
| `division=0 occlusion=0` | 창을 만든 **직후**에 읽었다 | 레이아웃이 끝날 때까지 기다린 뒤 읽는다 |
| 명령이 안 끝남 | `--console-pty` 는 앱이 죽을 때까지 붙어 있다 | 분리 실행하고 파일로 회수 |

네 번째가 제일 조용하다. 값이 0 으로 나와도 오류가 아니라서, 기다리지 않으면 "힌지 없음"을
사실로 적게 된다.

## 자세 이름은 창에서 읽는다

`fold` 에 무엇을 요청했든, 라벨은 **실제 창 크기**로 붙인다. 요청과 실제가 어긋날 때 라벨이
거짓말하는 것을 막는다.

```swift
let wide = size.width > size.height
let inner = max(size.width, size.height) > 800
"\(inner ? "inner" : "outer")-\(wide ? "landscape" : "portrait")"
```

## 남는 비용 — 스텁

위 전부가 전제하는 것이 하나 있다. **대상 화면을 생성할 수 있어야 한다.**

```swift
HomeView(store: .stub)   // ← 이 .stub 을 누가 만드나
```

의존성 없는 화면이면 공짜다. 스토어·DI 를 요구하면 그 수만큼 더미를 써야 하고, **그게 이
방법의 진짜 비용**이다. 레포가 얼마나 준비돼 있는지는 등록된 의존성 수 대비 preview/test 값의
비율로 미리 가늠할 수 있다.

## 못 하는 것

| | |
| --- | --- |
| 탭·스크롤 **이후**의 화면 | 상태를 바꿔 다시 그리는 것은 되지만, 실제 조작은 앱 주행이 필요 |
| 전환 애니메이션 | |
| 제스처 | 시뮬레이터로도 부정확하다. 실기기 |
