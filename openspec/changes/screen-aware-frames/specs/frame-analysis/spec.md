# Delta: frame-analysis

## ADDED Requirements

### Requirement: Video sources produce a timestamped frame manifest
When the lesson source is a video container, the skill SHALL sample a
sparse set of frames (uniform backbone plus scene-change picks, capped by
default) into the lesson's gen folder with a manifest mapping each frame to
its source timestamp.

#### Scenario: Sampling run on a video source
- **WHEN** `scripts/sample_frames.py` is run on a video file
- **THEN** downscaled JPEG frames and a timestamp manifest are written to
  the lesson's gen folder
- **THEN** the frame count does not exceed the configured cap

#### Scenario: Audio-only source skips sampling
- **WHEN** the lesson source contains no video track
- **THEN** the frame-analysis step is skipped and the notes state
  audio-only analysis as the analysis mode

### Requirement: Frames are analysed by the agent's vision tool, not by script-side model calls
Frame interpretation SHALL be performed with the host agent harness's own
vision tool over the frame manifest; scripts SHALL NOT call vision models
directly.

#### Scenario: Manifest handed to harness
- **WHEN** the frame manifest is complete
- **THEN** SKILL.md directs the agent to inspect frames serially with its
  vision tool (Hermes: `vision_analyze`) rather than any script-side API
  client

### Requirement: Frame evidence is scoped to behavioural and on-screen facts
Frame-derived claims SHALL be limited to behavioural, UI-text and
annotation facts; judging pitch, intonation, or note-level score content
from frames SHALL remain forbidden, and frame evidence SHALL be presented
as a distinct, timestamped, reduced-confidence class in the notes.

#### Scenario: UI text is admissible
- **WHEN** a frame renders lesson-software UI text such as metronome tempo
  or sync mode
- **THEN** it may be recorded in the notes as a timestamped "seen on screen"
  observation

#### Scenario: Musical judgement from frames is refused
- **WHEN** deriving pitch, intonation, or note-level score content would
  require reading a frame
- **THEN** the claim is not made from the frame and remains governed by the
  audio pipeline rules
