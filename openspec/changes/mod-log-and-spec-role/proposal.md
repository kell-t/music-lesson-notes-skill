# Proposal: mod-log-and-spec-role

## Why

The openspec suite in this pack is a development instrument. On an
actively-used install it was at risk of reading as a leash: agents could
get the impression the skill is frozen, or that modifications need
user-consent ceremony. Owner clarified (2026-12-04): an agent skill is
fluid by design — user requests and harness-granted agent agency (e.g.
Hermes) outrank the pack's own specs; consent framing applies only at
explicit forks the guided flow itself presents. What must survive edits is
the paper trail, so modifications can be reintegrated when the pack is
upgraded from the public repo.

## What Changes

Process and docs only — no changes under `openspec/specs/`:

- `.gitignore`: ignore `**/agent-mods/` and `**/user-mods/` (implements the
  existing *Runtime state never enters git* requirement for the new runtime
  paths; no spec delta needed).
- `SKILL.md`: new *Editing this skill* section — fluidity statement,
  per-change journals in `docs/agent-mods/` / `docs/user-mods/`, evergreen
  intent-tracking changes, enforcement scope.
- `INSTALL.md`: matching *Modifying an installed skill* section.
- `openspec/config.yaml`: `active-use` block — role of the spec on an
  installed copy (guide/starting point; validate/test recommended, not
  enforced; CI enforcement belongs to public-skill development) and the
  two evergreen changes (`changes/agent-mods/`, `changes/user-mods/`).

## Impact

- Installed copies: agents know they may edit and how to journal it.
- Upgrades: mod journals + evergreen changes give a reintegration path
  ("the user would like to upgrade and reintegrate any user or agent
  change"); the user is not expected to review their contents.
- Public development flow: unchanged — CI gates keep enforcing on PRs to
  the public repo.
