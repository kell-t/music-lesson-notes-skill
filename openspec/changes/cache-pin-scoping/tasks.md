# Tasks: cache-pin-scoping

## Propose (this PR)
- [x] Measure env semantics in persistent-session harness (design.md F4)
- [x] Fact-check fermion cache resolution chain (design.md F2)
- [x] Spec delta: MODIFIED pinning requirement + ADDED clobber-prevention
      requirement

## Apply (after approval; touches files outside changes/)
- [ ] INSTALL.md: per-invocation prefix as primary mechanism; demote
      activate+export with deactivate-leak and later-export caveats;
      pre-existing-value reporting; correct "Phonon ignores HF_HOME" claim
- [ ] tests/test_contract_misc.py: two new `@spec_case` doc-contract tests
      (scenarios: 'Pinning never leaks into the user's global environment',
      'Pre-existing cache vars reported and handled explicitly')

## Archive
- [ ] Merge delta into openspec/specs/self-contained-install/spec.md
      (openspec archive), full validate + offline tier green
