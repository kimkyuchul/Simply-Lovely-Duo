# 듀오가 들고 온 API

**이름을 찾는 표다.** 쓰는 법은 헤더가 더 정확하고 항상 최신이니 **쓰기 전에 헤더에서 확인한다.**

```bash
SDK=$(xcrun --sdk iphonesimulator --show-sdk-path)
grep -rn "<이름>" "$SDK/System/Library/Frameworks/UIKit.framework/Headers"
grep -rln "<이름>" "$SDK/System/Library/Frameworks/" --include="*.swiftinterface"
```

**버전은 헤더가 적은 것만 옮겼다.** 빈 칸은 모르는 것이지 없는 것이 아니다.

**범위 칸은 이 플러그인의 최소 대응 기준이다.** `안 씀` 은 그 API 가 나쁘다는 뜻이 아니라
[duo-fix](../skills/duo-fix/SKILL.md) 의 움직임이 거기까지 가지 않는다는 뜻이다. 범위를
넓힐 때 어디를 보면 되는지 알라고 남겨 둔다.

**세로 바를 켜는 API 는 없다.** 켜는 법은 **최신 SDK 로 다시 빌드하고 네비게이션 컨테이너가
주는 바를 쓰는 것**이다. 직접 만든 `UIToolbar` · `UINavigationBar` · `UITabBar` 인스턴스의
내용은 **고려되지 않는다.** 여기 있는 것은 전부 이미 켜진 것을 **조정하는** 쪽이다.

다만 **바 항목 안의 커스텀 뷰는 다르다.** 기본값 `automatic` 은 내용을 보고 축을 정하는데,
**텍스트와 이미지를 같이 쓰는 커스텀 뷰는 가로에 묶어 둔다.** 세로 표현이 있으면
`axisBehavior = .verticalPreferred` 로 보낸다. 못 가는 것은 커스텀 **컨테이너**다.

| 항목이 | |
| --- | --- |
| **글자만 있다** | 세로 바는 아이콘을 쓴다. **심볼을 붙여야 거기 간다** |
| 심볼 하나로 설 수 있다 | **그게 제일 낫다.** 숫자는 `badge` 로 돌린다 |
| 세로 표현이 있는 커스텀 뷰 | `.verticalPreferred` |
| 심볼과 글을 오가는 것 | `.horizontalOnly`. 세로 바에서는 안 보이는 편이 낫다 |

## 바가 세로로 설 때

| 이름 | 버전 | 무엇 | 범위 |
| --- | --- | --- | --- |
| `UITraitCollection.verticalBarEdge` · `UIVerticalBarEdge` | 27.1 | 바가 **설** 변. 서 있다는 뜻이 아니다 | 씀 |
| `UITraitCollection.systemTraitsAffectingVerticalBarEdge` | 27.1 | `registerForTraitChanges` 에 넘긴다 | 씀 |
| `UIBarButtonItem.axisBehavior` · `UIBarButtonItemAxisBehavior` | 27.1 | 항목이 세로를 선호하게. `automatic` 은 내용을 보고 정한다 | 씀 |
| `UIBarButtonItemVisibilityPriority` | **27.0** | 오버플로 순서. 기본 `.standard` | 씀 |
| `UINavigationItem.verticalBarCompressionBehavior` · `UIVerticalBarCompressionBehavior` | 27.1 | 좁을 때 툴바와 탭바 중 무엇을 남길지. **기본 `automatic` 은 탭바를 남긴다** | 씀 |
| `UIViewController.preferredVerticalBarBehavior` · `UIVerticalBarBehavior` | 27.1 | 그 화면만 세로 바를 **안 쓰게** | 씀 |
| `UIViewController.setNeedsUpdateOfVerticalBarConfiguration` | | 위 값을 다시 읽게 한다 | 씀 |

SwiftUI 짝.

| 이름 | 어디 | 범위 |
| --- | --- | --- |
| `ToolbarItemAxisBehavior` · `axisBehavior(_:)` | SwiftUI | 씀 |
| `ToolbarItemVisibilityPriority` · `visibilityPriority(_:)` | SwiftUI | 씀 |
| `ToolbarVerticalBehavior` · `toolbarVerticalBehavior(_:)` | SwiftUI | 씀 |
| `ToolbarVerticalCompressionBehavior` · `toolbarVerticalCompressionBehavior(_:)` | SwiftUI | 씀 |
| `EnvironmentValues.toolbarVerticalEdge` · `VerticalEdge` | **SwiftUICore** | 씀 |

## 항목을 묶고 넘치게 하기

| 이름 | 어디 | 무엇 | 범위 |
| --- | --- | --- | --- |
| `UIBarButtonItemGroup` · `ToolbarItemGroup` | UIKit / SwiftUI | 관련 항목을 묶는다. **간격을 직접 주지 않는다** | 씀 |
| `UINavigationItem.leftItemsSupplementBackButton` | UIKit | 뒤로 버튼을 앞쪽 묶음으로 대체할 때 | 씀 |
| `ToolbarOverflowMenu` · `toolbarOverflowMenu(content:)` | SwiftUI | 늘 넘침 메뉴에 두는 동작 | 씀 |
| `UINavigationItem.additionalOverflowItems` | UIKit | 같은 것의 UIKit 쪽 | 씀 |
| `UINavigationItem.leadingItemGroups` | UIKit 16.0 | 앞쪽 묶음 | 씀 |
| `ToolbarItemPlacement.cancellationAction` | SwiftUI | **뒤로·닫기 자리.** 세로 축 맨 위로 간다 | 씀 |

## safe area

| 이름 | 어디 | 무엇 | 범위 |
| --- | --- | --- | --- |
| `UIView.safeAreaInsets` · `safeAreaLayoutGuide` · `GeometryProxy.safeAreaInsets` | UIKit / SwiftUI | **변마다 다르다.** 좌우를 같다고 두면 바에 가린다 |  씀 |
| `UIViewController.additionalSafeAreaInsets` | UIKit | 직접 더 물릴 때 | 씀 |

## 배경과 시트

| 이름 | 버전 | 무엇 | 범위 |
| --- | --- | --- | --- |
| `UIBackgroundExtensionView` · `backgroundExtensionEffect()` | 27.1 / SwiftUI | **배경을 바 아래까지.** 조작 요소는 안, 배경은 밖 | 씀 |
| `UISheetPresentationController.preferredPlacement` · `presentationPlacement(_:)` · `PresentationPlacement` | **27.0** | 시트가 설 자리 | 씀 |

## 힌지와 예약 영역

| 이름 | 버전 | 무엇 | 범위 |
| --- | --- | --- | --- |
| `UIView.reservedRegionsOfKind(_:options:)` · `reservedRegions(_:)` | 27.1 / SwiftUICore | 피할 영역. 하네스가 이미 쓴다 | 씀 |
| `UIViewReservedRegion` · `Kind` · `Identifier` · `ReservedRegion` | 27.1 / SwiftUICore | 그 영역의 타입 | 씀 |
| `reservedRegions(kind:options:layoutDirectionBehavior:)` · `LayoutDirectionBehavior` | SwiftUICore | 좌우 뒤집는 언어에서 영역을 어떻게 볼지 | 씀 |
| `UIHinge` · `UIHingeStatus` · `DeviceHinge` | 27.1 | 접힘 각도. **레이아웃이 아니라 연출용** | 안 씀 |
| `UIHingeInteraction` · `onHingeChange(_:)` · `DeviceHingeContext` | 27.1 | 각도 변화 구독 | 안 씀 |

## 접힘에 맞춰 두 뷰를 놓기

전부 **안 쓴다.** 전용 컨테이너와 초점 영역 재계산을 부르고, 그건 최소 대응이 아니다.
[duo-judge](../skills/duo-judge/SKILL.md) 가 종류를 둘로만 가르는 이유가 여기 있다.

| 이름 | 어디 | 무엇 |
| --- | --- | --- |
| `UIArrangementViewController` · `UIArrangement` · `ViewPlacement` · `ViewState` | UIKit 27.1 | 접힘에 맞추는 컨테이너 |
| `ArrangementView` · `ArrangementViewStyle` · `arrangementViewStyle(_:)` | SwiftUICore | 같은 것의 SwiftUI 쪽 |
| `UISplitArrangement` · `SplitArrangementViewStyle` · `splitArrangementLayoutRatio` 등 | 둘 다 | 힌지 기준으로 나눠 놓기 |
| `UIOverlayArrangement` · `OverlayArrangementViewStyle` · `overlayArrangementEdge` 등 | 둘 다 | 배경 위에 띄우기 |
| `NavigationSplitView` · `UISplitViewController` | SwiftUI / UIKit | 넓은 화면에 계층을 한 단 더. **Apple 지침이지만 최소 대응이 아니다** |

## 이름만으로 모양이 안 나오는 것

나머지는 헤더를 보면 된다. 여기 여섯은 **짝이 안 보여서** 적는다.

바가 설 변을 읽기. 27.1 아래로 내려가는 앱은 **읽는 줄만** 감싼다. 감싸는 것은 가용성이지
동작 분기가 아니다.

```swift
// SwiftUI
@Environment(\.toolbarVerticalEdge) var edge

// UIKit
switch traitCollection.verticalBarEdge { ... }

// 27.1 아래를 받는다면
guard #available(iOS 27.1, *) else { return false }
return traitCollection.verticalBarEdge != .unspecified
```

변이 바뀔 때 다시 배치하기. 넘기는 배열은 헤더에 있지만 **무엇이 들었는지는 안 적혀 있다.**

```swift
registerForTraitChanges(
    UITraitCollection.systemTraitsAffectingVerticalBarEdge + [UITraitLayoutDirection.self]
) { (controller: UIViewController, _: UITraitCollection) in
    // 다시 배치
}
```

레이아웃 방향을 더하는 이유는 **값이 left/right 가 아니라 leading/trailing** 이라서다. 좌우를
뒤집는 언어에서는 같은 값이 다른 쪽 변을 뜻하고, 직접 배치를 맡은 코드는 거기서 어긋난다.
이미 배열에 들어 있으면 더해도 달라지는 것이 없다.

**핸들러가 불렸다고 변이 바뀐 것은 아니다.** 헤더가 그렇게 적는다. 읽어서 비교한다.

뒤로·닫기를 세로 축 맨 위로. UIKit 은 **두 줄이 한 짝**이다.

```swift
// SwiftUI
.toolbar { ToolbarItem(placement: .cancellationAction) { ... } }

// UIKit
navigationItem.leftItemsSupplementBackButton = false
navigationItem.leadingItemGroups = [UIBarButtonItemGroup(...)]
```

그 화면만 세로 바를 안 쓰기. 한쪽은 수식어, **다른 쪽은 override** 다.

```swift
// SwiftUI
NavigationStack { ContentView().toolbarVerticalBehavior(.disabled) }

// UIKit
override var preferredVerticalBarBehavior: UIVerticalBarBehavior { .disabled }
```

늘 넘침 메뉴에 둘 동작. UIKit 은 **`UIDeferredMenuElement` 로 감싼다.**

```swift
// SwiftUI
.toolbar { ToolbarOverflowMenu { Button("Scan") { ... } } }

// UIKit
navigationItem.additionalOverflowItems = UIDeferredMenuElement({ provider in
    provider(self.persistentOverflowItems())
})
```

힌지 띠를 읽기. **기본은 활성인 것만** 오고, 비활성까지 보려면 옵션을 준다.

```swift
// SwiftUI
GeometryReader { proxy in
    let regions = proxy.reservedRegions(kind: .division, options: .includeInactive)
    let frames = regions.map(\.frame)
}

// UIKit
let frames = view.reservedRegions(kind: .division).map(\.frame)
```

## 여기 없는 것

| | 어디서 |
| --- | --- |
| `UIScreen.main`, `userInterfaceIdiom`, 방향 분기, 고정 치수 치환 | Apple 의 `app-resizability` 스킬. `xcrun agent skills export` |
| `horizontalSizeClass` · `verticalSizeClass` | 듀오가 들고 온 것이 아니다. [duo-judge](../skills/duo-judge/SKILL.md) 의 가늠자 |
| 배지, `pinnedTrailingGroup` 같은 툴바 다듬기 | 깨진 것을 고치는 일이 아니다 |
| 이 표에 없는 이름 | 아래 헤더를 본다 |

```
UIVerticalBarEdge.h   UIViewReservedRegion.h   UIHinge.h   UIHingeInteraction.h
UIArrangementViewController.h   UISplitArrangement.h   UIOverlayArrangement.h
UINavigationItem.h   UIViewController.h   UIView.h   UIBackgroundExtensionView.h
UIBarButtonItem.h   UISheetPresentationController.h
```
