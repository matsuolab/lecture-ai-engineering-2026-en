# Lecture 09 answers

<!-- Record your homework results. You may include questions and changes from the exercise. -->

## Environment

- Environment used: open-quri (Codespaces), using aie-index-gemini.zip.
- Model used in open-quri (`model=` in the `[versions]` trace line):  gemini-3.5-flash-lite.

## Questions and ratings

<!-- Add as many rows as you need. -->

| # | Question | Rating (○ / △ / ×) | Brief note |
|---|---|---|---|
| 1 | What is the difference between vector search and keyword search in RAG? | △ | Conceptually correct, but relied on general knowledge without citations. Advanced: △, mixed grounding with one dropped evidence ID. |
| 2 | Is completing only one homework level sufficient for Lecture 7? | △ | Did not retrieve Lecture 7 materials. Advanced: △, the same retrieval issue remained. |
| 3 | Which Git commands should I run to recreate the Lecture 8 exercise branch if it already exists? | ○ | Correctly recommended git switch lec08. Advanced: △, introduced an incorrect git sync command. |
| 4 | What are the five stages of Quri's answer generation process described in Lecture 9? | × | No Lecture 9 materials were retrieved. Advanced: ×, repeated execution errors prevented a response. |
| 5 | How do Tree and Graph retrieval differ in Lecture 5? | ○ | Correctly explained both methods. Advanced: △, one evidence ID was dropped. |
| 6 | What is the difference between an evaluation set and a quality gate in Lecture 8? | ○ | Correctly explained both concepts. Advanced: △, one evidence ID was dropped. |
| 7 | What is the difference between LoRA and QLoRA? | ○ | Vector search recovered relevant Lecture 2 evidence. Advanced: ○. |
| 8 | What metrics should I record when comparing Full Context, Vector, Tree and Graph retrieval in Lecture 5? | △ | Explained most metrics but omitted the number of model responses. Advanced: ○, provisional rating based on the observed answer. |
| 9 | What is the main limitation of quality gates when the evaluation set does not cover a particular failure? | ○ | Correctly explained the limitation. Advanced: △, one evidence ID was dropped. |
| 10 | Do I need to complete all three homework levels in Lecture 9, and which file should I submit? | × | Did not identify the correct submission requirements. Advanced: ×. |
| 11 | What command should I use to run the MCP agent with tracing enabled in Lecture 6? | ○ | Retrieved the correct command after four searches. Advanced: ○. |
| 12 | What is the purpose of a Lambda alias when deploying an agent in Lecture 7? | ○ | Correctly explained traffic distribution and rollback. Advanced: ○. |
| 13 | What is the difference between MCP and A2A in Lecture 6? | ○ | Correctly explained both protocols. Advanced: ○. |
| 14 | Why should the same evaluation questions be used before and after changing a system prompt? | △ | Correct explanation without course-material grounding. Advanced: △. |
| 15 | How many homework levels does Lecture 6 have, and how many must a student complete? | △ | Factually correct, but cited other lectures. Advanced: ○, recovered relevant Lecture 6 evidence. |
| 16 | What is the difference between Blue/Green deployment and Canary release in Lecture 7? | ○ | Correctly compared deployment strategies. Advanced: ○. |
| 17 | What information should be recorded in a trace to diagnose an AI agent's failure? | ○ | Correctly identified relevant trace information. Advanced: ○. |
| 18 | What is the difference between a system prompt and a tool description in an AI agent? | △ | Correct explanation without citations. Advanced: △, relevant citations were recovered, but one evidence ID was dropped. |
| 19 | What roles do AWS Lambda and API Gateway play in the Lecture 7 deployment exercise? | ○ | Correctly explained both services. Advanced: ○. |
| 20 | Why should an evaluation criterion focus on required content rather than an exact wording match? | ○ | Correctly explained content-based evaluation. Advanced: △, no citations. |
| 21 | What is the difference between a model run and a trace in MLOps? | ○ | Correctly distinguished aggregate experiment results from individual execution details. Advanced: ○. |

- Likely source of the issue, in a few words: Retrieval ranking, insufficient grounding, incomplete answer generation, and evidence ID matching.
- Failure categories and counts (original configuration):
  - Required lecture materials not retrieved: 4 (Q2, Q4, Q10, Q15).
  - Answer without course-material grounding: 3 (Q1, Q14, Q18).
  - Incomplete answer: 1 (Q8).
  - No major problem: 13.
  - Total: 21 questions, including one supplementary comparison.

## Change and comparison

<!-- Required for Implementation and Advanced. Optional for Basic if you completed STEP 3. -->

- One change you made:
  - Exercise: I added the following sentence to _ANSWER_RULES in pydantic_ai_engine.py: "Even when the materials support most of the answer, label any step, command, or recommendation that does not appear in the retrieved materials as a general-knowledge supplement."
  - Implementation: I increased the keyword retrieval limit from 5 to 8 in apps/demo-api/src/main.py using SqliteKeywordRetriever(_index_conn, top_k=8).
  - Advanced: After reverting the Implementation change, I reduced the original keyword retrieval limit from 5 to 3 using SqliteKeywordRetriever(_index_conn, top_k=3).
  - For the retrieval experiments, the model, system prompt, materials index and vector-search limit were unchanged.

- Questions compared:
  - Exercise: Q3.
  - Implementation failure case: Q2.
  - Implementation control case: Q13.
  - Advanced: The complete evaluation set, with one supplementary question added after Q4 repeatedly failed to produce a response.
  - The same question wording and English-language instructions were used for comparisons.

- Before: main points of the answer and `prompt=` from the trace:
  - Exercise (Q3): Correctly recommended git switch lec08 and provided additional branch creation instructions. Prompt: e8bc154203bc. Time: 5.5 seconds. Input/output tokens: 7051/306.
  - Implementation (Q2): Failed to retrieve Lecture 7 materials. Rating: △. Prompt: e8bc154203bc. Time: 2.7 seconds. Input/output tokens: 33727/219.
  - Implementation (Q13): Correctly distinguished MCP from A2A. Rating: ○. Prompt: e8bc154203bc. Time: 5.7 seconds. Input/output tokens: 7648/294.
  - Advanced: Original keyword retrieval limit of 5. Prompt: e8bc154203bc.

- After: main points of the answer and `prompt=` from the trace:
  - Exercise (Q3): Retained git switch lec08 and produced a shorter answer. Prompt: 657aa0594389. Time: 6.1 seconds. Input/output tokens: 7150/218.
  - Implementation (Q2): Retrieved eight results per search, but none from Lecture 7. Rating: △. Prompt: e8bc154203bc. Time: 9.0 seconds. Input/output tokens: 42348/237.
  - Implementation (Q13): Correct explanation of MCP and A2A was retained. Rating: ○. Prompt: e8bc154203bc. Time: 8.7 seconds. Input/output tokens: 9421/336.
  - Advanced: Reduced keyword retrieval limit of 3. Prompt: e8bc154203bc.

- Differences, including any lack of change:
  - Exercise: The response became shorter, but the improvement in grounding was inconclusive because I could not confirm whether the additional git merge --abort command appeared in the retrieved materials.
  - Implementation: Increasing the keyword retrieval limit did not resolve the failure in Q2. The control case remained correct, but both questions required more tokens and took longer.
  - Advanced: Reducing the keyword retrieval limit substantially decreased total token consumption, although some previously correct responses became partially correct due to grounding, citation, or command errors.
  - The modifications were reverted after the experiments.

## Homework

<!-- Complete any one level. -->
### Level: Advanced 

- Hypothesis (Implementation and Advanced):
  - Implementation: The missing lecture-specific evidence might have been excluded by the original limit of five keyword-search results. Increasing this limit could improve evidence coverage.
  - Advanced: Reducing the keyword retrieval limit could lower input token consumption while preserving acceptable answer quality, particularly for questions where only a few relevant chunks are necessary.

- Results (Advanced: include times or token counts before and after):
  - Original evaluation: 21 questions, including the supplementary question. Correct: 13. Partially correct: 6. Incorrect: 2.
  - Reduced retrieval limit: 10 correct, 9 partially correct, and 2 incorrect or unsuccessful responses, with Q8 rated provisionally.
  - Q4 repeatedly failed during the reduced-limit experiment due to service availability and tool-call limit errors. No valid post-change trace was available for this question.
  - Q21 was added to obtain 20 complete measurement pairs. It was first evaluated with the reduced limit and then with the original limit.
  - The following aggregate metrics use only the same 20 questions with successful traces under both configurations, excluding Q4.

  | Metric | Before (top_k=5) | After (top_k=3) |
  |---|---:|---:|
  | Comparable questions | 20 | 20 |
  | Correct answers | 13 | 10 |
  | Partially correct answers | 6 | 9 |
  | Incorrect answers | 1 | 1 |
  | Total response time (seconds) | 124.4 | 126.3 |
  | Input tokens | 415087 | 287397 |
  | Output tokens | 6470 | 6653 |
  | Total tokens | 421557 | 294050 |

  - Input token reduction: 30.76%.
  - Total token reduction: 30.25%.
  - Total response time increased by approximately 1.53%.

  Reducing the retrieval limit decreased total token consumption without increasing the number of incorrect answers among comparable cases. However, several previously correct responses became partially correct, indicating a trade-off between resource consumption and answer quality.

- Observations and questions:
  - Increasing the number of retrieved chunks does not necessarily improve their relevance.
  - Reducing retrieved context can lower token consumption, but it does not guarantee lower latency because the model may perform additional searches.
  - Vector search recovered relevant evidence in several cases where keyword search was unsuccessful.
  - Some answers were conceptually correct but lacked citations, while others lost evidence IDs during citation validation.
  - Although Advanced reduced token consumption, I would not adopt the change without further investigation of the observed regressions.
  - Future improvements could include multilingual retrieval, query translation, document-title-aware ranking, and more reliable citation matching.
  - The results are based on a limited number of observations and may also be affected by model variability and temporary API availability.

### Results by homework level:
  - Basic: Completed the evaluation of 10 questions, obtaining 5 correct, 3 partially correct and 2 incorrect answers. Identified and counted the main failure categories.
  - Implementation: Extended the evaluation to 20 questions, obtaining 12 correct, 6 partially correct and 2 incorrect answers. Increased the keyword retrieval limit from 5 to 8 and compared a failure case (Q2) and a control case (Q13). The change did not resolve the retrieval failure.
  - Advanced: Reduced the keyword retrieval limit from 5 to 3 and evaluated 20 comparable question pairs. Total token consumption decreased by 30.25%, with the same number of incorrect answers but some regressions in partial correctness and citation quality.