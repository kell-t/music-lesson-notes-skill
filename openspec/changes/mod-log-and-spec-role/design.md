# Design: mod-log-and-spec-role

## Owner's philosophy (2026-12-04, verbatim intent)

- An agent skill is supposed to be fluid — easily changed by the needs and
  wants of the user, or of the agent if the harness gives it that agency
  (as Hermes does).
- No "user-consent" machinery except at a specific fork in the road the
  guided flow deliberately presents. A user's ask to change things, or the
  agent's own agency, **trumps the skill's openspec**.
- The openspec in an actively-used copy is a guide and a starting point.
  Validating and testing are good-to-haves there, not mandatory and not
  enforced; enforcement belongs to skill development aimed at improving
  the public skill via PR.

## Decisions

- **E1 — Editability parity.** Treat this skill like any other skill for
  editing eligibility. Specs describe intent at publish time; they do not
  gate future edits.
- **E2 — Mod journals.** Every self-directed change gets an md file under
  `docs/agent-mods/`; every user-directed change under `docs/user-mods/`.
  One file per change, `YYYY-MM-DD-<slug>.md`: what changed, why, and
  which spec/script it touches. Journals exist solely as reintegration
  evidence for a future upgrade — the user is not expected to review them.
- **E3 — Evergreen intent changes.** Where the installed environment
  includes openspec, the agent mirrors modification intent into two
  never-archiving changes: `openspec/changes/agent-mods/` and
  `openspec/changes/user-mods/`, as applicable. They track spec-change
  intent for upgrade/reintegration only; `openspec archive` is never run
  on them, and on the next upstream pull the folder names tell the
  upgrade which local modifications to reconcile.
- **E4 — Gitignore parity.** `**/agent-mods/` and `**/user-mods/` are
  runtime state (both the doc journals and the evergreen change folders
  match), so the pack's existing law — every runtime path gitignored —
  covers them without a spec change.
- **E5 — Enforcement scope.** `openspec validate` and the pytest suite
  stay mandatory in the public repo's CI (development mode). INSTALL/SKILL
  now state explicitly that installed copies need not run them.

## Non-goals

- No approval workflow, no consent prompts, no write-protection.
- No expectation that journals or evergreen changes are clean, complete,
  or reviewed — they are breadcrumbs, not contracts.
