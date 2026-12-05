# lesson-notes-format Specification

## Purpose
The notes document the pipeline delivers has a fixed, student-facing
structure (SKILL.md step 6), rendered through `make_spec.py` +
`build_pdf_local.py` into PDF and `md2html.py` into HTML. The bundled
`examples/example-lesson-notes.md` is the normative example (synthetic
violin content).

## Requirements

### Requirement: Claims carry timestamps
Rendered notes SHALL keep the source timestamp markers next to teacher
quotes so every claim is checkable against the recording.

#### Scenario: Timestamps survive HTML rendering
- **WHEN** the example notes pass through `md2html.py`
- **THEN** the `(MM:SS)` timestamp markers appear intact in the HTML text

### Requirement: Unresolved proper nouns flagged, never asserted
Passages whose proper nouns could not be settled SHALL carry an explicit
UNVERIFIED marker naming how to confirm them, and the rendering pipeline
SHALL NOT strip or soften the marker.

#### Scenario: UNVERIFIED marker survives rendering
- **WHEN** the example notes pass through `md2html.py`
- **THEN** the UNVERIFIED marker text still appears in the HTML

### Requirement: Headings stay with their content
The PDF builder SHALL set keep-with-next on heading styles so a section or
exercise heading never strands alone at a page foot.

#### Scenario: Heading styles configured
- **WHEN** `build_pdf_local.py` is inspected
- **THEN** Heading1/Heading2/Heading3 styles are set with `keepWithNext`
