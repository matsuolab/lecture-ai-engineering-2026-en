# Lecture 08 answers

## Exercise

I ran everything on my Windows laptop (VS Code + Git Bash, `uv`, MLflow 3.18.0 started locally) instead of Codespaces.

- STEP 1–3 decisions (pass / fail): STEP 1 **pass**, STEP 2 **fail** (exit code `1`), STEP 3 **pass** (on the second run; see below).

| Run | instructions | Stage 0 | Stage 1 | pass_rate / citation_rate | Latency mean / median / max |
|---|---|---|---|---|---|
| `step1` | `28311a20723b` | 30 passed | 3/3 pass | 1.00 / 1.00 | 7.9 / 8.7 / 11.2 s (4× 503 retries) |
| `no-citations` | `189ff346c6ad` | 30 passed | 0/3 pass: `Citation ✗`, `Expected lecture ✗` on every case | 0.00 / 0.00 | 3.9 / 3.8 / 4.9 s |
| `restored` (1st try) | `28311a20723b` | 30 passed | lec01 pass, **lec02 fail** (answer cited "Lecture 02 (slide 52)", not the "Lecture N · p.N" form), then the run stopped on repeated 503 errors | — | — |
| `new-rule` (same restored instructions, gate with my extra rule) | `28311a20723b` | 33 passed | 3/3 pass | 1.00 / 1.00 | 7.0 / 7.4 / 8.1 s |

```text
[stage1] Measure 3 regression cases with the LLM.            (no-citations)
  lec01-5steps   Citation ✗  Search ✓  No search error ✓  Expected lecture ✗  → fail (2 model responses, 3.8 s)
      Answer excerpt: According to Lecture 01, AI engineering is a cycle consisting of the following f…
  lec02-lora     Citation ✗  Search ✓  No search error ✓  Expected lecture ✗  → fail (2 model responses, 3.0 s)
  lec03-loop     Citation ✗  Search ✓  No search error ✓  Expected lecture ✗  → fail (3 model responses, 4.9 s)
[decision] 3 regression cases failed. The gate stopped this change.
$ echo $?
1
```

- Why STEP 2 failed, based on the runs and traces: between the `step1` and `no-citations` runs the only condition that changed was `instructions_sha` (`28311a20723b` → `189ff346c6ad`); model, index, tools and `rag_top_k` were the same, and Stage 0 reported `Changed since baseline: Instructions`. In the `search_materials` spans the search still returned results with `lecture`, `page` and `citation`, and the `Search` and `No search error` rules passed, so retrieval worked: the evidence was available, but the answers ("According to Lecture 01, …") no longer cited it. The cause is on the answer side: the deleted citation instruction. The unit tests still passed (30 passed) because they use a fixed test model that always cites; only the live model in Stage 1 reveals the drop.
- Notes or questions:
  - **Same conditions, different outputs.** With the instruction restored, one answer in my first STEP 3 run cited "slide 52" instead of "Lecture 2 · p.52" and failed; the next runs passed 3/3. One run is not enough to call a change good or bad (Lecture 8, slide 27).
  - **Windows line endings change a fingerprint.** On my laptop every run showed `Changed since baseline: Evaluation set` even with nothing changed, while the same commit on GitHub Actions (Linux) showed `none` or only `Instructions`. Git on Windows checks text files out with CRLF line endings, so the byte hash of `lec08_regression.jsonl` differs. A fingerprint over raw bytes depends on the operating system; the baseline and the gate should run on the same OS (as CI does), or the hash should normalise line endings. `instructions_sha` was not affected because Python reads the string the same way.
  - **503 "model busy" was frequent** (December evening, Dubai time): most runs needed 30–60 s retries. A gate in CI must tell "the model was unavailable" (exit code 2) apart from "quality dropped" (exit code 1).
  - The rules check the form of a citation, not its meaning, so "Lecture 2 materials, page 52" or "slide 52" fails although it cites. And the gate's own code is not part of the fingerprint: if someone edits `check_answer`, Stage 0 still says "none". Both points led to my Implementation and Advanced work.

## Homework

- Level (Basic / Implementation / Advanced): **Basic, Implementation and Advanced** (all three).

### Basic — fallback model `gemini-3.1-flash-lite`

- What you did: `AIE_MODEL=gemini-3.1-flash-lite uv run --with mlflow==3.18.0 python -m app.gate --repeat 3 --name backup-model --wait 60` (no code change). Stage 0: `30 passed`, `Changed since baseline: Model, Evaluation set` (the Evaluation set entry is the Windows line-ending effect above, so the real change is Model only).
- Results: on 11 December at about 20:30 Dubai time the backup model was **overloaded**. The first case needed one retry and then passed (`lec01-5steps`, all 4 rules ✓, 2 model responses, **8.2 s**), but the next calls kept returning
  `status_code: 503, model_name: gemini-3.1-flash-lite … 'This model is currently experiencing high demand …', 'status': 'UNAVAILABLE'`,
  and after the gate's retries the run stopped with an error, so no full comparison could be made. At the same time the primary `gemini-3.5-flash-lite` answered (with some 503 retries) and passed 3/3 at 7.0–7.9 s mean.
- Decision: **not usable as the only fallback right now.** A fallback is meant for the moment the primary fails, but this one was unavailable while the primary was still working, and its one completed answer was no faster. The quality signal (1 case passed all rules) is too small to approve it. What I would do: keep it as a candidate, re-run the 3 × 3 evaluation at a quieter time before relying on it, and add a fallback from a different model family or provider so that one provider's high demand does not take out both. Its retirement date (no earlier than 2027-05-07, slide 63) also means a successor must be evaluated in advance.
- Notes or questions: an outage fallback has to be checked for **availability** as well as quality. The gate measures quality per answer, but a scheduled run (Stage 3) on the fallback would also record how often it returns 503.

### Implementation — rule "Cited pages"

- What you did: in `app/gate.py` I added `cited_pages(answer)`, which extracts every (lecture, page) pair the answer cites, and a fifth rule `cited_pages_retrieved` in `check_answer`: it passes only if every cited pair is among `retrieved`, the (lecture, displayed page) pairs that `search_materials` actually returned.
  - It handles one page (`Lecture 2 · translated PDF, p. 52`), lists (`p. 51, p. 52`, `p.51 and p.53`) and ranges (`p. 51–53`, at most 20 pages). A list item must start with `p.`, so a number such as "2026" after a citation is not read as a page.
  - An answer with no citation passes this rule, because the existing Citation rule already fails it; one problem is not counted twice.
  - Display name `Cited pages` in `CHECK_NAMES`, a new metric `cited_pages_retrieved_rate`, and the recorded grader is now `Rule-based checks v2: 5 rules incl. cited pages`, so runs graded with 4 and 5 rules are not compared as if they were the same (Lecture 8: graders have versions too).
  - 3 new tests in `tests/test_gate.py`: lists, ranges, two lectures, a bare number; an invented page alone and inside a list; the right page with the wrong lecture; and a full agent case with an invented page that must fail.
- Results:

```text
$ uv run pytest -q
33 passed
check_answer('Lecture 2 · translated PDF, p. 52', ['search_materials'], [], 2, {(2, 52)})
→ {'citation': True, 'searched': True, 'no_search_error': True, 'expected_lecture': True, 'cited_pages_retrieved': True}
check_answer('Lecture 2 · translated PDF, p. 99', ['search_materials'], [], 2, {(2, 52)})
→ {'citation': True, 'searched': True, 'no_search_error': True, 'expected_lecture': True, 'cited_pages_retrieved': False}

$ uv run --with mlflow==3.18.0 python -m app.gate --name new-rule --wait 60
  lec01-5steps   Citation ✓  Search ✓  No search error ✓  Expected lecture ✓  Cited pages ✓  → pass (2 model responses, 8.1 s)
  lec02-lora     Citation ✓  Search ✓  No search error ✓  Expected lecture ✓  Cited pages ✓  → pass (2 model responses, 7.4 s)
  lec03-loop     Citation ✓  Search ✓  No search error ✓  Expected lecture ✓  Cited pages ✓  → pass (3 model responses, 5.4 s)
  pass_rate: 1.00  citation_rate: 1.00  search_error_rate: 0.00  requests_per_question: 2.33
[decision] All regression cases passed.
```

- Notes or questions: the full gate still passes, and every real answer cited only pages it had retrieved. The rule catches invented page numbers with no extra model call; it cannot tell whether the cited page actually supports the sentence, which still needs LLM grading (Lecture 4).

### Advanced — the gate in GitHub Actions

- What you did:
  1. Committed `.github/workflows/gate.yml` (the course template) to `lec08`, together with the new rule and a `.github/CODEOWNERS` file, and pushed.
  2. Created `lec08-gate-test`, deleted the citation instruction (same line as STEP 2), and opened PR #1 `lec08-gate-test` → `lec08` in my own fork: https://github.com/boomiappdeveloper1992-hub/lecture-ai-engineering-2026-en/pull/1
  3. After the ✗, `git revert --no-edit HEAD` and push; the check turned ✓. I closed the PR without merging.
- Results:

| Run on PR #1 | Check | Stage 0 | Stage 1 |
|---|---|---|---|
| 1st run (citation line removed) | **✓, but a false pass** | passed | **skipped**: `Stage 1 skipped because GEMINI_API_KEY is missing from Actions secrets.` |
| Re-run after adding the Actions secret | **✗** `Process completed with exit code 1` (2 m 22 s) | `33 passed`, `Changed since baseline: Instructions` (`instructions 189ff346c6ad`) | all 3 cases `Citation ✗ … Expected lecture ✗ … Cited pages ✓ → fail`; pass_rate 0.00, citation_rate 0.00; latency mean 7.5 s, max 12.8 s; 3× 503 retries; `[decision] 3 regression cases failed. The gate stopped this change.` |
| After `git revert` | **✓** (1 m 48 s) | `33 passed`, `Changed since baseline: none` (`instructions 28311a20723b`) | all 3 cases pass with all 5 rules ✓; pass_rate 1.00, citation_rate 1.00; latency mean 4.1 s, median 4.3 s, max 4.8 s; 2× 503 retries; `[decision] All regression cases passed.` |

  `Cited pages ✓` on the failing run is expected: with no citations there is no invented page, and the Citation rule already failed those cases.
- What I learned and how to stop authors from rewriting the gate:
  - **The gate failed open.** Without the Actions secret, the template only warns and skips Stage 1, so a quality-breaking change got a green check. For a branch that must be protected, the missing-key step should end with `exit 1` (fail closed). The course template lets it pass so that forks without a key can still run Stage 0, but in a real project a gate that cannot measure must not report success.
  - **`.github/CODEOWNERS`** (in this branch) names me as owner of `app/gate.py`, `data/eval/`, `tests/test_gate.py`, `.github/workflows/` and `CODEOWNERS` itself.
  - **Branch protection** on `main` (Settings → Branches / Rulesets): require a pull request, require the `gate` status check to pass, require review from Code Owners, and include administrators. Then a PR that edits the regression cases, the rules, the thresholds or the workflow cannot merge without the owner's review, and no PR merges with a red gate. Coding agents' PRs should never get approval rights over these paths (slide 41).
  - In my one-person fork this is only partly meaningful: I am both the author and the code owner, and GitHub does not let authors approve their own PRs, so I would have to bypass the rule as admin. In a team, the gate's owners should be people who do not write the feature changes.
- Notes or questions: Actions secrets are not passed to pull requests from other people's forks, so outside contributors' PRs would only get Stage 0, and with the fail-open template they would look green. How do teams usually handle this: a maintainer-triggered run, or `pull_request_target` with extra safeguards?