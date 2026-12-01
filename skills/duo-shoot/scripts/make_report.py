#!/usr/bin/env python3
"""Lay the shots out as one page, a card per screen with its poses behind chips.

    make_report.py <shots-dir> [--phone <dir>] [--fixed] [--no-open]
                   [--map <screens.md>] [--findings <findings.md>]
                   [--out <report.html>] [--title <name>] [--env <text>] [--link]

Reads only what the sweep, the map and the judgment already wrote, so it collects nothing and
judges nothing. Defaults: the map at <shots-dir>/../screens.md, the findings beside it, the
page at <shots-dir>/../report.html. With no findings file every screen renders as before.

One sheet per file. Run it twice after a fix, once over the before folders and once over the
after ones with --fixed, and compare by flipping between two tabs: the rows line up, so a
pose that changed is the one that moves. One page holding both meant scrolling past every
screen to reach its own after row, and a file carrying twice the pictures.

--fixed says these shots were taken after the fix. The page then reads the findings' result
column rather than restating the fault: a finding marked fixed loses its ring and goes quiet,
one still open keeps both. Without it the after page would draw the same rings as the before
page and look like nothing had happened.

A row is a screen and every pose stands in it at once, bottom edges aligned, each drawn at
its true size relative to the others. The job is picking the bad frame out of a set, which is
what a contact sheet is for, and a view that shows one pose at a time hides the comparison
that does it.

Each pose carries a block to copy into a session that will fix it. The measurements go in the
block: without them whoever fixes it is reading a picture and guessing the numbers back out.

The shots are carried inside the page, downscaled, so the file shows everything on its own and
can be sent to someone who has none of this. PNG rather than JPEG: a compression artifact on a
screenshot reads as a rendering fault, and the whole point here is telling those apart. Pass
--link to reference the files on disk instead, which regenerates faster while iterating.
"""

import base64
import html
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HEAD = re.compile(r"^\[(?P<pose>[^\]]+)\]\s+(?P<name>\S+)\s*(?P<rest>.*)$")
PAIR = re.compile(r"(\w+)=(\S+)")
SIZE = re.compile(r"(\d+)x(\d+)")


def read_sweeps(shots, prefix="", into=None):
    """screen -> pose -> fields. Tolerant of older runs: every value is a key=value token or
    an indented line kept verbatim, so a field that did not exist yet is simply absent.

    A prefix keeps two devices apart. The harness names a pose by the window it measured, and
    an ordinary iPhone is tall enough to be called inner-portrait, which is also what the Duo
    calls its open portrait. Each pose remembers the folder it came from, since the images of
    a run live beside their own report and not beside each other."""
    screens = into if into is not None else {}
    for report in sorted(shots.glob("sweep-*.txt")):
        current = None
        for line in report.read_text(errors="replace").splitlines():
            head = HEAD.match(line)
            if head:
                pose = prefix + head["pose"]
                current = {"pose": pose, "dir": shots, **dict(PAIR.findall(head["rest"]))}
                screens.setdefault(head["name"], {})[pose] = current
                continue
            if current is not None and line.startswith("  "):
                body = line.strip()
                current.update(dict(PAIR.findall(body)))
                for lead, key in (("wrote ", "image"), ("safeArea ", "safeArea"), ("over it ", "over")):
                    if body.startswith(lead):
                        current[key] = body.removeprefix(lead)
            else:
                current = None
    return screens


def read_table(path):
    """The first markdown table in a file, as a list of dicts. Columns are found by their
    headings rather than by position, since these files are written by hand and grow."""
    if not path or not path.exists():
        return []
    out, header = [], None
    for line in path.read_text(errors="replace").splitlines():
        if not line.strip().startswith("|"):
            if header:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if header is None:
            header = cells
            continue
        # A row with the wrong number of cells silently shifts every value one column left
        # and the page then states something nobody wrote. Said out loud instead: these
        # files are edited by hand and one stray pipe is easy to make and hard to see.
        if len(cells) != len(header):
            print(
                f"{path.name}: {cells[0] if cells else '?'} 줄의 칸이 {len(cells)}개, "
                f"머리글은 {len(header)}개. 맞춰야 값이 제자리에 들어간다",
                file=sys.stderr,
            )
        out.append(dict(zip(header, cells)))
    return out


def named(row):
    return next((v for k, v in row.items() if "화면" in k), "").strip("`")


def read_map(path):
    """One row per screen: where it lives, how it was staged, and the verdict on it."""
    return {named(r): r for r in read_table(path) if named(r)}


def read_findings(path):
    """One row per finding, not per screen, because a screen can fail more than one check
    and a per-screen row has nowhere to put the second one. Grouped back by screen here and
    counted by symptom at the foot of the page."""
    found = {}
    for row in read_table(path):
        if named(row):
            found.setdefault(named(row), []).append(row)
    return found


HERE = Path(__file__).resolve().parent


def asset(name):
    """CSS and JS kept as CSS and JS. Held in Python strings they had to be escaped by hand,
    which is where two of this page's own bugs came from."""
    return (HERE / name).read_text(encoding="utf-8")


def t(en, ko):
    """Both languages in the markup, one shown by CSS. The page carries its pictures so it
    can be sent to someone who cannot regenerate it, and that someone may not read Korean.
    Swapping text nodes from script would mean wiring every string; a pair of spans and one
    attribute on the root does the same for a few hundred bytes."""
    return f"<span lang='en'>{html.escape(en)}</span><span lang='ko'>{html.escape(ko)}</span>"


# The four words duo-judge writes, in the order they are worth reading. An unknown word is
# carried through as written rather than dropped, because the map is edited by hand and a
# verdict nobody recognises still has to reach the person who wrote it.
VERDICT = {
    "고칠 것": ("fix", "Fix", "고칠 것", 0),
    "의심": ("susp", "Suspect", "의심", 1),
    "판정 불가": ("void", "No verdict", "판정 불가", 2),
    "통과": ("pass", "Pass", "통과", 3),
}


def verdict_of(row):
    raw = (row.get("판정") or "").strip().strip("`")
    if not raw:
        return None
    return next((v for word, v in VERDICT.items() if word in raw), ("susp", raw, raw, 1))


def rank_of(row):
    """Broken first. A report that leads with what passed buries the only rows anyone opened
    it for, and the map is written in whatever order the screens were found."""
    v = verdict_of(row)
    return v[3] if v else 4


def aimed(found):
    """The poses the findings point at, as token sets. Matched loosely so a note that says
    outer-portrait still marks outer-portrait-trailing, which is what the sweep named the
    file. Without this the reader has five shots and a sentence about one of them."""
    out = []
    for row in found:
        # Stripped per name, not once over the cell: a list reads `a`, `b` and quoting only
        # the ends would leave a backtick inside every name but the first.
        for part in (row.get("자세") or "").split(","):
            name = part.strip().strip("`").strip().lower()
            if name:
                out.append(set(name.split("-")))
    return out


def group_of(row):
    for key in ("모듈/폴더", "모듈", "폴더", "그룹"):
        if row.get(key):
            return row[key]
    return ""


BOX = 300  # the longest side any pose is drawn at
# Sized for the lightbox and not for the thumbnail. Clicking a shot blows it up to most of
# the window, which on a retina screen asks for around 1400 device pixels, so a copy cut to
# twice the 300px box was being stretched two and a half times and every zoom looked soft.
EMBED = 1600
QUALITY = "80"


def embed(png, scratch, cache):
    """A downscaled copy of the shot as a data URI. The originals are 3x device pixels and
    run to tens of megabytes together, which no one wants in one file. JPEG rather than PNG,
    because the size this needs is set by the lightbox: as PNG the same page runs past
    fifteen megabytes, and on a screenshot downscaled from 3x there is nothing left to see
    of the compression. The originals on disk are untouched, and --link points at them when
    the exact pixels matter. Falls back to the plain path when the resampler is
    unavailable, so a missing tool costs quality and not the page.

    Keyed by folder and name together. The four shot folders hold the same file names on
    purpose, because the harness names a pose after the window it measured and a plain
    iPhone reports the same portrait as the open Duo; keying on the name alone served
    whichever folder was read first to all of them, which put the phone's picture in the
    Duo's cell and would have put the before shot in the after section."""
    key = f"{png.parent.name}/{png.name}"
    if key in cache:
        return cache[key]
    small = scratch / (key.replace("/", "__") + ".jpg")
    try:
        subprocess.run(
            ["sips", "-Z", str(EMBED), "-s", "format", "jpeg",
             "-s", "formatOptions", QUALITY, str(png), "--out", str(small)],
            check=True, capture_output=True, timeout=60,
        )
        uri = "data:image/jpeg;base64," + base64.b64encode(small.read_bytes()).decode()
    except (OSError, subprocess.SubprocessError):
        uri = ""
    cache[key] = uri
    return uri


def size_of(fields):
    """The window in points, as the sweep measured it."""
    m = SIZE.match(fields.get("window", ""))
    return (int(m[1]), int(m[2])) if m else (0, 0)


def area(fields):
    """Window area, used only to lead with the tightest pose. Read off the shot rather than
    ranked by name, so a device reporting something unexpected still sorts."""
    w, h = size_of(fields)
    return w * h if w else 1 << 30


def drawn(fields, scale):
    """Pixel size to draw at. One scale across every pose, so the outer display really does
    look smaller than the inner one and a landscape pose really is wider than it is tall.
    Fitting each shot to a common box instead would hide the geometry, which is the thing
    being looked at."""
    w, h = size_of(fields)
    return (round(w * scale), round(h * scale)) if w else (0, 0)


TURN = {"portrait": "Portrait", "landscape": "Landscape"}
EDGE = {"1": ("Leading", "왼쪽"), "2": ("Trailing", "오른쪽"), "0": ("None", "없음")}


# Drawn rather than described, because the names only mean something to someone who has
# held the device. Two panels: closed shows one, folded shows the far one turned away, open
# shows both flat.
ART = {
    "Outer display": "<rect x='7' y='1' width='10' height='16' rx='2'/>",
    "Partially folded": "<rect x='1' y='1' width='10' height='16' rx='2'/>"
    "<path d='M13 2.6 L22 5 V13 L13 15.4 Z'/>",
    "Fully open": "<rect x='1' y='1' width='10' height='16' rx='2'/>"
    "<rect x='13' y='1' width='10' height='16' rx='2'/>",
}
GLOSS = {
    "Outer display": ("closed, front panel", "닫은 채 바깥 화면"),
    "Partially folded": ("half folded, inner panel", "반쯤 접은 안쪽 화면"),
    "Fully open": ("flat open, inner panel", "활짝 편 안쪽 화면"),
}
# Every pose the device has: two panels, and the inner one flat or half folded, each way up.
# Hard-coded because it is the hinge, not anything about an app. A run that reached three of
# these examined three of these, and the page has to say so.
ALL_POSES = [
    (state, turn)
    for state in ("Outer display", "Fully open", "Partially folded")
    for turn in ("Portrait", "Landscape")
]


def art(state):
    return (
        f"<svg class='pose' viewBox='0 0 24 18' width='24' height='18' aria-hidden='true'>"
        f"{ART.get(state, '')}</svg>"
    )


def label(pose):
    """Apple's own words for the pose, which it uses as the captions on these same pictures:
    Outer display, Fully open, Partially folded. The sweep's name is built for filenames and
    stays the evidence; squashed into a caption it reads as a run-on.

    The bar edge is not in the caption. It names the side the system would use, which it
    reports whether or not a bar is actually standing there, so a screen whose own bar never
    joined still reads Trailing. Said as the edge and not as the bars, because the second
    reading would turn an empty strip into a bar that is present."""
    parts = pose.split("-")
    turn = next((TURN[part] for part in parts if part in TURN), "")
    if parts[0] == "phone":
        return "iPhone", turn
    if "folded" in parts:
        state = "Partially folded"
    elif parts[0] == "outer":
        state = "Outer display"
    else:
        state = "Fully open"
    return state, turn


def copy_block(name, pose, f, row):
    out = [f"듀오 수정: {name} / {pose}"]
    for word, key in (("파일", "경로"), ("컨테이너", "컨테이너"), ("채운 내용", "채운 내용")):
        value = (row.get(key) or "").strip("`")
        if value:
            out.append(f"{word}  {value}")
    measured = [f"창 {f.get('window', '?')}"]
    for word, key in (("views", "views"), ("root", "root"), ("바가 설 변", "verticalBarEdge")):
        if f.get(key):
            measured.append(f"{word} {f[key]}")
    out.append("  ".join(measured))
    for word, key in (("safeArea", "safeArea"), ("위에", "over"), ("사진", "image")):
        if f.get(key):
            out.append(f"{word}  {f[key]}")
    return "\n".join(out)


def picker(groups):
    named = sorted(g for g in groups if g)
    if len(named) < 2:
        return ""
    options = "".join(f"<option value='{html.escape(g)}'>{html.escape(g)}</option>" for g in named)
    # An <option> renders as plain text, so the pair of spans that works everywhere else
    # would print both languages here. Its label is set from script instead.
    return (
        "<p class='find'><select id='pick'>"
        f"<option value='' data-en='All screens' data-ko='전체'>All screens</option>"
        f"{options}</select></p>"
    )


def png_size(path):
    """Pixel size from the PNG header. The frames on this page are drawn at explicit sizes
    rather than left to the image, because a button sized by its content collapses and clips
    what is inside it. Thirteen bytes beats spawning a tool per file."""
    try:
        with path.open("rb") as f:
            head = f.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return (0, 0)
        return (int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big"))
    except OSError:
        return (0, 0)


def summary(screens, groups, images):
    """What was shot, and in what. Someone opening this later asks which poses were covered
    before they ask anything about one screen, and a sentence carrying four numbers does not
    answer that. The window sizes sit here once instead of being read off every caption."""
    e = html.escape
    seen = {}
    for per_pose in screens.values():
        for pose, f in per_pose.items():
            got = seen.setdefault(pose, {"window": f.get("window", ""), "shots": 0})
            if f.get("image"):
                got["shots"] += 1

    poses = "".join(
        f"<tr><td class='art'>{art(label(pose)[0])}</td>"
        f"<td>{e(label(pose)[0])}</td>"
        f"<td class='gloss'>{t(*GLOSS.get(label(pose)[0], ('', '')))}</td>"
        f"<td>{e(label(pose)[1])}</td>"
        f'<td class="num">{e(v["window"].replace("x", " × "))}</td>'
        f'<td class="num">{v["shots"]}</td></tr>'
        for pose, v in sorted(seen.items(), key=lambda kv: (area(kv[1]), kv[0]))
    )
    # What the device can show, so the page can name what is absent. A pose that was never
    # reached leaves no trace in the shots, and a report that only lists what it has lets a
    # whole fold go unexamined without anyone noticing.
    missing = [p for p in ALL_POSES if p not in {label(pose) for pose in seen}]
    gap = (
        f"<tr class='gap'><th scope='row' colspan='5'>{t('Not shot', '안 찍힌 자세')}</th>"
        f"<td class='num'>{len(missing)}</td></tr>"
        + "".join(
            f"<tr class='gap'><td class='art'>{art(state)}</td><td>{e(state)}</td>"
            f"<td class='gloss'>{t(*GLOSS.get(state, ('', '')))}</td><td>{e(turn)}</td>"
            f"<td class='num'></td><td class='num'>0</td></tr>"
            for state, turn in missing
        )
        if missing
        else ""
    )
    named = sorted(g for g in groups if g)
    where = "".join(
        f"<tr><th scope='row' colspan='5'>{e(g)}</th>"
        f"<td class='num'>{t(str(len(groups[g])), f'화면 {len(groups[g])}')}</td></tr>"
        for g in named
    )
    return (
        "<div class='wide'><table class='facts'>"
        f"<caption>{t('Poses shot', '찍은 자세')}</caption>"
        f"<thead><tr><th></th><th>{t('Fold', '접힘')}</th><th></th>"
        f"<th>{t('Orientation', '방향')}</th>"
        f"<th class='num'>{t('Window', '창')}</th>"
        f"<th class='num'>{t('Shots', '사진')}</th></tr></thead>"
        f"<tbody>{poses}{gap}</tbody>"
        f"<tfoot><tr><th scope='row' colspan='5'>"
        f"{t(f'{len(screens)} screens', f'화면 {len(screens)}')}</th>"
        f"<td class='num'>{t(str(images), f'{images}장')}</td></tr>{where}</tfoot>"
        "</table></div>"
    )


def tail(path, keep=1):
    """Just the file. The module is already the section heading, and the whole path is one
    hover or one copy away, so printing it under every name cost three lines and said little
    that the name above it had not."""
    parts = path.split("/")
    return "/".join(parts[-keep:]) if len(parts) > keep else path


def tally(found, rows):
    """What came back, by symptom. At six screens the rows above say it; at three hundred
    nobody reads them in order and the only useful question is which symptom to work on
    first. Counting screens rather than findings, since the work is per screen."""
    e = html.escape
    by = {}
    for name, items in found.items():
        for item in items:
            key = (item.get("항목") or "").strip().strip("`")
            if key:
                by.setdefault(key, set()).add(name)
    if not by:
        return ""
    body = "".join(
        f"<tr><th scope='row'>{e(key)}</th>"
        f"<td class='num'>{t(str(len(who)), f'화면 {len(who)}')}</td>"
        f"<td class='who-list'>{e(', '.join(sorted(who)))}</td></tr>"
        for key, who in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    )
    open_ = sorted(n for n, r in rows.items() if verdict_of(r) and verdict_of(r)[0] != "pass")
    return (
        "<section class='tally'><div class='wide'><table class='facts'>"
        f"<caption>{t('By symptom', '증상별')}</caption>"
        f"<thead><tr><th>{t('Symptom', '항목')}</th>"
        f"<th class='num'>{t('Screens', '화면')}</th><th></th></tr></thead>"
        f"<tbody>{body}</tbody>"
        f"<tfoot><tr><th scope='row'>{t('Screens with something open', '남은 화면')}</th>"
        f"<td class='num'>{len(open_)}</td><td class='who-list'>{e(', '.join(open_))}</td>"
        "</tr></tfoot></table></div></section>"
    )


def row_html(name, poses, row, found, src_of, every=None, fixed=False):
    """One screen, one row: every pose laid out at true relative scale and aligned along a
    common bottom edge. A contact sheet, because the job is picking the bad frame out of a
    set, and anything that shows one pose at a time hides the comparison that does it."""
    e = html.escape
    path = (row.get("경로") or "").strip("`")
    status = row.get("상태") or ""
    warn = bool(status) and ("못" in status or "비었" in status)
    seen = verdict_of(row)

    # Every note is written once, in the margin, and numbered. Repeating it under each shot
    # it names filled a row with the same two sentences four times over. The number is what
    # pairs a note with its shots, so one copy still says which pictures it is about; with a
    # single finding there is nothing to pair and the number is dropped.
    numbered = list(enumerate(found, 1))
    many = len(numbered) > 1

    def closed(item):
        """Whether the fix reports this finding as dealt with. Only consulted on the page
        shot after the fix, where a finding still open is the only thing worth a ring."""
        return "고침" in (item.get("결과") or "")

    def note_html(n, item):
        """What is wrong and, on the next line, which way to go. The reader of this page is
        the person who will open the file, and a note that only names the fault sends them
        back to work it out again. After the fix the fault is history, so the line leads with
        what became of it."""
        what = (item.get("원인") or item.get("무엇이") or "").strip()
        if not what:
            return ""
        done = fixed and closed(item)
        tag = f"<i>{n}</i>" if many else ""
        if fixed:
            mark = t("Fixed", "고침") if done else t("Open", "남음")
            cls = " done" if done else ""
            return f"<li class='was{cls}'>{tag}<b>{mark}</b><span>{e(what)}</span></li>"
        fix = (item.get("수정") or "").strip()
        return f"<li>{tag}<b>{e(what)}</b>{f'<span>{e(fix)}</span>' if fix else ''}</li>"

    why = (
        f"<ul class='why'>{''.join(note_html(n, i) for n, i in numbered)}</ul>"
        if numbered
        else ""
    )

    # A pose this screen never reported, drawn as an empty frame at the size the others had.
    # Dropping it would close the gap up and the row would read as a complete set, which is
    # the one reading that must not happen: a missing shot is not a passing one.
    poses = dict(poses)
    for pose, window in (every or {}).items():
        poses.setdefault(pose, {"pose": pose, "window": window})

    longest = max((max(size_of(f)) for f in poses.values()), default=0)
    scale = BOX / longest if longest else 1

    frames = []
    for pose in sorted(poses, key=lambda p: (area(poses[p]), p)):
        f = poses[pose]
        w, h = drawn(f, scale)
        state, turn = label(pose)
        src = src_of(f.get("dir"), f.get("image"))
        # A button, not a link: it opens the picture here rather than navigating away, and
        # a dialog gives Escape, the backdrop and focus handling without writing any of it.
        shot = (
            f'<button type="button" class="shot" style="width:{w}px;height:{h}px">'
            f'<img src="{e(src)}" alt="{e(name)} {e(pose)}" loading="lazy"></button>'
            if src
            else f'<div class="shot gone" style="width:{w or 120}px;height:{h or 180}px"></div>'
        )
        # Only what the picture cannot say. The view count and whatever was presented over
        # the screen are both visible in the shot itself; the window size is not, because
        # these are drawn to scale against each other rather than at life size, and neither
        # is the edge a bar would stand on, least of all when none is standing.
        facts = "".join(
            f"<dt>{k}</dt><dd>{v}</dd>"
            for k, v in (
                (t("Window", "창"), e(f.get("window", "").replace("x", " × "))),
                (
                    t("Vertical bar edge", "바가 설 변"),
                    t(*EDGE[f["verticalBarEdge"]]) if f.get("verticalBarEdge") in EDGE else "",
                ),
            )
            if v
        )
        bar = f"<dl>{facts}</dl>" if facts else ""
        tokens = set(pose.lower().split("-"))
        # A plain iPhone is a control, not a subject. It answers whether the screen already
        # looked like this, so a Duo finding never points at it and it never takes a ring.
        # A finding the fix closed stops ringing its poses. Keeping the ring would say the
        # screen is still broken, which is the one thing the page after a fix must not say.
        mine = [] if pose.startswith("phone-") else [
            i for i in found
            if any(want <= tokens for want in aimed([i])) and not (fixed and closed(i))
        ]
        said = (
            f"<p class='tags'>{''.join(f'<i>{n}</i>' for n, i in numbered if i in mine)}</p>"
            if mine and many
            else ""
        )
        hit = " hit" if mine else ""
        frames.append((pose,
            f'<figure class="cell{hit}" style="width:{max(w, 112)}px">{shot}'
            f'<div class="meta">'
            f'<figcaption><b>{e(state)}</b><span>{e(turn)}</span></figcaption>'
            # An empty frame reads as a blank screen unless it says otherwise, and a blank
            # screen is a finding while a missing shot is an unanswered question.
            + ("" if src else f"<p class='absent'>{t('Not shot', '안 찍힘')}</p>")
            + said
            + f"{bar}"
            f'<button type="button" class="copy" data-copy="{e(copy_block(name, pose, f, row))}"'
            f" data-done-en='Copied' data-done-ko='복사됨'>"
            f"{t('Copy', '복사')}</button></div></figure>"
        ))

    duo = [f for p_, f in frames if not p_.startswith("phone-")]
    phone = [f for p_, f in frames if p_.startswith("phone-")]
    # The phone sits in its own strip under the Duo poses. Standing it among them put a
    # device that cannot show the fault in the middle of the set that does.
    strips = f'<div class="strip">{"".join(duo)}</div>' + (
        f'<div class="strip phone">{"".join(phone)}</div>' if phone else ""
    )
    return (
        f'<div class="row {seen[0] if seen and not fixed else ""}" data-name="{e(name.lower())}">'
        f'<div class="who">'
        + (f'<p class="verdict {seen[0]}">{t(seen[1], seen[2])}</p>' if seen and not fixed else "")
        + f"<h3>{e(name)}</h3>"
        + (f'<p class="path" title="{e(path)}">{e(tail(path))}</p>' if path else "")
        + why
        + (f'<p class="flag">{e(status)}</p>' if warn else "")
        + f'</div><div class="sheets">{strips}</div></div>'
    )





def main(argv):
    if not argv:
        sys.exit(__doc__)
    shots = Path(argv[0])
    if not shots.is_dir():
        sys.exit(f"not a directory: {shots}")
    map_path = Path(argv[argv.index("--map") + 1]) if "--map" in argv else shots.parent / "screens.md"
    found_path = (
        Path(argv[argv.index("--findings") + 1])
        if "--findings" in argv
        else shots.parent / "findings.md"
    )
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else shots.parent / "report.html"
    # The repo this was shot from, two levels up from the shots. A reader opening the file
    # months later needs to know which app it is before anything else on the page.
    title = (
        argv[argv.index("--title") + 1]
        if "--title" in argv
        else shots.resolve().parent.parent.name
    )

    # Dated from the newest report rather than from now, so regenerating the page does not
    # claim the shots were taken today.
    stamps = [r.stat().st_mtime for r in shots.glob("sweep-*.txt")]
    taken = datetime.fromtimestamp(max(stamps)) if stamps else None
    when = (
        t(taken.strftime("Shot %-d %b %Y, %H:%M"), taken.strftime("%Y년 %-m월 %-d일 %H:%M 촬영"))
        if taken
        else ""
    )

    env = argv[argv.index("--env") + 1] if "--env" in argv else ""

    def folder(flag):
        return Path(argv[argv.index(flag) + 1]) if flag in argv else None

    # An ordinary iPhone is shot too, because a width cap does not ask what device it is on
    # and the Duo is never the only thing that changed. Its shots live in their own folder
    # and take a prefix, since the harness would name its portrait the same as the Duo's.
    phone = folder("--phone")
    fixed = "--fixed" in argv

    screens = read_sweeps(shots)
    if phone:
        read_sweeps(phone, prefix="phone-", into=screens)
    if not screens:
        sys.exit(f"no sweep-*.txt in {shots}")

    rows = read_map(map_path)
    found = read_findings(found_path)

    groups = {}
    for name in screens:
        groups.setdefault(group_of(rows.get(name, {})), []).append(name)

    poses = sorted({p for v in screens.values() for p in v})

    def sizes(per_screen):
        """The window each pose reported, from whichever screen reached it, so a screen that
        missed that pose can still be given an empty frame of the right size."""
        out = {}
        for per_pose in per_screen.values():
            for pose, f in per_pose.items():
                out.setdefault(pose, f.get("window", ""))
        return out

    windows = sizes(screens)
    cache = {}
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)

        def src_of(folder, image):
            if not image or not folder:
                return ""
            folder = Path(folder)
            link = f"{folder.name}/{image}"
            if "--link" in argv:
                return link
            return embed(folder / image, scratch, cache) or link

        def sheet():
            """The contact sheet. One state per page, so a row never holds two pictures a
            reader has to tell apart."""
            out = []
            for group in sorted(groups, key=lambda g: (g == "", g)):
                made = "".join(
                    row_html(n, screens[n], rows.get(n, {}), found.get(n, []), src_of,
                             windows, fixed)
                    for n in sorted(groups[group], key=lambda n: (rank_of(rows.get(n, {})), n))
                    if n in screens
                )
                label = f"<h2>{html.escape(group)}</h2>" if group else ""
                tag = html.escape(group, quote=True)
                out.append(f"<section data-group='{tag}'>{label}{made}</section>")
            return "".join(out)

        body = []
        if fixed:
            # The counts are the first thing anyone wants from this page, and until now they
            # were printed to a terminal the person who opens the file never saw.
            shut = sum(1 for v in found.values() for i in v if "고침" in (i.get("결과") or ""))
            whole = sum(len(v) for v in found.values())
            body.append(
                "<p class='note state'>"
                f"<b class='closed'>{t('Fixed', '고침')} {shut}</b>"
                f"<b class='rest'>{t('Open', '남음')} {whole - shut}</b>"
                + t("Shot after the fix. A finding the fix closed is green here and has lost "
                    "its ring; one still open keeps both.",
                    "고친 뒤 찍었다. 고쳐진 발견은 초록이고 테두리가 없다. 남은 것만 둘 다 들고 있다.")
                + "</p>"
            )
        body.append(sheet())

    images = sum(1 for v in screens.values() for f in v.values() if f.get("image"))
    where_html = f"<p class='where'>{html.escape(env)}</p>" if env else ""
    out.write_text(
        "<!doctype html><html lang='en' data-lang='en'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{html.escape(title)} Duo{' after the fix' if fixed else ''}</title>"
        f"<style>{asset('report.css')}</style>"
        "<div class='masthead'><div class='lang'>"
        "<button type='button' data-lang='en' aria-pressed='true'>EN</button>"
        "<button type='button' data-lang='ko' aria-pressed='false'>한국어</button></div>"
        f"<button type='button' class='print'>{t('Print', '인쇄')}</button>"
        f"<h1>{html.escape(title)} "
        f"{t('Duo report', '듀오 보고서') if not fixed else t('Duo report after the fix', '듀오 보고서 · 고친 뒤')}"
        "</h1>"
        f"<p class='count'>{when}</p>"
        f"{where_html}"
        f"{summary(screens, groups, images)}"
        f"{picker(groups)}</div>"
        f"<main>{''.join(body)}{tally(found, rows)}</main>"
        "<dialog id='zoom'><figure><img alt=''>"
        "<figcaption><span class='who'></span><span class='what'></span></figcaption>"
        f"</figure><button type='button' class='shut' aria-label="
        f"\"{t('Close', '닫기')}\">\u00d7</button></dialog>"
        "<script>try{document.documentElement.dataset.lang="
        "localStorage.getItem('duo-lang')||'en'}catch(e){}</script>"
        f"<script>{asset('report.js')}</script>",
        encoding="utf-8",
    )
    # Counted per sheet, not in one total. The four folders are the whole point of the
    # layout and an empty one is the mistake worth seeing: a run that re-shot over the
    # before pictures, or one that forgot to pass --after, both show up here as a zero
    # and nowhere else.
    def pose_rows(phone):
        return sum(
            1
            for v in screens.values()
            for pose, f in v.items()
            if f.get("image") and pose.startswith("phone-") == phone
        )

    state = "고친 뒤" if fixed else "고치기 전"
    print(f"화면 {len(screens)} · 자세 {len(poses)} · 사진 {images}")
    print(f"{state}   듀오 {pose_rows(False)} · iPhone {pose_rows(True)}")
    if fixed:
        shut = sum(1 for v in found.values() for i in v if "고침" in (i.get("결과") or ""))
        total = sum(len(v) for v in found.values())
        print(f"발견 {total} · 고침 {shut} · 남음 {total - shut}")
    # The path is the one line someone has to find in a wall of output, so it goes last,
    # alone, absolute and labelled. A relative path in English sits invisible among Korean.
    full = out.resolve()
    # Three states, not two. Saying it failed when it was never tried is as wrong as saying
    # it opened when it did not, and both send the reader looking for a window.
    if "--no-open" in argv:
        said = "안 열었다"
    else:
        try:
            ok = subprocess.run(
                ["open", str(full)], capture_output=True, timeout=20
            ).returncode == 0
        except (OSError, subprocess.SubprocessError):
            ok = False
        said = "열었다" if ok else "열지 못했다. 위 경로를 브라우저로 연다"
    print()
    print(f"보고서  {full}")
    print(said)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
