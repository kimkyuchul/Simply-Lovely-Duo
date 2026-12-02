#!/usr/bin/env python3
"""Find the code shapes that break when the window resizes. Judges nothing.

Everything here is stable across projects: the names Apple published as the ones to
replace, and the primitives an app wraps when it invents its own. None of it has to
change when the next repo arrives.

What is left out is every judgement. Whether a hit matters, whether a wrapper is
really a device branch, which of several call sites is the point to fix. Those read
as mechanical until a repo spells them differently, so they belong to whoever reads
this output.

Two passes:

  direct    a published name used anywhere
  wrapper   a local symbol whose body reads one of those primitives, plus a count of
            how often that symbol is used. An app that hides `safeAreaInsets` behind
            a name of its own is invisible to the first pass and is the thing most
            often missed.

Every hit carries a count of how many places use it, because a helper nothing calls
is dead code and should not be read as work.

Prints plain lines on stdout, or JSON with --json for a machine.

With --uses it answers one question instead: every place a named symbol is used. A
component found at the cause of a finding has to be counted before it can be
replaced, because replacing it everywhere but one place leaves it alive.

Usage: scan_code.py <repo path> [--json]
       scan_code.py <repo path> --uses <symbol>
"""
import json
import os
import re
import sys

SKIP_DIRS = {
    ".git", ".build", "Pods", "Carthage", "DerivedData", "build", "node_modules",
    ".duo", "Duo",
}

# Apple's own replace-this list, plus the two that only bite a two-window device.
# group, pattern, what it is, what to do instead
DIRECT = [
    ("Shared state", r"\bUIScreen\.main\b",
     "UIScreen.main", "view.bounds / window.bounds, traitCollection.displayScale"),
    ("Shared state", r"\bUIScreen\.screens\b",
     "UIScreen.screens", "view.window?.windowScene?.screen"),
    ("Shared state", r"connectedScenes\s*\.\s*first",
     "connectedScenes.first", "창이 둘일 수 있다. 지금 보고 있는 창을 읽는다"),
    ("Shared state", r"\bUIWindow\(frame:",
     "UIWindow(frame:)", "UIWindow(windowScene:)"),
    ("Shared state", r"UIApplication\.shared\.(?:windows|keyWindow)",
     "앱 전역 창 목록", "지금 보고 있는 창. 창이 둘일 수 있다"),
    ("Shared state", r"\b(?:statusBarOrientation|interfaceOrientation)\b",
     "interfaceOrientation", "쓸 수 있는 폭과 높이를 비교한다"),
    ("Device branch", r"UIDevice\.current\.orientation",
     "UIDevice.current.orientation", "쓸 수 있는 폭과 높이를 비교한다"),
    ("Device branch", r"userInterfaceIdiom\s*==",
     "userInterfaceIdiom 비교", "idiom 으로 레이아웃을 고르지 않는다"),
    ("Device branch", r"\bbounds\.(?:height|width)\s*[=!<>]=\s*\d",
     "기기 치수 비교", "지운다. 듀오에 안 맞는다"),
    # The one above wants an equals sign, so a threshold written with a bare < or >
    # went past it. A breakpoint is the same fixed assumption as a device comparison,
    # and three digits is where a dimension starts and a count stops.
    ("Device branch", r"\b(?:bounds|size)\.(?:width|height)\s*[<>](?!=)\s*\d{3}",
     "치수 임계값으로 가르기", "size class 로 가른다. 듀오의 폭은 그 표에 없다"),
    ("Device branch", r"horizontalSizeClass\s*==\s*\.regular",
     "regular 를 iPad 로 보는 코드", "iPhone 도 regular 가 된다"),
    ("Fixed size", r"\.(?:scaleAspectFill|aspectRatio\(contentMode:\s*\.fill)",
     "전면 fill", "size class 나 종횡비로 fit 과 가르거나 초점을 정한다"),
    ("Fixed size", r"\bcontentInset\b(?!\s*=)",
     "contentInset 으로 계산", "adjustedContentInset. safe area 가 빠진다"),
    # Duo's insets are asymmetric, so doubling one edge is wrong on the device the
    # app is being adapted for. Only the fix was written down; nothing looked for it,
    # and a portrait-only app has no line anywhere that ever considered a side inset.
    ("Fixed size", r"safeAreaInsets\.(?:left|right|top|bottom)\s*\*\s*2",
     "좌우 인셋을 하나로 계산", "변마다 따로. `bounds.inset(by:)`"),
    ("Custom container", r"=\s*UI(?:Navigation|Tool|Tab)Bar\(",
     "바를 직접 만든다", "컨테이너가 주는 바에 항목을 올린다"),
    ("Custom container", r"setNavigationBarHidden|navigationBar\.isHidden",
     "바를 숨긴다", "숨긴 바에는 세로 바가 설 수 없다"),
]

# A local symbol is a wrapper when its declaration is followed closely by one of these.
PRIMITIVES = re.compile(
    r"UIScreen\.|safeAreaInsets|connectedScenes|interfaceOrientation|userInterfaceIdiom"
)
DECL = re.compile(r"^\s*(?:public |private |internal |fileprivate |static |final )*"
                  r"(?:var|func)\s+(\w+)")
LOOK = 6  # lines of a declaration body to read before giving up


def walk(root):
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.endswith(".xcodeproj")]
        for name in files:
            if name.endswith(".swift"):
                yield os.path.join(base, name)


def scan(root):
    files = sorted(walk(root))
    texts = {}
    for path in files:
        try:
            texts[path] = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue

    hits = []
    for group, pattern, what, instead in DIRECT:
        rx = re.compile(pattern)
        where = []
        for path, text in texts.items():
            for n, line in enumerate(text.splitlines(), 1):
                if rx.search(line):
                    where.append((os.path.relpath(path, root), n, line.strip()[:120]))
        if where:
            hits.append({"kind": "direct", "group": group, "what": what,
                         "instead": instead, "count": len(where), "where": where})

    # Wrappers: a name declared over a primitive, and everywhere that name is used.
    wrappers = []
    for path, text in texts.items():
        lines = text.splitlines()
        for i, line in enumerate(lines):
            m = DECL.match(line)
            if not m:
                continue
            body = "\n".join(lines[i:i + LOOK])
            if not PRIMITIVES.search(body):
                continue
            name = m[1]
            if len(name) < 3:
                continue
            use = re.compile(r"[.\s(\[]" + re.escape(name) + r"\b")
            used = []
            for other, blob in texts.items():
                for n, l in enumerate(blob.splitlines(), 1):
                    if other == path and n == i + 1:
                        continue
                    if use.search(l):
                        used.append((os.path.relpath(other, root), n, l.strip()[:120]))
            wrappers.append({
                "kind": "wrapper", "group": "Device branch", "what": name,
                "instead": "그 안의 원본을 보고, 레이아웃을 가르면 지운다",
                "declared": (os.path.relpath(path, root), i + 1),
                "count": len(used), "where": used,
            })

    wrappers.sort(key=lambda w: -w["count"])
    return {"root": root, "files": len(texts), "direct": hits, "wrappers": wrappers}


def uses(root, name):
    """Every place a symbol appears, declaration included. Counting is the whole job:
    a component replaced in three of its four users is still in the app."""
    rx = re.compile(r"\b" + re.escape(name) + r"\b")
    out = []
    for path in sorted(walk(root)):
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if rx.search(line):
                out.append((os.path.relpath(path, root), n, line.strip()[:120]))
    return out


def render(found):
    out = [f"# swift\t{found['files']}"]
    out.append("")
    out.append("# 직접\t그룹\t무엇\t쓰는 곳\t치환")
    for h in found["direct"]:
        out.append(f"direct\t{h['group']}\t{h['what']}\t{h['count']}\t{h['instead']}")
        for path, n, line in h["where"][:12]:
            out.append(f"\t\t{path}:{n}\t{line}")
        if h["count"] > 12:
            out.append(f"\t\t… 그 밖 {h['count'] - 12}곳")
    if not found["direct"]:
        out.append("(없음)")

    out.append("")
    out.append("# 래퍼\t이름\t선언\t쓰는 곳")
    for w in found["wrappers"]:
        path, n = w["declared"]
        out.append(f"wrapper\t{w['what']}\t{path}:{n}\t{w['count']}")
        for p, ln, line in w["where"][:8]:
            out.append(f"\t\t{p}:{ln}\t{line}")
        if w["count"] > 8:
            out.append(f"\t\t… 그 밖 {w['count'] - 8}곳")
    if not found["wrappers"]:
        out.append("(없음)")
    return "\n".join(out)


def main():
    argv = sys.argv[1:]
    want = None
    if "--uses" in argv:
        i = argv.index("--uses")
        if i + 1 >= len(argv):
            sys.exit(__doc__)
        want = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    args = [a for a in argv if a != "--json"]
    if len(args) != 1 or args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    root = os.path.abspath(args[0])
    if not os.path.isdir(root):
        sys.exit(f"not a directory: {root}")

    if want:
        where = uses(root, want)
        files = sorted({p for p, _, _ in where})
        if "--json" in sys.argv:
            print(json.dumps({"symbol": want, "count": len(where),
                              "files": files, "where": where},
                             ensure_ascii=False, indent=2))
        else:
            print(f"{want}\t줄 {len(where)}\t파일 {len(files)}")
            for path, n, line in where:
                print(f"\t{path}:{n}\t{line}")
        return 0

    found = scan(root)
    if "--json" in sys.argv:
        print(json.dumps(found, ensure_ascii=False, indent=2))
    else:
        print(render(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
