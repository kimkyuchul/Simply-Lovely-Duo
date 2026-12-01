#!/usr/bin/env python3
"""Check that the page says what the files say. Run it: python3 test_make_report.py

Builds reports from a fixture written in a temp directory, so it needs no shots, no
simulator and no network. Every case here is a fault this page actually shipped: the phone's
picture served to a Duo cell, the fix's own notes copied under the after shots, a renamed
column read as empty. A fault that reached a reader once is the one worth a check.
"""
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE / "make_report.py"

POSES = {
    "outer-portrait-trailing": "466x678",
    "inner-landscape-trailing": "951x669",
    "inner-portrait": "669x951",
}
SCREENS = ("alpha", "beta")


def png(w, h):
    """Just enough PNG for the header read that sizes a frame: signature, then an IHDR
    whose first eight bytes are the dimensions."""
    return (
        b"\x89PNG\r\n\x1a\n"
        + (13).to_bytes(4, "big") + b"IHDR"
        + w.to_bytes(4, "big") + h.to_bytes(4, "big")
        + b"\x08\x06\x00\x00\x00" + b"\0" * 4
    )


def sweep(folder, pose, window, names):
    """One sweep report in the shape the harness writes it. The image name comes from an
    indented `wrote` line, not from the file sitting in the folder."""
    out = []
    w, h = (int(n) for n in window.split("x"))
    for n in names:
        shot = f"{pose}-{n}.png"
        out.append(f"[{pose}] {n} window={window} views=120")
        out.append(f"  safeArea t=0.0 l=0.0 b=34.0 r=84.0")
        out.append(f"  wrote {shot}")
        (folder / shot).write_bytes(png(w * 3, h * 3))
    (folder / f"sweep-{pose}.txt").write_text("\n".join(out) + "\ndone: 1\n")


def fixture(root, fixed_result=None):
    """Four folders holding the same file names on purpose, which is how the real run names
    them: the harness names a pose after the window it measured, and a plain iPhone reports
    the same portrait as the open inner display."""
    for name in ("shots", "phone", "after", "phone-after"):
        (root / name).mkdir()
    for pose, window in POSES.items():
        sweep(root / "shots", pose, window, SCREENS)
        sweep(root / "after", pose, window, SCREENS)
    sweep(root / "phone", "inner-portrait", "402x874", SCREENS)
    sweep(root / "phone-after", "inner-portrait", "402x874", SCREENS)

    (root / "screens.md").write_text(
        "| 화면 | 모듈/폴더 | 경로 | 컨테이너 | 상태 | 종류 | 판정 |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n"
        "| alpha | Core | `A.swift` | nav | 세움 | column | 고칠 것 |\n"
        "| beta | Core | `B.swift` | 없음 | 세움 |  | 통과 |\n"
    )
    done = fixed_result or ("고침. 지점 1", "남음. 대개 남긴다")
    (root / "findings.md").write_text(
        "| 화면 | 항목 | 자세 | 원인 | 수정 | 결과 |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        f"| alpha | Safe area | `outer-portrait` | 좌우를 같다고 뒀다 (`A.swift:10`) | 변마다 | {done[0]} |\n"
        f"| alpha | Readable width | `inner-portrait` | 폭 상한이 없다 (`A.swift:20`) | 상한 | {done[1]} |\n"
    )


def build(root, *args):
    out = root / "out.html"
    done = subprocess.run(
        [sys.executable, str(REPORT), *args, "--link", "--no-open", "--out", str(out)],
        cwd=root, capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stderr or done.stdout
    return out.read_text(), done.stdout


def load_report():
    """The script as a module, for the few checks that call one function instead of reading
    the page it produced."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("make_report", REPORT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def count(page, pattern):
    return len(re.findall(pattern, page))


def check(name, got, want):
    if got != want:
        print(f"FAIL  {name}: {got} != {want}")
        return 1
    print(f"ok    {name}")
    return 0


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        fixture(root)

        before, said = build(root, "shots", "--phone", "phone")

        bad += check("row per screen", count(before, r'class="row '), 2)
        # Every pose the sweep reported, plus the phone's, drawn once each.
        bad += check("every pose drawn", count(before, r'class="shot"'), 8)
        # The phone stands apart: its own strip, and never a ring, because a width cap
        # cannot fire at 402pt and a Duo finding has nothing to say about it.
        bad += check("phone in its own strip", count(before, r'class="strip phone"'), 2)
        bad += check("phone never ringed",
                     count(before, r'class="cell hit"[^>]*>\s*<button[^>]*>\s*<img[^>]*402'), 0)
        # outer-portrait and inner-portrait named by the two findings, on one screen.
        bad += check("rings follow the findings' poses", count(before, r'class="cell hit"'), 2)
        bad += check("verdict shown", count(before, r'class="verdict '), 2)
        # Written once in the margin and numbered, not repeated under each shot it names.
        bad += check("notes written once", count(before, r"<li><i>\d</i>"), 2)
        bad += check("before has no result wording", count(before, r"class='was"), 0)
        bad += check("tail names the state", "고치기 전" in said, True)
        # The one line someone has to find in a wall of output: last, alone, absolute.
        tail = [l for l in said.strip().splitlines() if l.strip()][-2:]
        bad += check("tail ends with the path", tail[0].startswith("보고서  /"), True)
        bad += check("tail says it was not opened", tail[1], "안 열었다")

        # The same file names in four folders: keyed by name alone, one folder's picture
        # was served to all of them, and a 402x874 phone shot filled a 669x951 cell.
        bad += check("phone window drawn", "402 × 874" in before, True)
        bad += check("duo window drawn", "669 × 951" in before, True)
        # Two pages with the same title are two pages nobody can tell apart in a tab strip.
        # The phrase also lives in an inlined CSS comment, so the tag itself is the check.
        bad += check("before is not labelled after",
                     count(before, r"after the fix</title>"), 0)

        after, said = build(root, "after", "--phone", "phone-after", "--fixed")

        bad += check("after has no verdict", count(after, r'class="verdict '), 0)
        bad += check("after keeps the rows", count(after, r'class="row '), 2)
        # One finding closed, one open: the closed one goes quiet and loses its ring.
        bad += check("only the open finding rings", count(after, r'class="cell hit"'), 1)
        bad += check("closed finding marked", count(after, r"class='was done'"), 1)
        bad += check("open finding kept", count(after, r"class='was'"), 1)
        bad += check("after says so", count(after, r"class='note state'"), 1)
        bad += check("tail counts the close", "고침 1 · 남음 1" in said, True)
        bad += check("after is labelled in the tab", "<title>" in after
                     and "after the fix</title>" in after, True)
        bad += check("after is labelled in the heading",
                     count(after, r"Duo report after the fix"), 1)
        # The counts were printed to a terminal the reader of the file never saw.
        bad += check("after counts on the page", count(after, r"class='closed'>.*?1</b>"), 1)
        bad += check("after counts what is left", count(after, r"class='rest'>.*?1</b>"), 1)
        # t() returns markup. Escaping it printed <span lang='en'> as words on the page.
        bad += check("result word is not escaped", count(after, r"&lt;span lang"), 0)
        bad += check("result word is rendered",
                     count(after, r"<b><span lang='en'>Fixed</span>"), 1)
        # A bilingual pair is two spans, and the note's own sentence is a span too. Unscoped,
        # the pair inside the b took the sentence's grey, its arrow and its line break.
        css = (HERE / "report.css").read_text()
        bad += check("note sentence styled by child only",
                     count(css, r"\n\.why span"), 0)
        # The frame around a shot is an outer shadow and the strip clips at its padding box,
        # so with no side padding the first and last shot each lose one border.
        bad += check("strip leaves room for the frame",
                     count(css, r"\.strip \{[^}]*padding:1px 1px"), 1)

        # A renamed column must not read as empty: the cause was 무엇이 before it was 원인.
        (root / "findings.md").write_text(
            (root / "findings.md").read_text().replace("| 원인 |", "| 무엇이 |")
        )
        old, _ = build(root, "shots", "--phone", "phone")
        bad += check("old column still read", "좌우를 같다고 뒀다" in old, True)

        # A row with a stray pipe shifts every value one column left. Said out loud.
        (root / "screens.md").write_text(
            (root / "screens.md").read_text() + "| gamma | Core | `C.swift` | nav |\n"
        )
        _, _ = build(root, "shots", "--phone", "phone")

        # The embedded copies are cached, and the four folders hold the same file names on
        # purpose. Keyed by name alone one folder's picture was handed to all of them. The
        # page above is built with --link, which never reaches this, so it is called here.
        mod = load_report()
        cache = {}
        with tempfile.TemporaryDirectory() as scratch:
            for folder in ("shots", "phone"):
                mod.embed(root / folder / "inner-portrait-alpha.png", Path(scratch), cache)
        bad += check("embed keyed by folder and name", len(cache), 2)
        # Sized and encoded for the lightbox, which blows a shot up to most of the window.
        bad += check("embedded copy is sized for the zoom", mod.EMBED >= 1400, True)
        bad += check("embedded copy is jpeg",
                     all(u.startswith("data:image/jpeg") for u in cache.values() if u), True)

        # Nothing judged yet: the first report after shooting carries no verdicts at all.
        (root / "screens.md").unlink()
        (root / "findings.md").unlink()
        bare, _ = build(root, "shots", "--phone", "phone")
        bad += check("bare report has no verdict", count(bare, r'class="verdict '), 0)
        bad += check("bare report has no ring", count(bare, r'class="cell hit"'), 0)
        bad += check("bare report still draws", count(bare, r'class="row '), 2)

    print("\n실패 없음" if not bad else f"\n{bad}건 실패")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
