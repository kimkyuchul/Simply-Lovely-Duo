---
name: duo-check
description: "이 맥이 iPhone Duo 를 돌릴 수 있는지 확인한다. Xcode 버전과 듀오 전용 시뮬레이터 런타임이 있는지 보고, 시뮬레이터를 만들 때 쓸 런타임 식별자를 알려준다. 듀오 대응을 시작할 때, '듀오 시뮬이 없다', '시뮬레이터가 안 만들어진다', 'Incompatible device' 같은 말이 나올 때 쓴다. 읽기만 하고 아무것도 설치하지 않는다."
---

# 듀오 환경 확인

```bash
python3 scripts/check_env.py
```

읽기만 한다. 설치하지 않고, 설정을 바꾸지 않고, 빌드 설정은 건드리지도 않는다. 스킴과 빌드
옵션은 레포마다 달라서 손대면 남의 환경을 망가뜨린다.

## 종료 코드

| 코드 | 뜻 | 다음 |
| --- | --- | --- |
| `0` | 듀오 시뮬을 만들 수 있다 | 출력된 **식별자**를 그대로 쓴다 |
| `2` | Xcode 는 되는데 듀오 런타임이 없다 | 받거나, 코드만 보고 진행한다 |
| `1` | 중단 | Xcode 를 올린다 |

## 왜 Xcode 27.1 이 하한인가

링크한 SDK 가 듀오에서의 동작을 정한다. 27.1 미만으로 빌드하면 화면 가장자리를 쓰지 못하고
표준 바가 세로로 서지 않는다. **코드를 고쳐도 그 바이너리는 듀오용이 아니다.** 그래서 중단이다.

27.2 이상을 요구할 이유는 없다. 27.1 이 싣는 SDK 가 이미 기준을 넘고, 올려도 아래 문제는 그대로다.

## 왜 버전이 아니라 능력을 묻는가

`xcodebuild -downloadPlatform iOS` 가 받아주는 런타임에 **iPhone Duo 가 없을 수 있다.** 듀오는
전용 런타임으로 따로 온다.

```
iOS 27.2 (24B8117)     …SimRuntime.iOS-27-2               기기 63종, Duo 없음
iOS 27.2 (24B91016s)   …SimRuntime.iOS-27-2-iPhone19-4    기기 1종, Duo 전용
```

이름이 둘 다 "iOS 27.2" 다. 버전 문자열로는 구분되지 않고, 앞쪽으로 만들면 이렇게 된다.

```
An error was encountered processing the command (code=403): Incompatible device
```

그래서 각 런타임에게 `supportedDeviceTypes` 를 묻고, **쓸 식별자를 그대로 출력한다.**

## 런타임이 없을 때

```bash
xcodebuild -downloadPlatform iOS
```

**받은 뒤 다시 확인한다.** 일반 런타임만 올 수 있다.

## 레거시 API 치환이 필요하면

Apple 이 `app-resizability` 스킬을 Xcode 에 넣어 보낸다. `UIScreen.main`, 방향 분기,
idiom 분기, `topLayoutGuide`, 씬 라이프사이클을 치환해 준다. 복사본을 들고 다니지 않는다.
Xcode 가 올라가면 갱신되는 쪽이 항상 맞다.

```bash
xcrun agent skills export --output-dir <경로>
```

## 시뮬레이터는 고르는 것이 먼저다

[../../docs/again.md](../../docs/again.md) 가 정한다. 스크립트가 있는 것과 상태를 출력하고,
**어느 것을 쓸지는 그 목록을 보고 고른다.** 꺼져 있으면 부팅하고, 하나도 없을 때만 만든다.

```bash
xcrun simctl create "Duo" \
  com.apple.CoreSimulator.SimDeviceType.iPhone-Duo \
  <check_env 가 출력한 런타임 식별자>
```

부팅 중 `Data Migration Failed` 가 보여도 쓸 수 있다.

디스플레이가 둘이라 스크린샷에 대상을 지정해야 한다. 꺼진 쪽을 찍으면 **새까만 PNG** 가 나온다.

```bash
xcrun simctl io <UDID> enumerate | awk '/UUID:/{u=$2} /Display class: 0/{print u}'
```

## 돌려줄 것

- Xcode 버전과 듀오 런타임 유무
- 있으면 **식별자**, 없으면 받는 법
- 종료 코드가 뜻하는 것

**Reply:** 위 세 줄. 환경을 바꾸는 명령은 제안만 하고 실행하지 않는다.
