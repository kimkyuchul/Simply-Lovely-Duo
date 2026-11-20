#!/usr/bin/env python3
"""Work out how a screen in this repo can be put on a Duo, and how far that gets.

A screen has to appear on the device before anyone can say it breaks. Reaching it
through the app means logging in and navigating, which differs per project and is
where a general tool usually stops. So the question is not "how do I navigate
there" but "what does this repo already give me".

Four routes, cheapest first. The route decides the reach, not a preference:

  A  put the view in a window of the app's own scene     everything is real
  B  a launch switch the app already has + dummy data    everything is real
  C  render into a window attached to no scene           no bar, no hinge
  D  nothing — read the code                             no pictures

This script counts signals and proposes. It does not conclude: whether a deep
link opens an arbitrary screen is not written in the code, and whether previews
actually run cannot be learned from a file. Both are settled by trying once.

Usage: probe_project.py <repo path> [--json]
"""
import json
import os
import re
import sys

SKIP_DIRS = {".git", ".build", "Pods", "Carthage", "DerivedData", "build", "node_modules"}

IS_VIEW = re.compile(r":\s*View\b")
PREVIEW = re.compile(r"#Preview|PreviewProvider")

# A launch switch: something that reads the environment or the arguments, or a
# handler that turns a URL into a destination.
LAUNCH_SWITCH = {
    "환경변수": re.compile(r"ProcessInfo\.processInfo\.environment\s*\["),
    "실행인자": re.compile(r"CommandLine\.arguments"),
    "딥링크": re.compile(r"onOpenURL|application\(\s*_:?\s*\w*\s*UIApplication,\s*open"),
    "라우터": re.compile(r"\bDeepLink\w*|handleDeepLink|\bRouter\b.*\bURL\b"),
}

# Dummy data. A view that needs a store or a client cannot be built without one,
# so the ratio of stand-ins to registrations says how much writing is left.
STUBS = {
    "preview/test 값": re.compile(r"\bpreviewValue\b|\btestValue\b"),
    "라이브 등록": re.compile(r"\bliveValue\b"),
    "Mock/Stub 타입": re.compile(r"\b(?:struct|class|enum)\s+(?:Mock|Stub|Fake)\w*"),
    "static mock": re.compile(r"static\s+(?:let|var)\s+(?:mock|stub|sample|preview)\w*"),
}

# SwiftUI's own wrappers. Anything else in front of a property is someone's
# injection, which is the thing a view cannot be built without.
SWIFTUI_WRAPPERS = {
    "State", "Binding", "StateObject", "ObservedObject", "EnvironmentObject",
    "Environment", "FocusState", "GestureState", "Namespace", "AppStorage",
    "SceneStorage", "FetchRequest", "Query", "Bindable", "Previewable",
    "ViewBuilder", "MainActor", "Observable", "AppDependency",
}
WRAPPER = re.compile(r"@([A-Z]\w*)")
STORE = re.compile(r"\bStoreOf<|\bViewStore\b")

def usage(status=0):
    """The header is the help text; keeping one copy means they cannot drift."""
    doc = __doc__ or ""
    print(doc.strip(), file=sys.stderr if status else sys.stdout)
    sys.exit(status)


def parse_args(flags):
    """Positional repo path plus the named flags. Anything else is a usage error."""
    root, seen = None, set()
    for arg in sys.argv[1:]:
        if arg in ("-h", "--help"):
            usage()
        elif arg in flags:
            seen.add(arg)
        elif arg.startswith("-"):
            print(f"error: unknown option: {arg}", file=sys.stderr)
            usage(2)
        elif root is None:
            root = arg
        else:
            print(f"error: one repo path, got a second: {arg}", file=sys.stderr)
            usage(2)
    if root is None:
        print("error: repo path required", file=sys.stderr)
        usage(2)
    if not os.path.isdir(root):
        print(f"error: not a directory: {root}", file=sys.stderr)
        sys.exit(1)
    return root, seen


def swift_files(root):
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.endswith(".xcodeproj")]
        for name in names:
            if name.endswith(".swift"):
                yield os.path.join(base, name)


def scan(root):
    out = {
        "swift": 0, "views": 0, "previews": 0, "views_with_preview": 0,
        "views_needing_injection": 0,
        "launch": {k: [] for k in LAUNCH_SWITCH},
        "stubs": {k: 0 for k in STUBS},
    }
    for path in swift_files(root):
        out["swift"] += 1
        try:
            src = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        rel = os.path.relpath(path, root)

        for name, pattern in LAUNCH_SWITCH.items():
            for match in pattern.finditer(src):
                line = src.count("\n", 0, match.start()) + 1
                out["launch"][name].append(f"{rel}:{line}")

        for name, pattern in STUBS.items():
            out["stubs"][name] += len(pattern.findall(src))

        if PREVIEW.search(src):
            out["previews"] += len(PREVIEW.findall(src))

        if not IS_VIEW.search(src):
            continue
        out["views"] += 1
        if PREVIEW.search(src):
            out["views_with_preview"] += 1
        injected = {w for w in WRAPPER.findall(src) if w not in SWIFTUI_WRAPPERS}
        if injected or STORE.search(src):
            out["views_needing_injection"] += 1
    return out


def route(data):
    """Say what the numbers mean for the stub bill. A is the answer either way.

    An earlier version picked B whenever a launch switch turned up. It was wrong on
    the first repo it saw: the switch was a generated bundle helper reading the
    environment for a resource path, nothing to do with screens. A grep cannot tell
    those apart, so this no longer tries — it reports the bill and leaves the switch
    to be opened and read.
    """
    views = max(data["views"], 1)
    injection_share = data["views_needing_injection"] / views
    preview_share = data["views_with_preview"] / views
    stubbed = data["stubs"]["preview/test 값"]
    registered = data["stubs"]["라이브 등록"]

    if injection_share < 0.2:
        bill = "싸다 — 뷰 대부분이 의존성 없이 만들어진다"
    elif preview_share >= 0.3:
        bill = "중간 — Preview 가 널리 쓰인다. 거기 쓰인 스텁을 재사용하라"
    elif registered and stubbed / registered >= 0.5:
        bill = "중간 — 등록된 의존성의 절반 이상에 preview/test 값이 있다"
    else:
        bill = "비싸다 — 스텁을 새로 써야 한다"
    return "A", bill


def main():
    root, flags = parse_args({"--json"})
    data = scan(root)

    if "--json" in flags:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0

    views = max(data["views"], 1)
    print(f"구조        swift {data['swift']}  ·  View {data['views']}")
    print(
        f"의존성      View 중 외부 주입을 요구 {data['views_needing_injection']}"
        f" ({data['views_needing_injection'] / views:.0%})"
    )
    print(
        f"Preview     {data['previews']}건 / View {data['views_with_preview']}개"
        f" ({data['views_with_preview'] / views:.0%})"
    )
    print(
        "더미 데이터  "
        + " · ".join(f"{k} {v}" for k, v in data["stubs"].items())
    )

    print()
    print("실행 스위치 후보  (읽어서 확인할 것. 있다는 사실이 '임의 화면을 연다'는 뜻은 아니다)")
    found = False
    for name, places in data["launch"].items():
        if not places:
            continue
        found = True
        print(f"  {name}  {len(places)}곳")
        for place in places[:3]:
            print(f"      {place}")
        if len(places) > 3:
            print(f"      … 외 {len(places) - 3}")
    if not found:
        print("  없음")

    choice, bill = route(data)
    print()
    print(f"경로 {choice} — 앱 창에 얹는다.  스텁 비용 추정: {bill}")
    print("  ※ 비율은 전체 View 기준이라 버튼·배지 같은 부품에 희석된다.")
    print("    화면만 추리면 더 높다. 고른 화면 하나로 직접 확인할 것.")
    print()
    print("확인해야 넘어간다")
    print("  · 위 스위치 후보를 열어 읽는다. 화면 하나를 이름으로 지정해 열 수 있으면 B 도 된다.")
    print("    (리소스 경로를 읽는 생성 코드 같은 것이 여기 섞인다 — 보고 판단할 것)")
    print("  · 대상 화면을 스텁으로 만들 수 있는지부터 본다. 거기가 유일한 비용이다.")
    print("  · 듀오 런타임이 없으면 C 에서 멈춘다 — 바와 예약 영역은 못 본다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
