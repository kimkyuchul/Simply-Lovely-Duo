#!/usr/bin/env python3
"""Inventory every screen in a repo — SwiftUI and UIKit — and what is known about each.

This does not filter. An earlier version only listed views that tripped a signal,
which was backwards: the signals exist to describe a screen, not to decide whether
anyone looks at it. Once a sweep is running, showing one more screen costs a root
view controller swap, so the cheap move is to show them all and let the pictures
say which are wrong.

What it separates instead is **screen from part**. A badge and a button are views
too, and putting them on a Duo tells you nothing. A type is called a screen when
something presents it — a navigation destination, a sheet, a tab, a window root,
or a `UIViewController` — because that is a structural fact rather than a guess
from its name. Naming is exactly where this kind of tool goes wrong: a bar called
`LiquidGlassTabBar` turned out to wrap `UITabBarController`, so it was a system
container all along.

The other column that matters is whether the screen can be built with no
arguments. Those can be swept today. The rest need a stub written first, and that
— not the screenshotting — is the bill.

Signals (legacy APIs, fixed sizes, safe-area opt-outs) ride along as columns. They
say where to look first. They never remove a screen from the list.

Usage: list_screens.py <repo path> [--json] [--all]
"""
import json
import os
import re
import sys

SKIP_DIRS = {".git", ".build", "Pods", "Carthage", "DerivedData", "build", "node_modules"}

# --- declarations -----------------------------------------------------------
SWIFTUI_VIEW = re.compile(
    r"^\s*(?:public\s+|private\s+|internal\s+|fileprivate\s+|final\s+)*"
    r"struct\s+(\w+)\s*:\s*[^{]*\bView\b",
    re.M,
)
UIKIT_VC = re.compile(
    r"^\s*(?:public\s+|private\s+|internal\s+|fileprivate\s+|final\s+|@\w+\s+)*"
    r"class\s+(\w+)\s*:\s*[^{]*\b(?:UIViewController|UITableViewController"
    r"|UICollectionViewController|UIHostingController)\b",
    re.M,
)

# --- presented by something, therefore a screen -----------------------------
PRESENTERS = [
    re.compile(r"NavigationLink\s*\([^)]*destination:\s*(?:\{\s*)?(\w+)\s*\("),
    re.compile(r"\.navigationDestination\([^)]*\)\s*\{[^}]*?\b(\w+)\s*\("),
    re.compile(r"\.sheet\([^)]*\)\s*\{[^}]*?\b(\w+)\s*\("),
    re.compile(r"\.fullScreenCover\([^)]*\)\s*\{[^}]*?\b(\w+)\s*\("),
    re.compile(r"\bTab\s*\([^)]*\)\s*\{[^}]*?\b(\w+)\s*\("),
    re.compile(r"\bWindowGroup\s*(?:\([^)]*\))?\s*\{\s*(\w+)\s*\("),
    re.compile(r"(?:pushViewController|present)\s*\(\s*(\w+)\s*\("),
    re.compile(r"rootViewController\s*=\s*(\w+)\s*\("),
]

# --- signals, as columns ----------------------------------------------------
SIGNALS = {
    "UIScreen.main": re.compile(r"UIScreen\.main"),
    "방향분기": re.compile(
        r"UIDevice\.current\.orientation|statusBarOrientation|\binterfaceOrientation\b"
    ),
    "idiom분기": re.compile(r"userInterfaceIdiom"),
    "기기크기비교": re.compile(
        r"(?:height|width)\s*[=<>!]=?\s*(?:844|812|896|926|667|736|932|852)\b"
    ),
    "안전영역무시": re.compile(r"\.ignoresSafeArea\b|\.edgesIgnoringSafeArea\b"),
    "레이아웃가이드": re.compile(r"\btopLayoutGuide\b|\bbottomLayoutGuide\b"),
    "full-bleed": re.compile(r"scaledToFill|contentMode:\s*\.fill|\.scaleAspectFill\b"),
}
SCROLLER = re.compile(
    r"\bScrollView\b|\bList\b|\bLazyVStack\b|\bTable\b|\bForm\b|\bUIScrollView\b"
    r"|\bUITableView\b|\bUICollectionView\b"
)
VERTICAL = re.compile(
    r"Spacer\(minLength:\s*\d|\.frame\((?:[^()]*,\s*)?(?:min)?[Hh]eight:\s*\d"
    r"|\.padding\(\.(?:top|bottom|vertical),\s*\d"
)
FIXED_WIDTH = re.compile(r"(?:\.frame\((?:[^()]*,\s*)?(?:min)?[Ww]idth:|width:)\s*(\d{3,})")
SCALED = re.compile(r"\b\d+(?:\.\d+)?\s*\.\s*[A-Za-z_]\w*")
TOKEN = re.compile(r"(?:height|minHeight|minLength|top|bottom|vertical):\s*[A-Za-z_]\w*\.")

# A stored property with no default needs an argument at the call site.
STORED_NO_DEFAULT = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*(?:let|var)\s+\w+\s*:[^={\n]+$", re.M)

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


def body_of(src, name):
    """Source of one type, by brace matching. Good enough to count its own signals."""
    match = re.search(r"\b(?:struct|class)\s+" + re.escape(name) + r"\b", src)
    if not match:
        return src
    depth, started, start = 0, False, match.start()
    for i in range(match.start(), len(src)):
        if src[i] == "{":
            depth += 1
            started = True
        elif src[i] == "}":
            depth -= 1
            if started and depth <= 0:
                return src[start : i + 1]
    return src[start:]


def scan(root):
    types, presented = {}, set()
    files = 0
    for path in swift_files(root):
        files += 1
        try:
            src = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue

        for pattern in PRESENTERS:
            presented.update(pattern.findall(src))

        found = [(n, "SwiftUI") for n in SWIFTUI_VIEW.findall(src)]
        found += [(n, "UIKit") for n in UIKIT_VC.findall(src)]
        for name, kind in found:
            body = body_of(src, name)
            types[name] = {
                "name": name,
                "kind": kind,
                "path": os.path.relpath(path, root),
                "signals": [k for k, p in SIGNALS.items() if p.search(body)],
                "scrolls": bool(SCROLLER.search(body)),
                "vertical": len(VERTICAL.findall(body)),
                "fixed_widths": sorted({int(w) for w in FIXED_WIDTH.findall(body) if int(w) > 380}),
                "scaled_literals": bool(SCALED.search(body)),
                "token_sizes": bool(TOKEN.search(body)),
                "needs_arguments": len(STORED_NO_DEFAULT.findall(body)),
            }

    for name, info in types.items():
        # A view controller is presented by definition; a SwiftUI view has to be shown
        # somewhere to count as a screen rather than a part.
        info["is_screen"] = info["kind"] == "UIKit" or name in presented
    return files, list(types.values())


def main():
    root, flags = parse_args({"--json", "--all"})
    files, types = scan(root)
    screens = [t for t in types if t["is_screen"]]
    parts = [t for t in types if not t["is_screen"]]
    sweepable = [s for s in screens if s["needs_arguments"] == 0]

    if "--json" in flags:
        print(json.dumps({"swift_files": files, "types": types}, indent=2, ensure_ascii=False))
        return 0

    print(f"swift {files}  ·  타입 {len(types)}  ·  화면 {len(screens)}  ·  부품 {len(parts)}")
    print(f"인자 없이 생성 가능 {len(sweepable)} / {len(screens)}  ← 스텁 없이 바로 쓸 수 있는 화면")
    print()
    if not screens:
        print("화면을 찾지 못했다. 표현되는 지점(NavigationLink·sheet·Tab·rootViewController)을")
        print("이 레포가 어떻게 쓰는지 확인하고, 필요하면 --all 로 전체 타입을 본다.")
        return 0

    show = types if "--all" in flags else screens
    header = "전체 타입" if "--all" in flags else "화면"
    print(f"{header}  (전부 띄워 본다. 신호는 어디부터 볼지 정할 때만 쓴다)")
    for t in sorted(show, key=lambda t: (not t["is_screen"], t["path"], t["name"])):
        marks = []
        if not t["is_screen"]:
            marks.append("부품")
        marks.append(t["kind"])
        if t["needs_arguments"]:
            marks.append(f"인자 {t['needs_arguments']}")
        if t["vertical"] >= 3 and not t["scrolls"]:
            marks.append(f"스크롤없는 세로스택 {t['vertical']}")
        if t["fixed_widths"]:
            marks.append("고정폭 " + ",".join(str(w) for w in t["fixed_widths"]))
        marks += t["signals"]
        if t["scaled_literals"]:
            marks.append("숫자에 배율")
        if t["token_sizes"]:
            marks.append("크기가 상수")
        print(f"  {t['name']}   {t['path']}")
        print(f"      {' · '.join(marks)}")

    print()
    print("읽는 법")
    print("  · '인자 N' 은 스텁을 N 개 써야 한다는 뜻이다. 0 인 화면부터 쓸면 공짜다.")
    print("  · 신호는 결함이 아니라 '여기부터 보라'다. 신호 없는 화면도 깨질 수 있다.")
    print("  · '부품' 판정은 표현되는 지점을 못 찾았다는 뜻이기도 하다. --all 로 확인할 것.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
