# media-recovery Specification

## Purpose
Large recordings often arrive split by chat bridges into ordered chunks
(`name.z01 … name.zNN` + `name.zip`). The recovery procedure defined in
SKILL.md step 1 reassembles and verifies them against the archive's own
records before anything is extracted or transcribed.

## Requirements

### Requirement: Split archive verified before extraction
The recovery procedure SHALL read the concatenated archive's end-of-central-
directory record (`PK\x05\x06`), take the declared volume count, per-entry
CRC-32 and uncompressed size, and check the reassembled stream against all
three BEFORE extracting content.

#### Scenario: Well-formed split archive passes
- **WHEN** an archive split into N ordered parts is concatenated
- **THEN** the declared volume count matches the part count
- **AND** recomputed CRC-32 and byte size match the central directory

#### Scenario: Corrupted part detected
- **WHEN** any byte of one part is altered after splitting
- **THEN** the verification fails on CRC or size instead of extraction
  proceeding blindly
