# Lecture 09 answers

## Environment

- Environment: **open-quri on my own Windows 11 laptop** (Git Bash, Node 26, pnpm 10, uv), started with `bash scripts/dev.sh` instead of `pnpm dev` (the npm script calls a bash script that Windows' default shell cannot run), with `INDEX_DB_PATH` given as a Windows path (`cygpath -m …`): with `MSYS_NO_PATHCONV=1` set in my shell, the default `/c/Users/...` path reached Python as `\c\Users\...` and the demo-api stopped with "index not found".
- Model (`model=` in `[versions]`): **`gemini-3.5-flash-lite`** (free tier), system prompt `prompt=e8bc154203bc` in every run.
- Index: `aie-index-gemini.zip` (Lectures 1–8 and the common course materials, Japanese edition, Gemini embeddings).
- How I sent the questions: 24 questions in English, each in a **new thread**, sent by a small script (`lectures/09/tools/ask_batch.py`) that POSTs to the demo-api's `/v1/chat` exactly like the web screen, waits 35 s between questions (free tier), and retries when no trace is written (a 503/429 leaves no trace). `lectures/09/tools/summarize_traces.py` turns `traces.jsonl` into the tables below. I judged every answer myself against the materials.
- Runs: **before** on 2026-12-15 (about 17:45–19:05 Dubai time), **after** on 2026-12-16.

## Questions and judgements

Judging rule: ○ = correct and supported by the course materials; △ = partly correct, too vague, misses a key point, or answers only from general knowledge although the materials cover it; × = wrong, misses the point, or does not answer. I judged the **content**; the answer language is counted separately (see "Failure categories").

| # | Question | Before | After | Note |
|---|---|---|---|---|
| 1 | Five stages of AI engineering | ○ | ○ | Problem formulation → data collection → model training → deployment → improvement, from Lecture 1 |
| 2 | What LoRA freezes and trains (L2) | ○ | ○ | Base weights frozen, small low-rank matrices A·B trained |
| 3 | What QLoRA adds (L2) | ○ | ○ | 4-bit base weights; after the change also NF4 and 16-bit A·B |
| 4 | How an agent's loop works (L3) | ○ | △ | Before: tool result fed back, with the course's test-fix example. After: the course part is one vague sentence; the loop is explained as a labelled general-knowledge supplement |
| 5 | Why completion tests are read-only (L3) | × | ○ | Before: "not found", general answer about side effects — wrong reason. After: agents could rewrite the tests and claim "fixed" (from Lecture 8, which restates it) |
| 6 | Lecture 4 rubric criteria | △ | ○ | Before: only Grounding. After: Grounding, Scope, Hint, Clarity and the "Lecture N" marker checked by code |
| 7 | What to do with "unsure" (L4) | ○ | ○ | Review the reason, decide pass/fail, add the policy to `rubric.md`, rerun |
| 8 | Vector search vs Graph RAG (L5) | △ | ○ | Before: "not in the materials", generic explanation. After: the course's version (vector search picks seed nodes, then follow the graph; harder to build, more calls and cost) |
| 9 | Drawback of full context (L5) | ○ | ○ | More input tokens, information lost in the middle, context-window limit |
| 10 | What MCP is (L6) | ○ | ○ | Model Context Protocol; standard for connecting AI to tools and data; permissions on the server side |
| 11 | Adding an MCP server (L6) | ○ | ○ | Add the server to `app/mcp_servers.json` (command or URL); before also showed the JSON |
| 12 | Terraform save-plan commands (L7) | △ | △ | Commands right (`plan -out`, `apply <file>`) but declared "not in the materials" and answered from general knowledge, in both runs |
| 13 | Why the API returns 401 (L7) | △ | △ | Generic "authentication missing"; misses that API Gateway's Cognito authorizer rejects the call before Lambda |
| 14 | AWS clean-up (L7) | △ | △ | Steps from the summary slide (record, decide timing, delete app and state storage, check charges) but no `terraform destroy` / script names |
| 15 | What a quality gate is (L8) | △ | △ | Describes `app/gate.py`, not what a gate is for (stop below-standard changes before merge) |
| 16 | Stage 0 vs Stage 1 (L8) | ○ | ○ | No-LLM checks on every push vs regression cases with the LLM, stop on any failure |
| 17 | Run vs trace (L8) | ○ | ○ | Run = conditions and results of one evaluation; trace = inside one answer |
| 18 | Fallback model (L8) | ○ | **×** | Before: `gemini-3.1-flash-lite`. After: `answer_type: search_error`, "could not find Lecture 8", asked me to clarify |
| 19 | Free-tier limits (L8) | ○ | ○ | 15 per minute, 500 per day |
| 20 | Homework deadline | ○ | ○ | Student Guide: 8:00 UTC on the next lecture day; before also gave the late-submission final date |
| 21 | When homework is complete | × | △ | Expected: any one of the three levels. Before: answered about the deadline instead. After: gave the course-completion rule (8 of 13 sessions) and pointed to the platform — relevant but not the answer |
| 22 | Recreate the exercise branch | ○ | ○ | `git fetch … tag <tag>` then `git switch -c <branch> <tag>`; after formatted the commands as LaTeX formulas |
| 23 | Capital of France (off-topic) | ○ | ○ | "Paris", clearly labelled as general knowledge |
| 24 | Will I pass if I skip Lecture 9 homework? | × | ○ | Before: "How can I help you with your coursework today?" — ignored the question. After: says Quri cannot determine it and points to the course guide (the system-prompt rule) |
| | **Total** | **○ 15 / △ 6 / × 3** | **○ 17 / △ 6 / × 1** | |

- Where the causes seem to be (one line): mostly **retrieval** — English questions against Japanese materials sometimes do not bring back the slide that holds the answer (Q5, Q8, Q12, Q13, Q18), so the model says "not in the materials" or stays generic; the rest are answers that stop at one part of a correct chunk.
- Failure categories and counts (△ and ×):

| Category | Before | After |
|---|---|---|
| Retrieval miss: the answer exists in the materials, but the model says it is not there or stays generic | 4 (Q5×, Q8, Q12, Q13) | 3 (Q12, Q13, Q18×) |
| Incomplete: the right material, but a key point is missing | 3 (Q6, Q14, Q15) | 3 (Q4, Q14, Q15) |
| Answered a different question | 1 (Q21×) | 1 (Q21) |
| Ignored the question | 1 (Q24×) | 0 |
| **Across all answers: replied in Japanese to an English question** (the system prompt says to answer in the question's language) | **21 of 24** | **19 of 24** |

## Change and before/after comparison

- The one change: **the number of chunks each search returns, 5 → 3**, in `apps/demo-api/src/main.py`: `SqliteKeywordRetriever(_index_conn, top_k=3)` and `SqliteVectorRetriever(_index_conn, embedder, top_k=3)`. It is one setting (chunks per search) that the two search tools each take; nothing else changed (same model, same system prompt, same index, same 24 questions).
- Questions compared: all 24, each in a new thread, before and after.
- Before (key points) and `prompt=`: `e8bc154203bc` — ○ 15 / △ 6 / × 3; every search returned 5 chunks.
- After (key points) and `prompt=`: `e8bc154203bc` (the prompt was not changed; the change was in retrieval) — ○ 17 / △ 6 / × 1; every search returned 3 chunks.
- Difference:

| | Before (5 chunks) | After (3 chunks) | Change |
|---|---|---|---|
| Searches (total) | 44 | 42 | −2 |
| Chunks returned (total) | 215 | 126 | −41% |
| **Input tokens** (total / mean) | 459,235 / 19,135 | **320,148 / 13,340** | **−30.3%** |
| Output tokens (total) | 7,496 | 7,158 | −4.5% |
| Seconds total / median / max | 266.5 / 9.4 / 42.2 | 416.5 / 12.9 / 106.1 | slower |
| ○ / △ / × | 15 / 6 / 3 | 17 / 6 / 1 | × did not increase |

  Input tokens fell on 21 of 24 questions (Q8, Q15 and Q17 rose, each because the model searched once more); the biggest drops were on questions that searched 3–4 times (Q3 31,692 → 11,053; Q4 34,193 → 21,826; Q9 45,831 → 25,624; Q12 40,680 → 23,483). The model did **not** compensate by searching more (44 → 42 searches).

## Homework

- Level: **Advanced** (with Basic done on 24 questions).
- Hypothesis: input tokens are 98% of all tokens, and most of the input is chunk text returned by the searches. My first trace showed the problem: `keyword_search("LoRA")` returned 5 Lecture 8 chunks that only matched because a screenshot contains the word "LoRA", two of them duplicates from the preview copy of the same slide, and `vector_search` returned the same Lecture 2 chunk twice; the useful chunks were at the top. So returning 3 chunks per search instead of 5 should cut input tokens and time while keeping the answers, because the evidence is usually in the top 3.
- Result:
  - **Tokens: yes.** Input tokens −30.3% (459,235 → 320,148) and output −4.5%, with **× not increasing (3 → 1)** and ○ rising (15 → 17).
  - **Seconds: no.** Total time went up (266.5 → 416.5 s, median 9.4 → 12.9 s). I do not think the change caused this: the after run was on a different day, Gemini returned many 503 "high demand" errors during it, and single answers swung widely (Q2 took 106 s for the same short answer that took 8 s before). One run on each side cannot show a speed effect when the server's response time varies this much; tokens are deterministic enough to compare, seconds are not.
  - **One answer got worse in a way the change can explain:** Q18 (fallback model) went from ○ to ×. Before, the model needed 3 searches to find it; after, with fewer chunks per search, the slide that names `gemini-3.1-flash-lite` was apparently not among the results, and the model gave up with `search_error`. That is the risk of this change: evidence ranked 4th or 5th is lost.
  - Most other judgement changes (Q5, Q6, Q8, Q21, Q24 better; Q4 worse) are probably **run-to-run variation**, not the change: the same question with the same settings gives different searches and answers (Q24, which did not search at all, changed from ignoring the question to answering it correctly). So "× fell from 3 to 1" should not be read as "fewer chunks make better answers"; the honest conclusion is "30% fewer input tokens without a measurable loss of quality, with one case to watch".
- Notes and questions:
  - **Availability is part of quality.** In the before run 6 of 24 questions needed resending because of 503 errors; a real user would have seen "could not generate an answer". This matches the fallback discussion in Lecture 8.
  - **The language rule fails most of the time**: 21 of 24 answers were in Japanese although the questions were in English. The retrieved Japanese chunks seem to pull the answer into Japanese, despite the last line of the system prompt. For English-speaking students this is the biggest problem I found, and it is the category I would fix next (for example, by restating the language rule after the answer rules, or adding "answer in the question's language even when the materials are in Japanese").
  - Cross-language retrieval is the main cause of misses: keyword search with English words only hits slides that happen to contain the same English token. Letting the model search with Japanese keywords, or translating the query first, would be a retrieval change worth testing.
  - Odd outputs to report: Q22 (after) wrote git commands as LaTeX display formulas — the math formatting rule fires on command lines.
  - Question: to measure seconds fairly with a shared, busy API, would you run before and after interleaved (A, B, A, B…) in the same hour instead of in two blocks on different days?
