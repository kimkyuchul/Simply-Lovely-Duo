#!/usr/bin/env python3
"""Lay the shots out as one page, a card per screen with its poses behind chips.

    make_report.py <shots-dir> [--map <screens.md>] [--out <report.html>] [--title <name>]
                   [--env <text>] [--link]

Reads only what the sweep and the map already wrote, so it collects nothing and judges
nothing. Defaults: the map at <shots-dir>/../screens.md, the page at <shots-dir>/../report.html.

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


def read_sweeps(shots):
    """screen -> pose -> fields. Tolerant of older runs: every value is a key=value token or
    an indented line kept verbatim, so a field that did not exist yet is simply absent."""
    screens = {}
    for report in sorted(shots.glob("sweep-*.txt")):
        current = None
        for line in report.read_text(errors="replace").splitlines():
            head = HEAD.match(line)
            if head:
                current = {"pose": head["pose"], **dict(PAIR.findall(head["rest"]))}
                screens.setdefault(head["name"], {})[head["pose"]] = current
                continue
            if current is not None and line.startswith("  "):
                body = line.strip()
                current.update(dict(PAIR.findall(body)))
                for prefix, key in (("wrote ", "image"), ("safeArea ", "safeArea"), ("over it ", "over")):
                    if body.startswith(prefix):
                        current[key] = body.removeprefix(prefix)
            else:
                current = None
    return screens


def read_map(path):
    """The first markdown table in the map, keyed by the screen name. Columns are found by
    their headings rather than by position, since the map is written by hand and grows."""
    if not path or not path.exists():
        return {}
    rows, header = {}, None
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
        row = dict(zip(header, cells))
        name = next((v for k, v in row.items() if "화면" in k), "")
        if name:
            rows[name.strip("`")] = row
    return rows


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


def group_of(row):
    for key in ("모듈/폴더", "모듈", "폴더", "그룹"):
        if row.get(key):
            return row[key]
    return ""


BOX = 300  # the longest side any pose is drawn at
EMBED = BOX * 2  # and twice that embedded, so the page is sharp on a retina display


def embed(png, scratch, cache):
    """A downscaled copy of the shot as a data URI. The originals are 3x device pixels and
    run to tens of megabytes together, which no one wants in one file; at twice the drawn
    size the page stays sharp and stays sendable. Falls back to the plain path when the
    resampler is unavailable, so a missing tool costs quality and not the page."""
    if png.name in cache:
        return cache[png.name]
    small = scratch / png.name
    try:
        subprocess.run(
            ["sips", "-Z", str(EMBED), str(png), "--out", str(small)],
            check=True, capture_output=True, timeout=60,
        )
        uri = "data:image/png;base64," + base64.b64encode(small.read_bytes()).decode()
    except (OSError, subprocess.SubprocessError):
        uri = ""
    cache[png.name] = uri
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


def art(state):
    return (
        f"<svg class='pose' viewBox='0 0 24 18' width='24' height='18' aria-hidden='true'>"
        f"{ART.get(state, '')}</svg>"
    )


def label(pose):
    """Apple's own words for the pose, which it uses as the captions on these same pictures:
    Outer display, Fully open, Partially folded. The sweep's name is built for filenames and
    stays the evidence; squashed into a caption it reads as a run-on.

    Which edge the bars took is not in the caption. Apple calls them vertical controls, not a
    tab bar: on this device the navigation bar, toolbar and tab bar stand together along one
    side, and a screen with no tab bar still gets them. It is a side, so it sits under the
    shot where there is room to name one."""
    parts = pose.split("-")
    if "folded" in parts:
        state = "Partially folded"
    elif parts[0] == "outer":
        state = "Outer display"
    else:
        state = "Fully open"
    return state, next((TURN[part] for part in parts if part in TURN), "")


def copy_block(name, pose, f, row):
    out = [f"듀오 수정: {name} / {pose}"]
    for word, key in (("파일", "경로"), ("컨테이너", "컨테이너"), ("채운 내용", "채운 내용")):
        value = (row.get(key) or "").strip("`")
        if value:
            out.append(f"{word}  {value}")
    measured = [f"창 {f.get('window', '?')}"]
    for word, key in (("views", "views"), ("root", "root"), ("bar", "verticalBarEdge")):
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
        f"<tbody>{poses}</tbody>"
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


def row_html(name, poses, row, src_of):
    """One screen, one row: every pose laid out at true relative scale and aligned along a
    common bottom edge. A contact sheet, because the job is picking the bad frame out of a
    set, and anything that shows one pose at a time hides the comparison that does it."""
    e = html.escape
    path = (row.get("경로") or "").strip("`")
    status = row.get("상태") or ""
    warn = bool(status) and ("못" in status or "비었" in status)

    longest = max((max(size_of(f)) for f in poses.values()), default=0)
    scale = BOX / longest if longest else 1

    frames = []
    for pose in sorted(poses, key=lambda p: (area(poses[p]), p)):
        f = poses[pose]
        w, h = drawn(f, scale)
        state, turn = label(pose)
        src = src_of(f.get("image"))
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
        # is the edge the bars took, least of all when they took none.
        facts = "".join(
            f"<dt>{k}</dt><dd>{v}</dd>"
            for k, v in (
                (t("Window", "창"), e(f.get("window", "").replace("x", " × "))),
                (
                    t("Vertical controls", "세로 컨트롤"),
                    t(*EDGE[f["verticalBarEdge"]]) if f.get("verticalBarEdge") in EDGE else "",
                ),
            )
            if v
        )
        bar = f"<dl>{facts}</dl>" if facts else ""
        frames.append(
            f'<figure style="width:{max(w, 112)}px">{shot}'
            f'<figcaption><b>{e(state)}</b><span>{e(turn)}</span></figcaption>'
            f"{bar}"
            f'<button type="button" class="copy" data-copy="{e(copy_block(name, pose, f, row))}"'
            f" data-done-en='Copied' data-done-ko='복사됨'>"
            f"{t('Copy', '복사')}</button></figure>"
        )

    return (
        f'<div class="row" data-name="{e(name.lower())}">'
        f'<div class="who"><h3>{e(name)}</h3>'
        + (f'<p class="path" title="{e(path)}">{e(tail(path))}</p>' if path else "")
        + (f'<p class="flag">{e(status)}</p>' if warn else "")
        + f'</div><div class="strip">{"".join(frames)}</div></div>'
    )





def main(argv):
    if not argv:
        sys.exit(__doc__)
    shots = Path(argv[0])
    if not shots.is_dir():
        sys.exit(f"not a directory: {shots}")
    map_path = Path(argv[argv.index("--map") + 1]) if "--map" in argv else shots.parent / "screens.md"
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

    screens = read_sweeps(shots)
    if not screens:
        sys.exit(f"no sweep-*.txt in {shots}")
    rows = read_map(map_path)

    groups = {}
    for name in screens:
        groups.setdefault(group_of(rows.get(name, {})), []).append(name)

    poses = sorted({p for v in screens.values() for p in v})
    cache = {}
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)

        def src_of(image):
            if not image:
                return ""
            if "--link" in argv:
                return f"{shots.name}/{image}"
            return embed(shots / image, scratch, cache) or f"{shots.name}/{image}"

        body = []
        for group in sorted(groups, key=lambda g: (g == "", g)):
            made = "".join(
                row_html(n, screens[n], rows.get(n, {}), src_of) for n in sorted(groups[group])
            )
            label = f"<h2>{html.escape(group)}</h2>" if group else ""
            tag = html.escape(group, quote=True)
            body.append(f"<section data-group='{tag}'>{label}{made}</section>")

    images = sum(1 for v in screens.values() for f in v.values() if f.get("image"))
    where_html = f"<p class='where'>{html.escape(env)}</p>" if env else ""
    out.write_text(
        "<!doctype html><html lang='en' data-lang='en'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{html.escape(title)} Duo</title>"
        f"<style>{asset('report.css')}</style>"
        "<div class='masthead'><div class='lang'>"
        "<button type='button' data-lang='en' aria-pressed='true'>EN</button>"
        "<button type='button' data-lang='ko' aria-pressed='false'>한국어</button></div>"
        f"<button type='button' class='print'>{t('Print', '인쇄')}</button>"
        f"<h1>{html.escape(title)} {t('Duo report', '듀오 보고서')}</h1>"
        f"<p class='count'>{when}</p>"
        f"{where_html}"
        f"{summary(screens, groups, images)}"
        f"{picker(groups)}</div>"
        f"<main>{''.join(body)}</main>"
        "<dialog id='zoom'><figure><img alt=''>"
        "<figcaption><span class='who'></span><span class='what'></span></figcaption>"
        f"</figure><button type='button' class='shut' aria-label="
        f"\"{t('Close', '닫기')}\">\u00d7</button></dialog>"
        "<script>try{document.documentElement.dataset.lang="
        "localStorage.getItem('duo-lang')||'en'}catch(e){}</script>"
        f"<script>{asset('report.js')}</script>",
        encoding="utf-8",
    )
    print(f"화면 {len(screens)} · 자세 {len(poses)} · 사진 {images}")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
