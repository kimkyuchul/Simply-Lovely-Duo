# Readable width

판정이 `Readable width` 일 때 읽는다.

## 한 이름 밑에 셋이 있다

**먼저 어느 것인지 가른다.** 하나로 처리하면 둘은 엉뚱한 데를 고친다.

| 늘어난 것이 | 진짜 문제 | 거는 것 |
| --- | --- | --- |
| **긴 글** | 한 줄에 글자가 너무 많아 눈이 되돌아온다 | 본문 뷰에 폭 상한. UIKit 은 `readableContentGuide` 먼저 |
| **한 행이 양끝으로 벌어짐** | `HStack` 가운데 `Spacer`. 행 하나 문제다 | **그 행만.** `Spacer` 를 빼거나 행에 상한 |
| **카드·그리드가 한 줄에 하나씩 거대** | 열 수가 안 는다 | **열 수를 창이 정하게.** 최소 카드 폭만 준다 |

세 번째에 폭 상한을 걸면 **반대 방향**이다. Apple 이 넓은 화면에서 바라는 것은 "같은 것을
가운데" 가 아니라 **"더 보여 주기"** 다. 접힌 자세에서 한쪽 패널이 통째로 비는 일이 여기서
난다.

## 상한은 "많아야" 다

| | 뜻 | 창이 402 일 때 |
| --- | --- | --- |
| `frame(width: 520)` | 무조건 520 | **520.** 넘쳐서 잘린다 |
| `frame(maxWidth: 520)` | **많아야 520** | 402. 그대로 |

Apple 이 금지한 것은 앞쪽이다. **고정 폭과 특정 화면에 묶인 값.** 뒤쪽은 여전히 리사이즈하는
레이아웃이고, 좁은 창에서는 아무 일도 안 한다.

## 1. 긴 글

**UIKit 은 `readableContentGuide` 를 먼저 본다.** Apple 이 2015년부터 이름 붙여 둔 것이고
헤더가 그대로 적는다. 읽기 쉬운 폭으로 묶인 **가운데 영역**.

| | `readableContentGuide` | 상수 |
| --- | --- | --- |
| 숫자 | **Apple 이 정한다** | 우리가 정한다 |
| Dynamic Type | **글자를 키우면 같이 넓어진다** | 안 바뀐다 |
| 쓸 수 있는 곳 | UIKit 만 | 둘 다 |
| 글 아닌 것 | 좁을 수 있다 | 원하는 값 |

```swift
// UIKit. 제약 넷이 한 짝이다
NSLayoutConstraint.activate([
    body.centerXAnchor.constraint(equalTo: view.centerXAnchor),
    body.widthAnchor.constraint(lessThanOrEqualToConstant: 520),
    body.leadingAnchor.constraint(greaterThanOrEqualTo: guide.leadingAnchor),
    body.trailingAnchor.constraint(lessThanOrEqualTo: guide.trailingAnchor),
])
let grow = body.widthAnchor.constraint(equalTo: guide.widthAnchor)
grow.priority = .defaultHigh      // 상한에 지는 우선순위
grow.isActive = true
```

`guide` 는 `view.safeAreaLayoutGuide`. **채우기가 없으면 좁은 창에서 뷰가 안 늘어난다.**
상한은 required, 채우기는 high. 좁으면 채우기가 이기고 넓으면 상한이 이긴다.

```swift
// SwiftUI. 세 줄이 한 짝
콘텐츠
  .frame(maxWidth: 520)        // 안쪽: 많아야 520
  .frame(maxWidth: .infinity)  // 바깥쪽: 남는 자리를 먹고 안쪽을 가운데로
  .background(Color.surface)   // 배경: 그 바깥에
```

### 여백은 그 뷰의 배경이다

**그 뷰는 전체 폭을 그대로 들고 자기 배경을 칠한다. 묶이는 것은 안의 콘텐츠다.** 여백을
부모한테 미루면 그 화면이 자기 배경을 책임지지 않게 되고, 부모가 무엇을 칠하는지에 따라
결과가 달라진다.

**그래서 배경을 붙이는 순서가 중요하다.**

```swift
// 틀림. 배경이 콘텐츠를 따라 520 으로 줄어든다
콘텐츠.background(Color.surface).frame(maxWidth: 520).frame(maxWidth: .infinity)

// 맞음. 묶고, 채우고, 그다음 배경
콘텐츠.frame(maxWidth: 520).frame(maxWidth: .infinity).background(Color.surface)
```

UIKit 도 같다. **루트 뷰를 묶지 않는다.** 루트는 전체 폭으로 두고 `backgroundColor` 를
그대로 들게 한 뒤, 그 안의 콘텐츠 컨테이너에 위 제약을 건다. 루트를 묶으면 양옆에 창
바탕이 비친다.

```
view            전체 폭 · backgroundColor      ← 여백이 여기 보인다
└ content       maxWidth 520 · centerX
```

## 2. 한 행이 벌어진다

이름과 값이 양끝으로 멀어지는 것은 **줄 길이 문제가 아니다.** 본문 전체를 묶으면 다른 행까지
같이 줄어든다. **그 행만** 고친다.

## 3. 카드와 그리드

**최소 카드 폭만 말하고 열 수는 창이 세게 한다.**

```swift
LazyVGrid(columns: [GridItem(.adaptive(minimum: 280))]) { ... }
```

창이 951 이면 세 열, 466 이면 한 열. Apple 이 말하는 "allow the existing layout to expand" 가
이것이다.

**열 수는 짝수가 좋다.** 그래야 접힘선에서 내용이 깔끔하게 나뉜다. 지금 접혀 있는지와
무관하게 성립해야 하니, 판단할 때는 비활성 영역까지 본다.

```swift
let regions = proxy.reservedRegions(kind: .division, options: .includeInactive)
```

**듀오의 접힘선은 평평할 때 폭이 0 이다.** 그래서 `.includeInactive` 로 **어디에 올지**를 미리
알고 맞춰 두면, 접힐 때 레이아웃이 안 튄다.

`UICollectionViewFlowLayout` 으로 셀 크기를 직접 계산한다면
[safe-area.md](safe-area.md) 의 `adjustedContentInset` 과 `invalidationContext` 도 같이 본다.

## 4. 숫자가 필요할 때 520pt

기본값이다. 앱이 다른 값을 원하면 바꾼다.

| 창 | 520 상한이 하는 일 |
| --- | --- |
| 402 (iPhone 세로) | **아무것도** |
| 466 (외부 세로) | **아무것도.** 좁은 자세는 그대로다 |
| 669 | 양옆 74pt 씩 |
| 678 | 79pt |
| 951 | 215pt |

**좁은 자세를 안 건드리면서 넓은 자세 셋에 전부 걸리는 값**이면 된다. `466 이상 669 미만` 이
그 구간이고, 바꿀 때는 **구간 안인지만** 본다. 벗어난 값은 조용히 아무 일도 안 한다.

**다른 숫자는 지어내지 않는다.** 근거를 못 대면 묻는다.

## 크기는 화면이 아니라 입을 것을 기준으로

```swift
// 틀림. 창이 바뀌면 화면 치수는 뜻을 잃는다
let width = UIScreen.main.bounds.width * 0.4

// 맞음. 입을 것이 크기를 제안한다
GeometryReader { proxy in Rectangle().frame(width: proxy.size.width * 0.4) }
```

나쁜 것은 `GeometryReader` 가 아니라 **화면을 읽는 것**이다. 입을 것 기준의 비율 여백은
괜찮다. 비율만 계산하려고 둔 `GeometryReader` 는 `containerRelativeFrame(_:alignment:)` 로
그대로 바꿀 수 있다. 가장 가까운 입을 것의 크기에서 safe area 를 뺀 값으로 잰다.

## 안 하는 것

| | |
| --- | --- |
| 셋을 한 도구로 | 카드에 폭 상한을 걸면 반쪽이 빈다 |
| 숫자를 열한 군데에 쓰기 | 선언은 한 곳. 값도 한 곳 |
| 스크롤 뷰를 묶기 | [safe-area.md](safe-area.md) |
| 기기를 묻는 분기 | Apple 이 명시적으로 금지했다. 새 폼팩터에 안 살아남는다 |
