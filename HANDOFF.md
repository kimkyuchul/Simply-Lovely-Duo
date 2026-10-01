# Figma QA 툴 설계 핸드오프

> 다른 세션/레포에서 이 프로젝트를 이어받기 위한 문서.
> **"기각된 대안" 절을 먼저 읽을 것.** 이미 검토하고 버린 선택지를 다시 제안하지 않기 위한 문서다.

작성 2026-10-01 / 기반 레포: PayWatchKoreaiOS (Swift 6, SwiftUI, Tuist, iOS 17+)

---

## 1. 무엇을 만드는가

구현된 iOS 화면을 피그마 시안과 **값 단위로** 대조해 불일치를 리포트하는 Mac 앱 + iOS SDK.

오픈소스 + 포트폴리오 목표를 겸한다.

---

## 2. 문제 정의

### 현상
디자인 시안과 구현의 불일치(문구 오타/누락/줄바꿈, 폰트 weight 어긋남)가 **QA 단계에서** 발견된다.

### 비용 구조
```
QA 발견 → 개발자 리턴 → 수정 → QA가 같은 화면 재검증
```
왕복 1회당 해당 화면의 QA 시간이 2배가 된다. 개발 리소스 대비 QA 리소스가 부족한 조직에서 이 왕복이 대기열을 직접 늘린다.

### 왜 사람이 못 잡나
한 화면에 문구가 30~50개다. 두 이미지를 눈으로 문자 단위 비교하는 것은 인간이 가장 못하고 기계가 가장 잘하는 종류의 일이다.

### 도구 공백
| 도구 | 하는 일 | 왜 안 되나 |
|---|---|---|
| swift-snapshot-testing | 이전 커밋 대비 회귀 감지 | golden이 이전 커밋. 피그마와 대조 안 함 |
| Figma AI Design QA Agent | 피그마 **내부** 디자인 검사 | 구현과 대조 안 함 |
| Applitools | 피그마 프레임 vs 빌드 | 상용, 웹 중심, iOS 네이티브 약함 |
| uiprobe 류 | 라이브 페이지 property 비교 | 웹 전용 |

**확인된 범위에서 "구현된 iOS 네이티브 화면 vs 피그마 시안"을 대조하는 오픈소스가 없다.** 공개 전 재검증 필요.

### 아직 없는 근거
**Jira에서 지난 3개월 문구/디자인 리턴 건수.** 이게 README 첫 문단이 돼야 한다. 월 2~3건이면 프로젝트를 접는 근거이기도 하다. mcp-atlassian으로 조회 가능.

### 커뮤니케이션 제약 (조직 맥락)
1차는 **QA 운영팀과 커뮤니케이션 없이** 진행한다. 외부 설명에서 "QA 리소스 부족을 AI로 해결"이라는 프레이밍은 금지. QA 인력 충원 요구를 기술로 무마하는 것으로 읽힌다.

| 쓰면 안 되는 말 | 대신 |
|---|---|
| QA 리소스 부족을 AI로 | 개발자가 넘기기 전에 스스로 거른다 |
| QA 자동화 / QA 툴 | 개발자 자가검증 |
| QA 시간을 줄인다 | QA에게 같은 화면을 두 번 보게 하지 않는다 |

방어 논리: QA 프로세스/TC/툴/일정 중 바뀌는 것이 하나도 없다.

---

## 3. 확정된 결정

| # | 결정 | 근거 |
|---|---|---|
| 1 | **Mac 앱 형태** | QA/디자이너도 실행해야 함 + 포폴/오픈소스 목표 |
| 2 | **iOS SDK 탑재 (필수)** | 폰트/색을 얻는 유일한 길. AX로는 불가 |
| 3 | **1차는 iOS 시뮬레이터만** | 개발자가 먼저 쓴다. usbmuxd 전체가 2차로 밀림 |
| 4 | **전송: loopback 1포트** | 시뮬레이터는 Mac 네트워크 스택 공유 |
| 5 | **앱이 listen, Mac이 connect** | usbmuxd 제약(2차)과 호환. necto와 동일 |
| 6 | **비교 축 = 문구 + 폰트** | 색/frame은 오탐 발생지. 수집만 하고 비교 안 함 |
| 7 | **화면 매칭 = 문구 지문 + 캐시** | 아래 5절 |
| 8 | **리포트 = HTML 파일** | Mac 앱 GUI 가치의 90%를 비용 0으로 |
| 9 | **실기기는 USB(usbmuxd), WiFi 아님** | 사내 WiFi AP isolation에 막힘 |

### 축별 가치 판단 (결정 6의 근거)

| 축 | 피그마 값 | SDK | 비교 명확성 | 결함 빈도 | 1차 |
|---|---|---|---|---|---|
| 문구 | `characters` | O | 1:1 명확 | 높음 | **비교** |
| 폰트 | `fontName`, `fontSize` | O | 1:1 명확 | 높음 (Semibold→Medium) | **비교** |
| 색 | `fills[0].color` | O | opacity/다크모드 오탐 | 낮음 (토큰 쓰면 안 틀림) | 수집만 |
| frame | `absoluteBoundingBox` | O | **거의 불가** | - | 수집만 |

frame 비교가 불가능한 이유: 피그마 캔버스 390pt 기준 vs 기기 393/430/440, 동적 레이아웃, 텍스트 길이에 따른 확장, safe area. 정규화 비용이 가치를 초과한다.

---

## 4. 기각된 대안 (다시 제안하지 말 것)

| 대안 | 기각 이유 |
|---|---|
| **스냅샷 테스트 (swift-snapshot-testing)** | golden이 이전 커밋. 피그마 대조와 목적이 다름. 골든 관리 비용만 추가 |
| **macOS Accessibility API로 Simulator.app 읽기** | 폰트/색을 못 줌. `.combine`으로 문구 뭉개짐. 2차에 버릴 코드가 됨 |
| **Bonjour + WiFi 전송** | 사내 WiFi AP isolation. "같은 와이파이인지 확인하세요"는 설명 비용이 큼 |
| **necto 채택 (플러그인으로 구현)** | necto `NectoModel`은 UI 의존성이 없어 뷰 계층 접근 불가. 뷰 덤프는 어차피 자작. 18k줄 스택을 지고 갈 이유 없음 |
| **necto식 플러그인 플랫폼 구조** | 플랫폼은 플러그인 N개 전제. 우리는 기능 1개 |
| **별도 웹 사이트 / 대시보드** | QA 산출물은 Confluence에 이미 쌓임. 새 링크는 아무도 안 봄. 승인 기록이 필요해질 때만 |
| **슬랙봇 진입점 (1차)** | Block Kit은 메시지 길이 제한 + 이미지 side-by-side 불가. 리포트 본문이 안 들어감. 트리거만 2차에 |
| **CI / Mac 러너 (EC2 Mac, GitHub macOS runner)** | QA 넘기는 순간은 사람이 트리거함. 무인 실행 불필요. EC2 Mac은 Dedicated Host 최소 24h 과금 |
| **기획서 → TC 자동 생성** | 모든 리서치가 "AI 결과는 초안, QA 검증 필수"라고 명시. 검수할 QA가 부족한 게 문제인데 검수 대상을 대량 생산하는 것 |
| **전 화면 자동 순회** | 금융앱은 로그인/급여계좌/연체/잔액/서비스시간으로 화면이 갈림. 데이터 상태 세팅이 비용의 90% |
| **이미지 diff / 픽셀 비교 (1차)** | 오탐의 주 발생지. 값 비교가 가능한데 이미지로 추측할 이유 없음 |
| **앱 선택 UI** | 1차는 앱 1개. 연결되면 자동 등장(necto 방식) |
| **스킬 파일만 (Mac 앱 없이)** | QA/디자이너가 실행 못 함 + 포폴 가치 없음 |

---

## 5. 아키텍처

```
┌─ Mac 앱 (SwiftUI, DMG) ───────────────────────┐
│  사이드바: 연결된 앱 (자동 등장)                  │
│  입력: 피그마 링크 한 줄                          │
│  [대조] → 불일치 목록 + 나란히 보기 + HTML 리포트   │
└──────────────────────────────────────────────┘
          ↕ loopback 127.0.0.1:9989 (1차)
          ↕ + usbmuxd (2차, 실기기)
┌─ iOS SDK (SPM, #if DEBUG) ───────────────────┐
│  리스너 + hello + 뷰 트리 덤프 1개 op            │
└──────────────────────────────────────────────┘
```

### 레포 구조
```
figma-qa/
├── Sources/FigmaQAKit/        # iOS SDK (리스너 + 뷰 덤프)
├── Sources/FigmaQATransport/  # 소켓 세션 (2차에 usbmuxd 추가)
├── Sources/FigmaQACore/       # 피그마 API + 지문 매칭 + diff 엔진
├── Host/                      # SwiftUI Mac 앱
├── ExampleApp/                # 데모. 오픈소스에 필수
└── mapping.json               # 화면 ↔ 피그마 노드
```

### 데이터 스키마 (처음부터 SDK 기준으로 고정)
```swift
struct ScreenNode {
  let text: String
  let fontName: String      // 1차 비교
  let fontSize: CGFloat     // 1차 비교
  let color: String         // 수집만
  let frame: CGRect         // 수집만 + 지문 매칭 보조
}
```
매칭/diff/리포트가 이 스키마 위에 올라간다. 수집 소스가 바뀌어도 코어는 그대로다.

### 연결 레이어 (1차 전체)

앱:
```swift
#if DEBUG
FigmaQA.start()   // 127.0.0.1:9989 loopback bind + listen + hello 전송
#endif
```

Mac:
```
2초마다 127.0.0.1:9989 다이얼
  → 붙으면 hello 수신 → 사이드바에 [아이콘] PayWatch · iPhone 16 Pro
  → [대조] 클릭 시 dumpScreen 요청 1회 (상시 스트림 불필요)
```

폴링 1포트 + 연결 뱃지(~15줄)는 남긴다. "왜 안 되는지" 문의를 전부 없앤다.

### 화면 ↔ 피그마 매칭 (결정 7)
```
구현 화면 문구 집합  {"충전 금액", "다음", "최소 1,000원"}
  ↕ Jaccard 유사도
피그마 각 프레임의 텍스트 노드 집합
  ↓
최고 점수 프레임 = 후보. 0.9 이상이면 자동 확정
  ↓
mapping.json에 캐시 → 다음부터 조회만
```
```json
{ "MoneyChargeInputView": { "fileKey": "abc", "nodeId": "1:234" } }
```
문구가 그대로 화면 식별자 역할을 한다. 이미지도 LLM도 불필요. 1차 목표(문구 대조)와 같은 데이터를 재사용한다.

---

## 6. 단계

| | 1차 | 2차 | 3차 |
|---|---|---|---|
| 대상 | iOS 시뮬레이터 | 시뮬레이터 | 실기기 |
| 사용자 | 개발자 | 개발자 | QA/디자이너 |
| 전송 | loopback | loopback | **+ usbmuxd** |
| 비교 축 | 문구 + 폰트 | + 색 | 동일 |
| 수집 축 | **문구+폰트+색+frame** (1차부터) | 동일 | 동일 |
| 진입점 | Mac 앱 | + 슬랙 알림 1줄 | + 슬랙 트리거 |
| Android | X | 에뮬레이터 (`adb forward`) | 실기기 (동일) |

1차부터 색/frame을 **수집**해두는 이유: 2차에 비교를 켤 때 SDK 재배포가 필요 없다.

Android는 전송 레이어가 1차=2차다. `adb`는 에뮬레이터/USB/WiFi 모두 동일 인터페이스. iOS만 2단계.

---

## 7. necto 코드 분석 (재사용 자산)

레포: https://github.com/toss/necto (MIT, Viva Republica). iOS 전용, Android 없음.

### 규모 (실측)
| | 줄 수 |
|---|---|
| SDK (`Sources/`) | 4,980 |
| Mac 서비스 (`NectoMac/Sources/`) | 5,842 |
| Mac 앱 UI (`Necto/`) | 7,160 |
| 합계 | **약 18,000** |

대부분이 플러그인 플랫폼 비용(매니페스트 스키마 검증, principal 인가, InstallCoordinator, 웹 패널 호스팅). 우리 추정 규모는 ~3,000줄.

### 앱 발견 메커니즘 (코드 확인)
**시뮬레이터를 찾는 게 아니다. 고정 포트를 노크한다. `simctl`을 호출하지 않는다.**

앱 쪽 `Sources/NectoSDK/NectoDeviceListener.swift`:
```swift
public static let defaultPort = 9979   // NectoTransportDefaults.devicePort
public static let portSpan = 8         // 9979 ~ 9986
address.sin_addr.s_addr = INADDR_LOOPBACK.bigEndian   // 와일드카드 아님
```
`rejectWildcardListener()`로 구버전 SDK의 와일드카드 리스너가 그림자로 덮는 것까지 방어한다.

Mac 쪽 `NectoMac/Sources/NectoMacService/NectoConnectionCenter.swift`:
```swift
public func start() {
  deviceWatcher = Task { await watchDevices() }           // usbmuxd Listen
  for candidate in Self.portsToDial(from: port, skipping: []) {
    startProbe(.local(port: candidate))                   // 8개 Task
  }
}
// 각 probe는 무한 루프: connect 시도 → 실패 → 2초 sleep → 재시도
```
닫힌 loopback 포트 connect는 `ECONNREFUSED`가 즉시 떨어져 비용이 0에 가깝다.

| | 시뮬레이터 | 실기기 |
|---|---|---|
| 발견 | 없음. loopback 8포트 2초 다이얼 | usbmuxd `Listen` 이벤트 |
| 연결 | `NectoLocalConnector` 직결 | usbmuxd `Connect` 터널 |
| 기기 ID | hello의 `simulatorID` (`SIMULATOR_UDID` 환경변수) | usbmuxd `SerialNumber` (UDID) |

발견 단위는 "시뮬레이터"가 아니라 **"리스너를 켠 앱"**이다. SDK 미탑재 앱은 존재 자체가 안 보인다.

### 베낄 것
| 항목 | 위치 | 비고 |
|---|---|---|
| **usbmuxd Swift 구현** | `NectoMac/.../NectoUSBHub.swift` | ~200줄. PeerTalk 의존 없이 plist over unix socket. 2차에 거의 그대로 |
| loopback 커넥터 | `NectoLocalConnector.swift` | ~40줄. 1차에 바로 |
| 앱 listen / Mac connect | - | usbmuxd 제약상 선택지 없음 |
| loopback 전용 bind | `NectoDeviceListener.swift` | 보안 |
| 2초 probe 재시도 루프 | `NectoConnectionCenter.swift` | 앱 재시작 자동 재연결 |
| hello 핸드셰이크 | `Sources/NectoModel/NectoHandshake.swift` | bundleID, appName, appVersion, deviceName, osVersion, sdkVersion, **앱 아이콘 PNG**, simulatorID |
| lockdownd 기기 이름 질의 | `NectoUSBHub.deviceName` | 포트 62078, `GetValue DeviceName`. iOS가 entitlement 없는 앱에 기기 이름을 안 주므로 Mac이 대신 가져온다 |
| `#if DEBUG` 가드 정책 | `docs/setup.md` | 금융앱 필수 |
| CLI control socket | `docs/control-socket.md` | AI 연동 시. 설계: **스킬은 디스커버리/스키마 조회만 가르치고 플러그인 목록을 하드코딩하지 않는다** |

### 버릴 것
플러그인 매니페스트/레지스트리, principal 인가, 웹 패널, InstallCoordinator, `stream`/`subscribe`(우리는 `once`만), 터치 주입, 네트워크 캡처, 프로세스 메트릭.

### 주의
- 포트는 necto와 겹치지 않게 (9989~ 권장)
- necto는 Bonjour/멀티캐스트를 명시적으로 쓰지 않는다

---

## 8. 미해결 리스크 (최우선)

### SwiftUI 뷰 트리에서 폰트가 런타임에 뽑히는가

**이게 1차 비교 축을 결정한다.**

- UIKit: `view.subviews` 재귀 + `UILabel.font` → 쉽다
- **SwiftUI: 공식 리플렉션 API 없음.** `Text`가 `UILabel`이 아니라 자체 드로잉 뷰(`CGDrawingView` 등)로 렌더됨. 텍스트는 `accessibilityLabel`로 나오지만 폰트가 나올지 불확실

검증 코드: 이 핸드오프와 같은 디렉토리의 `ViewTreeProbe.swift`
App 타겟에 넣고 검증할 화면에서 호출 (레이아웃 완료 후여야 함):
```swift
.task {
  try? await Task.sleep(for: .milliseconds(500))
  ViewTreeProbe.dump()
}
```

| 결과 | 1차 비교 축 |
|---|---|
| `font→Pretendard-SemiBold/16` 나옴 | 문구 + 폰트. 설계 그대로 |
| `ax="충전 금액"`만, 폰트 없음 | 플랜 B 적용 |
| 텍스트도 없음 | 설계 재검토 |

### 플랜 B: 디자인 시스템 계측 (PayWatch 전용 길)

PayWatch는 `PWFontViewModifier`가 모든 타이포그래피의 단일 통로다. Debug 전용 기록 훅을 넣으면:
```
PWFontViewModifier → (토큰, frame) 기록
뷰 트리 덤프       → (텍스트, frame)
                   → frame으로 조인 → (텍스트, 폰트)
```
범용 오픈소스에는 못 넣지만 **"디자인 시스템이 있으면 폰트까지, 없으면 문구만"** 2단 전략으로 README에 쓸 수 있다.

### 기타 확인 항목
1. **오픈소스 공백 재검증**: GitHub에서 "iOS 네이티브 vs 피그마 대조" 유사 프로젝트 유무
2. **SDK 보안 검토**: PayWatch에 Debug 전용 SPM 추가 가능 여부. **선례 있음: PayWatch 의존성에 Pulse / PulseUI(네트워크 디버깅 인스펙터)가 이미 포함돼 있다.** necto와 같은 카테고리이므로 장벽이 낮다
3. **Figma API 레이트리밋 / 토큰 관리**

---

## 9. 다음 액션 (순서)

1. **`ViewTreeProbe.swift` 실행** → 1차 비교 축 확정 (폰트 가능 여부)
2. **Jira 조회**: 지난 3개월 문구/디자인 리턴 건수 → README 첫 문단 + 프로젝트 가부
3. **Figma API 응답 형태 확인**: 텍스트 노드에서 `characters` / `fontName` / `fontSize` 추출 샘플
4. 레포 스캐폴딩 + ExampleApp
5. SDK 리스너 + hello (necto `NectoDeviceListener` / `NectoHandshake` 참고)
6. Mac 앱 폴링 + 연결 뱃지
7. 뷰 덤프 op → 문구 지문 매칭 → diff → HTML 리포트

1번이 선행이다. 결과에 따라 5~7의 스키마가 바뀐다.

---

## 10. 작업 원칙 (PayWatch 레포 규약 중 이 프로젝트에 적용)

- 빌드/테스트는 자동 실행하지 않는다. 사용자가 Xcode에서 직접
- 큰 리팩토링은 작은 단위로 쪼개 단계별 승인
- 답변은 물어본 지점만. 요청하지 않은 요약표/대안 나열 금지
- 주석은 한 줄 요약. 변경 이력이나 마이그레이션 경위 서술 금지
- em dash(`—`) 사용 금지
- 2 spaces 들여쓰기, 파일 헤더 주석 필수

---

## 11. 참고 자료

### necto
- https://github.com/toss/necto
- `docs/architecture.md`, `docs/control-socket.md`, `docs/setup.md`

### 진입점 설계 근거
- [슬랙봇 디자인 101 (Toss Tech)](https://toss.tech/article/22439) 설계 원칙 3번: "단순 열람 vs 인터랙션 필요 여부에 따라 접근방식이 달라진다. 복잡한 설정은 웹페이지로 분리하는 것이 낫다"
- [카카오페이 척척박사봇](https://tech.kakaopay.com/post/dictionary-bot/) 기능 완성 ≠ 사용됨. 전사 공지 + 초기 유도 메시지 + 문의 채널 연동 후에 트래픽이 났다
- [우아한형제들 UI 회귀테스트](https://techblog.woowahan.com/6460/) 검증 5시간 → 5분. CI 연동은 Phase 2로 미뤘다
- [당근 AI 에이전트 (Byline)](https://byline.network/2025/11/25_danggn-2/) LLM-as-a-judge 주기평가: 사람이 먼저 평가하고 LLM이 90% 이상 일치할 때 자동화. **오탐 관리에 그대로 적용할 것**

### QA 영역 리서치
- [EXEM: QA도 시간도 없던 팀](https://ex-em.com/en/blog/ai-test-code-automation-experience-lessons-learned) 우리와 동일 조건(QA 부재, 개발자가 직접 QA). 답은 QA 도구가 아니라 개발자 도구였다. 함정: AI가 "오류 있는 기존 코드를 인정한 채 테스트만 수정" → **우리 등가 함정: AI가 피그마 대신 구현을 정답으로 취급. 프롬프트에서 피그마를 단일 정답으로 못 박아야 한다**
- [한컴: 생성형 AI 테스트 케이스 자동 생성](https://tech.hancom.com/generative-ai-test-case-automation/) AI 결과는 초안, QA 검증 필수
- [SK플래닛: 생성형 AI로 QA 업무](https://techtopic.skplanet.com/qa-chatgpt/) 복합 케이스/전체 시스템 이해에서 한계

### 비교 대상
- [Applitools Figma](https://applitools.com/solutions/figma/) 대시보드의 존재 이유는 이미지 비교가 아니라 **합의와 승인 기록**
- [Figma AI Design QA Agent](https://www.figma.com/solutions/ai-design-qa-agent/)
