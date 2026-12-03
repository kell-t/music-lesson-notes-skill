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

#### Scenario: Host cache configuration has no effect on the skill
- **WHEN** the host environment already defines `HF_HOME` or
  `FERMION_CACHE_DIR` to other locations
- **THEN** skill invocations still read and write only the in-folder caches
  (per-invocation prefixes override inherited values; the ~700 MB
  duplication is the accepted cost of full separation)
