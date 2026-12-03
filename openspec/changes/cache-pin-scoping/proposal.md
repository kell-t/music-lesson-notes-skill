# Proposal: cache-pin-scoping

## Why

Issue #1: the `self-contained-install` spec pins `HF_HOME` /
`FERMION_CACHE_DIR` to the skill folder and says "make the settings
persistent" — without stating scope. `HF_HOME` is the **global** Hugging
Face cache root honored by every `huggingface_hub`-based tool, so
user-global persistence silently redirects unrelated downloads into the
skill folder, and pre-existing user cache values are neither reported nor
reused (redundant ~650 MB re-download on machines that already have
Whisper/Phonon). Measurements (see design.md) also show `deactivate` does
not undo exported vars and is unavailable in harness child shells.

## What Changes

- `self-contained-install`:
  - MODIFIED *Model caches pinned in-folder before first use* — pinning is
    confined to the skill's own runtime; user-global shell/desktop files
    are forbidden; per-invocation application named for harnesses that run
    commands in separate shells.
  - ADDED *Pre-existing cache configuration never silently clobbered* —
    report existing values; skill-scoped override or consented reuse.
- Deferred to apply/archive: INSTALL.md guidance rework (prefix form
  primary) and two new `@spec_case` doc-contract tests — tracked in
  tasks.md. This change touches nothing outside `openspec/changes/`.

## Impact

- Affected spec: `openspec/specs/self-contained-install/spec.md` (at
  archive).
- Affected docs at apply: `INSTALL.md`.
- Affected tests at apply: `tests/test_contract_misc.py`.
- No script behavior changes; no breaking installs.
