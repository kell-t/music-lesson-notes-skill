"""spec:lesson-notes-format + spec:rendering-qa — md2html/PDF/QA chain."""
import re
import subprocess
import sys

from conftest import EXAMPLE_MD, SCRIPTS, run_script
from specmap import spec_case

SPEC_NOTES = "spec:lesson-notes-format"
SPEC_QA = "spec:rendering-qa"


def to_html(tmp_path):
    out = tmp_path / "notes.html"
    r = run_script("md2html.py", EXAMPLE_MD, out)
    assert r.returncode == 0, r.stderr
    return out.read_text()


@spec_case(SPEC_NOTES, "Claims carry timestamps",
           "Timestamps survive HTML rendering")
def test_timestamps_survive_html(tmp_path):
    html = to_html(tmp_path)
    assert re.search(r"\(\d{2}:\d{2}\)", html), "no (MM:SS) marker in HTML"


@spec_case(SPEC_NOTES, "Unresolved proper nouns flagged, never asserted",
           "UNVERIFIED marker survives rendering")
def test_unverified_marker_survives_html(tmp_path):
    assert "UNVERIFIED" in to_html(tmp_path)


@spec_case(SPEC_NOTES, "Headings stay with their content",
           "Heading styles configured")
def test_heading_keepwithnext_configured():
    src = (SCRIPTS / "build_pdf_local.py").read_text()
    assert "keepWithNext" in src
    for style in ("Heading1", "Heading2", "Heading3"):
        assert re.search(rf'styles\["{style}"\]\.keepWithNext\s*=\s*1', src), \
            f"{style} keepWithNext missing"


@spec_case(SPEC_QA, "Phone-friendly HTML is a single self-contained file",
           "No external asset references")
def test_html_self_contained(tmp_path):
    html = to_html(tmp_path)
    assert not re.search(r"<link[^>]+stylesheet", html, re.I)
    assert not re.search(r"<script[^>]+src=", html, re.I)


@spec_case(SPEC_QA, "Phone-friendly HTML is a single self-contained file",
           "Title carried over")
def test_html_title_carried(tmp_path):
    html = to_html(tmp_path)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.S)
    assert h1 and "lesson notes" in h1.group(1).lower()


@spec_case(SPEC_QA, "QA renders pages and checks the text layer",
           "Built PDF yields per-page PNGs and a report")
def test_qa_render_page_pngs(example_pdf):
    outdir = example_pdf.parent / "qa"
    outdir.mkdir()
    prefix = outdir / "page-"
    r = run_script("qa_render.py", example_pdf, prefix, "--dpi", "80")
    assert r.returncode == 0, r.stderr[-600:]
    assert "page" in r.stdout.lower()
    pngs = sorted(outdir.glob("page-*.png"))
    assert pngs, f"no PNGs; stdout={r.stdout[:400]}"
    try:
        import pypdfium2 as pdfium
        npages = len(pdfium.PdfDocument(str(example_pdf)))
        assert len(pngs) == npages, f"{len(pngs)} PNGs vs {npages} pages"
    except ImportError:
        pass  # count check is best-effort; PNG emission already asserted
