# clip-retranscription Specification

## Purpose
`scripts/clip_retranscribe.py SRC OFFSET DUR "context prompt"` settles a
doubtful passage with a fresh short decode carrying a hand-written context
prompt, instead of trusting surrounding transcript text.

## Requirements

### Requirement: Positional contract
The script SHALL require `SRC OFFSET DUR CONTEXT` (plus optional knobs), and
SHALL exit with a usage message when invoked without the required arguments.

#### Scenario: Missing arguments rejected with usage
- **WHEN** `clip_retranscribe.py` is invoked with no arguments
- **THEN** it exits nonzero and prints its usage line

### Requirement: Context-prompted decode settles a passage
Given a real clip, the script SHALL decode just that span with the provided
context prompt so an expected reading is favored.

#### Scenario: Clip decode end to end
- **WHEN** `clip_retranscribe.py` decodes an offset+duration of a real
  recording
- **THEN** it prints the clip transcript and exits zero
