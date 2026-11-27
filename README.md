# duo

iPhone Duo 최소 대응 플러그인. **깨진 것만 고친다.** 동작에 무리가 가지 않는 선까지가 범위고,
보기를 더 좋게 만드는 일은 하지 않는다. 그건 디자인 결정이지 고장이 아니다.

## 설치

```
/plugin marketplace add kimkyuchul/simply-lovely-duo
/plugin install duo@simply-lovely-duo
```

세션을 새로 시작한 뒤 `/duo` 로 들어간다.

## 필요한 것

| | 없으면 |
| --- | --- |
| Xcode 27.1 이상 | **중단.** 27.1 미만으로 링크한 바이너리는 가장자리를 못 쓰고 세로 바가 서지 않는다 |
| 듀오 전용 시뮬 런타임 | 사진을 못 찍는다. 코드만 보는 쪽으로 내려앉는다 |
| `agent-device` MCP | 시뮬레이터를 접는 공개 API 가 없다. 안 뜨면 사용자가 두 번 접는다 |

런타임 이름이 일반 iOS 런타임과 같은 "iOS 27.2" 라 버전 문자열로는 안 갈린다. 그래서
`skills/duo-build/scripts/check_env.py` 가 각 런타임에 `supportedDeviceTypes` 를 물어 쓸
식별자를 그대로 출력한다. 인증서, 프로비저닝, 개발자 계정은 필요 없다.

## 여덟 단계

`/duo` 가 순서를 끌고, 규칙은 각 스킬이 가진다.

| | 스킬 | 답하는 질문 | 산출물 |
| --- | --- | --- | --- |
| 1 | `duo-build` | 맥이 되나, 레포가 서나 | 판정 |
| 2 | `duo-map` | 어디서 작업하나 | 호스트 표 |
| 3 | `duo-scan` | 코드에 무엇이 위험한가 | `.duo/scan.md` |
| 4 | `duo` | 어디를 어디까지 | 사용자의 선택 |
| 5 | `duo-stage` | 화면을 세울 수 있나 | `.duo/screens.md`, 레포 변경 |
| 6 | `duo-shoot` | 자세마다 어떻게 보이나 | 사진, `.duo/report.html` |
| 7 | `duo-judge` | 무엇이 듀오 탓인가 | `.duo/findings.md` |
| 8 | `duo-fix` | 어디를 고치면 되나 | diff, `.duo/plan.md`, 전후 사진 |

3 은 사진이 못 보는 쪽이다. 레포를 안 바꾸고 찍기 전에 도니, 범위가 `구조만` 이어도 손에
남는 것이 생긴다. `duo-build` 와 `duo-map` 은 따로도 쓴다.

## 범위를 묻는다

4 에서 어디부터 볼지와 어디까지 갈지를 `AskUserQuestion` 으로 묻는다. 범위를 대신 정하지
않는다.

| | 손에 남는 것 | 레포를 바꾸나 |
| --- | --- | --- |
| **구조만** (기본) | 2 의 표와 3 의 스캔 발견 | 아니다 |
| 보고서까지 | 모든 자세로 찍고 판정해 `.duo/report.html` 한 장. 사진이 그 안에 들어 있다 | 파일 둘 + 한 줄 |
| 고치기까지 | 보고서 + 지점을 세어 고치고 다시 찍기 | 레이아웃 코드. **커밋은 안 한다** |

기본이 구조만인 이유는 남의 레포를 고치는 쪽이 되돌리기 어려워서다. 찍으려면 레포가 바뀐다 —
밖에서 찍으면 세로 바가 서지 않아 증거가 되지 않는다.

## 상태 파일

파이프라인이 공유하는 상태는 레포 안 `.duo/` 하나다. 마크다운이라 컴파일되지 않고 사람이 읽고
고칠 수 있다. 모양은 [docs/screens.md](docs/screens.md) 에.

## 레이아웃

```text
skills/duo          순서만 정하는 진입점
skills/duo-build    환경과 빌드 관문
skills/duo-map      호스트 표
skills/duo-scan     코드 스캔
skills/duo-stage    화면 세우기. 하네스 참고 구현 둘
skills/duo-shoot    촬영과 HTML 보고서 생성
skills/duo-judge    판정
skills/duo-fix      원인별 수정 레시피
agents/             판정을 화면 단위로 나눠 맡는 서브에이전트
docs/               출력 형식, 화면 맵, 자세, API
```

## 확인하지 않은 것

- 실기기로는 확인하지 않았다. 전부 시뮬레이터다.
- [docs/apis.md](docs/apis.md) 는 이름을 찾는 표다. 버전은 SDK 헤더가 적은 것만 옮겼고
  빈 칸은 모르는 것이지 없는 것이 아니다. 쓰기 전에 헤더에서 확인한다.
