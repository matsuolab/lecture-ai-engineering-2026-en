# Lecture 06 answers

## Exercises

<!-- Paste the original [tool call] lines. Leave unfinished steps blank. -->

- Tool name in STEP 1 —
- STEP 2 [tool call] —
- STEP 3 [tool call] —
- STEP 4 [tool call] —
- Observations and questions —

## Homework

<!-- Complete one of the Basic, Implementation, or Advanced levels. -->

- Level attempted (Basic / Implementation / Advanced) — Implementation
- What you did — Implemented `make_quiz(lecture: int)` in `app/tools.py` and exposed it as `glossary_make_quiz` in `app/mcp_server.py`. It returns a clear message for unavailable lectures and for lectures with no glossary terms.
- Results — The tool list shows `glossary_make_quiz` with an integer `lecture` argument. The Lecture 99 trace called `glossary_make_quiz({'lecture': 99})` and returned a normal message listing available lectures. The Lecture 2 trace called `glossary_make_quiz({'lecture': 2})` and returned a quiz question and answer. All 21 pytest tests pass.
- Observations and questions — A missing lecture is returned as normal tool content, so the model explains that no quiz can be created instead of receiving an exception. In valid traces, the model asked the returned review question and added a short hint.
