# Vertical controls

판정이 `Vertical controls` 일 때 읽는다. 이름은 [../../../docs/apis.md](../../../docs/apis.md)
에 있고 **쓰기 전에 헤더에서 확인한다.**

## 바가 세로로 서는 자세

| 어디 | 바 |
| --- | --- |
| 외부 화면 (닫힘) | **세로** |
| 내부 화면, 세로 | **가로.** 위아래가 충분하다. Apple 이 집어 둔 예외 |
| 내부 화면, 가로 | **세로** |
| split view 의 sidebar · content 열 | 가로 |
| split view 의 detail 열 | 세로 |
| 외부 화면의 시트 | 기본 세로 |
| 내부 화면의 시트 | 가로 |

**바는 하드웨어를 따라간다.** 카메라 쪽에 서므로 **닫은 기기를 돌리면 왼쪽에 온다.** 오른쪽에
있다고 가정한 코드는 절반의 경우에 틀린다. 좌우를 뒤집는 언어에서도 **물리적 변은 같다.**

## 이 동작은 켜는 API 가 없다

**iOS 27.1 SDK 이상으로 빌드하면 시스템이 한다.** deployment target 이 낮아도 받는다.
`if #available(iOS 27.1, *)` 로 감싸는 것은 **조정하는 API 쪽**이지 동작이 아니다.

조건은 하나다. **바의 내용이 네비게이션 컨테이너에 실려 있을 것.**

| | |
| --- | --- |
| SwiftUI | `NavigationStack` · `NavigationSplitView` 에 붙인 `.toolbar { }` |
| UIKit | `UINavigationController` 안의 뷰컨에 설정한 `navigationItem` · 툴바 항목 |

직접 놓은 `UIToolbar`, 자작 하단 `HStack`, 서브뷰로 더한 `UITabBar` 는 **참여하지 않는다.**

## 1. 탭바를 먼저 본다

**시스템이 좁은 자세에서 먼저 지키는 바가 탭바다.** 기본 compression behavior 가 탭바를
남기고 바 항목 쪽을 밀어낸다. 헤더 원문이 `On iOS, this behavior prefers the tab bar` 다.

자작 탭바는 **그 대상이 아니다.** 띠는 비고, 탭은 하단에 가로로 그대로 남는다.

**고치는 지점은 하나인데 덮는 화면은 탭 안의 전부다.** 지점당 효과가 제일 크고, 그래서
상단 바보다 먼저 본다.

| | |
| --- | --- |
| 컨테이너로 옮긴다 | `UITabBarController` · `TabView`. **그것만으로 자리를 받는다** |
| 자작으로 남긴다 | 누르고 있을 때 각 탭의 라벨을 보여 주는 것 같은 세부까지 **전부 직접 만든다** |

### 버전으로 가르지 않는다

```swift
if #available(iOS 27, *) { TabView { … } } else { <자작 탭바> }   // 하지 않는다
```

| | |
| --- | --- |
| 둘 다 **새 API 가 아니다** | 예전부터 있다. 가를 이유가 없다 |
| 27 에서 달라지는 것은 **자리뿐** | 같은 코드가 듀오에서 알아서 변으로 간다 |
| 가르면 **탭바를 둘 유지한다** | OS 에 따라 생김새가 갈린다 |

**진짜 비용은 버전이 아니라 생김새다.** 시스템 탭바로 가면 듀오만이 아니라 **모든 아이폰에서**
모양이 바뀐다. 그건 디자인 결정이지 기술 결정이 아니다. 2차이고, 범위가 앱 전체이므로
[duo-fix](../SKILL.md) 의 「언제 묻나」 셋째 칸이다.

## 2. 상단 바를 옮긴다

**앱이 어디까지 와 있는지부터 센다.** 비용이 지점 하나에서 화면 수만큼까지 벌어진다.

| 앱이 | 하는 것 | 비용 |
| --- | --- | --- |
| 이미 컨테이너가 주는 바를 쓴다 | 항목에 축과 자리만 준다 (3) | 지점 하나 |
| 바는 시스템, 항목이 글+그림 커스텀 뷰 | 항목을 바꾼다 (3) | 항목 수만큼 |
| 바 자체를 뷰로 그렸다 | 항목을 `navigationItem` 으로 옮긴다 | **공용 컴포넌트면 지점 하나**, 화면마다면 화면 수만큼 |

**키보드 accessory 바는 올리지 않는다.** 키보드에 붙여 둔다.

| 무엇이 | 어디로 |
| --- | --- |
| 뒤로, 닫기 | `navigationItem`. **세로 축 맨 위** |
| 그다음 눈에 띄는 동작 (완료) | 그 아래 |
| 바가 없거나 `fullScreen` 인 화면 (스플래시, 로그인) | 바를 만들지 않는다. **배경을 띠까지 늘린다** |

```swift
// SwiftUI
.toolbar { ToolbarItem(placement: .cancellationAction) { ... } }

// UIKit 은 두 줄이 한 짝
navigationItem.leftItemsSupplementBackButton = false
navigationItem.leadingItemGroups = [UIBarButtonItemGroup(...)]
```

**생김새는 따라간다.** 바탕색·서체·뒤로 아이콘·커스텀 뷰는 `UINavigationBarAppearance` 와
`titleView` 로 넘어간다. **확인하고 안 넘어가는 것만 잃는 것에 적는다.**

**유지는 예외다.** 구조가 표준에 안 맞아 다시 못 만들 때만 `verticalBarEdge` 를 구독해 직접
옮긴다. 그러면 **세로 배치를 앞으로 계속 앱이 책임진다.**

## 3. 항목이 세로 바에 가려면

**세로 바에는 아이콘이 들어간다.**

| 어디 | 무엇으로 그려지나 |
| --- | --- |
| 세로 바 | **아이콘** |
| 가로 바 | 아이콘 또는 타이틀. 아이콘 우선 |
| 넘침 메뉴 | 아이콘 **과** 타이틀 |

| 항목이 | 하는 것 |
| --- | --- |
| **글자만 있다** (`완료`, `취소`) | **심볼을 붙인다.** 글은 그대로 둔다. 넘침 메뉴가 그 글을 쓴다 |
| 심볼 하나로 설 수 있다 | 그게 제일 낫다. 숫자는 `badge` 로 |
| 세로 표현이 있는 커스텀 뷰 | `axisBehavior = .verticalPreferred` |
| 넓어야 뜻이 있는 것 (segmented control) | `.horizontalOnly` |

**`accessibilityLabel` 은 타이틀의 대체재가 아니다.** VoiceOver 에 가는 값이고 시스템이 표현을
고르는 데 쓰이지 않는다.

**글이 심볼을 보충만 하는지, 그 자체가 정보인지 본다.** 공유 아이콘 옆의 "공유" 는 보충이라
떼면 되고, 합계 금액을 보여 주는 장바구니 버튼은 정보라 가로 바에 남긴다.

```swift
// 숫자는 라벨이 아니라 badge 로. 그래야 세로 바에 설 수 있다
Button { showInbox() } label: { Label("Inbox", systemImage: "tray") }
    .badge(unreadCount)

// UIKit
item.badge = .count(unreadCount)
item.badge = .indicator()   // 점만
```

## 4. 순서와 넘침

세로 축 맨 위는 **주 네비게이션(뒤로·닫기)** 몫이고, 그다음이 눈에 띄는 동작이다.

| | |
| --- | --- |
| 기본 넘침 순서 | **아래에서 위로** |
| 순서를 바꾼다 | `visibilityPriority(_:)` / `UIBarButtonItemVisibilityPriority`. **그룹 먼저**, 더 잘게 필요할 때 항목 |
| 뒤쪽에 고정 | `.topBarPinnedTrailing`. 검색이 돌아 자리가 모자랄 때만 넘침으로 간다 |
| 늘 넘침에 둘 동작 | `ToolbarOverflowMenu` / `additionalOverflowItems` |
| 묶기 | `ToolbarItemGroup` · `UIBarButtonItemGroup`. **간격을 직접 주지 않는다** |

```swift
// UIKit 의 넘침 추가 항목은 UIDeferredMenuElement 로 감싼다
navigationItem.additionalOverflowItems = UIDeferredMenuElement({ provider in
    provider(self.persistentOverflowItems())
})
```

**앱이 자기 "…" 메뉴를 갖고 있으면 시스템 것에 합친다.** iPhone 에서 "…" 는 넘침의 기호이니
다른 메뉴에는 다른 심볼을 준다.

**넘침은 듀오만의 일이 아니다.** 외부 화면을 눕히거나 키보드가 뜨면 똑같이 넘친다.

## 5. 툴바와 탭바가 같이 못 설 때

| 값 | 무엇을 남기나 |
| --- | --- |
| `.automatic` (기본) | **탭바.** 바 항목이 넘침으로 밀린다 |
| `.prefersTabBar` | 같은 것을 명시 |
| `.prefersToolbarItems` / UIKit `.prefersBarItems` | **바 항목.** 탭바를 줄인다 |

**그 화면이 무엇을 위한 것인지로 고른다.** 돌아다니는 화면이면 탭을 남기고, 일을 끝내는
화면이면 조작을 남긴다.

```swift
navigationItem.verticalBarCompressionBehavior = .prefersBarItems
```

## 6. 세로 바를 안 쓰는 화면

```swift
NavigationStack { ContentView().toolbarVerticalBehavior(.disabled) }

override var preferredVerticalBarBehavior: UIVerticalBarBehavior { .disabled }
```

**진짜 가로가 맞는 화면만이다.** 전체화면 동영상 플레이어, 계산기처럼 스크롤 안 하는 화면,
내용이 아래쪽에 몰린 한 페이지짜리 앱, 바 항목이 닫기 하나뿐인 시트.

**화면마다 정하고 움직이지 않는 값으로 다룬다.** 이동할 때마다 켜고 끄거나 뷰 상태로 바꾸면
바가 나타났다 사라져 조작이 어디 있는지 알 수 없게 된다. 한 화면에서 바를 숨기고 싶으면
`toolbarVisibility(_:for:)` 를 쓴다. **레이아웃 형태를 안 바꾸고 숨긴다.**

실제로 먹는 값은 컨테이너가 정한다. `NavigationStack` 은 맨 위 뷰, `TabView` 는 선택된 뷰,
`NavigationSplitView` 는 맨 뒤 열.

## 7. 바 옆에 자기 UI 를 둘 때

```swift
@Environment(\.toolbarVerticalEdge) var edge   // HorizontalEdge?

FloatingToolPalette()
    .frame(maxWidth: .infinity, alignment: edge == .trailing ? .trailing : .leading)
```

**지금 바가 보이는지와는 무관하다.** 시스템이 세로 바를 결코 두지 않는 곳에서는 `nil` 이다.

## 8. 투명도를 줄이면 배경이 붙는다

세로 바에는 기본적으로 스크롤 가장자리 효과가 없다. 그런데 손쉬운 사용의 **"투명도 줄이기"**
를 켜면 배경을 그린다. **커스텀 뷰 내용은 둘 다에서 읽혀야 한다.** 한 번 켜고 돌아본다.

**간격을 직접 더하지 않는다.** 늘어나는 `Spacer` 는 세로 축에서 크기 0 으로 찌그러진다.
그룹이 이미 간격을 준다.

## 안 하는 것

| | |
| --- | --- |
| **OS 버전으로 바를 가르기** | 구현이 둘이 되고 보통 iPhone 까지 바뀐다 |
| 기본 바 배치를 덮어쓰기 | 세로 바가 듀오의 중심 형태다 |
| 공용 네비바 래퍼를 새로 만들기 | **그 래퍼도 커스텀 컨테이너다.** 같은 자리로 돌아온다 |
| 바가 trailing 에 있다고 가정 | 닫고 돌리면 왼쪽이다 |
