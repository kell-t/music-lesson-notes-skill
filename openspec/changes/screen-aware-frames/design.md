# Design: screen-aware frame analysis

## Context

Empirical basis: a real screen-recorded online violin lesson (65 min mp4,
video-call layout — student main tile, teacher PiP inset), the production
brief quoted in the Appendix, and direct vision probes over extracted
frames. Two implementation routes and two sampling models were exercised
against the real video before choosing.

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

Decision: the script's job is extraction only — named JPEGs plus a manifest.
The agent inspects with its harness vision tool. Keeps the skill harness-
agnostic (docs name Hermes `vision_analyze` as reference), avoids the
silent-empty failure mode, and inherits the harness's cost bounds. Vision
calls run **serially** — parallel requests to a vision endpoint commonly
time out (brief §7, SKILL.md).

### D2 — Pulls are targeted by the adjudication list, not swept at intake

Superseded first draft of this change: sparse-uniform + scene-change sweep
at media intake. The production brief's model wins on evidence:

- The questions frames answer (who said it, what action, what was
  demonstrated) only exist **after** fusion + clip re-transcription produce
  the adjudication list; intake-time sweeps don't know what to look at.
- Cost: a 60–70 min lesson needs ~3–6 targeted frames, versus ~15 swept
  frames analysed on spec — targeted is cheaper and every frame is on-topic.
- Drift handling is better targeted: for a question at `MM:SS` grab that
  frame plus one or two context frames a few seconds away, because the
  moment of speaking drifts from the transcript timestamp.

Triggers (open question after the text pipeline):
1. speaker attribution of a quoted passage (mouth open/closed per tile;
   student mid-play or not);
2. object/action claims (grip, hand frame, bow hold, "your right hand");
3. engines agree but the sentence is physically implausible (shared
   mis-hear reality check);
4. deictic homework references ("do this one", "like that").

Anti-triggers: wording, negations, numbers, proper nouns — audio questions,
audio answers (clip re-transcription channel).

### D3 — Extraction mechanics (brief §3 traps)

- `-ss` takes **numeric seconds only** (`18:55` → `1135`); `MM:SS` strings
  (apply-PR amendment: `grab_frames.py` accepts transcript forms verbatim
  and converts internally — deterministic arithmetic belongs in tested
  code, not in the agent's head, and transcripts quote `MM:SS` natively)
  fail with `Invalid duration for option ss`.
- Scale ~960 px wide JPEG: enough for pose/mouth/gesture reading, small
  enough for fast vision calls (measured 26–30 KB/frame).
- Name files by timestamp (`f1135.jpg`) — self-documenting trail.
- Keep the source `.mp4` through the whole run (audio→WAV extraction as
  usual, but never discard the video).

### D4 — Evidence rule: observable behaviour yes, score content never, UI state narrowly

docs/research/dual-engine-fusion.md rule 6 stands, hardened by brief §4:

- PERMITTED: which tile shows an open mouth / appears to be speaking;
  whether the student's bow is on the string / playing; gross hand/bow
  posture; who is holding what; on-screen annotations.
- FORBIDDEN: score content, piece names, note names, measure numbers,
  fingerings — camera angle and resolution do not support it and a vision
  model will happily confabulate plausible notation. Measure references
  and note letters are **not verifiable from video**, full stop. Never
  attribute motive or pedagogy; describe only the observable.
- Frames **modulate confidence of existing audio-grounded readings; they
  never create content** the audio did not say. Notes never claim what a
  frame did not clearly show.

AMENDMENT (probes vs brief): the brief bans reading any text from frames.
Probes on screen-recorded lessons show lesson-platform UI state (Metronome,
Tempo 30–200, Sync Mode, Mirror) renders large and reads cleanly at 960 px.
Reading interface state is OCR of machine-rendered text, categorically
different from inferring notation from a blurry lesson-cam score — the
brief's confabulation argument does not apply. Narrow rule: UI-state text
is admissible only when clearly legible at extraction scale, always quoted
verbatim with its frame timestamp, at reduced confidence, and it covers
app state only — never score regions, chat free-text at small size, or
piece identifiers from score imagery.

### D5 — Prompt discipline: layout-anchored, observable-only, bounded

Vision prompts state the layout first ("student = large main tile; teacher
= small PiP inset"), ask only machine-checkable questions, demand one-line
answers, permit "inconclusive", and explicitly forbid reading music or
text (except D4 UI-state calls). No interpretation of lesson content in
vision calls.

### D6 — Audit trail: corroborates / weakens / inconclusive, flags preserved

Every consulted frame is logged in the adjudication file beside the notes:
a frames line (timestamps + what was seen) and per-row effects against
disputed items. A check that fails to settle keeps the item flagged — the
logged-outcome pattern the brief insists on preserving. Notes usage:
frame-backed attribution is used silently (quotes get speaker + timestamp);
the Transcript quality notes section lists which timestamps were video-
corroborated and states score content cannot be recovered from frames.

### D7 — Audio-only mode becomes explicit

When the source has no video track, the step skips and notes state the
analysis mode positively ("audio-only analysis") as a documented mode
rather than an apology line.

### D8 — Timestamp input grammar: decide acceptance from the text, never from the converted value

Input forms follow upstream: the transcript trail renders `MM:SS` with
unbounded zero-padded minutes (engine A: `122:05` for 2h), machine-side
engine B reports float seconds (`1135.3`). Both are accepted verbatim —
deterministic arithmetic belongs in tested code, and base-60 math in an
agent's head is an error surface. **Bare integers are refused**: an agent
that drops a colon turns `11:35` into `1135`, a valid bare-seconds input
that silently grabs a frame 7 minutes away; the accepted grammar is kept
disjoint from its own degraded forms so the collapse fails loudly,
before any ffmpeg invocation, with the accepted forms named.

REJECTED VARIANT (probed, kept for pattern recognition): validating by
`float(token)` first, then type-checking the result —

```
try: value = float(token)      # 1. gate
except ValueError: -> colon path
if isinstance(value, float):   # 2. always True: float() returns float
    return round(value)
```

Probe results: `float("1135")` → `1135` (**the colon-drop trap stays
open**); `isinstance` after `float()` is inert — the int/float
distinction is a property of the input TEXT (the dot), and conversion
discards it one-way; `float()` also accepts `"1e3"`→1000, `"inf"`
(OverflowError crash), `"nan"`, `"1_000.5"`, whitespace, `+`-signs.
Acceptance must be decided from the raw string (here: a digits-dot-digits
regex) **before** conversion, because conversion is lossy in exactly the
dimension the safety rule lives in.

## Rejected alternatives

- **Intake-time sweep (this change's first draft)** — superseded by D2:
  questions don't exist pre-adjudication; 3× the vision calls for off-topic
  frames.
- **Script-side vision API client** — silent-empty reasoning-budget failure
  observed firsthand; duplicates harness capability; breaks harness-agnostic
  stance.
- **Full-frame-rate video understanding** — cost explosion; lessons are
  mostly static.
- **Frames as score OCR / inaudible-word recovery** — violates research
  rule #6 and brief §4; confabulation risk confirmed as the reason.
- **`float()`-first input validation** — conversion discards the very
  property (the dot) the safety rule needs; probed, see D8.

## Appendix — source brief

`video-frame-spotchecks-brief.md`, authored by the lesson-notes assistant
after the production lesson (sections: mental model; triggers; procedure;
prohibitions; audit format; notes integration; cost limits). Adopted as the
normative basis for D2–D7; incorporated into SKILL.md wording at apply time
(same owner, this repo's own workflow — no licensing concern).
