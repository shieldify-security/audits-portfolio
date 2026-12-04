#!/usr/bin/env python3
"""Regenerate the README table badges.

Usage (from the repo root):  python3 scripts/gen_badges.py

Adding a review: add a row at the top of the table in README.md. The ID and
date cells may be written as plain text, e.g.

    | #181 | **[Name](https://site)** | <small>Short description</small> | ![Solidity](assets/t-solidity.svg) | ![Soon](assets/r-soon.svg) | December 2026 |

then run this script. It rewrites those cells as badges, (re)creates every SVG
under assets/id, assets/date and assets/light, and wraps each badge in <picture>
so GitHub's light theme gets the light variant. Safe to re-run. Protocol names
and descriptions stay plain text (searchable) and are edited directly.
"""
import html
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
README = os.path.join(ROOT, "README.md")

FONT = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
DARK = dict(bg="#05080c", stroke="#1d3a40", text="#fff", soft="#d7e3e5", accent="#08e8ff")
LIGHT = dict(bg="#f6f8fa", stroke="#d1d9e0", text="#1f2328", soft="#3d444d", accent="#0a7f91")
# Colour swaps used to derive light variants of the hand-made t-/r-/h- badges.
STATIC_MAP = {"#05080c": "#f6f8fa", "#1d3a40": "#d1d9e0", "#3a4448": "#d1d9e0",
              "#fff": "#1f2328", "#08e8ff": "#0a7f91", "#8c9a9c": "#59636e", "#000": "#000"}
NO_LIGHT = {"r-pdf"}  # solid cyan button reads fine on both themes

ID_W, DATE_W = 58, 84


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def frame(w, h, label, body, c):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{html.escape(label)}"><title>{esc(label)}</title>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="5" fill="{c["bg"]}" '
            f'stroke="{c["stroke"]}" stroke-width="1.5"/>{body}</svg>')


def label(w, text_len, inner, c):
    return (f'<text x="{w / 2 + .5}" y="17.2" text-anchor="middle" {FONT} font-size="11" font-weight="700" '
            f'letter-spacing="1" fill="{c["text"]}" textLength="{round(text_len * 7.6 - 1, 1)}" '
            f'lengthAdjust="spacingAndGlyphs">{inner}</text>')


def id_svg(n, c):
    return frame(ID_W, 26, "#" + n, label(ID_W, len(n) + 1, f'<tspan fill="{c["accent"]}">#</tspan>{n}', c), c)


def date_svg(month, year, c):
    short = month[:3].upper()
    return frame(DATE_W, 26, f"{month} {year}",
                 label(DATE_W, 8, f'{short} <tspan fill="{c["accent"]}">{year}</tspan>', c), c)


def lighten_static(svg):
    def swap(m):
        col = m.group(0).lower()
        if col in STATIC_MAP:
            return STATIC_MAP[col]
        if len(col) == 4:
            col = "#" + "".join(ch * 2 for ch in col[1:])
        return "#" + "".join(f"{int(int(col[i:i + 2], 16) * .72):02x}" for i in (1, 3, 5))
    return re.sub(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", swap, svg)


def write(rel, content):
    path = os.path.join(ASSETS, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)


def img(src, alt):
    return f'<img src="assets/{src}.svg" alt="{html.escape(alt)}">'


def normalise(line):
    """Reduce every badge to a bare <img> (and markdown links to <a>) so wrapping is idempotent."""
    line = re.sub(r"<picture><source[^>]*>(<img[^>]*>)</picture>", r"\1", line)
    line = re.sub(r"!\[([^\]]*)\]\(assets/([\w/-]+)\.svg\)", lambda m: img(m.group(2), html.unescape(m.group(1))), line)
    return re.sub(r"\[(<img[^>]*>)\]\(([^)\s]*)\)", r'<a href="\2">\1</a>', line)


def themed(line):
    def wrap_img(m):
        if not os.path.exists(os.path.join(ASSETS, "light", m.group(1) + ".svg")):
            return m.group(0)
        return (f'<picture><source media="(prefers-color-scheme: light)" '
                f'srcset="assets/light/{m.group(1)}.svg">{m.group(0)}</picture>')
    return re.sub(r'<img src="assets/([\w/-]+)\.svg" alt="[^"]*">', wrap_img, line)


def main():
    for d in ("id", "desc", "date", "light"):  # "desc" is legacy
        shutil.rmtree(os.path.join(ASSETS, d), ignore_errors=True)
    for name in sorted(os.listdir(ASSETS)):
        stem = name[:-4]
        if re.match(r"[trh]-.*\.svg$", name) and stem not in NO_LIGHT:
            write(f"light/{name}", lighten_static(open(os.path.join(ASSETS, name)).read()))

    lines = open(README).read().split("\n")
    seen = set()
    for i, raw in enumerate(lines):
        if not raw.startswith("|"):
            continue
        cells = normalise(raw).split("|")
        if len(cells) != 8:
            raise SystemExit(f"README line {i + 1}: expected 6 table cells, found {len(cells) - 2}")
        m = re.search(r"#(\d+)", cells[1])
        if m and "h-id" not in cells[1]:
            n = m.group(1)
            if n in seen:
                raise SystemExit(f"README line {i + 1}: duplicate ID #{n}")
            seen.add(n)
            for sub, c in (("", DARK), ("light/", LIGHT)):
                write(f"{sub}id/{n}.svg", id_svg(n, c))
            cells[1] = f' {img(f"id/{n}", "#" + n)} '

            d = cells[3].strip()  # descriptions stay real text so they are searchable
            alt = re.search(r'<img src="assets/desc/[^"]*" alt="([^"]*)">', d)
            if alt:
                cells[3] = f" <small>{alt.group(1)}</small> "

            dm = re.search(r"(%s)(?:&nbsp;|\s)+(\d{4})" % "|".join(MONTHS), cells[6])
            if not dm:
                raise SystemExit(f"README line {i + 1}: date must look like 'December 2026'")
            month, year = dm.groups()
            key = f"{year}-{MONTHS.index(month) + 1:02d}"
            for sub, c in (("", DARK), ("light/", LIGHT)):
                write(f"{sub}date/{key}.svg", date_svg(month, year, c))
            cells[6] = f' {img(f"date/{key}", f"{month} {year}")} '
        lines[i] = themed("|".join(cells))
    with open(README, "w") as f:
        f.write("\n".join(lines))
    print(f"{len(seen)} rows processed")


if __name__ == "__main__":
    main()
