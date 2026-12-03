# transcription Specification

## Purpose
Convert a lesson recording into an incremental `[MM:SS]` transcript with
`scripts/transcribe.py` (engine A, faster-whisper on CPU), suitable for
background execution and for dual-engine comparison.

## Requirements

### Requirement: Instrument-neutral defaults with per-lesson tailoring
The default Whisper prompt SHALL use generic music-lesson vocabulary; a
tailored `--prompt` is the documented way to specialize per instrument.

#### Scenario: Default domain prompt is instrument-neutral
- **WHEN** `transcribe.py` is invoked without `--prompt`
- **THEN** the Whisper initial prompt is the generic music-lesson vocabulary
- **AND** it names no single instrument as the default assumption

### Requirement: Engine knobs exposed on the CLI
`transcribe.py` SHALL expose `--model`, `--lang`, `--threads`, `--prompt`.

#### Scenario: Engine knobs are exposed
- **WHEN** `transcribe.py --help` is inspected
- **THEN** `--model`, `--lang`, `--threads` and `--prompt` flags are listed

### Requirement: Incremental timestamped transcript
`transcribe.py SRC OUT` SHALL write one `[MM:SS] text` line per segment to
OUT, flushing periodically so a still-running job can be inspected, and SHALL
print progress lines to stdout.

#### Scenario: A real decode produces timestamped lines
- **WHEN** `transcribe.py` decodes an audio file end to end
- **THEN** OUT exists and every nonempty line starts with `[MM:SS] `

### Requirement: Audio decoded via ffmpeg to raw PCM
`transcribe.py` SHALL decode any supported media through ffmpeg to 16 kHz
mono float PCM in memory, never handing Whisper a file path or wav buffer
directly.

#### Scenario: Video container accepted
- **WHEN** `transcribe.py` is pointed at a video file containing an audio
  track
- **THEN** decoding succeeds via ffmpeg and transcription proceeds
