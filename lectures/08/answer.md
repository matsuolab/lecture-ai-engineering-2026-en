# Lecture 08 answers

## Exercise

<!-- Leave incomplete steps blank. -->

- STEP 1–3 decisions (pass / fail):
- Why STEP 2 failed, based on the runs and traces:
- Notes or questions:

## Homework

<!-- Complete one level. -->

- Level (Basic / Implementation / Advanced): Basic
- What you did: Kept the code unchanged and ran the gate with `AIE_MODEL=gemini-3.1-flash-lite uv run --with mlflow==3.18.0 python -m app.gate --repeat 3 --name backup-model` (9 questions). Stage 0 passed (30 tests) and reported only "Model" as changed. In MLflow, I compared this run with my STEP 1 baseline run (gemini-3.5-flash-lite). All other parameters were identical (instructions_sha 28311a20723b, index_sha 330f1c05596a, eval_set_sha 842df824d9ab, embedding_model gemini-embedding-001, rag_top_k=5, git_commit 4dcfece, git_dirty=False).
- Results:

  | Metric | Baseline (gemini-3.5-flash-lite, 3 questions) | Fallback (gemini-3.1-flash-lite, 9 questions) |
  |---|---|---|
  | model_version | gemini-3.5-flash-lite | gemini-3.1-flash-lite |
  | pass_rate | 1.0 | 0.667 (std 0 across rounds) |
  | citation_rate / expected_lecture_rate | 1.0 / 1.0 | 0.667 / 0.667 |
  | latency mean / median / max (s) | 15.35 / 11.65 / 24.98 | 2.13 / 2.11 / 2.75 |
  | requests_per_question / searches_per_question | 2.33 / 1.33 | 2.00 / 1.00 |
  | input_tokens (total → per question) | 9,828 → ~3,276 | 20,275 → ~2,253 |
  | output_tokens (total → per question) | 742 → ~247 | 1,968 → ~219 |
  | cost_usd (total → per question) | 0.005 → ~0.0017 | 0.008 → ~0.0009 |

  The gate exited with code 1: 3 of 9 cases failed (lec03-loop in round 1, lec02-lora in rounds 2 and 3). Every failure was a citation failure: search ran without errors, but the model wrote "Lecture 02 (page 52)" or only "Lecture 02" instead of the provided citation label (e.g. `Lecture 2 · PDF p.52`), so the citation and expected-lecture rules both failed.

  Decision: the fallback is **not suitable** as a drop-in replacement. It is about 7x faster (median 2.1 s vs 11.7 s, no long outliers) and about half the cost per question, but it fails the citation rule in 1 of 3 answers. The failing case changes between rounds, so the cause is unreliable instruction-following, not a single hard question: a regression the quality gate must block. It could be reconsidered with a stricter citation instruction or a post-processing step that appends the retrieved citation label, followed by another `--repeat 3` gate run.
- Notes or questions: Totals must be normalized per question because the runs have different sizes (3 vs 9 questions). The baseline has only one round (std = NaN), and its mean latency is inflated by long outliers (max 24.98 s) and extra requests/searches per question. A fairer comparison would also run the baseline with `--repeat 3`.
