# Tasks: cache-pin-scoping

## Propose (this PR)
- [x] Measure env semantics in persistent-session harness (design.md F4)
- [x] Fact-check fermion cache resolution chain (design.md F2)
- [x] Spec delta: MODIFIED pinning requirement (scoped confinement +
      host-env idempotence scenario)
- [x] Owner decisions recorded: per-invocation prefix (D1); full
      separation, ~700 MB duplication accepted (D3, supersedes the
      report-and-reuse draft)

## Apply (after approval; touches files outside changes/)
- [ ] INSTALL.md: per-invocation env prefixes as the SOLE pinning mechanism
      (setup, prefetch, and pipeline commands all prefixed; host env values
      overridden, never consulted); remove the `export HF_HOME=...` /
      `export FERMION_CACHE_DIR=...` lines; scripted runs use
      `.venv/bin/python`; activate documented interactive-PATH-only, never
      for cache pinning; correct "Phonon ignores HF_HOME" claim
- [ ] tests/test_contract_misc.py: two new `@spec_case` doc-contract tests
      (scenarios: 'Pinning never leaks into the user's global environment',
      'Host cache configuration has no effect on the skill')

## Archive
- [ ] Merge delta into openspec/specs/self-contained-install/spec.md
      (openspec archive), full validate + offline tier green
