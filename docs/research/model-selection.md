# Model selection research — equal-weight quality vs dollars-per-task

Research document for the music-lesson-notes-skill pack · snapshots verified 3 December 2026 · figures are dated leaderboard reads, not constants.

## Reference baseline

This skill was developed and run in production (four real lessons, Nov–Dec 2026) with the reasoning model **Qwen3.8 Flash Next — Unsloth UD-Q4_K_XL quantization**, served locally. That quantized build is the quality bar: alternatives qualify by producing the same or equivalent lesson notes at lower cost. A hosted model from the same family is the closest hosted analogue; quantization can differ marginally from the hosted build, so treat the hosted row as approximate parity.

## Selection rule

1. **Two quality axes, equal weight:** non-hallucination (grounded faithfulness) and logic/reasoning.
2. **Cost metric: dollars per completed lesson task**, not headline token rates — a cheaper rate card on a model that needs more passes or more tokens is not cheaper.
3. Prefer the cheapest model that is **comparable or better** on both axes; only pay above that floor for evidence of a real advantage.

## Task metering

One standard task = 65-minute lesson recording → drafted notes → dual-engine adjudication → finalized notes. Metered from the production run's real intermediate files:

| Pass | Input | Output |
|---|---|---|
| Drafting (skill + prior notes + both transcripts) | ≈ 24k | ≈ 5k |
| Adjudication (disagreement worksheet) | ≈ 11k | ≈ 2k |
| Revision (transcript + worksheet + draft) | ≈ 46k | ≈ 5k |
| **Total (standard tier)** | **≈ 81k** | **≈ 12k** |

Prompt caching and Batch (−50%) cut every dollar figure further; repeated prefixes (skill, transcript) cache well.

## Benchmarks used

- **Vectara HHEM** — grounded summarization hallucination rate over 7,700+ enterprise articles; lower is better. Closest published analogue to this task (faithful extraction from a supplied document). Caveats: low answer-rates flatter a model; verbatim copying would score perfectly (which is close to what lesson notes should do).
- **FACTS Benchmark Suite** (Google DeepMind, Kaggle) — four-slice factuality (grounding / parametric / search / multimodal); higher is better.
- **GPQA-Diamond** — graduate-level scientific reasoning; **Epoch AI independent runs preferred** over vendor numbers, OpenRouter leaderboard as cross-check.
- **AA-Omniscience v1.1** — closed-book factual recall + calibration; used as a *sanity flag only*, excluded from the weighted axes (see addendum below): knowledge boards and grounded boards proved essentially uncorrelated (Spearman −0.14 across models on both boards), and abstention dominates the rate (a model that declines every hard question scores 0%).
- **AA-LCR v1.1** (Artificial Analysis Long Context Reasoning) — multi-hop reasoning over supplied 10k–100k-token documents; the closest published proxy to the adjudication/revision passes. Used as a **long-context gate, not a ranker** (see addendum 2).
- **MLCR-AA** (Artificial Analysis × Wisedocs) — cited multi-document synthesis over 25k–64k-token fragmented records; pass = complete + zero claims contradicting the source. Our primary *grounded non-hallucination* board (closest published analogue to the whole notes task); reference row 20.6/54.4/28.9. Caveats: medical domain, 60 questions × 3 runs, accuracy↔completeness trade-off.
- **AA-run GPQA Diamond** — logic axis on the AA field (reference 92.3); for newest closed-lab builds use Epoch AI / OpenRouter rows as AA lacks fresh GPQA entries for them.
- Real-world corroboration: an independent multi-model trial suite (220+ trials, strict machine-parseable output requirements) used as behavioral evidence, especially for JSON discipline which the pack depends on.

**Effort/thinking rule — REVISED by the MLCR ladder data (see Addendum 4).** The earlier caveat ("heavy reasoning amplifies grounded hallucination 2–3×") came from secondary surveys of *short-summarization* faithfulness — a construct that punishes added claims. On the workload-shaped board it reverses: across 15 MLCR-scored models with ≥3 effort levels, 9 improve pass at higher effort (Haiku low→max +22.8, Qwen3.8-27B +15.0, GPT-6.1 Sol +11.6, GPT-6 Sol +8.3, Terra +7.2, Luna +7.2 with accuracy +13.9), the anti-contradiction accuracy component rises nearly everywhere, and Omniscience/AA-LCR ladders agree in direction. The sole regressor is Gemini 3.8 Flash (15.6→12.8→10.6 — effort monotonically hurts it). Mechanism: effort amplifies output volume; short-summarization scoring punishes that, synthesis scoring (ours) rewards completeness — the sign flips with the construct. The operational split survives on **economics, not safety**: drafting ≈2/3 of pipeline tokens stays no/low thinking; the marginal thinking goes where the zero-contradiction verdict is made — adjudication at medium; on cheap tiers (Haiku, Qwen-27B class) **max effort at adjudication pays for itself**. Gemini: thinking off. Flag-don't-guess applies at every effort level.

## The matrix (Dec 2026, dated snapshots)

| Model | Vectara ↓ | FACTS ↑ | GPQA-D ↑ | $ / lesson | Verdict under equal weights |
|---|---|---|---|---|---|
| **DeepSeek V4.1 Flash** | **4.2%** | – | **89.8 ±1.7** | **$0.007** | **Winner:** better grounded than baseline tier, logic −2 pt (comparable), ~40× cheaper |
| Qwen3.8 Flash (hosted twin of baseline) | – | – | 92.3 (OR) | $0.018 | Logic ≥ baseline; no grounded row yet |
| GPT-6 Luna | – | 64.8 | – | $0.014 | Decent FACTS; one slip on a hard logic trial — drafting material |
| Claude Haiku 5.5 | – | **47.3** | 89.6 ±2.0 | $0.014 | Logic comparable, FACTS weak — draft only |
| GPT-5.4 nano | 3.1% | – | 78.5 ±2.4 | $0.031 | Grounded star; logic falls out under equal weights |
| Claude Sonnet 5.5 | – (unscored) | – | beats GPT-6 Sol on every shared launch benchmark | $0.28 | Claude pick: half of Opus, strict-JSON clean in trials |
| GPT-6 Sol | 6.5% | – | 91.9 (OR) / 94.3 (Epoch max) | $0.28 | Balanced baseline-class reference |
| Gemini 3.8 Flash | – | 71.2 | – | ≈ $0.18 (intro) | Solid FACTS; price doubles 2027-01-01 |
| Gemini 3.1 Pro | 10.4% | 69.1 | 94.3 (launch) | $0.31 | Strong logic; grounded worse than baseline |
| Claude Opus 5.5 | 9.9% | 66.5 | – | $0.56 | Worse grounded than baseline at 2× Sonnet; strict-JSON format failures in trials |
| Gemini 4 Argon | **12.1%** | 72.4 | **96.5** (OR leader) | $0.56 | Logic king, worst grounded of shortlist; price doubled 2026-12-01 |

Not recommended: the absolute Vectara leader (an enterprise Ant Group model) has no self-serve API.

## Consequences of equal weighting

- **Cheapest tier wins.** The DeepSeek-class flash model beats the flagship baseline on grounded faithfulness while landing within ~2 points on independently-measured logic, at $0.007/lesson (~$0.003 batched); the trial suite corroborates (all trials passed at ~$0.016/task on its own unit).
- **A grounded-board leader was demoted**: 3.1% hallucination with a 78.5 GPQA no longer qualifies once both axes weigh the same. Single-axis selection would have kept it — this is the concrete cost of optimizing one metric.
- **Mid-tier flagships buy little here**: $0.28+ buys better open-book logic but no better grounded score than the cheap tier for this task.
- **Family guidance:** Anthropic = Sonnet-class (half of Opus, better JSON); Google = 3.8-Flash-class (watch the Jan 2027 price step; the provider reroutes older 2.5 model names to newer models at new prices — check the live catalog before scripting); OpenAI = Luna-class drafting / Sol-class adjudication; DeepSeek/Qwen = the value floor.
- **In-app subscriptions** bill marginal cost ≈ $0 — inside an app, choose on the two quality axes alone.

## Addendum — AA-Omniscience v1.1 read (3 Dec 2026): what it tests, why it stays off the weighted axes

**What the benchmark measures.** 3,000 questions (v1 had 6,000; v1.1 removed saturated items, so scores are not comparable to the older paper's figures) across 6 domains / 42 economically relevant topics, generated from authoritative academic and industry sources. It is a **closed-book knowledge test**: the model answers from parametric memory, with no source document supplied. Metrics: Net Score index (−100…100; rewards correct, penalizes confident-wrong, no penalty for abstaining), Accuracy, Attempt Rate, and Hallucination Rate = **share of *attempted* answers that are confidently wrong**.

**Why it is off-axis for this pipeline.** Our task is grounded transformation end to end: adjudicate between two ASR transcripts of one recording and write notes constrained to that supplied text. The model is never quizzed on world knowledge without context — every fact it must handle arrives in the input. The failure mode we defend against is unfaithfulness to *supplied evidence*, which is exactly the Vectara/FACTS-grounding construct, not closed-book recall. Two structural confounds: (1) the hallucination rate is largely an **answer-style artifact** — the HR leaderboard is topped by abstainers (best ~4–8% at 56–64% attempt rate) and bottomed by attempters (97% attempt → 89% HR); (2) the decisive sanity check: this pack's own production reference, Qwen3.8 Flash Next, scores index −12.2 / HR 46.8% on the board while reliably producing good lesson notes — a board that fails the reference build on a workload it demonstrably handles is measuring a different workload.

**Dated read of the kit's shortlist (v1.1, 3 Dec 2026; index / HR / attempt):**

| Model (effort) | Index | HR% | Att% |
|---|---|---|---|
| Gemini 4 Hydrogen (xhigh) | 46.3 | 8.5 | 56.0 |
| Gemini 4 Carbon (high) | 53.5 | 11.4 | 64.3 |
| Claude Sonnet 5.5 (max) | 30.5 | 43.3 | 76.3 |
| Claude Opus 5.5 (max) | 48.1 | 50.3 | 86.7 |
| Claude Haiku 5.5 (max) | 12.3 | 34.2 | 60.0 |
| GPT-6.2 Sol (max) | 40.4 | 55.4 | 85.4 |
| GPT-6.1 Terra (max / low / non-reasoning) | 29.6 / 22.9 / −5.0 | 34.5 / 41.6 / 77.1 | 68.4 / 70.3 / 88.6 |
| **GPT-6 Luna (max / med / low)** | **−8.3 / −13.6 / −18.1** | **79.3 / 85.3 / 84.8** | 90.4 / 93.8 / 93.3 |
| **DeepSeek V4.1 Flash 1017 (max)** | 0.9 | 64.1 | 82.5 |
| **Qwen3.8-Flash-Next (baseline)** | −12.2 | 46.8 | 61.3 |
| Tencent Hy4 (board floor) | 5.4 | 89.1 | 97.2 |

Board best: Claude Fable 5.2 (max) index 66.8 / HR 59.3 at 94.8 attempt — i.e. the index leader *also* hallucinates on most attempts, because it answers almost everything; the balanced index is the only defensible read of this board.

**Genuinely transferable sliver.** Closed-book confabulation predicts the risk of a model *confidently "correcting" a garbled proper noun* (piece names, bowing terms) toward a wrong real-world term. That is why the SKILL rule is "flag garbled proper nouns, never assert them" plus clip re-transcription — the pipeline stays safe on high-confabulation models, but the rule must not be relaxed on models that score well here. Also note Terra non-reasoning (77.1) vs Terra low (41.6): deliberation *helps* closed-book calibration here — the opposite sign of the grounded reasoning-tax above, further evidence the two boards are uncorrelated constructs.

**Decision:** recommendations unchanged; Luna-class stays a *grounded drafting* pick justified by FACTS/cost, not a knowledge-retrieval pick. Re-verify before re-quoting.

## Addendum 2 — AA-LCR v1.1 read (3 Dec 2026): the relevant one, as a gate not a ranker

**What it measures.** 100 questions over real long-form documents of 10k–100k tokens (academic papers, financials, government consultations, legal documents, industry reports): each answer demands multi-step synthesis of information dispersed across the document. Unlike Omniscience, everything needed is *supplied in context* — grounded correctness under long context.

**Why it maps onto this pipeline.** The drafting pass feeds ≈24k tokens and the revision pass ≈46k — squarely inside the LCR band — and the adjudication task is exactly LCR's construct: hold two long transcripts plus a disagreement worksheet in mind and reconcile dispersed passages. It tests the failure mode the other boards miss: **losing track at length**. Two hard caveats: (1) n=100 → one question = one point; at p≈0.83 the 95% CI is roughly ±7 pt, so LCR **cannot rank the top cluster** — our shortlist spans 79.7–84.7%, entirely inside the noise band — it can only veto clearly weak models; (2) the corpus is polished documents, not noisy multi-speaker ASR dialogue, and scoring is correctness, not faithfulness — Vectara/FACTS remain the anti-fabrication axes.

**Dated field read (597 scored models, 3 Dec 2026; $/lesson = our metered 81k in / 12k out):**

| Row | Score | Rank | $/task | $/lesson |
|---|---|---|---|---|
| Kimi K3 (max) — deprecated | 88.7% | 1 | $0.309 | $0.423 |
| Kimi K3.1 Pro (OW) | 86.3% | 3 | $0.214 | $0.282 |
| MiMo-V2.6-Pro (OW) | 86.3% | 4 | $0.047 | $0.046 |
| Claude Opus 5.5 (max) | 84.7% | 6 | $0.677 | $0.564 |
| **GPT-6 Luna (max)** | **83.3%** | **26** | **$0.010** | **$0.014** |
| Claude Sonnet 5.5 (max) | 82.7% | 41 | $0.339 | $0.282 |
| Claude Haiku 5.5 (max) | 82.7% | 44 | $0.019 | $0.014 |
| **DeepSeek V4.1 Flash 1017 (max, OW)** | **82.7%** | **45** | **$0.033** | **$0.039** |
| Gemini 3.8 Flash (high) — deprecated name | 81.3% | 65 | $0.099 | $0.106 |
| **Qwen3.8-Flash-Next (baseline, OW)** | **79.7%** | **107** | $0.018 | $0.018 |

**The Luna reversal, completed.** Worst class on closed-book Omniscience (index −8.3, HR 79%) yet #26 here at the cheapest good price — same story as Gemini on the opposite axis: boards measure disjoint constructs, so a model must be judged on the board whose construct matches the workload. For *this* pipeline (grounded long-context work), Luna's board is the right board and it clears comfortably; Omniscience tells us almost nothing we act on.

**Effort ladder (paired on the same 100 questions, so more reliable than cross-model deltas):** Luna max 83.3 → high 79.3 → medium 78.3 → low 74.0 — long-context adjudication genuinely consumes thinking budget on Luna-class models; Terra stays 80.7–82.7 across efforts. Supports the standing rule: cheap/no thinking for drafting, real effort reserved for adjudication.

**Watch-list (this board only — no grounded/logic rows yet, NOT promoted to brief picks):** MiMo-V2.6-Pro (#4, OW, $0.046/lesson), Inkling 2 Small (#10, OW, $0.036), Solar Mini 4 ($0.013), Agnes 2.5 Pro Theta (#5 score at $0.012 — obscure provider, treat with suspicion), Ling 3.1 Flash 1019. Revisit when Vectara/GPQA-class rows appear.

**Decision:** recommendations unchanged and now corroborated on a workload-shaped axis; the DeepSeek value pick and Luna drafting pick both clear the long-context gate. Re-verify before re-quoting.

## Addendum 3 — cheapest per harness/provider vs the reference (AA-LCR field, 597 models, 3 Dec 2026)

Reference row: **Qwen3.8-Flash-Next — LCR 79.7%, $0.018/lesson**. Gate = LCR ≥ reference (remember ±7 pt noise: deltas inside ~±4 pt are *comparable*, not *better*). $/lesson = our metered 81k in / 12k out at AA's listed price card.

| Harness / family | Actually cheapest | Verdict vs reference | Cheapest that does NOT underperform |
|---|---|---|---|
| OpenAI | gpt-oss-20b 34.7% @ $0.007 | collapses (−45) | **GPT-6 Luna (max) 83.3% @ $0.014** — beats ref and its own twin's price |
| Anthropic | **Haiku 5.5 (max) 82.7% @ $0.014** | clears LCR, but FACTS 47.3 keeps it draft-only (addendum-ground rule) | Haiku for drafting; Sonnet 5.5 82.7% @ $0.282 for adjudication |
| Google | Gemma 4 31B 69.7% @ ~$0 | collapses (−10) | nothing clear until 3.1 Pro Preview 82% @ $0.306; 3.5 Flash-Lite 76% @ $0.054 is comparable-band, not better |
| DeepSeek | **V4.1 Flash 1017 (max) 82.7% @ $0.039** | clears (2.2× ref price, cheapest non-ref clear) | itself |
| Alibaba / Qwen | Qwen3.5 9B 70.0% @ $0.013 | underperforms (−10) | **the reference itself is the family value point**; next is Qwen3.8 27B 82% @ $0.076 |
| xAI | Grok 4.7 (low) 80.0% @ $0.234 | clears barely, 13× ref price | not competitive here |
| Xiaomi | MiMo-V2.6-Flash 74.3% @ $0.015 | −5.4, comparable-band | MiMo-V2.6-Pro 86.3% @ $0.046 (best $/quality on the whole field) |

**Families with no clearing model at any price:** Mistral (best 69.3%), Amazon Nova (64.7%), Cohere (52.7%), IBM Granite (45%), Microsoft Phi (15.3%). Rows scoring exactly 0.0% (Reka Flash 3, Sarvam 105B) are harness/parse failures, not true zeros — do not quote them as measured.

**OpenRouter-side standouts at reference-class or better, pending grounded/logic rows (watch-list, not picks):** K2 Horizon 375B A23B 80.0% at $0.00 listed; GLM-5.3-Flash (max) 80.0% @ $0.018 (exact ref parity in price and score, open weights); Inkling 2 Small 83.3% @ $0.036; Ling 3.1 Flash 1019 82.3% @ $0.035; MiniMax-M3 83.0% @ $0.039. Agnes 2.5 Pro Theta 84.7% @ $0.012 and Solar Mini 4 83.3% @ $0.013 lead the price/quality frontier but come from obscure providers — treat their scores with suspicion until independently reproduced.

**Net:** the brief's harness picks are each their harness's cheapest non-underperforming option except Google, where no cheap model clearly beats the reference — Gemini 3.8 Flash-class stays recommended on its FACTS 71.2 row with this caveat attached. *(Superseded by addendum 4 for the Google route.)*

## Addendum 4 — the AA benchmark map for our two weighted axes (MLCR-AA + GPQA), 3 Dec 2026

Scanned every evaluation Artificial Analysis runs, keeping only boards where the reference build (Qwen3.8-Flash-Next) is itself a tested model. Result: AA covers both weighted axes, and one board is the single most workload-faithful public benchmark found to date.

**Non-hallucination axis → MLCR-AA (Medical Long Context Reasoning, from Wisedocs).** [Page](https://artificialanalysis.ai/evaluations/mlcr-aa). 25k–64k-token *fragmented* synthetic medical records; the model reconstructs chronology/causality and answers in cited paragraphs; a 3-LLM-judge panel checks against expert ground truth **and the source record**; headline = pass rate, where a pass means *complete with no claim that contradicts the record*. Private held-out, two hardest tiers, 60 questions × 3 runs. Why it's our axis: cited synthesis over messy long records with zero-contradiction scoring is the lesson-notes construct almost point-for-point — it tests precisely the fabrication-into-a-source-text failure Vectara (short clean articles) and Omniscience (closed-book) cannot. Reference row: **pass 20.6 / accuracy 54.4 / completeness 28.9**. Caveats: medical domain, n=60×3 (±~7 pt), effort ladders on the board are non-monotonic (judge noise), accuracy↔completeness is a real trade-off (Terra 98.3 acc / 30.6 compl vs Anthropic high compl / low acc).

**Logic axis → AA-run GPQA Diamond (198 questions).** Reference row **92.3** — independently corroborates the hosted-twin figure already in our matrix. Coverage gap: AA's board lacks fresh GPQA rows for the newest closed-lab builds; keep Epoch AI runs / OpenRouter leaderboard as the cross-check for those.

**Excluded for no reference row:** IFBench (instruction-following generalization — would have been directly relevant to the pack's strict-format/JSON discipline, but Flash Next is unscored), HealthBench, agentic boards (Briefcase, analystAgent, tau-banking, Terminal-Bench, GDPval), and closed-knowledge boards (HLE — ref tested at 38.0 but off-axis like Omniscience).

**Shortlist on MLCR-AA (pass / acc / compl):** Sonnet 5.5 max **41.7 / 60.9 / 64.8** (board #2–3; Claude pick confirmed on the workload axis) · Haiku 5.5 max 35.0 / 58.9 / 51.7 (beats ref here despite FACTS 47.3 — mixed; stays draft-only) · Terra max 30.6 / **98.3** / 30.6 · Kimi K3.1 Pro 38.3 / 93.9 / 39.4 · **DeepSeek V4.1 Flash 1017 26.7 / 67.8 / 35.6 — beats the reference on all three dimensions**, kit winner corroborated on the most workload-faithful board found · **Luna max 26.1 / 88.9 / 27.8** — top-tier grounded accuracy (its Omniscience confabulation does not transfer to grounded work; ChatGPT pick confirmed) · Inkling 2 Small 20.6 = ref tie.

**Watch-list pruning (addendum 3 candidates vs MLCR):** MiMo-V2.6-Pro 12.8 ✗ · GLM-5.3-Flash 11.7 ✗ · K2 Horizon 12.2 ✗ · MiniMax-M3 **4.4** ✗ (with GPQA 92.9 — a textbook demonstration that reasoning scores do not imply faithfulness) · Terra 30.6 ✓ · Kimi K3.1 Pro 38.3 ✓ (price premium).

**Google route verdict, final:** every tested Google mid/cheap row sits under the reference on MLCR — Gemini 3.8 Flash 10.6–12.8, 3.5 Flash-Lite 10.6, Gemini 4 Argon (high) 13.9. Full audit of all 11 Google models with MLCR rows (every generation and effort, incl. 3.1 Pro Preview, 2.5 Pro, all 3.x Flash): the best Google pass anywhere is **15.6 vs the reference's 20.6** — so no Google model on any routing (OpenRouter included, since routes map to these same models) clears the no-underperform bar as of 3 Dec 2026. Re-check when successors are added. Under the standing rule, the Gemini/OpenRouter-Google route is demoted to *stack-locked use only, with heightened output verification*; it does not satisfy the non-hallucination axis for this workload even though its FACTS row looked fine — further proof grounded boards disagree with each other and the workload must decide which one counts.

## Sources (read 3 Dec 2026)

- Vectara hallucination leaderboard — github.com/vectara/hallucination-leaderboard (board updates tracked via suprmind.ai/hub/ai-hallucination-rates-and-benchmarks/)
- FACTS Benchmark Suite — kaggle.com/benchmarks/google/facts · deepmind.google/blog/facts-grounding
- GPQA-Diamond independent runs — ai.info/tracker/benchmarks/gpqa-diamond (Epoch AI data) · openrouter.ai/benchmarks/gpqa-diamond
- AA-Omniscience methodology + caveats — artificialanalysis.ai/evaluations/omniscience · artificialanalysis.ai/methodology/intelligence-benchmarking#aa-omniscience · arxiv.org/abs/2511.13029 (v1 paper; v1.1 dataset artificialanalysis.ai/datasets/aa-omniscience) · testmuai.com/learning-hub/ai-hallucination-rate · axis-intelligence.com/ai-hallucination-statistics (cross-board correlation)
- AA-LCR methodology + full field data — artificialanalysis.ai/evaluations/artificial-analysis-long-context-reasoning · artificialanalysis.ai/methodology/intelligence-benchmarking#aa-lcr · dataset artificialanalysis.ai/datasets/aa-lcr
- Pricing sheets — benchlm.ai (Anthropic/OpenAI/Google API pricing pages), morphllm.com/bearly.ai Gemini trackers, openrouter.ai model pages and provider analyses
- Trial-suite behavioral data — kingy.ai (DeepSeek V4.1 Flash vs frontier; Sonnet 5.5 specs/benchmarks reviews)
- Reasoning-tax survey — codingfleet.com/blog/ai-model-hallucination-rates-2026

All leaderboard rows are point-in-time; re-verify before quoting. Nothing here is a substitute for running your own A/B on your corpus.
