# Installation guide (for agents)

This file is written for the **agent performing the installation**. Follow the steps in order;
report each result to the user. A human can also follow it directly. The pipeline itself lives in
`SKILL.md`; this file covers installing it and configuring the agent around it.

What this pack is: a skill pack (native [Hermes Agent](https://hermes-agent.nousresearch.com/docs)
skill, or plain runbook for any agent harness) that turns a recording of a private music lesson —
violin, piano, guitar, voice, winds, … — into timestamped notes, a clean PDF, and an optional
phone-friendly HTML page. Transcription and rendering run locally on the user's machine; the
reasoning model can be any agent harness. The bundled example is a violin lesson, used as the
example instrument.

## 1. Install the skill

Three install states exist. Ask the user which one they want — and when in doubt, offer
states 2 and 3 before state 1:

1. **Home install** — copy this folder into the agent's home skills directory,
   `~/.<harness-home>/skills/`. Hermes: default profile `~/.hermes/skills/` (or
   `$HERMES_HOME/skills/`), named profile `$HERMES_HOME/profiles/<profile>/skills/`. Other
   harnesses: their persistent skills / custom-instructions equivalent. Available to every
   project afterward. **Only with the user's explicit agreement — always ask first.**
2. **Project install** — copy this folder into the *project's* agent skills directory,
   `.<agent>/skills/` (e.g. `.hermes/skills/` inside the project root, or the harness's
   project-scoped equivalent). Scoped to that project only; nothing touches the user's home.
3. **Self-contained (in place, no install)** — the folder stays exactly where it is and is used
   from there; because all runtime artifacts (`.venv/`, `.cache/`, `lesson-notes/`, `gen/`) live
   inside it and are gitignored, the skill works from any location:
   - The agent may **suggest opening the skill folder itself as the project** (cleanest: updates
     are just `git pull`).
   - Otherwise it **reads the skill files directly in place** from the parent project folder —
     wire the project's agent rules to the folder's path, or load `SKILL.md` on lesson-recording
     tasks. No copy anywhere, ever.

Harnesses with no skills directory at all: the agent keeps `SKILL.md` as a pasted/attached
working procedure, runs the scripts from the skill folder's venv, and has transcripts / results
pasted back into the chat to adjudicate and draft.

After a home or project install, verify the harness picks the skill up in a new session
(indexing behaviour varies — Hermes indexes automatically); list skills and check
`music-lesson-notes-skill` appears.

**Self-containment rule (unless the user requests otherwise):** all venvs, pip installs, model
caches, working files and generated deliverables live **inside the skill folder** — nothing
scattered into the home directory or OS temp dirs.

```
<skill-folder>/
├── .venv/              # Python deps (created at install)
├── .cache/             # model caches (HF_HOME + FERMION_CACHE_DIR prefix target; created on first run)
├── lesson-notes/       # generated deliverables: notes .md + PDF/HTML per lesson
└── gen/
    └── <lesson-id>/    # one folder per lesson: transcript, spec .json, clip decodes,
                        #   QA render PNGs, temp archives — everything working-file
```

## 2. Verify prerequisites

```bash
python3 --version          # 3.10+
ffmpeg -version            # must be on PATH
cd <skill-folder>
python3 -m venv .venv                          # inside the skill folder
.venv/bin/pip install -r requirements.txt      # ALL deps, both engines — see note below
python3 -m py_compile scripts/*.py             # all seven scripts must compile
```

**Cache pinning — prefix form, on every command, and nothing else.** Every skill command that
touches a model runs prefixed:

```bash
HF_HOME="$PWD/.cache" FERMION_CACHE_DIR="$PWD/.cache/fermion" <command>
```

Never `export` these variables and never write them into a shell profile/rc file, a project
env file, the desktop environment, or the venv's `activate` script. `HF_HOME` is the *global* Hugging Face cache root:
exported user-wide it silently redirects every `huggingface_hub`-based download on the machine
into the skill folder. And exports leak even "locally": `deactivate` restores only
PATH/VIRTUAL_ENV/PS1 (not your exports), and in harnesses that run each command in a fresh
child shell the `deactivate` function doesn't exist at all — one exported session poisoned,
none of it undoable. The prefix form is applied at exec time, overrides any value the host
environment already carries (the skill is idempotent from the host's environment — your own
`HF_HOME`, if you have one, keeps serving your own tools untouched), and leaves no residue.
~700 MB of models inside the skill folder is the accepted cost of that full separation.

**Install everything, ask nothing about components.** `requirements.txt` is the complete,
assumed install — engine A, engine B, and rendering together. Do not offer the user a menu of
packages or skip engine B to "save space"; dual-engine fusion is the pack's core guarantee and a
partial install voids it. The only user questions during install are the §1 location questions.

**Prefetch both models in the same setup pass** (do not defer downloads to the first lesson),
with the same prefix:

```bash
HF_HOME="$PWD/.cache" FERMION_CACHE_DIR="$PWD/.cache/fermion" \
  .venv/bin/python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8'); print('engine A model cached')"
HF_HOME="$PWD/.cache" FERMION_CACHE_DIR="$PWD/.cache/fermion" \
  fermion transcribe phonon-2.5-en --download-only
```

- **Engine B (dual-engine fusion):** `pip install fermion-research` puts the `fermion` CLI
  (Phonon ASR — an engine family independent of Whisper, which is what the fusion gate needs)
  in the same venv.  Engine B over the same recording, with the lesson's domain vocabulary as
  hotwords (cache prefix included):
  `HF_HOME="$PWD/.cache" FERMION_CACHE_DIR="$PWD/.cache/fermion" fermion transcribe phonon-2.5-en RECORDING --hotwords "vibrato, detache, intonation, ..." --json > gen/<lesson-id>/engine-b.json`
  (`--json` output carries per-segment timestamps and feeds `transcript_diff.py` directly;
  `phonon-2.5-en` ~158 MB EN, `phonon-2.5` covers 25 languages, `fermion models` lists the rest;
  downloads honour `FERMION_CACHE_DIR` (its documented override; it falls back to `HF_HOME`, so
  the prefix pins both explicitly). If no second engine is installed, runs proceed in
  single-engine degraded mode and must say so in the notes.
- Apply the cache prefix to **every model-touching pipeline command** — `transcribe.py`,
  `fermion`, `clip_retranscribe.py` (or the harness's equivalent) — from the first run onward.
  Model sizes: Whisper ~500 MB for `small`; Phonon ~158 MB; both stay in the skill folder,
  never in the user's home caches. Prefix only: no exports, no shell state that outlives a
  command (see the pinning note above).
The visual QA step wants a vision-capable tool (e.g. Hermes: `vision_analyze`). Without one, fall
back to the programmatic text-layer check from `scripts/qa_render.py` and tell the user visual QA
is degraded.
- **Smoke test (optional, cheap):** rebuild the example end-to-end without any ASR —
  `mkdir -p gen/qa && python scripts/make_spec.py examples/example-lesson-notes.md gen/qa/spec.json &&
  python scripts/build_pdf_local.py gen/qa/spec.json gen/qa/example.pdf` — the spec → PDF leg works
  offline and confirms the rendering chain, writing only into `gen/`.

## 3. Tell the user their optimal model (do this at install time)

If you know which harness you are running in, or you can enumerate the models the user has access
to (e.g. an OpenRouter key with a model list), **tell the user which row below applies to them**,
with its cost, before finishing the install. If you cannot determine your harness or model list,
say so and show both tables, then ask which harness they intend to run.

Reference point: this pack was built and run in production by **Qwen3.8 Flash Next — Unsloth
UD-Q4_K_XL quant** (local serving). Every pick below reproduces that output quality at minimum
cost, measured in *dollars per completed lesson* (one lesson ≈ 81k input / 12k output tokens,
metered from real run files; Batch −50% and caching cut further). Each model clears the reference
on both weighted axes — grounded non-hallucination (AA MLCR-AA, the closest published analogue to
this task) and logic (GPQA-Diamond) — plus the AA-LCR long-context gate. Full benchmark evidence,
matrices and sources: `docs/research/model-selection.md`. Figures are dated snapshots (Dec 2026);
re-verify before quoting.

### One pick per commercial harness

| Harness  | Model | Thinking | Why (dated Dec 2026 snapshots) |
|---|---|---|---|
| ChatGPT  | GPT-6 Luna | low/default | clears the reference on both axes cheaply — MLCR-AA 26.1 pass at 88.9 accuracy (top-tier grounded), FACTS 64.8; Sol at low effort only for an adjudication upgrade |
| Claude   | Sonnet 5.5 | low/medium | MLCR-AA 41.7 — near the board top (pass 41.7 / acc 60.9 / completeness 64.8) — and beats GPT-6 Sol on every shared launch benchmark at half of Opus; strict-JSON clean where Opus failed format trials |
| Gemini   | — (no recommended model) | — | No Google model clears this kit's bar: the best Google row anywhere on MLCR-AA is 15.6 vs the reference's 20.6 (all 11 tested Google models, every generation/effort, Dec 2026), and effort settings actively hurt Gemini (thinking off if used at all). Not a benchmark failure in itself — the board's leader scores 43.9 — it simply underperforms the reference for this workload. If you are stack-locked: Gemini 3.8 Flash with thinking off and extra output verification; revisit when Google successors get MLCR rows |
| DeepSeek | V4.1 Flash (default tier) | no/low | overall best-value model for this pipeline at ~$0.007/lesson — and it clears the reference on all three MLCR-AA dimensions (26.7 / 67.8 / 35.6), not just on price |

### One option per family on OpenRouter (scripted agents)

| Family | Route | $ / lesson | Note |
|---|---|---|---|
| DeepSeek | `deepseek/deepseek-v4.1-flash` | $0.007 | Top pick overall: Vectara 4.2% grounded, Epoch GPQA 89.8, 1.05M context, mostly non-China ZDR endpoints |
| Qwen | `qwen/qwen3.8-flash` | $0.018 | Hosted twin of the reference quant this pack was developed on |
| OpenAI | `openai/gpt-6-luna` | $0.014 | Cheap drafting tier; gpt-6-sol at low effort for adjudication if desired |
| Anthropic | `anthropic/claude-haiku-5.5` | $0.014 | Drafting only (weak FACTS); claude-sonnet-5.5 ($0.28) when the family must also adjudicate |
| Google | — (no recommended route) | — | Same verdict as above: no Google model on any routing clears the reference on the workload's non-hallucination board (best MLCR-AA row 15.6 vs 20.6; all 11 tested, Dec 2026). Stack-locked users: `google/gemini-3.8-flash` with thinking off, verify outputs; revisit when successors are tested |

In-app subscriptions bill marginal cost ≈ $0 — there, just take the row for your app.

Apply in any harness: *"Use only what is in the transcript. Keep quotes verbatim with timestamps.
If something is unclear, mark it UNVERIFIED — never guess."*

**Bottom line:** the discipline outperforms the model — the essential dual-engine fusion gate plus
flag-don't-guess hold quality up even at $0.007/lesson; the model choice raises the floor, it does
not replace the gate.

## 4. Configure reasoning effort per pipeline phase

Drafting carries roughly two-thirds of the pipeline's tokens, while the zero-contradiction verdict
is made at adjudication. The evidence (MLCR-AA ladder: 9 of 13 directional models improve with
more thinking, up to +23 pass on cheap tiers; hallucination never amplified) supports spending
marginal thinking narrowly — this is an economics call, not a safety one:

| Phase | Reasoning effort |
|---|---|
| Media recovery / archive verification | none / minimum (mechanical) |
| Transcription supervision | none / minimum |
| Drafting the notes from the adjudicated transcript | none / low (~2/3 of tokens) |
| **Adjudication of disagreement blocks** (SKILL.md step 3–4) | **medium; cheap tiers (Haiku, Qwen-27B class) at max — it pays for itself** |
| PDF build, HTML build, QA plumbing | none / minimum |
| Gemini (any phase) | thinking OFF — the one model that degrades with effort |

Flag-don't-guess holds at every effort level, including minimum.

## 5. Probe: does switching effort invalidate your prompt cache?

Step 4's schedule only saves money if your harness can change reasoning effort mid-session without
blowing away the prompt cache — on some harnesses the effort knob is part of the cache key, so
switching re-bills the whole context and the "cheap" switch costs more than it saves. **Detect,
don't assume.**

Detection (do this once per harness, at install):

1. Get into a state with a warm cache: hold a conversation long enough that the harness reports a
   nonzero *cached / cache-read* token count in an assistant message's usage stats (common field
   names: `cache_read_input_tokens`, `prompt_tokens_details.cached_tokens`).
2. Check your own chat history for the tell — switch effort to another value, send one trivial
   continuation turn (same context, a few new tokens), then read that turn's usage stats:
   - cached-read tokens ≈ the previous turn's → **effort switching is cache-safe here**; use the
     step 4 schedule directly.
   - cached-read tokens drop to **zero** on the turn right after the effort change (while the turn
     before it had a substantial cache read) → **the effort change invalidated the cache**.
3. If your harness exposes no usage/cache stats at all, or the history has no prior effort change
   to compare against, assume invalidation and use the fallback below.

Consequences:

- **Cache-safe harness:** run one session per lesson and follow the step 4 table, raising effort
  only for the adjudication pass and dropping it right after.
- **Cache-invalidating harness (or unknown):** do NOT toggle effort mid-session. Pin one effort
  for the drafting session, and run the adjudication pass in a **separate fresh session** (or
  sub-agent) whose context is only the disagreement blocks + the surrounding transcript excerpt —
  small enough that the uncached re-prompt costs cents, and the drafting session's cache is never
  broken. Record the detected behaviour (and the date) so future installs skip the probe.
- A harness with no effort control at all: same fallback, single session, model default.

## 6. First run

Send the user's lesson recording (split per their bridge's limits — only needed when the bridge
caps attachment size; see `SKILL.md` step 1) and say: *"Make lesson notes from this recording, PDF
included."* The agent will transcribe, fuse two engines, adjudicate, draft, build the PDF, QA every
page visually, and deliver. Ask for "the HTML version too" for a phone-scrollable copy.

**File placement:** deliverables (notes `.md`, PDF, HTML) go under `<skill-folder>/lesson-notes/`;
working files (transcript, spec `.json`, clip decodes, QA renders, temp archives) go under
`<skill-folder>/gen/<lesson-id>/`, one folder per lesson. After delivery, **share or link the
generated lesson notes directly** — do not wait for the user to ask for them.

## The process (what the agent actually does)

1. **Recover the media.** Split chunks are concatenated in order, then verified against the
   archive's own directory record (expected volume count, per-entry CRC, byte size) before anything
   is trusted.
2. **Transcribe locally** with ffmpeg + faster-whisper as a background job, producing an
   incremental `[MM:SS]` transcript. No cloud APIs required.
3. **Dual-engine fusion (essential).** A second independent ASR engine runs over the same audio;
   `transcript_diff.py` reports agreement and exports every disagreement block for adjudication.
   Without a second engine the run is single-engine degraded mode and says so.
4. **Settle the doubtful spots.** Negations, comparisons, numbers, proper nouns get a targeted clip
   re-transcription; video frames settle actions and speaker turns — never score content.
5. **Write the notes.** Fixed structure: exercises (numbered, teacher quotes + timestamps) · advice
   (bold lead-ins) · homework (carried forward) · transcript quality notes (agreement rate,
   adjudications, flagged proper nouns — never guessed).
6. **Build the PDF** (markdown → JSON spec → reportlab, keep-with-next headings; optional colour
   theme).
7. **QA before anything is sent:** programmatic text-layer check first, then serial per-page visual
   inspection.
8. **Deliver** PDF + markdown; optional single-file phone HTML, QA'd at a 390 px viewport.

## Production evidence — December 2026 run

One 65:24 violin lesson recording, delivered end-to-end with this pipeline:

- Arrived as 40 ordered Telegram chunks (39 × 10,000,000 B + 435,819 B = 390,435,819 B). The zip
  end-of-directory record declared 40 volumes; part count, CRC-32 and uncompressed size all
  verified before extraction.
- Dual engines agreed on 89.3% of content tokens (5,838 vs 5,905 tokens); 429 raw disagreement
  blocks filtered to 204 for adjudication; doubtful passages settled by clip re-transcription and
  video frames; an audit-trail file listed every adjudication that changed the text.
- Deliverables: structured markdown, themed 5-page PDF, phone HTML validated at 390 px
  (scrollWidth exactly 390, folded quality notes, no overflow).
- The shipped `transcript_diff.py` re-run against this run's real outputs reproduces its
  statistics exactly (89.3%, 429/204).
- Pipeline proven across four real lessons, November–December 2026.

## Split archives: why, and when you can skip it

Large recordings arrive as ordered chunks when the bridge requires it: the Telegram Bot API lets a
bot download files up to 20 MB via `getFile` (bot upload methods cap at 50 MB) — see the Telegram
Bot API FAQ and Bot API docs. Concatenate the parts in order and verify against the archive's
directory record before opening. If your harness accepts the full recording directly (desktop app
upload, shared filesystem, drive link), skip splitting entirely.

## Privacy review

- Generalized from a personal setup: all names, real lesson content, transcripts, machine paths
  and personal incidents removed; hardcoded paths replaced by command-line arguments; the example
  is synthetic and labeled.
- The sealed zip is re-extracted to memory and swept by regex for names, IDs, machine paths, dates
  and lesson-specific tokens.
- By design, your recordings, transcripts and notes never enter the skill folder; transcription
  runs on your machine.

## Modifying an installed skill

This skill is fluid by design. Once installed, it belongs to the user's
environment: user-directed changes are made on request without consent
ceremony, and where the harness grants the agent edit agency (e.g. Hermes),
self-directed improvements are equally in-scope. The pack's `openspec/` is
a guide and starting point on an installed copy — never a reason to refuse
an edit. `openspec validate` and the `tests/` suite are good-to-haves here,
not mandatory; their CI enforcement lives in the public repo's development
flow.

Keep the paper trail so a later upgrade can reintegrate local changes:
- `docs/agent-mods/YYYY-MM-DD-<slug>.md` — self-directed changes;
  `docs/user-mods/...` — user-directed. One file per change: what, why,
  which script/spec touched. Not reviewed by the user; upgrade evidence.
- If `openspec/` is present, append the intent to the two evergreen,
  never-archived changes `openspec/changes/agent-mods/` and
  `openspec/changes/user-mods/`.
- Both folder kinds are gitignored by the pack (`**/agent-mods/`,
  `**/user-mods/`), so journals never leak into git or into an upstream PR.

## Status & verification

- All scripts compile; `transcript_diff.py` reproduces the December production run's real
  statistics exactly; example rebuilt end-to-end with the updated scripts: spec → themed PDF
  (2 pages) → text-layer check clean → visual QA pages clean; timestamp regex unit-tested (pure
  lists wrap; prose parentheticals do not).
- Pipeline proven on four real lessons (Nov–Dec 2026), including a 40-part split archive and a
  dual-engine run with clip re-transcription.
- Model figures verified 3 Dec 2026 against the cited pages; leaderboard rows are dated snapshots.

MIT License — see `LICENSE`.
