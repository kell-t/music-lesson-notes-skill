# Music Lesson Notes — agent skill pack

A shareable skill pack (native [Hermes Agent](https://hermes-agent.nousresearch.com/docs) skill, or plain runbook for any agent) that turns private music lesson recordings — violin, piano, guitar, voice, winds, … — into timestamped lesson notes, a polished PDF, and an optional phone-friendly HTML page. The bundled example is a violin lesson, used as the example instrument.

- **Input:** a lesson recording (audio or video; even an archive split into chat-sized chunks by a messaging bridge).
- **Output:** `lesson-notes/lesson-notes-YYYY-MM-DD.md` inside the skill folder, a paginated PDF with page numbers and no orphaned headings, and optionally a dark-mode, phone-width HTML version. Working files (transcripts, specs, QA renders) stay in the per-lesson `gen/` folder.
- **Method:** local Whisper transcription with `[MM:SS]` timestamps, **dual-engine fusion** (a second independent ASR pass + agreement audit — the essential accuracy backbone, not an optional extra), targeted clip re-transcription for doubtful passages, structured notes (exercises / advice / homework / transcript-quality notes), every claim anchored to its recording timestamp, and a visual QA pass over every rendered page before delivery.

All processing runs locally on your own machine. No cloud APIs are required.

The pack works as a native [Hermes Agent](https://hermes-agent.nousresearch.com/docs) skill, and equally as a plain runbook for any other agent harness (ChatGPT, Claude, Gemini, DeepSeek, …): hand the folder's `SKILL.md` to the agent as its procedure and run the scripts yourself, pasting transcripts back into the chat. `INSTALL.md` (agent-facing) covers setup, your optimal model pick per harness, and reasoning-effort configuration; benchmark evidence and methodology live in `docs/research/`.

## Contents

```
music-lesson-notes-skill/
├── SKILL.md                      # The skill the agent follows (pipeline + pitfalls)
├── INSTALL.md                    # Agent-facing install: setup, optimal model, reasoning-effort config
├── README.md                     # This setup guide
├── requirements.txt              # Python deps (engine A + engine B + rendering)
├── openspec/                     # Behavioral specs (baseline) + config.yaml with testing procedures
├── tests/                        # Spec-mapped regression suite (see tests/README.md)
├── LICENSE                       # MIT
├── scripts/
│   ├── transcribe.py             # ffmpeg + faster-whisper -> [MM:SS] transcript
│   ├── transcript_diff.py        # two engines -> agreement + disagreement blocks (fusion gate)
│   ├── clip_retranscribe.py      # re-decode one doubtful clip with a context prompt
│   ├── make_spec.py              # notes .md -> reportlab spec .json
│   ├── build_pdf_local.py        # spec .json -> PDF (keep-with-next headings, optional colors)
│   ├── md2html.py                # notes .md -> single-file phone HTML
│   └── qa_render.py              # PDF pages -> PNGs + text-layer check for visual QA
├── docs/playbooks/               # situational procedures (not contracts)
│   └── video-frame-spotchecks.md # full frame tie-breaker playbook
├── docs/research/
│   ├── dual-engine-fusion.md     # why the fusion gate is essential; adjudication rules
│   └── model-selection.md        # benchmark methodology + dated model matrices
└── examples/
    ├── example-lesson-notes.md   # SYNTHETIC example input (fictional violin lesson)
    ├── example-lesson-notes.html # rendered example (HTML output)
    └── example-lesson-notes.pdf  # rendered example (PDF output)
```

At runtime the skill also creates, inside its own folder (all git-ignored): `.venv/` (deps),
`.cache/` (Whisper model, via `HF_HOME`), `lesson-notes/` (generated deliverables) and
`gen/<lesson-id>/` (per-lesson working files).

## Setup

### 1. Prerequisites
- An agent harness you can run scripts with (Hermes Agent, Claude Code, a scripted
  OpenAI/Anthropic/DeepSeek agent, …). For the native-skill install experience,
  [Hermes Agent](https://hermes-agent.nousresearch.com/docs) is used as the running example.
- Python 3.10+ and `ffmpeg` on PATH.

### 2. Python dependencies
All setup stays inside the skill folder (self-contained) unless you want it elsewhere:

```bash
cd music-lesson-notes-skill
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt   # everything, both engines — no component menu
export HF_HOME="$PWD/.cache"   # model caches stay in the skill folder
export FERMION_CACHE_DIR="$PWD/.cache/fermion"   # Phonon ignores HF_HOME
```

The first transcription downloads a Whisper model (~500 MB for `small`); with `HF_HOME` set it is cached inside the skill folder. The QA step wants a vision-capable tool (e.g. Hermes: `vision_analyze`); without one, run the programmatic text check from `qa_render.py` output manually (search extracted text for stray `*` markup).

### 3. Install the skill — three states
1. **Home install** — copy `music-lesson-notes-skill/` into your agent's home skills directory,
   `~/.<harness-home>/skills/` (e.g. Hermes: `~/.hermes/skills/`, profile:
   `$HERMES_HOME/profiles/<profile>/skills/`). Available everywhere; your agent should ask before
   doing this.
2. **Project install** — copy the folder into the project's own `.<agent>/skills/` directory.
   Scoped to that project; nothing lands in your home.
3. **Self-contained (in place)** — no copy at all: the skill is used exactly where the clone
   sits; everything it needs and generates stays inside its own folder (gitignored). Your agent
   may suggest opening the folder itself as the project (updates are then just `git pull`), or
   simply read the skill files in place from your project.

New sessions pick it up (Hermes indexes automatically); verify with the agent: *"list your skills and check music-lesson-notes-skill is available."*

### 4. First run
Send your agent a lesson recording and say, e.g.:

> Make lesson notes from this recording, PDF included.

The agent will transcribe, draft the notes, build the PDF, QA every page visually, and deliver the files. Ask for "the HTML version too" for a phone-scrollable copy.

## Manual script usage

| Script | Command | Needs |
|---|---|---|
| transcribe.py | `python scripts/transcribe.py INPUT.mp4 OUT.txt [--model small] [--lang en] [--threads 8]` | faster-whisper, numpy, ffmpeg |
| transcript_diff.py | `python scripts/transcript_diff.py ENGINE_A.txt ENGINE_B.json` | stdlib (B accepts whisper JSON / segments list / plain text) |
| clip_retranscribe.py | `python scripts/clip_retranscribe.py INPUT.mp4 OFFSET DUR "context prompt" [--model small]` | faster-whisper, numpy, ffmpeg |
| grab_frames.py | `python scripts/grab_frames.py SRC 18:55 1135.3 [--context 5]` | ffmpeg (MM:SS / H:MM:SS / decimal seconds; bare integers rejected) |
| make_spec.py | `python scripts/make_spec.py notes.md spec.json` | stdlib |
| build_pdf_local.py | `python scripts/build_pdf_local.py spec.json notes.pdf` | reportlab |
| md2html.py | `python scripts/md2html.py notes.md notes.html` | stdlib |
| qa_render.py | `python scripts/qa_render.py notes.pdf page- [--dpi 150]` | pypdfium2, pillow |

## Split archives (only when your bridge needs it)
Messaging bridges cap attachment size — the Telegram Bot API, for example, limits a bot to downloading files up to 20 MB, so large recordings are commonly re-sent as ordered chunks (`name.z01 … name.zNN` + `name.zip`). Concatenate the parts in order; `SKILL.md` step 1 covers verification against the archive's own directory record (volume count, CRC, byte size). If your setup accepts the full recording directly — desktop upload, shared filesystem, cloud drive link — skip splitting entirely.

## Optional companion skills
The pipeline is self-contained; nothing else is required. The two skills some installations add (split-archive reassembly, machine-specific Whisper venv conventions) only duplicate what `SKILL.md` and this README already describe.

## Privacy notes
This pack is scrubbed for sharing: no user names, no lesson content, no machine-specific paths. All hardcoded paths were replaced with command-line arguments. The bundled example uses fictional content and is labeled as such. Your own lesson recordings, transcripts and notes stay on your machine and are never part of the skill.

## License
MIT — see `LICENSE`.
