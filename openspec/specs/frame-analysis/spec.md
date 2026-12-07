# frame-analysis Specification

## Purpose
Grounds uncertain audio readings in video evidence when the source has a
video track: open attribution, action or deictic questions on the
adjudication list MAY be tie-broken by frames inspected through the
harness's own vision tool, always as observable-only evidence that
modulates confidence — frames never create lesson content, and every
check leaves an auditable trail in the notes.

## Requirements

### Requirement: Frames are pulled for open adjudication questions, not swept
After the fusion and targeted clip re-transcription channels produce the
adjudication list, each open attribution, action or deictic question MAY be
checked with one frame at its timestamp plus optional context frames;
frames SHALL NOT be sampled speculatively before that list exists. Wording,
negation, number and proper-noun questions SHALL stay in the audio
channels.

#### Scenario: Targeted pull on a video source
- **WHEN** `scripts/grab_frames.py` is run with timestamps on the retained
  source video
- **THEN** ~960 px JPEGs named by timestamp plus a manifest are written to
  the lesson's gen folder

#### Scenario: Transcript timestamps accepted verbatim
- **WHEN** timestamps are pasted straight from upstream formats —
  `MM:SS`/`HH:MM:SS` (transcript trail) or decimal seconds (engine B's
  JSON `start` values)
- **THEN** extraction proceeds identically (the script performs the
  conversion; the agent never does it by hand) and frames are named by
  the rounded seconds

#### Scenario: Malformed timestamps rejected
- **WHEN** a timestamp is malformed (`1:75`, `abc`) or a bare integer
  (`1135` — indistinguishable from a colon-dropped `11:35`, so the
  ambiguity is refused rather than guessed)
- **THEN** extraction fails fast with a message naming the accepted
  forms, before any ffmpeg invocation

#### Scenario: Audio-only source skips the step
- **WHEN** the lesson source contains no video track
- **THEN** frame checking is skipped and the notes state audio-only
  analysis as the analysis mode

### Requirement: Frames are analysed by the agent's vision tool, serially, with observable-only prompts
Frame interpretation SHALL be performed with the host agent harness's own
vision tool, one frame per call, serially; scripts SHALL NOT call vision
models directly. Prompts SHALL describe the source's actual video layout as
observed from the recording itself (layout is never assumed — tile counts,
sizes and role mapping differ between sources), ask only machine-checkable
observable questions, accept "inconclusive", and forbid interpreting
lesson content.

#### Scenario: Harness inspection
- **WHEN** extracted frames are ready
- **THEN** SKILL.md directs the agent to inspect them one at a time with
  its vision tool (e.g. Hermes: `vision_analyze`) rather than any script-side
  API client

#### Scenario: Layout derived, not assumed
- **WHEN** the agent prepares frame-inspection prompts for a source
- **THEN** the layout description (participants, tiles, roles) is taken
  from what the frames show, and a source without a recognisable
  call layout is handled without one

### Requirement: Frame evidence modulates confidence and never creates content
Frame-derived claims SHALL be limited to observable behaviour and posture
(who appears to be speaking, play state, hand/bow position, on-screen
annotations); frames SHALL only corroborate or weaken readings already
grounded in the audio, and reading score content, piece names, note names,
measure numbers or fingerings from frames SHALL be prohibited outright.

#### Scenario: Attribution corroborated
- **WHEN** a frame at a quoted passage shows one participant's mouth closed
  or hands occupied (e.g. mid-play) while another appears to be speaking
- **THEN** the attribution reading favouring the speaking participant is
  corroborated in the audit log with that frame timestamp

#### Scenario: Score reading refused
- **WHEN** settling an item would require reading notation, piece names,
  note names, measure numbers or fingerings from a frame
- **THEN** the check is not attempted and the item remains governed by the
  audio pipeline rules

#### Scenario: Inconclusive keeps the flag
- **WHEN** a frame check cannot settle the disputed item
- **THEN** the item stays flagged and the log records the check as
  inconclusive

### Requirement: Legible lesson-software UI state is admissible as quoted observation
On screen-recorded sources, the skill SHALL treat clearly legible
lesson-software UI text at extraction scale (e.g. metronome tempo, sync
mode) as admissible evidence only when recorded verbatim, frame-timestamped
and at reduced confidence, and SHALL limit this to interface state — never
score regions, small chat text, or piece identifiers read from score
imagery.

#### Scenario: UI state quoted
- **WHEN** a frame clearly renders the platform's tempo or mode controls
- **THEN** the notes may cite it verbatim with the frame timestamp at
  reduced confidence

### Requirement: Every frame consulted is logged in the adjudication trail
Each frame check SHALL be recorded in the adjudication file beside the
notes — a frames line listing timestamps and observations, and per-item
effects of corroborates, weakens, or inconclusive — and the notes'
Transcript quality section SHALL list which timestamps were video-
corroborated together with the statement that score content cannot be
recovered from frames.

#### Scenario: Trail completeness
- **WHEN** frame checks were performed for a lesson
- **THEN** every consulted timestamp appears in the adjudication file with
  its outcome, and items unresolved after checking remain flagged
