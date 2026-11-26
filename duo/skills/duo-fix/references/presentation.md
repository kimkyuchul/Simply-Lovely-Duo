# 시트·다이얼로그·메뉴

위에 띄우는 것들은 **거의 항상 공용 컴포넌트를 지난다.** 그래서 여기는 화면 수만큼이 아니라
**지점 하나**인 경우가 많다. 발견이 여러 화면에서 나왔는데 전부 같은 띄우기 경로를 쓰면,
고칠 자리는 그 경로다.

## 시스템 것은 이미 피한다

알림, 컨텍스트 메뉴, 시트, split view 는 **접힘선과 카메라를 알아서 피한다.** 반쯤 접으면
접힘선에 머물지 않고 옆으로 비킨다. 이유가 디자인 원칙으로 적을 값이 있다.
**접힘선에 온 버튼은 누르기 어렵다.**

직접 만든 것만 직접 해야 한다.

## 고정 바운딩 사이즈가 회전마다 깨진다

presentation controller 가 **띄울 수 있는 크기를 고정값으로** 잡고 거기서 높이·너비를
구하고 있으면, 접고 펴고 돌릴 때마다 틀린 그림이 나온다.

순서가 있다.

| | 어디서 | 무엇을 |
| --- | --- | --- |
| 1 | `containerViewWillLayoutSubviews` | **새 bounds 로 폭과 위치를 먼저** 계산 |
| 2 | 뷰컨의 `viewWillTransition` · `viewDidLayoutSubviews` | 그 폭에 맞춰 **높이 재계산** |
| 3 | `preferredContentSizeDidChange` | 너비·높이·위치를 **한 번 더 정확히** |

**1 을 건너뛰고 2 만 하면 옛 폭으로 높이를 잰다.** 그 순서가 요점이다.

## 접었을 때 어느 쪽에 설지

`division` 을 읽어 **왼쪽 칸인지 오른쪽 칸인지** 정한다.

```swift
// SwiftUI
GeometryReader { proxy in
    let folds = proxy.reservedRegions(kind: .division)
    // frame 은 이 뷰의 좌표이고 margins 를 이미 포함한다. 다시 더하지 않는다
}

// UIKit
let frames = view.reservedRegions(kind: .division).map(\.frame)
```

**이것은 `Reserved region` 을 남기지 않는 유일한 자리다.** 화면마다 하면 비싸지만
**공용 컴포넌트 한 곳**이면 그 컴포넌트를 쓰는 모든 화면이 공짜로 따라온다.

| | |
| --- | --- |
| 기본은 활성 영역만 | 펼치면 `division` 은 비활성이고 **폭이 0** 이다 |
| 비활성까지 | `options: .includeInactive`. 접히기 전에 미리 맞춰 두면 레이아웃이 안 튄다 |
| 어느 영역이든 | `isActive` 를 확인한다 |

영역을 묻는 것은 **콘텐츠를 놓는 그 뷰**에서 한다. 그래야 frame 과 놓는 자리가 같은 좌표다.

## 시트가 설 자리

| | |
| --- | --- |
| 외부 화면 | 시트의 조작도 다른 것과 같이 옆으로 간다 |
| 내부 화면 | 세로든 가로든 **보통의 가로 바**를 쓴다 |
| 고르고 싶으면 | `presentationPlacement(_:)` / `UISheetPresentationController.preferredPlacement` (`.automatic` `.center` `.leading` `.trailing`, 27.0) |

**바 항목이 닫기 하나뿐인 시트**에는 세로 바를 끄는 쪽이 맞다. 세로 바를 통째로 두기에는
잃는 폭이 아깝다. 그러면 시트가 전면 카메라 조금 앞에서 멈추고 상태 막대가 자리를 옮긴다.

**7.6인치에서 풀스크린 커버는 대개 잘못 고른 것이다.** 시트·팝오버로 충분한지 먼저 본다.

## 하네스로 찍을 때

시트와 알림은 **화면이 아니다.** root 에 꽂으면 전체 화면으로 그려져 detent 도 없고 뒤에
깔린 것도 없다. **열리는 화면을 주고 그 위에 띄운다.** [duo-stage](../../duo-stage/SKILL.md)
가 정한다.

## 안 하는 것

| | |
| --- | --- |
| 화면마다 `division` 읽기 | 공용 컴포넌트 한 곳에서 한다 |
| 힌지 각도로 위치 계산 | 레이아웃은 `reservedRegion` 과 size class 가 정한다. 각도는 연출용 |
| 시트를 root 로 찍기 | 앱이 안 보여주는 그림이 된다 |
