<p align="center">
    <img width="900px" src="assets/banner.png" alt="Simply Lovely Duo 배너">
</p>

<p align="right">
    <a href="README.md">English</a> · <a href="README.ko.md"><b>한국어</b></a>
</p>

# Simply Lovely Duo

iOS 앱의 iPhone Duo 최소 대응을 돕는 Claude Code 플러그인이다.

하는 일은 하나다. **듀오 대응을 안 한 앱이 듀오에서 겪는 일을 찾아서 고친다.** 가로로 놓으면
양옆에 검은 띠가 생기고, 세로 바가 서는 자리에 내용이 깔리고, 펼쳐서 화면이 넓어져도 레이아웃이
따라오지 않는다. 대응을 하면 없어지는 것들이다.

안쪽 화면이 허전해 보인다거나 더 잘 배치할 수 있다거나 하는 것은 건드리지 않는다. 그건
디자인 결정이지 고장이 아니다.

`/duo` 로 들어가면 순서대로 간다. 스킬 여덟 개와 서브에이전트 하나, 기기 MCP 서버가 환경
확인부터 전후 보고서까지 끌고 간다. 규칙은 각 단계가 자기 `SKILL.md` 에 들고 있어서, 스캔할 때
스캔 규칙을 읽고 고칠 때 수정 레시피를 읽는다.

## 누구한테 쓸모 있나

- 듀오 대응을 아직 안 한 기존 앱을 맡은 iOS 개발자. 레이아웃을 다시 짜지 않고 깨진 데만 고친다.
- 보고할 증거가 필요한 팀. 모든 자세를 고치기 전후로 찍어서 `report.html` 한 장으로 낸다.
- 듀오 시뮬 런타임이 없는 사람. 사진은 못 찍어도 코드 스캔은 돈다. 레포를 건드리기 전에 끝난다.

## 한 번 돌리면 무슨 일이 일어나나

<p align="center">
    <img width="700px" src="assets/how-duo-runs.ko.svg" alt="여덟 단계가 위에서 아래로 흐른다. 앞의 세 단계는 읽기만 하고, 가운데 분기에서 어디를 어디까지 할지 묻는다. 기본값은 아무것도 바꾸지 않고 거기서 끝난다. 뒤의 세 단계만 플러그인 밖에 쓰고, 마지막 단계는 다시 찍기로 돌아간다.">
</p>

| | 스킬 | 하는 일 | 남기는 것 |
| --- | --- | --- | --- |
| 1 | `duo-build` | `check_env.py` 로 Xcode 와 듀오 런타임을 확인하고, `xcodebuild` 로 시뮬레이터 빌드를 한 번 돌린다 | 통과 / 중단 |
| 2 | `duo-map` | `Package.swift`, `@main`, `Info.plist`, 디렉터리별 `.swift` 수와 상속·`import` 를 읽는다 | 호스트 표 |
| 3 | `duo-scan` | `UIScreen.main`, `userInterfaceIdiom` 분기, 치수 임계값, 좌우를 하나로 계산한 safe area, 앱이 직접 만든 바와 컨테이너, 그것들을 감싼 래퍼까지 정적 스캔. 각 항목의 사용처 수를 센다 | `.duo/scan.md` |
| 4 | `duo` | `AskUserQuestion` 으로 어디를 어디까지 할지 받는다 | 사용자의 선택 |
| 5 | `duo-stage` | `DuoSweep.swift` 와 `DuoScreens.swift` 를 앱 타겟의 `Duo/` 폴더에 넣고 시작 지점에 한 줄 추가. `DUO_SWEEP=1` 없이 뜨면 첫 줄에서 돌아 나온다 | `.duo/screens.md`, 레포 변경 |
| 6 | `duo-shoot` | 앱을 한 번 띄워 두고 접힘 3 × 방향 3 을 돌며, 화면마다 스크린샷과 `window`·`safeAreaInsets`·뷰 수를 기록해 컨테이너에서 꺼낸다 | `.duo/shots/`, `report.html` |
| 7 | `duo-judge` | 사진과 측정값을 읽고 듀오 탓인 것만 남긴다. 사진으로 안 갈리면 그 화면 파일을 열어 원인을 짚는다 | `.duo/findings.md` |
| 8 | `duo-fix` | 발견을 원인으로 묶어 화면이 아니라 지점 단위로 고치고 다시 찍는다. 사진을 안 찍은 범위면 사용처를 0 으로 만들어 보인다. 커밋은 하지 않는다 | diff, `.duo/plan.md`, 전후 보고서 |

1~3 은 읽기만 한다. 4 에서 고르기 전까지 레포는 바뀌지 않고, 기본값은 거기서 끝내는 쪽이다.

## 손에 남는 것

`report.html` 한 장이다. 화면마다 모든 자세가 들어가고, 발견이 그것을 보여주는 사진에 번호로
묶인다. 고치고 나면 같은 장을 한 번 더 찍어 고쳐진 상태로 만든다. 사진이 파일 안에 들어 있어서
그대로 첨부해 보낼 수 있다.

<p align="center">
    <img width="900px" src="assets/sample-report-fix.png" alt="같은 화면의 수정 전후. 전: 두 자세가 빨간 테두리를 두르고, 내용이 세로 바 밑으로 들어가 있으며, 넓은 자세에 좁은 1열만 차 있다. 후: 테두리가 사라지고 발견이 초록 Fixed 로 바뀌었으며, 내용이 바 앞에서 멈추고 넓은 자세가 3열로 찬다.">
</p>

한 줄에서 읽히는 세 가지 수정이다.

| | 고치기 전 | 고친 뒤 |
| :- | :- | :- |
| safe area | `safeAreaInsets.left` 를 양쪽에서 빼서, 바가 오른쪽에 선 자세에서 카드가 바 밑으로 들어간다 | 네 변을 각각 적용해 바가 어디 서든 비켜 간다 |
| 읽기 폭 | 폭 상한 390 때문에 951pt 자세가 대부분 비어 있다 | 상한을 풀고 열을 셋으로 늘린다 |
| 네비게이션 바 | 앱이 만든 바를 `y=0` 에 고정해서 상단 바가 덮는다 | 컨테이너가 주는 바를 쓰고 inset 아래에 앉는다 |

**샘플이다.** `FruitMarket` 은 가상의 앱이고 사진은 찍은 것이 아니라 그린 것이다. 자세의 창
크기와 safeArea 값만 실제 측정값이다. 직접 열어 보려면
[고치기 전](assets/sample-report-before.html) · [고친 뒤](assets/sample-report-after.html).
GitHub 는 HTML 을 소스로 보여주니 레포를 받거나 raw 파일을 내려받아 브라우저에서 연다.

## 쓰는 법

### 필요한 것

| | 없으면 |
| --- | --- |
| **Xcode 27.1+** | 중단. 그보다 낮은 SDK 로 링크한 바이너리는 화면 가장자리를 못 쓰고 세로 바가 서지 않는다. 코드를 고쳐도 마찬가지다 |
| 듀오 시뮬 런타임 | 사진을 못 찍는다. 코드만 보는 쪽으로 내려앉는다 |
| `agent-device` MCP | 시뮬레이터를 접는 공개 API 가 없어서 기기 도구를 함께 싣는다. 안 뜨면 사용자가 두 번 접는다 |
| 앱의 `UIRequiresFullScreen` | 켜져 있으면 가로 두 자세가 앱 레이아웃이 아니라 호환 창을 찍어서 증거가 안 된다. 세로는 멀쩡히 서고, 그 사실을 말한 뒤 코드만 보는 쪽으로 내려앉는다. `UIRequiresFullScreenIgnoredStartingWithVersion` (iOS 26.2+) 로 키를 두고도 풀 수 있다 |

인증서, 프로비저닝, 개발자 계정은 필요 없다. 시뮬레이터는 ad-hoc 서명으로 빌드된다.

듀오 런타임은 일반 iOS 런타임과 따로 오는데 **버전 문자열이 똑같아서** 버전으로는 안 갈린다.
`duo-build` 가 각 런타임에 `supportedDeviceTypes` 를 물어 쓸 식별자를 그대로 출력한다.

### Option A: Claude Code 플러그인 (권장)

1. 마켓플레이스를 추가한다.

   ```bash
   /plugin marketplace add kimkyuchul/Simply-Lovely-Duo
   ```

2. 플러그인을 설치한다.

   ```bash
   /plugin install simply-lovely-duo@simply-lovely-duo
   ```

3. 세션을 새로 시작하고 들어간다.

   ```
   /duo
   ```

진입 스킬이 환경을 확인하고, 레포를 훑고, 코드를 스캔한 다음, **어디를 어디까지 할지 묻고
나서** 바꾼다.

#### 릴리스 후 갱신

새 릴리스인데 예전 버전이 보이면 마켓플레이스를 먼저 갱신한다. Claude Code 는 로컬에 받아둔
`.claude-plugin/marketplace.json` 에서 버전을 읽는다.

```bash
/plugin marketplace update simply-lovely-duo
```

#### 프로젝트 설정

레포에서 일하는 사람 모두에게 자동으로 권하려면 그 레포의 `.claude/settings.json` 에 적는다.

```json
{
  "enabledPlugins": {
    "simply-lovely-duo@simply-lovely-duo": true
  },
  "extraKnownMarketplaces": {
    "simply-lovely-duo": {
      "source": {
        "source": "github",
        "repo": "kimkyuchul/Simply-Lovely-Duo"
      }
    }
  }
}
```

프로젝트를 열면 Claude Code 가 설치를 권한다.

### Option B: 수동 설치

1. 이 레포를 **클론**한다.
2. 쓰는 도구의 플러그인 설치 문서를 따라 **플러그인 디렉터리로 읽힌다.** 스킬은 `skills/`,
   서브에이전트는 `agents/` 에 있다.
3. 기기 MCP 서버는 `.mcp.json` 에 적혀 있다. 그것을 안 읽는 도구에서는 코드만 보는 경로로
   돌고, 시뮬레이터가 필요한 단계는 전부 멈춘다.

> 스킬 폴더만 복사하면 `.mcp.json` 과 `agents/` 가 빠진다. 사진과 판정 단계를 돌리는 것이
> 대부분 거기에 있다. Option A 를 권한다.

### 어디까지 가나

`/duo` 가 건드리기 전에 묻고, 기본값은 아무것도 안 바꾸는 쪽이다.

| | 손에 남는 것 | 레포를 바꾸나 |
| --- | --- | --- |
| **구조만** (기본) | 호스트 표와 코드 스캔 발견 | 아니다 |
| 코드만 | 스캔 발견이 고쳐진 diff 와 `BUILD SUCCEEDED`. 사진도 보고서도 없다 | 레이아웃 코드. **커밋은 안 한다** |
| 보고서까지 | 모든 자세로 찍고 판정해 `report.html` 한 장. 사진이 안에 들어 있어 그대로 보낼 수 있다 | 파일 둘 + 한 줄 |
| 고치기까지 | 보고서 + 지점을 세어 고치고 다시 찍기 | 레이아웃 코드. **커밋은 안 한다** |

기본이 구조만인 이유는 남의 레포를 고치는 쪽이 되돌리기 어려워서다.

**코드만** 은 사진이 애초에 증거가 아니었던 것을 고친다. 스캔이 찾는 줄은 오늘 멀쩡히 그려지고
창이 바뀌는 순간에만 틀리니, 거기서 사진을 빼도 잃는 것이 없다. 그리고 듀오 런타임이 없는
맥에서 도는 유일한 범위다. 증거는 고친 이름의 사용처가 0 이 되는 것과 빌드다. 못 보는 것은
한 번 읽어 둔 크기를 계속 쓰는 고장이고, 그건 펼쳐 봐야 보인다. 물을 때 그 사실을 함께 적는다.
