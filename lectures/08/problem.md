# Lecture 08 exercises and homework — Record changes and enforce a quality gate

## Goals

- Record each evaluation as an MLflow run with its model, instructions, reference data, tools, evaluation set version, and results.
- Use a quality gate to catch a regression that unit tests miss.
- Compare runs and traces to explain what changed and where the failure occurred.

Work in GitHub Codespaces on your fork. Use your Lecture 01 Gemini API key. MLflow runs in Codespaces and needs no separate account.

## Quality gate and baseline

A quality gate blocks changes that fall below a standard before merge. `app/gate.py` runs the cheaper check first.

| | Stage 0 | Stage 1 |
|---|---|---|
| Operation | Run unit tests and list differences from the baseline configuration | Generate answers for three regression cases and evaluate each using code |
| LLM | No | Yes, typically two or three model responses and search per case |
| Stop when | A unit test fails | A regression case fails |

The four rules require a lecture and page citation, a `search_materials` call, a search result without an `error`, and a citation for the case’s expected lecture. The rules do not use an LLM judge or assess the answer’s meaning. For semantic evaluation see Lecture 04.

The baseline file records the starting configuration for this language and preserves the instructor’s three Japanese measurements under `japanese_reference`. Those values describe the Japanese edition. Use your own STEP 1 run to compare measurements in this language.

## Files

- [app/gate.py](../../app/gate.py) runs the gate, logs to MLflow, and is the file you edit for Implementation homework.
- [lec08_regression.jsonl](../../data/eval/lec08_regression.jsonl) holds one question each from Lectures 01–03. [lec08_gate.json](../../data/eval/lec08_gate.json) holds the evaluation-set version and rule descriptions.
- [lec08_baseline.json](../../data/eval/lec08_baseline.json) holds the configuration fingerprint and the Japanese reference measurements.
- Edit one line in [app/agent.py](../../app/agent.py) in STEP 2 and restore it in STEP 3.
- [gate.yml](gate.yml) is the optional GitHub Actions homework template.

## Exercise (30 minutes)

Allow about 23 minutes from preparation through STEP 4.

### Preparation — Create lec08 (3 minutes)

On your fork choose **Sync fork → Update branch** if offered. Run in Codespaces:

```bash
git switch main
git pull --no-rebase
git switch -c lec08
uv sync --frozen
```

Download MLflow before class. The first run can take about 40 seconds. Confirm it prints `3.18.0`.

```bash
uv run --with mlflow==3.18.0 python -c "import mlflow; print(mlflow.__version__)"
```

Commit any unfinished changes before switching branches. Use `git switch lec08` if the branch already exists. If the pull conflicts, use `git merge --abort` and start from the tag below.

#### Start from the published tag if earlier work is unfinished

```bash
git fetch -f https://github.com/matsuolab/lecture-ai-engineering-2026-en.git tag lec08-start
git switch -c lec08 lec08-start
uv sync --frozen
```

This also works if Sync fork conflicts. Keep your existing commits by leaving **Discard commits** alone.

### STEP 1 — Run the gate and record a reference run (6 minutes)

```bash
uv run --with mlflow==3.18.0 python -m app.gate
```

Illustrative output. The timings, hashes, and model results will vary.

```text
[decision] All regression cases passed.
```

In `[config]`, the 12 characters after `instructions` identify `INSTRUCTIONS` in `app/agent.py`. Even one character changes the fingerprint. The gate reports categories that differ from the starting configuration. Previous homework edits can explain differences and you can continue.

Open another terminal with **+** and start MLflow there. Return to the first terminal for subsequent commands.

```bash
uv run --with mlflow==3.18.0 mlflow server --backend-store-uri sqlite:///.cache/mlflow/mlflow.db --port 5000
```

When Uvicorn reports `127.0.0.1:5000`, use **Open in Browser** or the globe icon for port 5000 in the **Ports** tab. In experiment `lec08-gate`, open your run. Check Parameters (`model`, `model_version`, `instructions_sha`, `tools_sha`, `index_sha`, `embedding_model`, `rag_top_k`, `eval_set`, `eval_set_sha`, `judge`) and Metrics (`pass_rate`, `citation_rate`, `requests_per_question`, token totals, and average, median and maximum latency).

Open a trace and inspect the `search_materials` span. Its results contain `lecture`, `page`, and, when available, the display label `citation`.

```text
Agent.run_sync          (one agent run)
  Agent.run
    GoogleModel.request (the model asks to search)
    search_materials    (returns lecture and page)
    GoogleModel.request (the model writes the answer)
```

### STEP 2 — Cause a regression and inspect it (8 minutes)

Delete this single line from `INSTRUCTIONS` in `app/agent.py`:

```text
- Cite the `citation` provided with each evidence item when available. Otherwise, cite the lecture and page. Distinguish examples, incorrect answers, and past specifications described in the materials.
```

```bash
git diff app/agent.py
uv run pytest -q
```

The ordinary tests use a deterministic test model, so they can pass even when a live model no longer cites sources. Run the gate and inspect its exit code.

```bash
uv run --with mlflow==3.18.0 python -m app.gate --name no-citations
echo $?
```

```text
[decision] 3 regression cases failed. The gate stopped this change. (exit code 1)
```

Exit code 0 means pass and 1 means a rule or test failed. Without the instruction, citations may disappear or use another format. The result can vary by run. This gate recognizes the supplied labels and forms such as `Lecture 2 · PDF p.52`; a page number on its own is insufficient.

In MLflow compare the STEP 1 and `no-citations` runs, especially `instructions_sha` and `citation_rate`. If search still returns evidence but the answer lacks citations, the trace helps locate the issue in answer generation.

### STEP 3 — Restore the instruction and rerun (3 minutes)

```bash
git restore app/agent.py
git diff app/agent.py
```

An empty diff confirms restoration. These commands assume you began with the course version of `app/agent.py`. If you had other intentional edits, put back only the removed line instead.

```bash
uv run --with mlflow==3.18.0 python -m app.gate --name restored
```

Compare with STEP 1. On the published starter, the starting fingerprints match again. The gate should pass with valid citations; if model output varies, inspect the failed example and retry.

### STEP 4 — Submit and stop Codespaces (3 minutes)

Record your results in [answer.md](answer.md).

```text
- STEP 1 and 3 passed. STEP 2 failed the citation and expected-lecture checks. The runs differed in instructions_sha, and search still returned pages.
```

```bash
git add -A
git commit -m "Lecture 08 exercise"
git push -u origin lec08
```

Open a PR from `lec08` to `main` within your fork. Submit partial work if needed and continue on the same branch. Git ignores local MLflow runs. Stop MLflow with **Ctrl+C** in its terminal, then select **Stop Current Codespace**.

### Troubleshooting

- If a rate limit persists after automatic 30-second retries, wait around one minute and retry. For a missing key, register the Codespaces secret and restart.
- If MLflow is unavailable, include `--with mlflow==3.18.0`. If port 5000 is busy, stop your earlier server or use port 5001. If there are no runs, launch from the repository root with the SQLite URI shown above.
- If `app.gate` is missing, update `main`, switch to `lec08`, and merge `main`. For a stage 0 failure, report the failed test. For a stage 1 failure, inspect the answer excerpt and trace. Share the symptom and error text if it persists.

## Homework — Complete one level

### Basic — Evaluate the fallback model

Keep the code and change only `AIE_MODEL`. Three rounds mean nine questions.

```bash
AIE_MODEL=gemini-3.1-flash-lite uv run --with mlflow==3.18.0 python -m app.gate --repeat 3 --name backup-model
```

Confirm the changed category is Model. Compare with your STEP 1 run in MLflow. Use `pass_rate`, `citation_rate`, `latency_sec`, `latency_sec_median`, `latency_sec_max`, `requests_per_question`, `input_tokens`, `output_tokens`, and `model_version`. Long outliers affect the mean. Rate limits are per model. Decide whether the fallback is suitable and justify the decision.

### Implementation — Check that citations were retrieved

In `check_answer` in `app/gate.py`, add a rule such as `cited_pages_retrieved`. Extract the lecture and all cited pages, including lists such as `Lecture 2 · PDF p.51, p.52`. Compare them with `retrieved`, a set of (lecture, displayed page) pairs. When translated PDF numbering differs, use the primary citation’s displayed page rather than the internal canonical `page`. Register the rule’s display name in `CHECK_NAMES`. Use these examples and expect the new rule to be True for p.52 and False for p.99.

```bash
uv run python -c "from app.gate import check_answer; print(check_answer('Lecture 2 · translated PDF, p. 52', ['search_materials'], [], 2, {(2, 52)}))"
uv run python -c "from app.gate import check_answer; print(check_answer('Lecture 2 · translated PDF, p. 99', ['search_materials'], [], 2, {(2, 52)}))"
```

```bash
uv run --with mlflow==3.18.0 python -m app.gate --name new-rule
```

Confirm the full gate still passes. This deterministic check catches invented page numbers without another model call.

### Advanced — Run the quality gate in GitHub Actions

1. In your fork on `lec08`, copy [gate.yml](gate.yml) to `.github/workflows/gate.yml`, commit, and run `git pull` in Codespaces.
2. If the **Actions** tab says workflows are disabled on the fork, enable them. If it shows the getting-started screen, proceed without creating a separate workflow.
3. Add a repository secret named `GEMINI_API_KEY` in **Settings → Secrets and variables → Actions**. This is separate from the Codespaces secret. With no Actions secret, only stage 0 runs.
4. Create a trial branch and remove the same line as in STEP 2.

```bash
git switch -c lec08-gate-test
# Remove the same line as in STEP 2 and save app/agent.py.
git add app/agent.py
git commit -m "Remove citation instruction to test the gate"
git push -u origin lec08-gate-test
```

5. Open a PR from `lec08-gate-test` to `lec08` in the same fork. Other forks do not receive this secret. Inspect the failing check under **Details**. Restore the change and check that the job passes.

```bash
git revert --no-edit HEAD
git push
```

6. Close the trial PR. If a job does not start, check **Settings → Actions → General → Actions permissions**, then push an empty commit to rerun. Record the failure and recovery, and consider how branch protection or CODEOWNERS can prevent unreviewed changes to the gate and evaluation data.

### Submit homework

In [answer.md](answer.md), report your level, changes, results, and what you verified. Push to the same `lec08` branch. You may use AI tools.

## References

- [MLflow tracing with Pydantic AI](https://mlflow.org/docs/latest/genai/tracing/integrations/listing/pydantic_ai/) · [Self-hosting MLflow](https://mlflow.org/docs/latest/self-hosting/)
- [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [GitHub Actions](https://docs.github.com/en/actions) · [Actions secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets) · [CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
