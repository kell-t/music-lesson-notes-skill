#!/usr/bin/env python3
"""Convert lesson-notes markdown into a reportlab spec JSON.

Usage:
    python make_spec.py notes.md spec.json

Mapping: '# ' -> Heading1, '## ' -> Heading2, '### ' -> Heading3,
'- ' -> bullet paragraph (nested indentation kept via non-breaking
spaces), 'N. ' -> bold-numbered paragraph, '|a|b|' row runs -> table
element, ``` fences -> monospace lines, other lines -> plain paragraphs.
Inline **bold**, *italics* and `code` are preserved.
Escape '&' first so later markup substitutions cannot corrupt entities.
"""
import json
import re
import sys


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


def inline(t):
    """Shared inline markup pipeline: code -> bold -> italics."""
    t = re.sub(r"`([^`]+)`", r'<font face="Courier">\1</font>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"\*([^*]+?)\*", r"<i>\1</i>", t)


def cellfmt(t):
    return inline(esc(t.strip()))


def main(src, dst):
    els = []
    fenced = False
    table_open = False
    for ln in open(src).read().splitlines():
        s = ln.strip()
        if s.startswith("```"):
            fenced = not fenced
            table_open = False
            continue
        if fenced:
            # Box-drawing glyphs are outside WinAnsi -> replace with ASCII.
            ascii_s = (s.replace("\u2502", "|").replace("\u251c", "+--")
                        .replace("\u2514", "\\--").replace("\u2500", "-")
                        .replace("\u252c", "+").replace("\u2534", "+"))
            els.append({"type": "paragraph",
                        "text": '<font face="Courier" size="7">'
                                + esc(ascii_s).replace(" ", "&nbsp;") + "</font>"})
            continue
        if s.startswith("|") and s.endswith("|"):
            cells = s.strip("|").split("|")
            if all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in cells):
                continue                      # header separator row
            if table_open:
                els[-1]["rows"].append([cellfmt(c) for c in cells])
            else:
                els.append({"type": "table", "rows": [[cellfmt(c) for c in cells]]})
                table_open = True
            continue
        table_open = False
        if not s:
            continue
        if ln.startswith("### "):
            els.append({"type": "heading", "level": 3, "text": esc(s[4:])})
        elif ln.startswith("## "):
            els.append({"type": "heading", "level": 2, "text": esc(s[3:])})
        elif ln.startswith("# "):
            els.append({"type": "heading", "level": 1, "text": esc(s[2:])})
        else:
            t = s
            if t.startswith("- "):
                nested = ln.startswith("  ")
                t = ("&nbsp;&nbsp;&nbsp;&nbsp;\u2022 " if nested else "\u2022 ") + esc(t[2:])
            elif re.match(r"^\d+\.\s", t):
                num, rest = t.split(".", 1)
                t = f"<b>{num}.</b> " + esc(rest.strip())
            else:
                t = esc(t)
            els.append({"type": "paragraph", "text": inline(t)})
    json.dump({"elements": els}, open(dst, "w"), indent=1)
    print("elements:", len(els))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
