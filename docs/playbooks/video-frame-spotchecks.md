# Playbook: video frame spot-checks

> **Provenance:** distilled by the lesson-notes assistant from a production
> 65-minute online violin lesson (dual-engine pipeline, 202 fusion blocks),
> Dec 2026. Adopted into this pack via OpenSpec change
> `screen-aware-frames`.
> **Status:** situational procedure, not a contract. Normative rules live in
> `SKILL.md` step 5 and the living `frame-analysis` spec. Details marked
> *observed in source* reflect the originating setup — verify them against
> your own recording; a rule never inherits force from this document alone.
> **Scope:** applies only when the recording has a video track; audio-only
> sources skip the frame channel entirely and state their analysis mode in
> the notes (SKILL.md step 5, audio-only clause).

---

# Brief for agents: using video frames in the lesson-notes pipeline

**Audience:** an AI agent executing the violin lesson-notes procedure (any harness).
**Scope:** how and when to consult video frames from the lesson recording to improve transcript adjudication and note accuracy. This complements — never replaces — the audio pipeline (dual-engine transcription + fusion + targeted clip re-transcription).

## 1. Mental model

The recording is a video call: the student occupies the main tile; the teacher appears in a small picture-in-picture (PiP) inset. There is **no speaker diarisation** — the audio is one mixed channel.

- Audio (two ASR engines + fusion) answers **what was said**.
- A video frame at the right timestamp answers **who said it** and **what physical action or object was being referenced**.
- Nothing on video answers **score content** — see §4 prohibitions.

Frames are a *targeted tie-breaker channel*: a handful of stills pulled at the timestamps of specific open questions, inspected with a vision model, and logged. They are not a transcription source, not a summary input, and not a way to "watch the lesson".

## 2. When to pull a frame (triggers)

Pull a frame when one of these is open after the text-level pipeline (fusion diff + targeted clip re-transcription) has run:

1. **Speaker attribution of a quoted passage.** The fused text suggests the teacher said something, but the dialogue turn is ambiguous. Frames show who was talking: mouth open/closed per tile, and whether the student was mid-play (bow on string).
2. **Object/action claims.** The teacher refers to a physical thing — a grip, hand frame, bow hold, "your right hand here". A frame corroborates or weakens the reading of the surrounding sentence.
3. **Engines agree but the sentence is physically implausible.** A still is a cheap reality check against a shared ASR mis-hear.
4. **Deictic references in homework.** "do this one", "like that" — a frame near the timestamp identifies what was demonstrated.

Do **not** pull frames to settle wording, negations, numbers, or proper nouns — that is the clip re-transcription channel's job (audio question, audio answer).

## 3. Procedure

1. **Keep the video file.** Extract audio to WAV for transcription as usual, but retain the source `.mp4` — the frame channel requires it.
2. **Choose timestamps from the adjudication list.** For a question at `18:55`, plan a frame at/near it plus, where cheap, one or two context frames a few seconds away (the moment of speaking may drift ± a few seconds from the transcript timestamp). **Never convert timestamps by hand** — paste them in whatever form they appear upstream.
3. **Extract single scaled frames** with the pack's wrapper:

   ```
   python scripts/grab_frames.py "lesson.mp4" 18:55 47:20 --context 5
   ```

   - Timestamps are accepted **verbatim from upstream formats**: `MM:SS` / `HH:MM:SS` (the `[MM:SS]` transcript trail) or decimal seconds (`1135.3`, engine B's JSON `start` form). The script converts; frames are named by the rounded seconds (`f1135.jpg`, self-documenting trail) and listed in a `frames.tsv` manifest.
   - **Bare integer seconds are refused** (`1135` → error): a colon-dropped `11:35` is indistinguishable from `1135`, and a silently wrong frame is worse than a loud failure. Malformed tokens fail before any ffmpeg runs, with the accepted forms named — read the message and re-paste.
   - `--context 5` adds ±5 s neighbours in the same call.
   - Raw ffmpeg reference (the reason the wrapper exists): `ffmpeg -ss 1135 -i "lesson.mp4" -frames:v 1 -vf scale=960:-1 f1135.jpg` — raw `-ss` accepts only numeric seconds and fails mid-run on `MM:SS` strings, which is precisely the trap the wrapper turns into a fast, instructive error.
4. **Inspect with a vision model, one frame per call, serially.** Parallel vision calls time out; keep prompts bounded and observable-only:
   - State the layout first — *observed in source:* "student = large main tile; teacher = small PiP inset"; derive the layout from the frames, never assume it for a different source.
   - Ask only machine-checkable questions: *Which tile shows an open mouth / who appears to be speaking? Is the student's bow on the string / is she playing? Is her right hand raised off the bow?*
   - Explicitly forbid the rest: *Do not read sheet music, note names, or text; if something is not clearly visible, answer "inconclusive".*
   - Ask for a one-line answer per question; no interpretation of what the lesson is about.
5. **Log the result** in the adjudication audit file (see §5). A frame check always ends in one of: corroborates, weakens, or inconclusive.

## 4. Prohibitions (hard rules)

- **Never read score content, piece names, note names, measure numbers, or fingerings from lesson-cam frames.** Camera angle and resolution do not support it, and a vision model will happily confabulate plausible music notation. Measure references and note letters are treated as **not verifiable from video**, full stop.
- Never use frames to "recover" inaudible words. Frames change the *confidence* of an existing audio-grounded reading; they never create content that the audio did not say.
- Never claim in the notes something a frame did not clearly show. If the check was inconclusive, the item stays flagged/`UNVERIFIED` — an inconclusive frame check is a legitimate, logged outcome, not a failure.
- Do not attribute motive or pedagogy from a frame; describe only the observable (open mouth, raised hand, bow position).
- *Amendment adopted with `screen-aware-frames` (design D4):* on **screen recordings**, clearly legible lesson-software UI state text (metronome tempo, sync mode) is admissible — quoted verbatim, frame-timestamped, reduced confidence. Interface state only; never score regions, small chat text, or piece identifiers from score imagery.

## 5. Audit-trail format

Every frame consulted appears in the adjudication file beside the notes, e.g.:

```
- Frames (960 px): 18:55, 22:05, 34:05 (+ context 44:10, 63:40) —
  vision: during quoted teacher passages the student is playing or
  has her mouth closed while the teacher speaks/gestures; the 22:05
  frame corroborates the grip discussion (right hand raised off the
  bow, fingers splayed).
- Per recipe: frames used only for attribution/action claims; no
  score content or piece names read from frames.
```

and per-row effects are recorded against the disputed item, e.g.

| t (transcript) | text | decision | note |
|---|---|---|---|
| 34:01 | "…can you send me a picture of yours…" | A (low conf) | frame at 34:05: teacher talking, student playing — supports speaker A |
| 18:48 | room-size exchange | flagged | attribution uncertain **after** frame check; left unresolved |

The second row is the pattern to preserve: when the frame does not settle it, say so and leave the flag in place.

## 6. How frame results feed the notes

- Attribution decisions backed by frames are used silently in the notes (quotes get speaker and timestamp), but the **Transcript quality notes** section lists which timestamps were video-corroborated and states explicitly that score content cannot be recovered from frames.
- Every claim in the notes still carries its recording timestamp; the frame check is evidence *about* the claim, recorded in the adjudication file, not extra prose in the notes.

## 7. Cost and limits

- A typical 60–70-minute lesson needs roughly 3–6 frames: one per open attribution/action question, plus occasional context frames. This is minutes of work, not a bottleneck.
- Vision is serial-only in this pipeline (parallel calls time out); keep each call to a single frame and a bounded question list.
- Frames cannot recover: audio content, anything said off-camera, score text, or small on-screen text. They reliably recover: who is speaking (mouth/play state), gross hand/bow posture, and who is holding what.

## 8. One-paragraph summary

Treat video frames as a narrow, logged tie-breaker: pull a scaled still at the exact timestamp of an open attribution or physical-action question, ask the vision model only observable, layout-anchored questions ("which tile has an open mouth; is the bow on the string"), record corroborate/weaken/inconclusive in the adjudication trail, and never, under any circumstance, read music or text from the frame. Audio decides what was said; frames decide who said it and what they were doing; unresolved stays flagged.
