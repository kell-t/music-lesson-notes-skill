# Proposal: screen-aware frame analysis

## Why

The kit treats lesson video as an audio carrier only: ffmpeg extracts audio,
everything downstream is transcript work. But the recordings are video calls
with **no speaker diarisation** — one mixed channel — so the fused transcript
cannot reliably answer **who said it**, and it cannot ground physical-action
or deictic claims ("your right hand here", "do this one"). A still frame at
the timestamp of such an open question answers exactly those: which tile has
an open mouth, whether the student is mid-play (bow on string), what posture
was demonstrated.

The operating model adopted here comes from a production brief written by the
lesson-notes assistant after a real 65-minute lesson (dual-engine pipeline,
202 fusion blocks; full text: design.md Appendix): frame checks corroborated
teacher/student attribution across quoted passages and a grip discussion
(right hand raised off the bow), while one exchange stayed flagged even after
checking — the preserve-the-flag pattern. Independent probes on the same
recording also showed lesson-software UI state rendered as large legible text
(Metronome, Tempo 30–200, Sync Mode) — interface state, not score content.

The existing research rule (docs/research/dual-engine-fusion.md #6: frames
settle actions, speaker turns, object claims — never musical content) stays
fully in force, hardened by the brief's prohibitions; this change
operationalises it instead of widening it.

## What changes

- New capability `frame-analysis`: after fusion and targeted clip
  re-transcription produce the adjudication list, each open attribution or
  action question MAY get one frame (plus a context frame or two for
  timestamp drift), extracted with ffmpeg and inspected serially with the
  agent harness's own vision tool, with layout-anchored, observable-only
  questions.
- New script `scripts/grab_frames.py`: numeric-second timestamps in,
  ~960 px JPEGs named by timestamp out, plus manifest; context-window flag.
- SKILL.md: frame tie-breaker step inserted **after clip re-transcription**
  (the question list must exist before frames are pulled); trigger taxonomy
  (speaker attribution / object-action claims / implausible agreement /
  deictic homework references); explicit anti-triggers — wording, negations,
  numbers, proper nouns stay in the audio channel.
- Adjudication audit trail: every consulted frame logs **corroborates /
  weakens / inconclusive** against the disputed item; inconclusive keeps the
  flag and is a legitimate logged outcome, not a failure.
- Prohibitions hardened per the brief: never read score content, piece
  names, note names, measure numbers or fingerings from frames (vision
  models confabulate plausible notation); frames modulate confidence of
  audio-grounded readings, never create content. One narrow amendment
  (design D4): large, clearly legible lesson-software UI state text from
  screen recordings is admissible as a quoted, timestamped, reduced-
  confidence observation.
- Audio-only sources: step skipped; notes state "audio-only analysis" as a
  documented mode.

## Impact

Affected specs: `frame-analysis` (new, ADDED requirements). Affected docs:
`SKILL.md`. Affected code: one new script. Audio pipeline order untouched —
the step hangs off the existing adjudication list.
