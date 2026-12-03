# Delta: self-contained-install

## MODIFIED Requirements

### Requirement: Model caches pinned in-folder before first use
Install docs SHALL pin both model caches (Whisper via `HF_HOME`, Phonon via
`FERMION_CACHE_DIR`) to the skill folder and prefetch both models during
setup. Pinning SHALL apply only to the skill's own runtime — per-invocation
env prefixes, session exports, project-scoped rules, or the skill venv's
`activate` script — and never to user-global shell or desktop environment
files.

#### Scenario: Both cache vars and prefetch documented
- **WHEN** INSTALL.md is inspected
- **THEN** `HF_HOME` and `FERMION_CACHE_DIR` exports and the two model
  prefetch commands appear in the setup section

#### Scenario: Pinning never leaks into the user's global environment
- **WHEN** INSTALL.md is inspected
- **THEN** it confines the cache exports to the skill runtime and explicitly
  forbids adding them to user-global shell or desktop environment files

## ADDED Requirements

### Requirement: Pre-existing cache configuration never silently clobbered
Where the user's environment already defines `HF_HOME` or
`FERMION_CACHE_DIR`, the installer SHALL report the existing value and SHALL
NOT silently relocate or override the user's global cache; the in-folder
override stays confined to the skill runtime, or the existing cache is
reused with the user's consent.

#### Scenario: Pre-existing cache vars reported and handled explicitly
- **WHEN** INSTALL.md is inspected
- **THEN** it directs the installer to report any pre-existing `HF_HOME` or
  `FERMION_CACHE_DIR` value and to choose between a skill-scoped override or
  consented reuse of the existing cache
