# Dual-engine fusion research — the accuracy backbone of this pack

Research document for the music-lesson-notes-skill pack · production data from a 65:24 real violin lesson · figures are dated observations, not constants.

## Why two engines are essential, not optional

A single ASR pass **silently fabricates**: it emits fluent text with no visible confidence, and the errors that matter most — dropped negations, wrong numbers, mangled proper nouns — look exactly like correct transcription inside one transcript. You cannot audit what you cannot see.

Two independent engines over the same audio turn invisible risk into a **bounded, enumerated review queue**: every place the engines disagree is a known-doubtful span, and the agreement rate becomes a measurable quality statistic for each lesson. In production, a single-engine transcript and the fused transcript of the same recording differ exactly where it hurts: negations ("can" vs "can't"), numbers, teacher names in the repertoire, and instructions that one engine swallowed whole.

Cost of the second pass: on the production run, the counter-check engine decoded 65:24 of audio in ~144 s on a CPU (int8 small model); the primary engine decoded the same audio in ~24 s (~165× real time). Seconds of compute and a few thousand review tokens — cents even on a budget model — buy the only hallucination gate this pipeline has. **Treat the dual-engine pass as essential for best results; single-engine runs are degraded mode and should say so in the notes.**

## Production evidence (Dec 2026 run)

- Two independent engines over one 65:24 lesson; Engine A = open-source small ASR with a domain `initial_prompt`; Engine B = fast specialized ASR with a 20-term domain hotword list (bowing/technique vocabulary) at moderate hotword weight.
- Content-token agreement **89.3%** (5,838 vs 5,905 tokens — note how close token counts are while ~11% of content disagrees).
- **429 raw disagreement blocks**, filtered by a mechanical gate (trivial inflections, phatic residue, spelling variants) to **204 adjudication blocks** ≈ 3.1 per minute of lesson.
- Every adjudication that changed the output was logged with timestamp, both readings, the choice, and the reason (audit trail file beside the notes).
- The shipped `transcript_diff.py` re-run against this run's outputs reproduces these statistics exactly (regression test).

## The fusion gate — how the comparison works

1. **Normalize to content tokens**: lowercase, strip punctuation, keep word sequence with timestamps. Comparing surface text would drown the queue in punctuation noise.
2. **Exact-string diff, not time windows**: time-window comparison pairs up segments that are not actually about the same words; block-level string alignment produces reviewable pairs.
3. **Output** a block list `{timestamp, engineA_text, engineB_text}` — the review queue — plus the agreement rate for the quality-notes section.

## Adjudication rules (learned the practical way)

1. **Dropout rule:** a span present in only one engine is that engine's *dropout*, not the other engine's fabrication. If the orphan span is plausible and carries content (e.g., an instruction the other engine skipped entirely), keep it at marked-down confidence — do not delete information because one engine was deaf to it.
2. **Resolution bias must be declared, per category.** Production bias: domain vocabulary → the engine carrying the domain prompt/hotwords; conversational completeness and punctuation → the other engine. No global "engine B is better".
3. **Never trust the diff gate alone for negations, numbers, comparisons or proper nouns.** These are the highest-damage, lowest-agreement categories: a single flipped "can/can't" inverts a homework item. They go to targeted clip re-transcription (`clip_retranscribe.py`: 30–60 s clip re-decoded with a hand-written context prompt stating the expected reading), with the result treated as corroboration, never as verbatim truth.
4. **Merged readings are legitimate.** When both engines cover the same span and each holds half the sense (A's verb + B's noun), a merged reading is a first-class outcome — record it as merged in the audit trail.
5. **Proper-noun garble families → blank + flag, never assert.** When every engine renders a teacher's name/workshop differently ("wolf-…" family, "…jo" family), the honest output is a flagged blank asking the student to confirm. Confidently guessing a name is the single worst failure mode of this document type.
6. **Video frames settle actions, speaker turns and object claims — never musical content.** A frame can show who is talking or that the bow left the string; it cannot score pitch, intonation or which note was meant.
7. **Keep an audit trail.** Every choice that changes the text: time, both readings, choice, reason. It makes the notes reviewable by the student, and next lesson's adjudications start from this one's vocabulary.

## Failure-mode taxonomy (observed, sanitized)

| Category | Example garble → reading | Handling |
|---|---|---|
| Domain homophones | "violence" → violin · "chess" → chest (voice) · "annock" → octave | domain-prompt engine bias + obviousness |
| Music vocabulary | "clav/clap/claff" → clef · "wall" → waltz · "douche/doce" → dolce | clip re-transcription + context; flag if unresolved |
| Negations | "can" vs "can't" in the same span | never asserted from the gate alone; hedged in notes |
| Dropout instructions | one engine silently skips a camera/edition request | keep at reduced confidence, marked |
| Artifact tokens | "soundrr", "trr" | mechanical drop |
| Sung content | letter-name sequences both engines garble | explicitly NOT asserted — "check your score" |
| Implausible readings | "children"/"boy" where lesson context is restart | drop, log, build no claim |

## Limits and honesty

- **Agreement ≠ correctness.** Two engines erring alike (shared acoustic confusion) pass the gate unnoticed; the fusion gate reduces fabrication, it does not certify truth. High-stakes items still deserve a clip pass.
- **Hotwords cut both ways**: they lift domain vocabulary but can bias an engine toward a prompted term that was not actually said — another reason domain-vocabulary disputes get clip checks, not blind trust.
- Rates shown (89.3% agreement, ~11% review load) are one-lesson observations across four lessons; expect drift with audio quality, accents and vocabulary.

## Tooling in this pack

- `scripts/transcript_diff.py` — engine-agnostic gate: accepts segment JSON or `[MM:SS]` text from any two engines; emits agreement + filtered block queue. Regression-checked against the production run.
- `scripts/clip_retranscribe.py` — 30–60 s clip re-decode with domain context prompt; timestamps returned on the source clock.
- Workflow position: transcribe A + B → gate → worksheet → clip passes for the never-trust categories → notes with a Transcript-quality section that quotes the agreement rate and lists flagged items.
