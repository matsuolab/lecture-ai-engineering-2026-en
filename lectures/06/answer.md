# Lecture 06 Answers

## Homework

- Level chosen: Basic
- What I did: The MCP server already published `get_lecture_summary`, so I left the server and agent code as they were. I listed the tools and asked, “What do we learn in Lecture 2?”
- Result: The tool list included `glossary_get_lecture_summary`. The trace showed it being called with lecture 2, and the agent returned the Lecture 2 summary. All 11 tests passed.
- What I noticed: The agent gets the tool list from the server when it starts, so I didn’t need to change the agent configuration. The server name is added to the tool name. I confirmed the tool list, trace, and test results myself. I used Copilot to help check the project and write up my results.
