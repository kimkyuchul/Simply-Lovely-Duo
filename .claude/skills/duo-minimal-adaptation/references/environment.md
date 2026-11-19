# 환경 — Xcode, 런타임, 시뮬레이터

## Xcode 27.1 이 하한이다

링크한 SDK 가 듀오에서의 동작을 정한다.

| 빌드한 SDK | 결과 |
| --- | --- |
| iOS 27 미만 | 화면 가장자리를 못 쓴다 |
| iOS 27 | 내부 디스플레이에서 상태바 옆까지 넓어진다 |
| **iOS 27.1+** | 가장자리까지 쓰고, **표준 바가 세로로 선다** |

27.1 미만이면 코드를 고쳐도 그 바이너리는 듀오용이 아니다. 그래서 중단이다. Xcode 를 올리라고
말하고 끝낸다.

**27.2 이상을 요구할 이유는 없다.** Xcode 27.1 이 싣는 iOS 27.1 SDK 가 이미 기준을 넘고,
올려도 아래의 런타임 문제는 그대로다.

## 런타임은 버전이 아니라 능력으로 묻는다

`xcodebuild -downloadPlatform iOS` 가 받아주는 iOS 27.2 런타임에는 **iPhone Duo 가 없다.**
듀오는 **전용 런타임**으로 따로 온다.

```
iOS 27.2 (24B8117)     com.apple.CoreSimulator.SimRuntime.iOS-27-2              기기 63종, Duo 없음
iOS 27.2 (24B91016s)   com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4   기기 1종, Duo 전용
```

이름이 둘 다 "iOS 27.2" 라서 **버전 문자열로는 구분되지 않는다.** 앞쪽 식별자로
`simctl create` 를 하면 이렇게 거절당한다.

```
An error was encountered processing the command (code=403): Incompatible device
```

그래서 `check_env.py` 는 각 런타임에게 `supportedDeviceTypes` 를 물어 `Duo` 가 있는지 보고,
**쓸 식별자를 그대로 출력한다.**

```bash
python3 scripts/check_env.py
```

```
Xcode      ✓  27.2
듀오 런타임  ✓  iOS 27.2 (24B91016s)
            com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4
```

## 시뮬레이터 만들기

```bash
xcrun simctl create "Duo" \
  com.apple.CoreSimulator.SimDeviceType.iPhone-Duo \
  com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4
xcrun simctl boot <UDID>
```

부팅 중 `Data Migration Failed` 가 보여도 쓸 수 있다.

디스플레이가 둘이라 스크린샷에 대상을 지정해야 한다. 꺼진 쪽을 찍으면 **새까만 PNG** 가 나온다.

```bash
xcrun simctl io <UDID> enumerate | awk '/UUID:/{u=$2} /Display class: 0/{print u}'
xcrun simctl io <UDID> screenshot --display <그중 하나> out.png
```

## 자세 바꾸기

`simctl` 에는 접는 명령이 없다. 시뮬레이터 HID 힌지 이벤트를 보내는 도구가 필요하다
(`agent-device fold`, `duoctl` 등).

```
closed → rotate → open → rotate      네 자세
half-open                            힌지 예약 영역이 생기는 자세
```

**접으면 `division` 이 0 이고, 펼치거나 반쯤 접어야 1 이다.** 힌지 관련 검사는 접힌 상태에서
하면 안 나온다.

## 앱에 환경변수 넘기기

```bash
# 틀림 — 실행 인자로 들어간다
xcrun simctl launch <UDID> <bundle> DUO_SWEEP=1

# 맞음
SIMCTL_CHILD_DUO_SWEEP=1 xcrun simctl launch <UDID> <bundle>
```

## 출력 회수

`print` 는 `simctl` 콘솔로 잘 올라오지 않고, `--console-pty` 는 앱이 죽을 때까지 명령이
끝나지 않는다. **앱이 파일로 쓰고 바깥에서 읽는 쪽**이 확실하다.

```bash
xcrun simctl get_app_container <UDID> <bundle> data
# → <그 경로>/Documents/ 에서 회수
```
