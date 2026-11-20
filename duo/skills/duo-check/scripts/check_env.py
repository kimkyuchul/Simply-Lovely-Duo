#!/usr/bin/env python3
"""Report whether this Mac can adapt and verify a screen for iPhone Duo.

Reads the toolchain only. Installs nothing, changes nothing.

Also lists the Duo simulators that already exist, because creating one every run is how
a Mac ends up with several devices of the same name.

Exit codes
  0  rung 5 reachable   Xcode >= 27.1 and a runtime that can create an iPhone Duo
  2  rung 4 at best     Xcode >= 27.1, no Duo runtime: size can be rendered,
                        the vertical bar and reserved regions cannot
  1  stop               Xcode too old, or the toolchain did not answer

Usage: check_env.py [-h]
"""
import json
import re
import subprocess
import sys

MIN_XCODE = (27, 1)


def run(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, str(exc)
    if p.returncode != 0:
        return None, (p.stderr or p.stdout).strip().split("\n")[0]
    return p.stdout, None


def xcode_version():
    """Xcode's own version. The SDK it carries is what decides Duo behaviour."""
    out, err = run(["xcodebuild", "-version"])
    if out is None:
        return None, err or "xcodebuild did not answer"
    m = re.search(r"Xcode\s+(\d+)\.(\d+)", out)
    if not m:
        return None, out.strip().split("\n")[0]
    return (int(m.group(1)), int(m.group(2))), None


def duo_runtimes():
    """Runtimes that list an iPhone Duo device type.

    Duo support rides on the runtime *build*, not the iOS version: 27.0 runtimes
    cannot create one and some 27.2 builds cannot either. Asking each runtime
    which device types it supports is the only answer that does not guess.
    """
    out, err = run(["xcrun", "simctl", "list", "runtimes", "--json"])
    if out is None:
        return None, None, err or "simctl did not answer"
    try:
        runtimes = json.loads(out).get("runtimes", [])
    except json.JSONDecodeError as exc:
        return None, None, f"could not read simctl output: {exc}"

    with_duo, without = [], []
    for r in runtimes:
        if not r.get("isAvailable", True):
            continue
        ids = [d.get("identifier", "") for d in r.get("supportedDeviceTypes", [])]
        label = f"{r.get('name', '?')} ({r.get('buildversion', '?')})"
        if any("Duo" in i for i in ids):
            # The identifier, not the name. Two runtimes answer to "iOS 27.2" and only one of
            # them can make a Duo; `simctl create` takes the identifier, so printing the name
            # alone sends the reader to the wrong one.
            with_duo.append((label, r.get("identifier", "?")))
        else:
            without.append(label)
    return with_duo, without, None


def duo_devices():
    """Duo simulators that already exist, booted ones first.

    Matched on the device type rather than the name, because names repeat. Which one to use
    is not decided here: whether one is in use, or which the reader had in mind, is not in
    this list.
    """
    out, err = run(["xcrun", "simctl", "list", "devices", "-j"])
    if out is None:
        return None, err
    try:
        data = json.loads(out)
    except ValueError as exc:
        return None, str(exc)

    found = []
    for devices in data.get("devices", {}).values():
        for d in devices:
            if "iPhone-Duo" not in d.get("deviceTypeIdentifier", ""):
                continue
            if not d.get("isAvailable", True):
                continue
            found.append((d.get("state", "?"), d.get("name", "?"), d.get("udid", "?")))
    found.sort(key=lambda t: (t[0] != "Booted", t[1]))
    return found, None


def main():
    for arg in sys.argv[1:]:
        if arg in ("-h", "--help"):
            print((__doc__ or "").strip())
            return 0
        print(f"error: unknown option: {arg}", file=sys.stderr)
        return 2

    lines, verdict = [], 0

    version, err = xcode_version()
    if version is None:
        print(f"Xcode      ✗  {err}")
        print("\n판정: 중단. 툴체인이 응답하지 않습니다.", file=sys.stderr)
        return 1
    if version < MIN_XCODE:
        lines.append(f"Xcode      ✗  {version[0]}.{version[1]}  (27.1 이상이 필요합니다)")
        verdict = 1
    else:
        lines.append(f"Xcode      ✓  {version[0]}.{version[1]}")

    with_duo, without, err = duo_runtimes()
    if with_duo is None:
        lines.append(f"듀오 런타임  ✗  {err}")
        verdict = max(verdict, 2)
    elif with_duo:
        for label, identifier in with_duo:
            lines.append(f"듀오 런타임  ✓  {label}")
            lines.append(f"            {identifier}")
    else:
        found = ", ".join(without) if without else "없음"
        lines.append(f"듀오 런타임  ✗  iPhone Duo 를 만들 수 있는 런타임이 없습니다 (설치됨: {found})")
        verdict = max(verdict, 2)

    devices, derr = duo_devices()
    if devices:
        for state, name, udid in devices:
            mark = "✓" if state == "Booted" else "·"
            lines.append(f"듀오 시뮬    {mark}  {name}  {state}")
            lines.append(f"            {udid}")
    elif devices is not None and verdict == 0:
        lines.append("듀오 시뮬    ·  없습니다. 하나 만들어야 합니다")
    elif derr:
        lines.append(f"듀오 시뮬    ✗  {derr}")

    print("\n".join(lines))
    print()
    if verdict == 1:
        print("판정: 중단. Xcode 27.1 미만에서는 빌드해도 듀오용 바이너리가 아닙니다.")
    elif verdict == 2:
        print("판정: 4칸까지. 자세 치수로 렌더해 볼 수는 있지만,")
        print("      세로 바와 예약 영역은 못 봅니다. 보고서에 그렇게 적으세요.")
        print("      xcodebuild -downloadPlatform iOS 로 받되, 받은 뒤 다시 확인하세요:")
        print("      일반 런타임에는 Duo 가 없고 전용 런타임이 따로 옵니다.")
    else:
        print("판정: 5칸까지. 듀오 네 자세에서 실제로 확인할 수 있습니다.")
        if devices:
            print(f"      시뮬 {len(devices)} 대가 이미 있습니다. 하나를 고르세요.")
            print("      새로 만드는 것은 하나도 없을 때뿐입니다.")
        else:
            print("      시뮬이 없습니다. simctl create 에는 위의 런타임 식별자를")
            print("      그대로 쓰세요. 이름으로 고르면 틀립니다.")
    return verdict


if __name__ == "__main__":
    sys.exit(main())
