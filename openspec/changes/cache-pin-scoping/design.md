# Design: cache-pin-scoping

Findings behind the delta, all measured on this fleet (Dec 3 2026),
runtime = agent harness where **each command runs as a child of one
persistent session shell**.

## F1 — HF_HOME is global, not Whisper-local

`HF_HOME` is the Hugging Face Hub cache root (`huggingface_hub`): every
tool in that family (faster-whisper, transformers, …) reads it. Exported
user-wide it redirects ALL hub downloads into the skill folder. This is
the host-environment risk raised in issue #1.

## F2 — fermion's real cache chain contradicts our docs

`fermion` (Phonon CLI) resolves its cache dir as
`FERMION_CACHE_DIR` → fallback `HF_HOME` (fermion/cli.py:184-191).
INSTALL.md claimed "Phonon does not read HF_HOME" — wrong. Pin both vars
explicitly; do not rely on the fallback.

## F3 — env var semantics that decide everything

- Child processes inherit a snapshot of the parent environment at spawn;
  later parent changes never reach already-running processes.
- Per-command prefix `VAR=val cmd` sets the value in that one command's
  environment — nothing in the shell changes.
- `(source activate && cmd)` runs activation inside a subshell — all its
  effects die with the subshell.
- Last write wins: an export made after venv activation in the same shell
  overrides the activation's value for anything run from it.

## F4 — measured: activate+export leaks in persistent-session harnesses

Tested across separate commands in ONE persistent terminal session:

| step | observed after |
|---|---|
| outer `export HF_HOME=/user/global/cache` | persists across later commands (session env) |
| `(source <skill venv>/activate && export HF_HOME=…)` | outer shell **untouched**: `HF_HOME` unchanged, `VIRTUAL_ENV` unset, PATH clean |
| `source <skill venv>/activate && export HF_HOME=…` | `HF_HOME`, `VIRTUAL_ENV`, venv PATH entry **persist into every later command** |
| `deactivate` in a LATER command | **no-op** — `deactivate` is a shell function, and functions are not exported; harness child shells inherit the env vars but not the function |

Consequences:
1. `deactivate` restores only `PATH`/`VIRTUAL_ENV`/`PS1` even when
   available — `HF_HOME` exports survive leaving the venv (leak direction
   = skill → user shell, mirror image of issue #1).
2. In agent harnesses, one activate+export permanently poisons the session
   with no in-band repair path (manual `unset` + PATH surgery required —
   performed to restore the test session).

## Decisions

- **D1: per-invocation prefix is the SOLE pinning mechanism (owner
  settlement, 2026-12-04)** —
  `HF_HOME=<skill>/.cache FERMION_CACHE_DIR=<skill>/.cache/fermion <cmd>`.
  Applied at exec time, it overrides whatever the shell holds (covers a
  user's later export — issue #1's case 2), needs no activation (covers
  forget-to-activate), leaves no residue, and works in per-command child
  shells. One rule, no judgment calls about which shells are safe to
  export in.
- **D2: exports are not a pinning mechanism at all.** F4 showed exports
  in persistent-session shells leak past `deactivate` and cannot be undone
  in harness child shells; a prefix does everything an export does for the
  skill with none of that surface. venv `activate` remains an optional
  interactive PATH convenience only — never used to pin cache vars;
  scripted invocation prefers `.venv/bin/python` so activation is not even
  needed.
- **D3: full separation — the skill always uses its own in-folder caches.**
  Host `HF_HOME`/`FERMION_CACHE_DIR` values are neither consulted nor
  reused; the per-invocation prefix overrides whatever was inherited.
  Cost: ~700 MB duplicated on machines that already cache these models —
  accepted by the owner (2026-12-04) as trivial against the simplicity of
  one env-independent, idempotent behavior. The only coupling that can
  exist is a user deliberately editing the skill, which is out of scope.
- **D4: no script-side env mutation.** Scripts stay env-agnostic;
  containment is an install/runtime contract, keeping scripts testable and
  portable.

## Rejected alternatives

- Setting `os.environ.setdefault(...)` inside scripts: hides the contract,
  and `setdefault` would let a host value win — the opposite of D3's
  idempotence. Containment stays an install/runtime contract; scripts stay
  env-agnostic and portable.
- Report-and-consented-reuse of a pre-existing host cache (earlier draft of
  D3): rejected by the owner for simplicity — the duplicate ~700 MB is
  cheaper than a branch in behavior plus a question to the user.
- Writing the vars into the user's shell profile: exactly the hazard issue
  #1 reports; forbidden by the delta.
