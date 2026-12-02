---
name: duo-scan
description: "레포 전체를 훑어 창 크기가 바뀔 때 깨지는 코드를 찾는다. UIScreen.main 같은 공유 상태, 기기로 가르는 분기, 앱이 직접 만든 바와 컨테이너, 그리고 그것들을 자기 이름으로 감싼 래퍼까지 센다. 사진과 무관하게 돌고 duo-map 다음에 쓴다. 고치지는 않는다."
---

# 사진에 안 나오는 것을 찾는다

**듀오에서 깨지는 코드의 상당수는 지금 화면에 안 보인다.** `UIScreen.main` 을 쓰는 줄은
오늘 멀쩡히 그려지고, 창이 바뀌는 순간에만 틀린다. `connectedScenes.first` 는 창이 하나일
때까지는 맞는 답을 준다.

[duo-judge](../duo-judge/SKILL.md) 는 사진을 본다. **사진에 안 찍히면 발견이 아니다.** 여기가
그 반대쪽을 맡는다.

| | 묻는 것 | 단위 |
| --- | --- | --- |
| **duo-scan** | **무엇이 위험한가** | 파일 : 줄 |
| duo-judge | 실제로 깨졌나, 어느 자세에서 | 화면 × 자세 |

**아무것도 안 고친다.** 찍기 전에 돌고, 레포를 안 바꾼다. 그래서 `구조만` 범위에서도 쓸 수
있다.

```bash
python3 scripts/scan_code.py <레포 경로>
```

---

## 1. 스크립트가 후보를, 내가 판단을

**grep 은 고정이고 판단은 앱마다 다르다.** 스크립트에 든 이름은 Apple 이 바꾸라고 공표한
것들이라 레포가 바뀌어도 그대로다. 그 줄이 **실제로 문제인지**는 읽어야 안다.

스크립트가 내는 것은 둘이다.

| | 무엇 |
| --- | --- |
| `direct` | 공표된 이름이 쓰인 곳. 그룹·치환·쓰는 곳 수와 함께 |
| `wrapper` | **원본을 자기 이름으로 감싼 것.** 선언 자리와 쓰는 곳 전부 |

두 번째가 이 단계의 값이다. 앱이 `safeAreaInsets` 나 `UIScreen` 을 자기 이름 뒤에 숨기면
**공표된 이름 목록으로는 영원히 안 걸린다.** 레이아웃을 가르는 상수가 거기 들어 있다.

### Apple 의 `app-resizability` 가 치환의 기준이다

Xcode 가 Apple 자신의 스킬을 싣고 온다. 레거시 API 를 **무엇으로 바꾸는지**가 거기 있고,
Xcode 가 올라가면 같이 갱신된다. **복사본을 들고 다니지 않는다.**

```bash
xcrun agent skills export --output-dir <경로>
```

```
app-resizability-ref-uiscreen-task.md
app-resizability-ref-orientation-task.md
app-resizability-ref-idiom-task.md
app-resizability-ref-safe-area-task.md
app-resizability-ref-scene-lifecycle-task.md
```

**역할이 갈린다.** 거기는 치환의 권위이고, 여기는 **이 레포 어디에 몇 개 있는지**다.

| | |
| --- | --- |
| `app-resizability` | 무엇을 무엇으로 바꾸나. Apple 이 정한다 |
| **duo-scan** | **어디에 있나. 몇 곳이 쓰나. 자기 이름으로 감쌌나** |

아래 치환 칸은 그 스킬과 같은 방향을 한 줄로 적은 것이다. **값이 갈리면 Apple 쪽이 맞다.**

## 2. 네 그룹

| 그룹 | 무엇 | 치환 |
| --- | --- | --- |
| **Shared state** | `UIScreen.main` · `UIScreen.screens` · `connectedScenes.first` · `UIWindow(frame:)` · `interfaceOrientation` | 지금 보고 있는 창과 trait 을 읽는다 |
| **Device branch** | 방향 · `userInterfaceIdiom` · 기기 치수 비교와 **치수 임계값** · `regular` 를 iPad 로 보는 코드 · **그걸 감싼 래퍼** | 쓸 수 있는 크기로 가른다 |
| **Custom container** | 직접 만든 바 · 시스템 바를 숨기는 줄 | 컨테이너가 주는 바에 올린다 |
| **Fixed size** | 전면 `fill` · `contentInset` 으로 한 계산 · **좌우 인셋을 하나로 계산** | 아래 |

`Fixed size` 는 **후보가 제일 시끄럽다.** 작은 아이콘의 `scaleAspectFill` 은 아무 문제가
없다. **전면이나 큰 카드에 쓰인 것만** 올린다.

## 3. 세어 보고 거른다

**쓰는 곳 수가 가장 중요한 칸이다.**

| 쓰는 곳이 | 뜻 |
| --- | --- |
| **0** | **죽은 코드다.** 지워도 런타임이 안 바뀐다. 발견으로 올리되 그렇게 적는다 |
| 1 | 그 자리만 |
| 여럿 | **지점이다.** 한 곳을 고치면 전부 따라온다 |

0곳짜리가 diff 에서 제일 눈에 띄는데 효과는 제일 없다. **수를 안 적으면 읽는 쪽이 그걸
모른다.**

## 4. 래퍼는 안을 보고 정한다

스크립트가 래퍼 후보를 주면 **선언을 열어 무엇을 읽는지 보고, 쓰는 곳이 무엇을 가르는지**
본다.

| 래퍼가 가르는 것 | 판정 |
| --- | --- |
| **레이아웃 상수** (높이, 폰트 크기, 셀 크기) | **발견이다.** 기기로 레이아웃을 가르고 있다 |
| 값 하나를 편하게 읽는 것 | 안이 틀렸으면 **안만** 고친다 |
| 안 쓰임 | 죽은 코드 |

## 5. 바를 숨기는 줄은 끝까지 따라간다

`setNavigationBarHidden(true)` 나 `navigationBar.isHidden = true` 가 나오면 **그 화면에서
무엇이 대신 서 있는지** 그 파일에서 본다. 보통 앱이 만든 바다.

찾으면 **이름을 세운다.**

```bash
python3 scripts/scan_code.py <레포 경로> --uses <그 이름>
```

**이 수가 [duo-fix](../duo-fix/SKILL.md) 가 쓸 수다.** 쓰는 곳 넷 중 셋만 옮기면 그 컴포넌트는
살아남고 앱에 패턴이 둘 생긴다. **세어 두면 규칙 없이도 전부 옮기게 된다.**

## 6. `.duo/scan.md` 에 적는다

```markdown
| 그룹 | 무엇 | 어디 | 쓰는 곳 | 치환 | 결과 |
| --- | --- | --- | --- | --- | --- |
| Shared state | `UIScreen.main.scale` | `Common/Extension/UIView+.swift:22` | 1 | `traitCollection.displayScale` | |
| Device branch | `hasNotch` 가 레이아웃 상수를 가른다 | `Common/Extension/UIDevice+.swift:11` | **3** | 쓸 수 있는 크기로 | |
| Custom container | `<이름>` | `<경로:줄>` | **4** | 항목을 `navigationItem` 으로 | |
```

**결과 칸은 비워 둔다.** fix 가 채운다.

안 올리는 것도 적는다.

```markdown
## 안 올린 것

| 무엇 | 왜 |
| --- | --- |
| `scaleAspectFill` <N>곳 | 전부 작은 아이콘이다 |
| `<이름>` | 쓰는 곳 0. 죽은 코드 (지워도 되지만 듀오와 무관) |
```

---

## 돌려줄 것

터미널에 내는 법은 [../../docs/output.md](../../docs/output.md) 가 정한다. **수가 먼저다.**

```markdown
## 스캔   swift <N> · 발견 <N> · 지점 <N>

| 그룹 | 무엇 | 어디 | 쓰는 곳 |
| --- | --- | --- | --- |
| <그룹> | <무엇> | `<경로:줄>` | <N> |

**쓰는 곳이 여럿인 것** <이름> <N>곳
**안 올린 것 <N>** <한 줄로>
```

- **쓰는 곳 많은 순.** 지점이 먼저다
- **죽은 코드는 그렇게 적는다.** 수가 0 이면 효과도 0 이다
- 발견이 **하나도 없는 것도 정당한 결과다**

**Reply:** 위 셋. 고치지 않는다.

## 안 하는 것

| | |
| --- | --- |
| 고치기 | `.duo/scan.md` 만 쓴다 |
| **예시에 돌린 레포의 이름 쓰기** | 결과를 옮길 때 이름을 바꾼다. `<화면 a>` · `TitleBarView` 처럼. 남의 코드는 이 레포에 안 들어간다 |
| 화면을 세우거나 찍기 | 그건 stage 와 shoot 이다 |
| **사진을 보고 판단하기** | 여기는 코드만 본다. 사진은 judge 가 본다 |
| **grep 결과를 그대로 올리기** | `scaleAspectFill` 열세 곳 중 열둘은 아이콘이다 |
| **쓰는 곳 수를 빼고 적기** | 죽은 코드와 지점이 같아 보인다 |
| 이 레포만의 이름을 스크립트에 넣기 | 패턴은 Apple 이 공표한 것만. 앱 고유의 것은 래퍼 패스가 찾는다 |
| 레이아웃 라이브러리별로 가르기 | 치환할 값을 말하고 문법은 그 레포를 따른다 |
