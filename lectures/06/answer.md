# Lecture 06 answers

## Exercises

<!-- Paste the original [tool call] lines. Leave unfinished steps blank. -->

- Tool name in STEP 1 —
- STEP 2 [tool call] —
- STEP 3 [tool call] —
- STEP 4 [tool call] —
- Observations and questions —

## Homework

- Level attempted: Basic
- What I did: Added `server.tool()(tools.get_lecture_summary)` to `app/mcp_server.py`. I left the MCP agent and server configuration unchanged.
- Results: Python syntax compilation passed. I could not run the tool-list command or test suite in this shell: the existing virtual environment pointed to a missing interpreter, and restoring dependencies was blocked by a package download timeout. I have not yet confirmed that the tool appears in the live tool list or is called in a trace.
- What AI helped with: Copilot found that the tool was not registered, added the registration line, and checked its syntax. It could not run the MCP integration checks because the environment dependencies were unavailable.
- What I checked myself: I have not yet personally rechecked the tool list, trace, or test output. I need to run those checks in the Codespace before claiming them complete.
- Observations and questions: The agent discovers tools when it starts the server. The prefixed tool name combines the configured server name `glossary` with the function name `get_lecture_summary`.
