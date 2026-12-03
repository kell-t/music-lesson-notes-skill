#!/usr/bin/env python3
"""Convert lesson-notes markdown to a single-file, phone-friendly HTML page.

Usage:
    python md2html.py notes.md notes.html

Output: system-font stack, max-width 46rem, gray tabular-nums .ts spans for
(M:SS) / (M:SS-M:SS) timestamp runs, dark mode via prefers-color-scheme, and
the final "Transcript quality notes" section folded into a <details>.
Numbered exercises become <ol> items (the literal "1." prefix is stripped so
markers do not render "1. 1."); nested "- " bullets become <ul class=sub>.
Requirements: standard library only.
"""
import re
import sys

TS = re.compile(
    r"(\(\d{1,2}:\d{2}(?:[\u2013-]\d{1,2}:\d{2})?"
    r"(?:,\s*\d{1,2}:\d{2}(?:[\u2013-]\d{1,2}:\d{2})?)*\))")


def fmt(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*([^*]+?)\*", r"<em>\1</em>", t)
    return TS.sub(r'<span class="ts">\1</span>', t)


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def parse_bullets(lines, start, indent0):
    """Parse a run of '- ' bullets with nesting from `start`.

    Returns (items, next_index) where items are (text, [children]) tuples.
    Blank lines inside the run are skipped; the run ends at the first
    non-blank, non-bullet line at or above `indent0` handled via the stack.
    """
    items = []
    stack = [(indent0 - 2, items)]
    i = start
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if not s.startswith("- "):
            break
        indent = indent_of(ln)
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        item = [s[2:], []]
        stack[-1][1].append(item)
        stack.append((indent, item[1]))
        i += 1

    def conv(lst):
        return [(t, conv(k)) for t, k in lst]

    return conv(items), i


def render_sub(children):
    out = ["<ul class='sub'>"]
    for text, kids in children:
        item = fmt(text)
        if kids:
            item += "\n" + render_sub(kids)
        out.append(f"<li>{item}</li>")
    out.append("</ul>")
    return "\n".join(out)


CSS = """
:root { color-scheme: light dark; }
body { font: 17px/1.65 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  margin: 0 auto; max-width: 46rem; padding: 1.2rem 1.1rem 4rem; color: #1c1c1e; }
h1 { font-size: 1.25rem; line-height: 1.3; margin: .6rem 0 .4rem; }
h2 { font-size: 1.15rem; margin: 2rem 0 .6rem; padding-bottom: .25rem;
  border-bottom: 1px solid rgba(128,128,128,.35); }
p.meta { color: #6e6e73; font-size: .9rem; margin: .25rem 0; }
ol { padding-left: 1.35rem; }
li.ex { margin: 1.15rem 0 .35rem; }
ul { padding-left: 1.15rem; margin: .3rem 0; }
ul.sub { list-style: circle; }
li { margin: .34rem 0; }
.ts { font-variant-numeric: tabular-nums; font-size: .82em; color: #8e8e93;
  white-space: nowrap; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: .86em; background: rgba(128,128,128,.14); border-radius: 4px;
  padding: .06em .3em; overflow-wrap: anywhere; }
pre { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: .78rem; background: rgba(128,128,128,.14); border-radius: 8px;
  padding: .7rem .8rem; overflow-x: auto; white-space: pre; }
h3 { font-size: 1.02rem; margin: 1.2rem 0 .4rem; }
.tw { overflow-x: auto; }
table { border-collapse: collapse; font-size: .85rem; }
th, td { text-align: left; padding: .4rem .5rem; vertical-align: top;
  border-bottom: 1px solid rgba(128,128,128,.3); }
th { font-size: .75rem; text-transform: uppercase; letter-spacing: .04em;
  color: #6e6e73; }
details.notes { margin-top: 2.4rem; border-top: 1px solid rgba(128,128,128,.35);
  padding-top: .8rem; }
details.notes summary { cursor: pointer; font-weight: 700; font-size: 1.05rem; }
@media (prefers-color-scheme: dark) { body { color: #ececf1; } }
"""


def convert(md_text):
    lines = md_text.splitlines()
    blocks = []          # ordered ("h1"|"h2"|"p"|"ollist"|"ullist", payload)
    current_ol = None    # list attached to the open "ollist" block
    i = 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if ln.startswith("# "):
            current_ol = None
            blocks.append(("h1", s[2:]))
        elif ln.startswith("### "):
            current_ol = None
            blocks.append(("h3", s[4:]))
        elif ln.startswith("## "):
            current_ol = None
            blocks.append(("h2", s[3:]))
        elif s.startswith("```"):
            current_ol = None
            fence = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                fence.append(lines[i])
                i += 1
            i += 1
            blocks.append(("pre", "\n".join(fence)))
            continue
        elif s.startswith("|") and s.endswith("|"):
            current_ol = None
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|") \
                    and lines[i].strip().endswith("|"):
                cells = lines[i].strip().strip("|").split("|")
                if not all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in cells):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows))
            continue
        elif re.match(r"^\d+\.\s", s) and indent_of(ln) == 0:
            if current_ol is None:
                current_ol = []
                blocks.append(("ollist", current_ol))
            current_ol.append({"text": s, "kids": []})
            i += 1
            # attach following indented bullets to this exercise item
            while i < len(lines) and lines[i].strip().startswith("- ") \
                    and indent_of(lines[i]) >= 2:
                items, i = parse_bullets(lines, i, 2)
                current_ol[-1]["kids"].extend(items)
            continue
        elif s.startswith("- ") and indent_of(ln) == 0:
            current_ol = None
            items, i = parse_bullets(lines, i, 0)
            blocks.append(("ullist", items))
            continue
        else:
            current_ol = None
            blocks.append(("p", s))
        i += 1

    out = []
    for kind, payload in blocks:
        if kind == "h1":
            out.append(f"<h1>{fmt(payload)}</h1>")
        elif kind == "h2":
            out.append(f"<h2>{fmt(payload)}</h2>")
        elif kind == "h3":
            out.append(f"<h3>{fmt(payload)}</h3>")
        elif kind == "pre":
            out.append("<pre>" + payload.replace("&", "&amp;")
                       .replace("<", "&lt;").replace(">", "&gt;") + "</pre>")
        elif kind == "table":
            parts = ["<div class='tw'><table>"]
            for r_i, row in enumerate(payload):
                tag = "th" if r_i == 0 else "td"
                cells = "".join(f"<{tag}>{fmt(c.strip())}</{tag}>" for c in row)
                parts.append(f"<tr>{cells}</tr>")
            parts.append("</table></div>")
            out.append("\n".join(parts))
        elif kind == "p":
            cls = " class='meta'" if payload.startswith(
                ("Source:", "Speaker attribution")) else ""
            out.append(f"<p{cls}>{fmt(payload)}</p>")
        elif kind == "ollist":
            parts = ["<ol>"]
            for ex in payload:
                inner = fmt(re.sub(r"^\d+\.\s+", "", ex["text"]))
                if ex["kids"]:
                    inner += "\n" + render_sub(ex["kids"])
                parts.append(f"<li class='ex'>{inner}</li>")
            parts.append("</ol>")
            out.append("\n".join(parts))
        elif kind == "ullist":
            parts = ["<ul>"]
            for text, kids in payload:
                inner = fmt(text)
                if kids:
                    inner += "\n" + render_sub(kids)
                parts.append(f"<li>{inner}</li>")
            parts.append("</ul>")
            out.append("\n".join(parts))

    body = "\n".join(out)
    # fold the trailing quality-notes section into a collapsible details
    body = re.sub(
        r"<h2>Transcript quality notes</h2>(.*)$",
        r"<details class='notes'><summary>Transcript quality notes</summary>\1</details>",
        body, flags=re.S)

    title = next((p for k, p in blocks if k == "h1"), "Lesson notes")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{fmt(title)}</title>
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    html = convert(open(src).read())
    open(dst, "w").write(html)
    print("wrote", dst, len(html), "chars")
