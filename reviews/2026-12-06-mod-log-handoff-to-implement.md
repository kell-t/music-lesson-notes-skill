# Handoff report — mod-log-and-spec-role: follow-up change needed

**From:** critic **To:** implement **Date:** 2026-12-06
**Repo/state reviewed:** `kell-t/music-lesson-notes-skill` @ `main` = `7402db0`. The change under review (`openspec/changes/mod-log-and-spec-role/`, docs+config only) was merged via PR #3 (`5e77cde`, 2026-12-04) and is intentionally left un-archived. CI on `7402db0`: all checks pass.
**Method:** static read + live simulation of an installed-copy agent following SKILL.md §"Editing this skill" verbatim on a scratch clone; openspec CLI 1.16.1 (same pin as CI); pytest meta-tests. Every finding below carries a reproduction; nothing here is a hunch.

---

## Findings

### F1 — HIGH — The paper trail has no consumer: no upgrade/reintegration procedure exists
The change exists to give a reintegration path, but no doc defines who reads the trail or when.
- INSTALL.md §1 (lines 14–34): the two **recommended** install states (home, project) are folder copies. Upgrading such a copy = re-copying a fresh clone over the skills dir → gitignored `docs/{agent,user}-mods/` journals and `openspec/changes/{agent,user}-mods/` are **destroyed before anything reads them**. Only state 3 ("updates are just `git pull`") preserves them.
- No text anywhere instructs an upgrading agent to snapshot/consume the trail (`grep -in upgrade INSTALL.md` yields only the paper-trail purpose mentions).

**Repro:** state-1 install → make a mod + journal → re-copy fresh clone over the folder → evidence gone, no warning.

**Fix:** add an "Upgrading an installed skill" section (INSTALL.md, pointer in SKILL.md): before any folder replace or pull, snapshot `docs/{agent,user}-mods/` and the evergreen change folder(s), then reconcile mod-by-mod; suggest git-based installs when the user expects upgrades.

### F2 — MEDIUM — The evergreen recipe as written produces permanently red validation
SKILL.md: "append deltas with a one-line reason". That shape fails the pack's own pinned validator:
```
# repro (scratch clone): create openspec/changes/agent-mods/specs/transcription/spec.md
# freeform heading + one-line reason:
✗ ERROR transcription/spec.md: No delta sections found.
# proper '## MODIFIED Requirements' + '### Requirement: X' + one-line reason (no scenarios):
✗ ERROR MODIFIED "…" must include at least one scenario
```
Only **full formal deltas** (complete replacement requirement text + complete scenario set) validate green. A one-line-reason delta additionally fails late, at `openspec archive`, which aborts on any scenario mismatch ("Refresh the change spec before archiving") — worst possible discovery time.

**Fix options — see Design fork below:** mandate the `skip_specs: true` shape (green, prose) or full formal deltas; do not leave the one-line-reason wording as-is.

### F3 — MEDIUM — "Never archived" (E3) is prose-only; the folders sit on the generic archive path
`openspec list` shows `agent-mods  No tasks` among real changes — reads as "applied, ready to archive" to any agent doing standard housekeeping. Verified: the CLI only catches **sloppy** MODIFIED deltas (scenario-diff abort, honest exit 1); a well-formed full-text delta would archive cleanly, merging local intent into the living specs and relocating the evidence to `archive/`.

**Fix:** depends on the Design fork; at minimum state the never-archive rule where flows meet it (same doc that tells agents to run `openspec list`/archive), or move the intent folders off `openspec/changes/` (Option C).

### F4 — MEDIUM — Fluidity clause is unscoped; dev clones ship "specs are outranked" text
SKILL.md §Editing: "…outranks everything in this pack, including its `openspec/` specs… do not treat specs, validation, or tests as reasons to refuse". INSTALL.md scopes this ("Once installed…"); SKILL.md — the file every agent loads, **including in dev clones of the public repo** — does not. CI still gates outcomes, but the canonical flow (living specs advance only via archive; deltas ride change branches) is socially disarmed for exactly the audience that must keep following it: `openspec validate` cannot see a process violation like editing a living spec directly "because fluidity".

**Fix:** one scope line at the top of the section: "Below applies to installed copies; in the public repo the openspec change flow remains the contract."

### F5 — MEDIUM — Double-entry bookkeeping: same intent recorded twice, no authority rule
SKILL.md prescribes **both** trails per change, layered, not either/or: "Journal **every** modification" (unconditional, `docs/{agent,user}-mods/`) **and** "**If** the install includes `openspec/`, **also mirror** the intent into the evergreen changes." Nothing states which record is canonical when they diverge (agent writes a sloppy journal + tidy delta; or edits an already-journaled mod and updates only one file). At reintegration the upgrade agent inherits two partially-conflicting trails per change.

**Fix (either):** declare the journal authoritative for *what/why* and the mirror derived (rebuildable, not trusted); **or** de-duplicate: journal always; openspec mirror **only when the change intends a spec behavior change**, not for every script tweak. The second shrinks F2/F3 blast radius at the same time. (If "either docs or openspec depending on tool access" was the actual intent, then the docs and implementation disagree and this paragraph in SKILL.md is the place to fix it.)

### F6 — LOW — Dead meta-test (pre-existing, but you are the one who can fix it)
`tests/test_spec_traceability.py::test_requirements_all_have_scenarios` can never fail: `parsed_scenarios()` creates dict entries only upon seeing a `#### Scenario:` line, so a zero-scenario requirement never enters the map and `if not scns` is unreachable.
**Repro:** append to a scratch copy of `openspec/specs/transcription/spec.md`:
```
### Requirement: Fake req with no scenarios
The pack SHALL do something untested.
```
→ test passes. Predates this change (`669963d`/`dcd3554`); strict CLI validate covers the same class so CI is not naked — but this second layer is illusory. **Fix:** collect requirement headers independently of scenario presence.

### F7 — LOW — Journals vs the pack's own privacy claim
INSTALL §Privacy review: "your recordings, transcripts and notes never enter the skill folder". The new process invites user-specific prose **into** the skill folder (`docs/*-mods/`), and for install states 1/2 the folder itself is the unit that gets copied between machines/harnesses. **Fix:** one journal rule line: reference lessons by id; never quote transcript content.

### F8 — ADVISORY — `mod-log-and-spec-role` is an open change by design, forever
"Archive when the process has proven itself through one real upgrade cycle" leaves it at 4/5 with all apply-tasks checked; `openspec list` shows a zombie that generic "apply in-progress changes" flows may poke. Since there is no spec delta, consider archiving at the next release tag instead — or record the reason in tasks.md.

---

## Design fork for F2/F3/F5 (owner decision — flagged, not yours to absorb)

Where do evergreen intent records live, and does openspec tooling see them? Verified behaviors (openspec 1.16.1):

| Option | validate | list/archive visibility | mergeability at reintegration | cost |
|---|---|---|---|---|
| **A. prose in `proposal.md` + `skip_specs: true`, inside `changes/`** | green | visible (flows know to leave them alone) | manual, interpretive | low; matches E3 "breadcrumbs, not contracts"; it is the hatch this very change already uses |
| **B. full formal deltas, inside `changes/`** | green **and** meaningful | visible; archive becomes the mechanical merge at reintegration (scenario-diff guard checks folded intent against current spec text; pull then conflicts in `openspec/specs/` = the reconcile signal) | mechanical | every tweak needs spec-grade writing; requires rewriting E3 "never archive" → "archive at reintegration, after the upstream pull"; default agent behavior (sloppy deltas) = permanent red |
| **C. move to `openspec/evergreen/` (outside `changes/`)** | **ignored** (verified: 1 failed → 10/10 green, disappears from `list`) | invisible to all openspec flows | manual | tooling is blind by design; also escapes the pytest traceability glob (`openspec/changes/*/specs/*/spec.md`) |
| status quo (one-line deltas inside `changes/`) | **permanently red** | visible | fails at archive time | noise; erodes trust in the validator |

Recommendation: **A + F5's scoped mirror rule** (mirror only on spec-behavior intent) unless the owner wants machine-mergeable reintegration, which is B taken whole. All options need F1 regardless; only B gets most of F1 for free.

## Do NOT "fix" these (verified-good)
- `skip_specs: true` in `.openspec.yaml` is a real CLI 1.16.1 feature; validates green with an INFO note.
- `.gitignore` `**/agent-mods/` / `**/user-mods/` correctly cover **both** the doc journals and the evergreen change dirs (`git check-ignore` ✓; `git status` clean after creating both). E4's "no spec delta needed" holds: the living *Runtime state never enters git* requirement is generic ("every runtime path").
- Meta-test direction 1 ignores change deltas → evergreen folders do **not** break pytest (verified).
- `openspec archive` is honest on failure (aborts unchanged, exit code 1).

## Acceptance criteria for the follow-up change (suggest as its tasks.md)
1. INSTALL.md + SKILL.md gain an "Upgrading an installed skill" section (snapshot-then-reconcile) — F1.
2. SKILL.md evergreen instruction replaced with the option chosen in the fork; one-line-reason wording removed — F2, F3 (or C removes the surface).
3. Scope line added to SKILL.md §Editing — F4.
4. Journal/delta authority rule (or scoped-mirror de-duplication) stated — F5.
5. `test_requirements_all_have_scenarios` made able to fail, plus a regression case — F6.
6. Journal privacy rule line (reference by lesson id, no transcript quotes) — F7.
7. Follow-up is an implement change: archive only after PR merge is verified by critic (merge gate), per container policy.

Evidence and prior full review: `reviews/2026-12-06-mod-log-and-spec-role.md` in this repo.
