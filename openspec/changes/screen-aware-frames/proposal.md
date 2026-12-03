# Proposal: screen-aware frame analysis

## Why

The kit treats lesson video as an audio carrier only: ffmpeg extracts audio,
everything downstream is transcript work. For phone-camera sources that is
nearly complete. But many lessons arrive as **screen recordings of dedicated
lesson software**, and those frames carry facts the audio never contains:
metronome/tempo and sync-mode settings rendered as machine-readable UI text,
on-screen annotations or slides, who is physically playing versus talking
(grounding speaker turns), and student/teacher identity tags.

Evidence from a real screen-recorded violin lesson (65 min): a frame at ~30
min exposed the lesson platform's toolbar (Metronome, Beat 1–10, Tempo 30–200,
Sync Mode Student/Teacher, Mirror toggles, "Select audio file") and showed
teacher and student bowing simultaneously; a frame at ~60 min identified a
talking/setup moment (violin down, teacher gesturing) — both anchoring facts
for transcript blocks that audio alone leaves ambiguous. The notes generated
from that lesson honestly declared "audio-only analysis": the capability gap
is by original design, not drift.

The existing research rule (docs/research/dual-engine-fusion.md #6: frames
settle actions, speaker turns, object claims — never musical content) stays
fully in force; this change operationalises it instead of widening it.

## What changes

- New capability `frame-analysis`: when the source is a video container,
  sample a small timestamped set of frames (sparse uniform + scene-change)
  and analyse them with the agent harness's own vision tool, producing an
  on-screen evidence list that feeds note writing as a confidence-capped
  "seen on screen" class.
- New script `scripts/sample_frames.py` (ffmpeg sparse/scene sampling →
  timestamped frame manifest in the lesson's gen folder).
- SKILL.md: frame-analysis step added, scoped by the evidence rule —
  behavioural/UI/annotation facts permitted; scoring pitch, intonation, or
  note-level score content from frames remains forbidden.
- No change to the audio pipeline; when the source is audio-only the step
  is skipped and notes no longer need the "audio-only analysis" apology —
  it becomes an explicit, documented mode.

## Impact

Affected specs: `frame-analysis` (new, ADDED requirements); related text in
`SKILL.md`, `INSTALL.md` (none required beyond noting ffmpeg already covers
sampling). Affected code: one new script. Audio pipeline untouched.
