# rendering-qa Specification

## Purpose
Deliverables are produced by `md2html.py` (single-file phone HTML) and
inspected before sending via `qa_render.py` (PDF pages to PNG + programmatic
text-layer check).

## Requirements

### Requirement: Phone-friendly HTML is a single self-contained file
`md2html.py IN.md OUT.html` SHALL produce one HTML file with all styling
inline and no external stylesheet or script references.

#### Scenario: No external asset references
- **WHEN** the example notes are converted
- **THEN** the HTML contains no external `src=`/`href=` asset references to
  css or js

#### Scenario: Title carried over
- **WHEN** the example notes are converted
- **THEN** the document H1 text appears in the HTML title area

### Requirement: QA renders pages and checks the text layer
`qa_render.py PDF PREFIX [--dpi N]` SHALL emit one PNG per page named
PREFIX+page index and report extracted text-layer findings (e.g. stray
markdown asterisks) for the visual pass.

#### Scenario: Built PDF yields per-page PNGs and a report
- **WHEN** `qa_render.py` runs on a freshly built example PDF
- **THEN** one PNG per PDF page exists at the requested prefix
- **AND** the text-layer check output is produced without error
