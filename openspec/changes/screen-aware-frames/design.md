# Design: screen-aware frame analysis

## Context

Empirical basis is a real screen-recorded online violin lesson (65 min mp4)
plus direct probes of a vision-capable model over extracted frames. Two
implementation routes were exercised against the real video before choosing.

## Decisions

### D1 — Frames are analysed by the agent's own vision tool, not script-side API calls

Two routes tested on identical frames:

- Raw OpenAI-compatible call from a script: worked for two frames, returned
  **silently EMPTY content** on a third (reasoning model consumed the entire
  `max_tokens` budget in `reasoning_content`; two of three probes needed a
  raised budget before any answer appeared).
- Hermes `vision_analyze`: same base model, all frames parsed with rich,
  structured reads; image byte budget, retries and reasoning budget are
  harness-managed.

Decision: the script's job is sampling only — emit a timestamped manifest
(e.g. `frames.tsv`: path, mm:ss). The agent reads the manifest and runs its
harness vision tool per frame. Keeps the skill harness-agnostic (any agent
with a vision tool; docs name Hermes `vision_analyze` as reference) and
avoids the silent-empty failure mode a raw client would have to defend
against itself. Cost bound inherited from SKILL.md: vision calls run
serially.

### D2 — Sampling policy: sparse uniform + scene-change, capped

Uniform-only sampling misses annotation windows; every-frame sampling is
waste. ffmpeg `-vf "select='lt(scene,0.3)'"` style scene detection plus a
uniform backbone (default: one frame per 3–5 min floor, cap ~15 frames per
lesson). Frames downscaled to ~960 px wide JPEG (test frames were 26–30 KB;
cheap to embed). Scene threshold and cap exposed as flags with these
defaults.

### D3 — Evidence class: behavioural/UI/annotation only (research rule kept)

docs/research/dual-engine-fusion.md rule 6 stands: frames settle actions,
speaker turns and object claims, never musical content. Operationally:

- PERMITTED: platform UI text (metronome tempo, sync mode, file pickers),
  who holds/plays an instrument in frame, on-screen annotations/slides/chat,
  visible participant identity tags.
- FORBIDDEN: judging pitch, intonation, or note-level score content from
  frames. Note titles legible on a stand are reported as "seen on screen"
  claims at reduced confidence, never as fact.

Evidence lands in notes as a distinct "seen on screen" class (or per-note
parenthetical), timestamped to the frame, so readers can weight it.

### D4 — Machine-readable app metadata is metadata, not score content

The lesson platform's rendered tempo (e.g. Tempo slider at N) is text the UI
displays; reading it is OCR of interface state, categorically different from
inferring musical content from a blurry score. Recorded explicitly because
it sits closest to the D3 boundary and future readers may think it violates
the rule — it does not.

### D5 — Audio-only mode becomes explicit

When the source has no video track (or frames yield nothing), the step
skips; notes state the analysis mode positively ("audio-only analysis") as
a documented mode rather than an apology line.

## Rejected alternatives

- **Script-side vision API client** — silent-empty reasoning-budget failure
  mode observed firsthand; duplicates harness capability; breaks the
  kit's harness-agnostic stance.
- **Full-frame-rate video understanding** — cost explosion; lessons are
  mostly static screen; sparse sampling sufficed for every probe.
- **Frames as score OCR** — violates research rule; stand scores in the
  probe were out of focus anyway.
