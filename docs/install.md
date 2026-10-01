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

창이 하나 열리고 사이드바가 비어 있다. "앱을 기다리는 중"이 보인다.

**그게 맞는 상태다.** 연결 레이어가 아직 없다. 앱 선택 UI도 없고, 앞으로도 없다. 발견의
단위는 "시뮬레이터"가 아니라 "리스너를 켠 앱"이어서, 연결되면 목록에 등장하는 것이 유일한
등장 방법이다. 근거는 [connection.md](connection.md#mac이-앱을-찾는-방법)에.

## 아직 없는 것

| 항목 | 어디로 가는가 |
| --- | --- |
| iOS 앱 연동 (`CotejoKit`) | 다음 작업. 연결과 함께 들어온다 |
| 연결, 폴링, 핸드셰이크 | 같음. 설계는 [connection.md](connection.md)에 |
| 포트 점유 확인 (`lsof -nP -iTCP:9989 -sTCP:LISTEN`) | 리스너가 생긴 뒤에 쓸 수 있다 |
| DMG, Homebrew, 공증, 자동 업데이트 | 릴리스 파이프라인이 생기면 |
