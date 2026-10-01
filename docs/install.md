---
summary: "Mac 앱을 소스에서 빌드해서 띄우는 방법. 지금 무엇이 보이고 무엇이 아직 없는지."
read_when:
  - Mac 앱을 처음 띄울 때
  - 빌드가 안 될 때
  - 배포 방식을 바꾸려 할 때
---

# 설치

**릴리스는 없다.** 소스에서 빌드한다. DMG도 Homebrew도 공증도 아직 없고, 생기면 여기에
적는다. 없는 것을 있다고 적지 않는다.

## 요구 사항

| | 값 |
| --- | --- |
| macOS | 15 이상 |
| Xcode | Swift 6 툴체인을 주는 버전 |
| 확인한 환경 | Xcode 27 (Swift 6.4), macOS 26.6 |

최소 버전의 근거는 [packages.md](packages.md#플랫폼-최소-버전)에.

외부 의존성은 없다. `corepack`도 Node도 Tuist도 필요하지 않다.

## 빌드와 실행

```bash
git clone https://github.com/kimkyuchul/Cotejo.git
cd Cotejo
xcodebuild -scheme Cotejo -configuration Debug build
```

또는 `Cotejo.xcodeproj`를 열고 `Cotejo` 스킴을 ⌘R로 실행한다.

빌드된 앱은 `~/Library/Developer/Xcode/DerivedData/Cotejo-*/Build/Products/Debug/Cotejo.app`
에 있다.

**서명은 ad-hoc이다.** Developer ID도 공증도 없고 팀 ID를 요구하지 않으므로, clone한 사람이
서명 설정을 건드리지 않고 빌드할 수 있다. 샌드박스는 꺼져 있다. 근거는
[packages.md](packages.md#앱-번들은-xcodeproj가-빌드한다)에.

## 띄우면 무엇이 보이는가

창이 하나 열리고 사이드바가 비어 있다. "앱을 기다리는 중"이 보인다. **SDK를 심은 앱을
실행하기 전까지는 그게 맞는 상태다.**

앱 선택 UI는 없고 앞으로도 없다. 발견의 단위는 "시뮬레이터"가 아니라 "리스너를 켠 앱"이라
연결되는 것이 유일한 등장 방법이다. 근거는
[connection.md](connection.md#mac이-앱을-찾는-방법)에.

## 붙는지 확인하기

`ExampleApp`이 레포에 들어 있다. 시뮬레이터에서 실행하면 Mac 앱 목록에 2초 안에 나타난다.

```bash
xcodebuild -scheme ExampleApp -configuration Debug -destination 'generic/platform=iOS Simulator' build
```

또는 Xcode에서 `ExampleApp` 스킴을 시뮬레이터에 ⌘R.

안 보이면 소켓을 직접 본다. **이 한 줄이 "SDK가 안 떴다"와 "Mac이 못 찾는다"를 가른다.**

```bash
lsof -nP -iTCP:9989
```

| 보이는 것 | 뜻 |
| --- | --- |
| 아무것도 없음 | SDK가 시작되지 않았다. `Cotejo.start()`가 `#if DEBUG` 안에 있는지, Debug 구성인지 확인한다 |
| `LISTEN` 한 줄만 | 앱은 떴고 Mac 앱이 안 붙었다. Mac 앱이 실행 중인지 본다 |
| `ESTABLISHED` 두 줄 | 붙었다 |

## 아직 없는 것

| 항목 | 어디로 가는가 |
| --- | --- |
| 뷰 수집, Figma 조회, diff, 리포트 | `CotejoViewTree`와 `CotejoCore` |
| 실기기 연결 (usbmuxd) | `CotejoTransport`에 추가 |
| DMG, Homebrew, 공증, 자동 업데이트 | 릴리스 파이프라인이 생기면 |
