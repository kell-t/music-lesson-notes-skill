#!/usr/bin/env python3
"""Render PDF pages to PNG for visual QA.

Usage:
    python qa_render.py IN.pdf OUTPREFIX [--dpi 150]
Writes OUTPREFIX-p1.png, OUTPREFIX-p2.png, ...

Requirements: pypdfium2, pillow.
After rendering, inspect each page (a vision-capable tool, e.g. Hermes
vision_analyze, or by eye) for stray
markup, orphaned headings, broken bullets and truncation. A programmatic
check is also printed: extracted text must not contain literal '*' or '[['.
"""
import argparse
import sys

import pypdfium2 as pdfium


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("prefix")
    ap.add_argument("--dpi", type=int, default=150)
    args = ap.parse_args()

    doc = pdfium.PdfDocument(args.pdf)
    all_text = []
    for i in range(len(doc)):
        page = doc[i]
        textpage = page.get_textpage()
        all_text.append(textpage.get_text_range())
        bitmap = page.render(scale=args.dpi / 72)
        out = f"{args.prefix}-p{i + 1}.png"
        bitmap.to_pil().save(out)
        print("wrote", out)

    joined = "\n".join(all_text)
    problems = []
    if "*" in joined:
        problems.append(f"{joined.count('*')} literal '*' left in text")
    if "[[" in joined:
        problems.append("nested '[[' found in text")
    print("pages:", len(doc), "| text chars:", len(joined),
          "| markup check:", "OK" if not problems else "; ".join(problems))


if __name__ == "__main__":
    main()
