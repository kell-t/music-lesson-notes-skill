#!/usr/bin/env python3
"""Build a PDF from a make_spec.py spec JSON.

Usage:
    python build_pdf_local.py spec.json out.pdf

Requirements: reportlab.
Behaviour beyond stock builders: keepWithNext on Heading1/Heading2 and on
'<b>N.</b>' lead-in paragraphs, so numbered exercise headings never strand
alone at a page foot. Footer: centred page number on every page.
"""
import json
import re
import sys

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(A4[0] / 2, 1.0 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build(spec_path, out_path):
    spec = json.load(open(spec_path))
    doc = SimpleDocTemplate(out_path, pagesize=A4,
                            leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    keep = styles["BodyText"].clone("KeepNext")
    keep.keepWithNext = 1
    styles["Heading1"].keepWithNext = 1
    styles["Heading2"].keepWithNext = 1
    styles["Heading3"].keepWithNext = 1
    # Optional heading colour theme, e.g.
    #   "colors": {"h1": "#1F3A5F", "h2": "#0E7490", "ex": "#1F3A5F",
    #              "rule": "#7FB3C8"}
    # h1 = document title, h2 = section headings, ex = numbered exercise
    # lead-ins, rule = thin line under each h2. Absent = all black.
    colors = spec.get("colors") or {}
    if colors:
        from reportlab.lib.colors import HexColor
        if colors.get("h1"):
            styles["Heading1"].textColor = HexColor(colors["h1"])
        if colors.get("h2"):
            styles["Heading2"].textColor = HexColor(colors["h2"])
        if colors.get("ex"):
            keep = keep.clone("KeepNextCol")
            keep.textColor = HexColor(colors["ex"])
    rule_color = colors.get("rule")
    story = []
    for el in spec.get("elements", []):
        t = el.get("type")
        if t == "heading":
            lvl = el.get("level", 2)
            hstyle = styles[f"Heading{lvl}"]
            if lvl == 2 and rule_color:
                from reportlab.lib.colors import HexColor
                # Rule as the heading's own borderBottom (single flowable):
                # a separate HRFlowable would absorb the heading's
                # keepWithNext and orphan heading+rule at a page foot.
                hstyle = hstyle.clone("H2rule")
                hstyle.borderBottom = (HexColor(rule_color), 0.7, 1, 6)
            story.append(Paragraph(el.get("text", ""), hstyle))
        elif t == "paragraph":
            txt = el.get("text", "")
            style = keep if re.match(r"^<b>\d+\.</b>", txt) else styles["BodyText"]
            story.append(Paragraph(txt, style))
        elif t == "table":
            from reportlab.lib import colors as rl_colors
            from reportlab.lib.colors import HexColor
            from reportlab.platypus import Table, TableStyle
            rows = el.get("rows") or []
            if not rows:
                continue
            ncol = max(len(r) for r in rows)
            rows = [r + [""] * (ncol - len(r)) for r in rows]
            avail = 17.0 * cm
            # Column widths proportional to max cell text length; each column's
            # floor fits its longest unbreakable token at Courier 8pt
            # (~0.17 cm/char) plus padding, so slugs like
            # deepseek/deepseek-v4.1-flash are never split mid-word.
            plain = [[re.sub(r"<[^>]+>", "", r[j]) for r in rows]
                     for j in range(ncol)]
            maxlen = [max(6, max(len(c) for c in col)) for col in plain]
            longword = [max((max((len(w) for w in c.split()), default=4)
                             for c in col), default=4) for col in plain]
            # floors in points: longest token at Courier 8pt (4.8 pt/char)
            # + ~14 pt cell padding; capped at 45% of the frame.
            floors_pt = [min(0.45 * avail, max(0.10 * avail,
                            lw * 0.17 * cm + 0.5 * cm))
                         for lw in longword]
            # Guaranteed-floor allocation: start every column at its floor, then
            # share the leftover proportionally to content length. (Weighting
            # then normalizing would shrink floors below the token width and
            # re-split slugs — the bug this loop removes. All units in pt.)
            colw = list(floors_pt)
            left = avail - sum(colw)
            if left > 0:
                ws = [max(m, 1) for m in maxlen]
                colw = [c + left * w / sum(ws) for c, w in zip(colw, ws)]
            else:  # floors alone exceed the frame: scale them down
                colw = [avail * f / sum(floors_pt) for f in floors_pt]
            cell = styles["BodyText"].clone("TableCell")
            cell.fontSize = 8
            cell.leading = 10
            hcell = cell.clone("TableHead")
            hcell.fontName = "Helvetica-Bold"
            grid = [[Paragraph(c, hcell if i == 0 else cell) for c in row]
                    for i, row in enumerate(rows)]
            tbl = Table(grid, colWidths=colw, repeatRows=1)
            tbl.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.4, rl_colors.Color(.6, .6, .6, .7)),
                ("BACKGROUND", (0, 0), (-1, 0),
                 rl_colors.Color(.5, .4, .7, .08)),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(tbl)
            story.append(Spacer(1, 8))
        elif t == "pagebreak":
            story.append(PageBreak())
    # Enforce keepWithNext structurally: reportlab honours the style flag only
    # when the following flowable cooperates (it skips pairing across some
    # flowable types, orphaning headings at page feet). Pair explicitly:
    # heading/lead-in + trailing spacers + exactly one following flowable.
    from reportlab.platypus import KeepTogether
    paired, i = [], 0
    while i < len(story):
        f = story[i]
        if getattr(getattr(f, "style", None), "keepWithNext", 0):
            grp = [f]
            j = i + 1
            while j < len(story) and isinstance(story[j], Spacer):
                grp.append(story[j]); j += 1
            if j < len(story) and not isinstance(story[j], PageBreak):
                grp.append(story[j]); j += 1
            paired.append(KeepTogether(grp) if len(grp) > 1 else f)
            i = j
        else:
            paired.append(f); i += 1
    doc.build(paired, onFirstPage=footer, onLaterPages=footer)
    print(json.dumps({"output": out_path,
                      "elements": len(spec.get("elements", []))}))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
