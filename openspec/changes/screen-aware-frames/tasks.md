# Tasks: screen-aware frame analysis

## 1. Propose (this PR)
- [x] proposal.md, design.md, delta spec `specs/frame-analysis/spec.md`

## 2. Apply (separate PR per repo convention)
- [ ] `scripts/sample_frames.py`: sparse-uniform + scene-change sampling,
  ~960 px JPEG, default cap ~15 frames, timestamped manifest in
  `gen/<lesson-id>/`, prefix-only cache rules do not apply (ffmpeg only)
- [ ] SKILL.md: insert frame-analysis step after media intake; scope it by
  the D3 evidence rule (permitted/forbidden lists); audio-only mode wording
- [ ] Doc-contract tests for the new spec scenarios (@spec_case, keyed to
  `screen-aware-frames`)
- [ ] Sample on the bundled example source if a video is available; else
  unit-test sampling math + manifest format against a synthetic clip

## 3. Archive (separate PR per repo convention)
- [ ] Merge delta into living `specs/frame-analysis/spec.md`; remove change
  folder; rekey test keys to `spec:frame-analysis`
