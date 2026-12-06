# self-contained-install Specification

## Purpose
Installation follows INSTALL.md: three install states (home / project /
in-place), complete dependency install, both ASR engines, and all runtime
state confined to the skill folder so user lesson data can never leak into
git or the user's home caches.

## Requirements

### Requirement: Complete install is assumed
`requirements.txt` is the whole install (engine A, engine B, rendering);
install docs SHALL instruct installing it in full, and SHALL NOT present a
per-component menu or permit skipping engine B.

#### Scenario: Requirements file names both engines and rendering
- **WHEN** `requirements.txt` is read
- **THEN** it includes faster-whisper, fermion-research, reportlab,
  pypdfium2 and pillow

#### Scenario: Docs forbid component selection
- **WHEN** INSTALL.md is inspected
- **THEN** it states the full install is assumed and asks nothing about
  components

### Requirement: Runtime state never enters git
The pack SHALL ship a `.gitignore` covering every runtime path it can create
inside the skill folder.

#### Scenario: Runtime paths ignored
- **WHEN** `.gitignore` is read
- **THEN** `.venv/`, `.cache/`, `lesson-notes/`, and `gen/` are all listed

### Requirement: Model caches pinned in-folder before first use
Install docs SHALL pin both model caches (Whisper via `HF_HOME`, Phonon via
`FERMION_CACHE_DIR`) to the skill folder and prefetch both models during
setup. Pinning SHALL be applied per invocation, as env-var prefixes on the
command itself, overriding any inherited host value; it SHALL NOT be done
via exports or any shell state (profile, rc file, activate script) that
outlives a single command.

#### Scenario: Both cache vars and prefetch documented
- **WHEN** INSTALL.md is inspected
- **THEN** `HF_HOME` and `FERMION_CACHE_DIR` appear as per-invocation
  prefixes on the setup, prefetch, and pipeline commands

#### Scenario: Pinning never leaks into the user's global environment
- **WHEN** INSTALL.md is inspected
- **THEN** it confines cache values to per-command prefixes and explicitly
  forbids placing them in user-global shell or desktop environment files

#### Scenario: Host cache configuration has no effect on the skill
- **WHEN** the host environment already defines `HF_HOME` or
  `FERMION_CACHE_DIR` to other locations
- **THEN** skill invocations still read and write only the in-folder caches
  (per-invocation prefixes override inherited values; the ~700 MB
  duplication is the accepted cost of full separation)
