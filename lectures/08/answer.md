# Lecture 08 answers

## Exercise

- **STEP 1–3 decisions (pass / fail):**
  - STEP 1 — PASS: The baseline quality gate was used as the reference configuration.
  - STEP 2 — FAIL (expected): Removing the citation instruction caused citation and expected-lecture checks to fail, while search continued to work.
  - STEP 3 — PASS: Restoring the original citation instruction resulted in all three regression cases passing.

- **Why STEP 2 failed, based on the runs and traces:**
  - The citation instruction was temporarily removed from `INSTRUCTIONS` in `app/agent.py`.
  - Unit tests still passed (30/30), but the live regression gate detected citation failures.
  - The `search_materials` tool was called successfully, and no search errors occurred.
  - Answers did not consistently include the required lecture citations, causing both Citation and Expected lecture checks to fail.
  - This demonstrated that unit tests alone cannot detect every regression in an agent's live responses.

- **Notes on questions:**
  - MLflow traces helped identify that the search tool retrieved relevant evidence, but generated answers did not consistently cite it.
  - Restoring the original citation instruction resolved the regression. All three cases passed with a 100% pass rate and citation rate.
  - Temporary Gemini API 503 errors occurred during evaluation, but retrying later allowed the tests to complete.

## Homework

- **Level:** Basic

- **What you did:**
  - Evaluated `gemini-3.1-flash-lite` as a backup model using the quality gate.
  - Ran three rounds, covering nine regression questions in total.
  - Compared the backup model with the restored `gemini-3.5-flash-lite` run using MLflow.
  - Examined quality metrics, latency, request count, token usage and cost.

- **Results:**

  **Backup model — gemini-3.1-flash-lite (9 traces):**
  - Pass rate: 0.667 (6 out of 9 cases passed).
  - Pass rate standard deviation: 0.333.
  - Citation rate: 0.667.
  - Citation rate standard deviation: 0.333.
  - Expected lecture rate: 0.667.
  - Search error rate: 0.00.
  - Requests per question: 2.00.
  - Searches per question: 1.00.
  - Mean latency: 14.98 seconds.
  - Median latency: 10.66 seconds.
  - Maximum latency: 52.9 seconds.
  - Input tokens: 19,715.
  - Output tokens: 2,019.
  - Total tokens: 21,734.

  **Restored reference — gemini-3.5-flash-lite (3 traces):**
  - Pass rate: 1.00 (3 out of 3 cases passed).
  - Citation rate: 1.00.
  - Expected lecture rate: 1.00.
  - Search error rate: 0.00.
  - Requests per question: 2.33.
  - Searches per question: 1.33.
  - Mean latency: 12.09 seconds.
  - Median latency: 11.49 seconds.
  - Maximum latency: 13.89 seconds.
  - Input tokens: 10,177.
  - Output tokens: 761.
  - Total tokens: 10,938.

  **Cost observations:**
  - MLflow Overview `cost_used` for backup-model: $0.00795725.
  - MLflow Overview `cost_used` for restored: $0.0049556.
  - The Run Details panels displayed different total-cost values ($0.003153 and $0.000837 respectively). This discrepancy should be noted rather than assuming the two cost displays use the same calculation.

  **Conclusion:** The backup model successfully performed searches but showed inconsistent citation and answer quality. Its 66.7% pass rate was lower than the restored reference run's 100%. Its median latency was slightly lower, but its maximum latency was considerably higher. Therefore, it may be useful as an experimental fallback, but it should not be treated as a reliable replacement without additional quality checks.

- **Notes or questions:**
  - MLflow was useful for comparing evaluation runs and inspecting individual traces.
  - The experiment demonstrated the importance of monitoring answer quality, citation reliability and latency when selecting a backup model.
  - The two runs contain different numbers of traces (9 versus 3), so total token and cost figures should not be treated as directly equivalent workloads.