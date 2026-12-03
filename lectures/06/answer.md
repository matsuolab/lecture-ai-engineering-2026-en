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

- Level attempted (Basic / Implementation / Advanced) — Basic
- What you did — Exposed `get_lecture_summary` as a tool on the glossary MCP server in `app/mcp_server.py`.
- Results — `git status` showed only `app/mcp_server.py` modified before this write-up. `--list-tools` showed `glossary_get_lecture_summary`, and the trace showed `glossary_get_lecture_summary({'lecture': 2})` returning the Lecture 02 summary. All 21 tests passed.
- Observations and questions — The agent discovered the new tool without changes to its code or configuration.
