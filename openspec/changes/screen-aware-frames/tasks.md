# Tasks: screen-aware frame analysis

## 1. Propose (this PR)
- [x] proposal.md, design.md (incl. Appendix: production brief adoption),
  delta spec `specs/frame-analysis/spec.md`

## 2. Apply (separate PR per repo convention)
- [x] `scripts/grab_frames.py`: SRC + numeric-second timestamps (+ context
  seconds flag) -> ~960 px JPEGs named `f<sec>.jpg` + manifest in
  `gen/<lesson-id>/`; accepts transcript forms (MM:SS/HH:MM:SS) verbatim,
  converts internally; fails fast on malformed tokens
- [x] SKILL.md: insert frame tie-breaker step AFTER clip re-transcription;
  triggers (attribution / object-action / implausible agreement / deictic
  homework) and anti-triggers (wording, negations, numbers, proper nouns);
  prompt discipline (layout anchor, observable-only, "inconclusive"
  allowed, serial calls); prohibitions incl. D4 UI-state carve-out wording
- [x] SKILL.md: "keep the source video" note in the intake step
- [x] Adjudication trail format guidance (frames line + per-item effect
  rows; preserve-the-flag pattern)
- [x] Doc-contract tests for the new spec scenarios (@spec_case, keyed to
  `screen-aware-frames`)
- [x] Unit-test grab_frames against a synthetic clip (ffmpeg-generated):
  naming, count; transcript-form conversion; malformed rejection

## 3. Archive (separate PR per repo convention)
- [ ] Merge delta into living `specs/frame-analysis/spec.md`; remove change
  folder; rekey test keys to `spec:frame-analysis`
