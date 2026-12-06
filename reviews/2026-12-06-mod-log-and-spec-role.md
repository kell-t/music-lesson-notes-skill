# Review: mod-log-and-spec-role (merged process change)

- **Target:** `openspec/changes/mod-log-and-spec-role/` on `main` @ `7402db0`, as merged by PR #3 (`5e77cde`, 2026-12-04). Implementation (.gitignore, SKILL.md §Editing, INSTALL.md §Modifying, config.yaml `active-use`) landed in the same PR; change intentionally unarchived.
- **Method:** static read + live simulation of an installed-copy agent following SKILL.md verbatim (scratch copy of main), openspec CLI 1.16.1 (same pin as CI), pytest meta-tests.
- **Baseline notes:** no store exists for this repo; CI checks on `7402db0` all pass (`openspec-validate`, `contract-tests`, 2×Analyze ✓).

## Findings

### H1 — The paper trail has no consumer: no upgrade/reintegration procedure exists (HIGH)
The change's whole purpose is "mod journals + evergreen changes give a reintegration path" (proposal Impact). But:
- INSTALL.md offers three install states (lines 14–34); the two *recommended* ones (1, 2) are **folder copies**. Upgrading such a copy = replacing/copying the folder over it → the gitignored `docs/{agent,user}-mods/` journals and `openspec/changes/{agent,user}-mods/` are silently **destroyed before anything reads them**. Only state 3 ("updates are just `git pull`") preserves them.
- No doc anywhere tells an upgrading agent to consume the trail. `grep -in upgrade INSTALL.md` yields only the paper-trail mentions themselves ("upgrade evidence"), never a procedure ("before replacing the folder, read …").
**Repro:** state-1 install → make a mod + journal → re-copy fresh clone over the skills dir → evidence gone, nothing warned.
**Fix:** add an "Upgrading an installed skill" section (INSTALL.md + SKILL.md): snapshot `docs/{agent,user}-mods/` and `openspec/changes/{agent,user}-mods/` out of the folder before any replace, then reconcile; prefer git-pull installs when the user expects upgrades.

### H2 — The evergreen recipe as written produces permanently red validation (MEDIUM-HIGH)
SKILL.md: "append deltas with a one-line reason". Verified in simulation (`openspec validate --all --strict`, CLI 1.16.1 — the pack's own pinned validator):
- freeform `## MODIFIED Requirement: X …reason…` → `ERROR: No delta sections found`;
- proper `## MODIFIED Requirements` + `### Requirement: X` + one-line reason → `ERROR: MODIFIED "…" must include at least one scenario`.
Only a **full formal delta** (complete replacement requirement text + complete scenario set) validates green. So the instruction as written makes the evergreen folders fail `validate --all` forever. That's tolerable only because active-use declares validation optional — but a validator that is *always red* trains agents to distrust or "clean up" it (see H3). Worse, half-formed deltas pass unnoticed until reintegration, where `openspec archive` aborts on any scenario mismatch ("Refresh the change spec before archiving" — verified) — the worst possible time to discover the breadcrumb shape was wrong.
**Fix:** pick one of the two shapes the CLI actually accepts and say so: (a) `.openspec.yaml` with `skip_specs: true` + intent appended to `proposal.md` as prose (zero deltas, stays green — the pack already uses `skip_specs` in this very change), or (b) full formal deltas only. (a) matches E3's "breadcrumbs, not contracts".

### H3 — "Never archived" is prose-only; the folders sit on the generic archive path (MEDIUM)
E3: `openspec archive` is never run on the evergreen changes. Nothing enforces it: `openspec list` shows `agent-mods  No tasks` among real changes — which reads as "applied, ready to archive" to any agent doing standard housekeeping. A well-formed delta there would archive cleanly, merging local intent into the living specs and moving the evidence away. Verified the CLI only catches *sloppy* MODIFIEDs (scenario-diff abort, honest `rc=1`); a faithful full-text delta sails through.
**Fix:** move the intent folders out of `openspec/changes/` entirely (e.g. `openspec/evergreen/`), or adopt a name the flows can't mistake (e.g. `evergreen-agent-mods`) and state the skip rule in the same breath as `openspec list` usage. Out-of-`changes/` also sidesteps H2 and the traceability glob (`tests/test_spec_traceability.py` scans `openspec/changes/*/specs/*/spec.md`) in one move.

### H4 — Fluidity clause is unscoped; dev clones ship the "specs are outranked" text too (MEDIUM)
SKILL.md §Editing: "…outranks everything in this pack, including its `openspec/` specs… do not treat specs, validation, or tests as reasons to refuse". INSTALL.md scopes this ("Once installed…"); SKILL.md — the file every agent actually loads, including agents working in a **dev clone of the public repo** — does not. CI still gates, but the canonical flow (living specs advance only via archive; change branches carry deltas) is socially disarmed for exactly the audience that must keep following it: an agent can rewrite a living spec "because fluidity" and `validate --strict` cannot see a process violation.
**Fix:** one scope line at the top of the section: "Below applies to installed copies; in the public repo the openspec change flow remains the contract."

### L1 — Dead meta-test: `test_requirements_all_have_scenarios` can never fail (LOW, pre-existing)
`parsed_scenarios()` creates dict entries only when a `#### Scenario:` line is seen, so a zero-scenario requirement never appears and `if not scns` is unreachable. **Repro:** appended a `### Requirement:` with no scenarios to a copy of `openspec/specs/transcription/spec.md`; the meta-test passed. Predates this change (file from `669963d`/`dcd3554`); strict CLI validate covers the case, so CI isn't naked — but this second layer is illusory. Fix: track requirement headers independently of scenario presence.

### L2 — Journals vs the pack's own privacy claim (LOW)
INSTALL §Privacy review: "your recordings, transcripts and notes never enter the skill folder". Journals invite user-specific prose *into* the skill folder; a folder copy (install states 1/2 double as the sync mechanism) now carries user-derived text. Add a journal rule: reference lessons by id, don't quote transcript content.

### L3 — The open change itself never closes (ADVISORY)
"Archive when the process has proven itself through one real upgrade cycle" leaves `mod-log-and-spec-role` open forever at 4/5 with all apply-tasks checked; `openspec list` shows a zombie that generic "apply in-progress changes" flows may poke. Since there is no spec delta, consider archiving at the next release tag instead — or keep, but say why in tasks.md.

## Verified-good (no action)
- `skip_specs: true` is a real CLI 1.16.1 feature; the change validates green with an INFO note.
- `**/agent-mods/`, `**/user-mods/` correctly ignore both journal docs **and** the evergreen change dirs (`git check-ignore` ✓; `git status` clean after creating both) — the "no spec delta needed" claim holds: the living *Runtime state never enters git* requirement is generic ("every runtime path"), so E4 is sound.
- Meta-test direction 1 ignores change deltas, so evergreen folders do **not** break the pytest suite (verified).
- `openspec archive` is honest on failure (aborts unchanged, exit code 1); CI on main green.

## Suggested priority
H1 then H2+H3 share one root (intent artifacts live on paths with tooling semantics). One follow-up change can fix all three: `openspec/evergreen/{agent-mods,user-mods}/` as `skip_specs`-style prose, an "Upgrading" section that consumes them, and the SKILL.md scope line.
