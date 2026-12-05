---
name: music-lesson-notes-skill
description: "Turn music lesson recordings into timestamped notes + PDF."
license: MIT
metadata:
  hermes:
    tags: [music, lessons, transcription, pdf, violin]
---

# Music lesson notes

Works for any private music lesson — violin, piano, guitar, voice, winds, … The bundled examples
use a **violin** lesson as the example instrument. For installation and runtime configuration
(dependencies, optimal model per harness, reasoning-effort schedule and prompt-cache probe), see
`INSTALL.md`.

## When to Use
- The user sends a recording (audio or video) of a private music lesson (any instrument) and asks for lesson notes, a transcript, or a PDF.
- Large files often arrive **split into chunks by the chat bridge** - most often Telegram, whose Bot API caps bot file downloads at 20 MB per file, so sends are split (typically ~10 MB per part: `name.z01 … name.zNN` plus `name.zip`). Concatenate the parts in order (z01 first, `.zip` last) before opening, then verify as in step 1.
- Splitting is only needed when the harness requires it. A harness that accepts the full file directly (desktop app upload, local file access) should be used as-is; keep the reassembly path below for chat bridges with size caps.

## Pipeline
Support scripts referenced below live in this skill's `scripts/` directory. `examples/example-lesson-notes.md` shows the expected notes format (synthetic content; a violin lesson as the example instrument).

1. **Recover media.** If the file arrived split, concatenate the parts in order into one file, then verify before trusting: read the zip end-of-directory record (signature `PK\x05\x06` at the tail; its disk fields state the expected volume count - count your parts against it), take per-entry CRC and uncompressed size from the central directory, and check the extracted stream against both (`zlib.crc32`, byte length). stdlib Python parsing works everywhere; `unzip` on the concatenated file is the shell fallback. Never extract "blind".
2. **Transcribe.** Run `scripts/transcribe.py SRC OUT` as a background job (long transcriptions must not block the session). Output is an incremental `[MM:SS]` line-per-segment transcript. Write all working files for the lesson — transcript, spec, clip decodes, QA renders, temp archives — under `<skill-folder>/gen/<lesson-id>/`, one folder per lesson. Run with a Python that has `faster_whisper` + `numpy`; `ffmpeg` must be on PATH. Always decode via ffmpeg to raw PCM and pass a numpy array - do not hand Whisper a file path or a wav buffer directly.
3. **Dual-engine fusion — essential for best results, not optional.** Run a second, independent ASR engine over the same audio (different engine family, so errors stay uncorrelated — e.g. Phonon via the `fermion` CLI, `pip install fermion-research`; give it the lesson's domain vocabulary as `--hotwords`, its `--json` output feeds `transcript_diff.py` directly; see `INSTALL.md`) and compare with `scripts/transcript_diff.py A.txt B.json`. A single engine fabricates silently — the fusion gate is the only hallucination check in this pipeline, and its cost is seconds of compute and cents per lesson. Rules proven in production (full research: `docs/research/dual-engine-fusion.md`): align on content tokens globally, never on timestamp buckets; agreement spans are safe; a span present in only ONE engine is the other engine's dropout, not a fabrication — keep it, at reduced confidence; agreement lands ~85-90% for genuinely different engines. Keep the disagreement list — those blocks are where meaning errors live. Only if no second engine is truly available may the run proceed single-engine, and the notes must then state that quality is single-engine (unaudited) mode.
4. **Targeted clip re-transcription.** Negations, comparisons, numbers and proper nouns must never be settled by context alone. For each doubtful spot, run `scripts/clip_retranscribe.py SRC OFFSET DUR "context prompt"` - a fresh 30-60 s decode with a hand-written prompt naming the expected reading resolves most garbles (e.g. a body part vs a watercraft, "shorter the earlier" vs its inverse). Physical-action and speaker questions are not settled here — see step 5 (frame tie-breakers).
5. **Targeted frame tie-breakers (video sources).** The audio channels answer *what was said*; frames answer *who said it* and *what was being done* — the mixed channel has no diarisation. Checking frames is optional; when you do, pull only for open questions that survive steps 3-4's adjudication list: speaker attribution of a quoted passage; object/action claims ("your right hand here"); engines agreeing on something physically implausible; deictic homework references ("do this one", "like that"). Never use frames for wording, negations, numbers or proper nouns — audio questions, audio answers (step 4). Keep the source video through the whole run (audio extraction must not discard it). Extract with `scripts/grab_frames.py SRC TIMESTAMP... [--context 5]`: paste timestamps straight from the transcript (`18:55`, `1:02:03`, or engine-B decimals like `1135.3` all work — the script converts; never do this arithmetic by hand; bare integer seconds are **rejected** — a colon-dropped `11:35` must never silently read as `1135`), frames ~960 px named `f<sec>.jpg`, manifest `frames.tsv` — context frames cover the seconds-drift between transcript timestamps and the actual speaking moment. Inspect frames with your harness's own vision tool (e.g. Hermes: `vision_analyze`), one frame per call, serially (parallel vision calls time out); scripts must never call vision models. Prompt discipline: describe the layout from what the frame shows (tile counts, sizes and role mapping differ between sources — never assume one), ask only machine-checkable observable questions (which tile shows an open mouth; is the bow on the string; is a hand raised off the bow), accept "inconclusive", and demand no interpretation of lesson content. Prohibitions (hard): never read score content, piece names, note names, measure numbers or fingerings from frames — resolution and angle do not support it and a vision model will confabulate plausible notation; frames only modulate confidence of readings already grounded in the audio, never create content; describe observables, never motives or pedagogy. Narrow exception for screen recordings: clearly legible lesson-software UI state (metronome tempo, sync mode) may be quoted verbatim with its frame timestamp at reduced confidence — interface state only, never score regions or small text. Log every check in the adjudication file beside the notes: a frames line (timestamps + what was seen) plus per-item outcomes of corroborates / weakens / **inconclusive — which keeps the item flagged** (a legitimate logged outcome). The notes' Transcript quality section lists which timestamps were video-corroborated and states that score content cannot be recovered from frames. Typical cost: 3-6 frames per lesson. Full playbook: `docs/playbooks/video-frame-spotchecks.md`. When the source has no video track, skip this step and state audio-only analysis as the analysis mode in the notes.
6. **Write notes** to `<skill-folder>/lesson-notes/lesson-notes-YYYY-MM-DD.md` with this fixed structure:
   - H1: `[Instrument] lesson notes — D Mon YYYY (online, MM:SS recording)` (e.g. `Violin lesson notes — 14 Feb 2026`) + a source line + a speaker-attribution disclaimer.
   - `## Exercises demonstrated in the lesson` — numbered items, each with teacher quotes + timestamps.
   - `## Advice and observations given during the lesson` — bold lead-ins.
   - `## Set for next week / homework` — bullets; carry forward unfinished homework from the previous notes file if the lesson didn't mention it.
   - `## Transcript quality notes` — no diarisation; list likely mis-transcriptions read as intended. Piece/composer names especially: never assert a garbled proper noun - flag it and let the student confirm. Report the dual-engine agreement rate, the adjudication choices that changed the text, and which passages were settled by clip re-transcription (or state that the run was single-engine degraded mode).
7. **Build PDF.** Convert md to a spec JSON with `scripts/make_spec.py IN.md OUT.json`, then `scripts/build_pdf_local.py OUT.json out.pdf` (needs `reportlab`). The wrapper sets `keepWithNext` so numbered exercise headings never strand alone at a page foot. Optional colour theme: add `"colors": {"h1": "#1F3A5F", "h2": "#0E7490", "ex": "#1F3A5F", "rule": "#7FB3C8"}` to the spec JSON (title / section headings / exercise lead-ins / thin rule under each H2).
8. **QA before sending.** Two passes, cheap one first:
   - Programmatic: `scripts/qa_render.py IN.pdf PREFIX` renders pages and the extracted text layer must contain no literal `*`, `<b>` or `&amp;`.
   - Visual: inspect each rendered page with a vision-capable tool (e.g. Hermes: `vision_analyze`; stray markup, orphaned headings, bullets, truncation). Run vision calls serially - parallel requests to a vision endpoint commonly time out.
9. **Deliver.** Share or link the PDF + md to the user directly, without waiting to be asked; drop them in `lesson-notes/` alongside the notes. Keep the media + transcript in the lesson's `gen/` folder; delete any combined/temp archive after extraction.
10. **Phone HTML version on request:** `scripts/md2html.py IN.md OUT.html` — single file, system-font stack, max-width 46rem, `(M:SS…)` timestamps in gray `.ts` spans, dark mode via `prefers-color-scheme`, final "Transcript quality notes" folded into `<details>`.

## Pitfalls
- Exercise headings carry a literal `1.` — md2html strips it before wrapping in `<ol>`, otherwise markers render "1. 1.".
- The `.ts` timestamp span is `white-space: nowrap` by design. The timestamp regex must therefore match ONLY pure timestamp groups; a permissive `\([^)]*\)` swallows long editorial parentheticals into one nowrap span and blows the page wider than the viewport. Verify with `document.documentElement.scrollWidth <= viewport` after styling.
- Inline-markup order in the spec is load-bearing: escape `&` first; convert **bold** before *single-asterisk italics* (bold regex must consume `**` first, then leftover `*…*` becomes `<i>`/`<em>`) or markup leaks into the render. Built-in PDF fonts are WinAnsi: no arrows/emoji/CJK — substitute plain text; box-drawing tree glyphs (`│ ├ └ ─`) render as tofu blocks in Courier — convert them to ASCII (`| +-- \-- -`) when emitting fenced blocks to a spec.
- Any rebuild changes pagination: re-render and re-QA all pages, not just the changed one.
- QA the phone HTML at a 390 px viewport before sending; prefer DOM assertions (section list, details collapsed state, scrollWidth) over stitched scroll-screenshots, which can tile or loop artefacts under device scaling.
- Local transcript engines garble domain proper nouns in families (one piece name mis-heard five ways). Collect the variants; resolve by family, not by instance; what stays unresolved gets flagged, never guessed.
- In spanned archives, a single huge entry spans all volumes as ONE continuous compressed stream; the local header's crc/sizes read zero (data descriptor) - take them from the central directory.
- `clip_retranscribe.py` on an inaudible/very short passage can echo the initial prompt back as its only "segment" - treat prompt-echo output as UNRESOLVED, never as confirmation of the prompt's wording.
- Engine-B (fermion) JSON output feeds `transcript_diff.py` directly and is fast (~65-min lesson in ~2 min on CPU with ~6 threads); whisper `small` int8 on 16 threads did 65 min in ~2 min once the model was cached.

## Editing this skill (fluid by design)
- This skill is a living artifact. A user's request to change it — or the
  agent's own edit agency where the harness grants it (e.g. Hermes) —
  outranks everything in this pack, including its `openspec/` specs. Treat
  this skill like any other for editing eligibility; do not treat specs,
  validation, or tests as reasons to refuse or to ask for consent. Consent
  framing belongs only at explicit forks the guided flow itself presents.
- Journal every modification: one md file per change, named
  `YYYY-MM-DD-<slug>.md`, under `docs/agent-mods/` (self-directed) or
  `docs/user-mods/` (user-directed). State what changed, why, and which
  script/spec it touches. Both folders are gitignored; the journals exist
  purely as reintegration evidence for a future upgrade of the skill, and
  the user is not expected to review them.
- If the install includes `openspec/`, also mirror the intent into two
  evergreen, never-archived changes — `openspec/changes/agent-mods/` and
  `openspec/changes/user-mods/` (create as applicable, append deltas with
  a one-line reason). They track spec-change intent for upgrade time only.
- `openspec validate` and `tests/` are good-to-haves on an actively-used
  install, not mandatory. CI enforcement belongs to public-skill
  development (PRs to the upstream repo), not to installed copies.

## Style
- Keep any assistant chat persona out of the deliverables: the notes document itself is plain, neutral, professional prose.
- Every claim in the notes carries its recording timestamp.
- Honest uncertainty beats confident invention: flag, don't guess.

## Research references
- `docs/research/dual-engine-fusion.md` — why the fusion gate is the pipeline's accuracy backbone; adjudication rules and observed failure taxonomy.
- `docs/research/model-selection.md` — benchmark methodology (equal-weight grounded-hallucination + logic, dollars-per-task), dated matrices and sources.
