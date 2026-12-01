#!/usr/bin/env python3
"""Collect the facts a reader needs to map a Swift repo. Judges nothing.

Everything here is stable across projects: Swift's import syntax, the `@main`
attribute, the names of manifest files, the keys in an Info.plist. None of it has
to change when the next repo arrives with a layout nobody has seen.

What is left out is everything a project decides for itself. Which directories are
modules, which target is the app, whether a type is a screen or a button, how many
hosts it takes to show them. Each of those reads as mechanical until a repo spells
it differently, and answering it here means adding a pattern per repo, which is a
list with no end. They are judgments, so they belong to whoever reads this output.

Prints plain lines on stdout, or JSON with --json for a machine.

Usage: collect_facts.py <repo path> [--json]
"""
import json
import os
import plistlib
import re
import sys

SKIP_DIRS = {".git", ".build", "Pods", "Carthage", "DerivedData", "build", "node_modules"}
MANIFESTS = ("Package.swift", "Project.swift", "Workspace.swift", "Tuist.swift")
LAUNCH_KEYS = (
    "UILaunchScreen", "UILaunchScreens", "UILaunchStoryboardName", "UILaunchStoryboards"
)

IMPORT = re.compile(r"^\s*(?:@\w+\s+)?import\s+(\w+)", re.M)
MAIN = re.compile(r"^\s*@main\b", re.M)
# What types inherit from, counted. Not which of them are screens: a project picks its
# own base classes, so any list of names to match would be this script's guess about one
# project and wrong about the next. A frequency table shows the project's own vocabulary
# and lets the reader recognise it.
DECLARES = re.compile(
    r"^\s*(?:public|private|internal|fileprivate|final|open|@\w+)?[\w\s@]*?"
    r"\b(?:struct|class)\s+\w+\s*:\s*([^{\n]+)",
    re.M,
)


def usage(status=0):
    print((__doc__ or "").strip(), file=sys.stderr if status else sys.stdout)
    sys.exit(status)


AS_JSON = False


def parse_args():
    global AS_JSON
    root = None
    for arg in sys.argv[1:]:
        if arg in ("-h", "--help"):
            usage()
        elif arg == "--json":
            AS_JSON = True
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
    return root


def walk(root):
    """Walks the tree, stopping at anything carrying its own repository marker.

    Anything inside carrying its own marker is a copy or someone else's code, and
    walking one multiplies every count by however many copies are lying around. The
    skipped paths are listed, so pointing this at the wrong folder returns little and
    says exactly where to point instead.
    """
    skipped = []
    for base, dirs, names in os.walk(root):
        keep = []
        for d in dirs:
            path = os.path.join(base, d)
            if d in SKIP_DIRS or d.endswith((".xcodeproj", ".framework", ".xcframework")):
                continue
            if os.path.exists(os.path.join(path, ".git")):
                skipped.append(os.path.relpath(path, root))
                continue
            keep.append(d)
        dirs[:] = keep
        yield base, names
    walk.skipped = skipped


def collect(root):
    manifests, plists = [], []
    mains, files = [], {}

    for base, names in walk(root):
        rel_base = os.path.relpath(base, root)
        for name in names:
            path = os.path.join(base, name)
            rel = os.path.relpath(path, root)

            if name in MANIFESTS:
                manifests.append(rel)
                continue

            # Not only the one spelled exactly that way. A repo with a plist per scheme
            # names the others Staging-Info.plist and the like, and the one that reaches the
            # build is often not the plain one, so reading only Info.plist reports a file
            # nobody ships.
            if name.endswith("Info.plist"):
                try:
                    with open(path, "rb") as handle:
                        plist = plistlib.load(handle)
                except (OSError, ValueError):
                    continue
                if not isinstance(plist, dict):
                    continue
                # Named by what it is not. A modern app target writes neither a package
                # type nor a bundle identifier into the file, leaving both to build
                # settings, so requiring either would drop the very plist being looked for.
                # A framework or a test bundle does say which it is, and a plist that is
                # some library's configuration carries no UIKit key at all.
                if plist.get("CFBundlePackageType") in {"FMWK", "BNDL"}:
                    continue
                if not any(k.startswith("UI") for k in plist):
                    continue
                plists.append({
                    "path": rel,
                    "bundle_id": plist.get("CFBundleIdentifier"),
                    "is_extension": "NSExtension" in plist,
                    "launch_keys": [k for k in LAUNCH_KEYS if k in plist],
                    "requires_full_screen": bool(plist.get("UIRequiresFullScreen")),
                    "full_screen_ignored_from":
                        plist.get("UIRequiresFullScreenIgnoredStartingWithVersion"),
                    "orientations": plist.get("UISupportedInterfaceOrientations"),
                })
                continue

            if not name.endswith(".swift"):
                continue

            try:
                src = open(path, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue

            entry = files.setdefault(
                rel_base, {"swift": 0, "inherits": {}, "imports": set()}
            )
            entry["swift"] += 1
            entry["imports"].update(IMPORT.findall(src))
            for inherits in DECLARES.findall(src):
                for parent in inherits.split(","):
                    parent = parent.strip().rstrip("{").strip()
                    if parent:
                        entry["inherits"][parent] = entry["inherits"].get(parent, 0) + 1
            if MAIN.search(src):
                mains.append(rel)

    return {
        "root": os.path.abspath(root),
        "manifests": sorted(manifests),
        "nested_checkouts_not_walked": sorted(getattr(walk, "skipped", [])),
        "info_plists": plists,
        "main_files": sorted(mains),
        # Per directory, not per file. The directory is enough to go and look, and a
        # file-by-file list buries the reader.
        "directories": {
            d: {
                "swift": v["swift"],
                "inherits": dict(sorted(v["inherits"].items(), key=lambda kv: -kv[1])),
                "imports": sorted(v["imports"]),
            }
            for d, v in sorted(files.items())
            if v["swift"]
        },
    }


def render(facts):
    """Sections of plain lines. The same facts as JSON in about half the tokens, because
    JSON repeats every key name once per directory and a repo has hundreds."""
    out = [f"root\t{facts['root']}"]

    out.append("")
    out.append(f"# manifests ({len(facts['manifests'])})")
    out += facts["manifests"]

    out.append("")
    out.append(f"# @main ({len(facts['main_files'])})")
    out += facts["main_files"]

    if facts["nested_checkouts_not_walked"]:
        out.append("")
        out.append("# nested checkouts, not walked")
        out += facts["nested_checkouts_not_walked"]

    out.append("")
    out.append(
        "# info.plist\tbundle id\textension\tlaunch keys"
        "\tUIRequiresFullScreen\tignored from\torientations"
    )
    for p in facts["info_plists"]:
        # Written short, because what matters is whether landscape is in the list at all.
        turns = p["orientations"]
        turns = (
            "-" if not turns
            else ",".join(
                sorted({t.replace("UIInterfaceOrientation", "")[:4] for t in turns})
            )
        )
        out.append(
            f"{p['path']}\t{p['bundle_id'] or '-'}\t{'ext' if p['is_extension'] else '-'}\t"
            f"{','.join(p['launch_keys']) or 'NONE'}\t{p['requires_full_screen']}\t"
            f"{p['full_screen_ignored_from'] or '-'}\t{turns}"
        )

    out.append("")
    out.append("# directory\tswift\tinherits (name:count)\timports")
    for path, v in facts["directories"].items():
        inherits = " ".join(f"{k}:{n}" for k, n in v["inherits"].items())
        out.append(f"{path}\t{v['swift']}\t{inherits}\t{' '.join(v['imports'])}")

    return "\n".join(out)


def main():
    facts = collect(parse_args())
    print(json.dumps(facts, indent=2, ensure_ascii=False) if AS_JSON else render(facts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
