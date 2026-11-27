# Safe area

판정이 `Safe area` 일 때 읽는다.

## 좌우가 다르다

세로 바가 **한쪽 변에만** 서니 마주 보는 변의 인셋이 다르다. 레이아웃 마진과 content inset 도
마찬가지다. **창을 리사이즈해서는 안 나오고 듀오에서만 나오는 깨짐이다.**

```swift
// 틀림. 좌우가 같다고 가정했다
let width = view.bounds.width - view.safeAreaInsets.left * 2

// 맞음. 변마다 다룬다
let width = view.bounds.inset(by: view.safeAreaInsets).width
```

**세로 고정 앱이 제일 노출돼 있다.** 위아래 인셋만 흘러와서, 좌우를 생각하고 쓴 자리가
코드 어디에도 없다.

내부 화면을 Split View 로 두 앱이 나눠 쓰면 **반대쪽 변에도 인셋이 붙는다.**

## 무엇을 안에 넣고 무엇을 밖에 두나

```
조작 요소와 전면 콘텐츠   safe area 안
배경                      safe area 밖. 바 뒤까지
```

**어기면 사진에 다르게 나온다. 양쪽을 다 본다.**

| 사진에서 | 무엇을 어겼나 | 어디로 |
| --- | --- | --- |
| 버튼이나 글이 띠에 걸쳐 **가려진다** | 조작이 밖으로 나갔다 | **안으로** |
| 띠에 **흰 줄이 보인다.** 지도·이미지가 그 앞에서 끊긴다 | 배경이 덜 갔다 | **밖으로** |

둘째가 놓치기 쉽다. 바는 제대로 섰는데 그 뒤가 비어 있어서, 고쳐 놓고도 **덜 고친 것처럼
보인다.** 배경 면만 끝까지 보내고 그 위의 조작은 그대로 둔다.

```
지도 면        가로 변을 superview 로      ← 배경
지도 위 버튼   safeAreaLayoutGuide 로       ← 조작
```

SwiftUI 는 처음부터 콘텐츠를 안에 넣으니 **조심할 것은 배경 쪽**이다. `ignoresSafeArea()` 는
**배경 층에만** 붙인다.

전체 폭 배경이나 헤더와, 인셋 안에서 스크롤하는 콘텐츠는 **같이 써도 된다.** 그때 **누를 수
있는 것은 전부 스크롤 영역 안**에 둔다.

바 아래까지 깔고 싶은 히어로 이미지에는 `backgroundExtensionEffect()` (SwiftUI) 나
`UIBackgroundExtensionView` (UIKit). 뷰를 거울처럼 비추고 흐려서 넓히므로 **콘텐츠는 인셋 안에
둔 채** 끝까지 깔린 것처럼 보인다. **한 화면에 배경 요소 하나 정도로 아껴 쓴다.**

### 배경을 깔아도 조작은 된다. 그래도 거기 두지 않는다

**safe area 는 그리는 경계지 터치 경계가 아니다.** 띠까지 늘린 뷰도 터치를 받는다. 막히는
것은 그 위에 바 버튼이나 상태 막대가 **덮여 있을 때**뿐이고, 그 사이 빈 자리는 뒤 뷰가 받는다.
지도를 띠까지 깔면 거기서도 끌린다.

그래도 **눌려야 하는 것은 거기 두지 않는다.**

| | |
| --- | --- |
| 자리가 바뀐다 | 바가 카메라를 따라가니 기기를 돌리면 반대쪽에 온다. Live Activity 가 오면 영역이 커진다 |
| 가려진다 | 지도 핀이 그 띠에 떨어지면 안 보이고 못 고른다 |
| 손이 안 간다 | Apple 이 조작을 안에 넣으라는 이유가 가림만이 아니라 **닿기**다 |

규칙은 **"안 눌린다"** 가 아니라 **"눌려야 하는 것을 거기 두지 않는다"** 다. 배경을 넓히는
것은 보이게 하려는 것이지 거기서 조작하게 하려는 것이 아니다.

> 조작을 밖에 두는 인정된 방법이 하나 있다. `reservedRegions` 를 읽어 **그 영역만 피해서**
> 직접 배치하는 것. 그러면 바가 설 변과 카메라와 접힘선을 **앞으로 계속 앱이 책임진다.**
> 최소 대응이 아니다.

## 가운데 정렬을 먼저 본다

가로에 조작 요소가 있으니 **대부분의 내용은 가려지지 않게 밀어야 한다.** 가로 safe area
인셋에 맞춰 두면 밀림이 저절로 붙는다.

화면 전체 가운데 정렬로 둬도 되는 것은 **스크롤하지 않는 몰입형 화면**뿐이고, 그것도 오른쪽
조작 요소가 누를 수 있는 것을 가리지 않는다고 확인했을 때다.

## 스크롤 뷰: `contentInset` 이 아니라 `adjustedContentInset`

셀 크기나 열 폭을 직접 계산하는 코드가 **`contentInset` 만 보고 있으면 듀오에서 틀린다.**
safe area 가 생겼기 때문이다.

```swift
// 틀림
let available = collectionView.bounds.width - contentInset.horizontal

// 맞음. safe area 가 합쳐진 값
let available = collectionView.bounds.width - collectionView.adjustedContentInset.horizontal
```

**스크롤 뷰 자체에 폭 상한을 걸지 않는다.** 가운데 520 안에서만 스크롤되고 양옆은 긁어도 안
움직인다. 스크롤 뷰는 전체 폭, **안의 콘텐츠만** 묶는다.

## 접었다 펼 때 레이아웃이 안 따라온다

`UICollectionViewFlowLayout` 이 **바뀌기 전 bounds 로 계산한 값을 그대로 쓰는** 경우가 있다.

| 흔히 시도하는 것 | 왜 안 되나 |
| --- | --- |
| trait 변화 감지 → `reloadData` | **trait 이 bounds 보다 먼저 온다.** 그 시점의 bounds 는 아직 옛날 값이다 |
| bounds 를 KVO 로 구독 | 갱신 주기와 어긋난다 |
| **`invalidationContext(forBoundsChange:)` 를 오버라이드** | **여기가 맞다** |

```swift
override func invalidationContext(
    forBoundsChange newBounds: CGRect
) -> UICollectionViewLayoutInvalidationContext {
    let context = super.invalidationContext(forBoundsChange: newBounds)
    if let old = collectionView?.bounds.width, old != newBounds.width,
       let flow = context as? UICollectionViewFlowLayoutInvalidationContext {
        flow.invalidateFlowLayoutDelegateMetrics = true
    }
    return context
}
```

`invalidateFlowLayoutDelegateMetrics` 를 세우면 `prepare` 와
`layoutAttributesForElements` 가 돌 때 **`sizeForItemAt` 을 다시 묻는다.** 저장해 둔 크기를
재사용하지 않는다.

**첫 번째가 실패하는 이유를 기억해 둔다.** "trait 이 바뀌면 다시 계산" 은 듀오 대응의 흔한
첫 수인데, 그 순간 bounds 는 아직 안 바뀌었다.

## UIKit 의 레이아웃 마진

iOS 27.1 부터 보통 `UIView` 의 기본 레이아웃 마진은 **0** 이다. 뷰 컨트롤러는 여전히 루트
뷰에 `systemMinimumLayoutMargins` 를 준다. 물려받아야 하는 서브뷰에는
`preservesSuperviewLayoutMargins = true` 가 필요하다.

## 안 하는 것

| | |
| --- | --- |
| **폭을 묶자고 화면의 safe area 를 줄이기** | 배경과 꽉 채우는 콘텐츠와 자식 전부가 같이 줄어든다 |
| 스크롤 뷰 자체를 묶기 | 가운데에서만 스크롤된다 |
| 좌우 인셋을 하나로 계산 | `left * 2` 는 듀오에서 반드시 틀린다 |
| `contentInset` 으로 셀 크기 계산 | safe area 가 빠진다 |
