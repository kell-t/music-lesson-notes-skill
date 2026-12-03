# dual-engine-fusion Specification

## Purpose
`scripts/transcript_diff.py` compares engine A and engine B transcripts of
the same recording, surfacing the disagreement blocks where meaning errors
live while suppressing known-benign noise. The fusion gate is the pack's
only hallucination check.

## Requirements

### Requirement: Global content-token alignment
The diff SHALL align the two transcripts on content tokens over the full
transcript, never on timestamp buckets, so differing segment granularities do
not deflate the agreement figure.

#### Scenario: Same words, different segmentation
- **WHEN** two transcripts carry the same sentence stream split into
  different segment boundaries
- **THEN** reported agreement is 100% and no real disagreement blocks are
  emitted

### Requirement: Single-engine dropout kept at reduced confidence
A span present in only ONE engine SHALL appear in the block list with the
other side empty (the other engine's dropout), never silently dropped.

#### Scenario: Phrase only in engine A
- **WHEN** engine A contains a multi-word phrase absent from engine B
- **THEN** a block records the phrase with an empty counterpart

### Requirement: Benign noise filtered
Blocks consisting solely of phatic/filler words, or of a single-word
morphological near-match, SHALL be filtered out of the adjudication list.

#### Scenario: Disfluency-only difference
- **WHEN** the only difference between the transcripts is filler
  (um/yeah/okay-class words)
- **THEN** the filtered block count is zero while agreement stays below 100%
  in raw terms

### Requirement: Fusion output placed next to input A
`transcript_diff.py A B [OUT]` SHALL write the adjudication JSON next to
input A by default (never relative to CWD), SHALL accept an explicit OUT
third argument, and SHALL print the absolute path written.

#### Scenario: Default placement ignores CWD
- **WHEN** the script runs from an unrelated working directory
- **THEN** `fusion_blocks.json` appears next to A and nothing is created in
  the working directory

#### Scenario: Explicit output path honored
- **WHEN** a third argument names the output file
- **THEN** the JSON is written exactly there
