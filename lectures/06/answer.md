# Lecture 06 answers

## Exercises

<!-- Paste the original [tool call] lines. Leave unfinished steps blank. -->

- Tool name in STEP 1 — `glossary_search_glossary` (the only tool, while just the glossary server was configured). After STEPs 3–4, `--list-tools` showed 7 tools: `glossary_search_glossary`, `fetch_fetch`, and five AWS tools (`aws_aws___search_documentation`, `aws_aws___read_documentation`, `aws_aws___list_regions`, `aws_aws___get_regional_availability`, `aws_aws___retrieve_skill`).
- STEP 2 [tool call] — `glossary_search_glossary({'query': '3 levels'})` (input 5,293 tokens / output 140 / model responses 2). It returned the "3 homework levels" glossary entry, and the answer listed Basic, Implementation and Advanced, said any one level completes the homework and that homework is not graded, and ended with "Lecture 1", which is correct here. I ran this step after adding fetch and aws, so all 7 tools were offered, and the model still picked the glossary tool for a course question.
- STEP 3 [tool call] — `fetch_fetch({'url': 'https://modelcontextprotocol.io/'})` (input 6,178 tokens / output 139 / model responses 2). The answer summarised MCP as an open standard for connecting AI applications to external data, tools and workflows, "like a USB-C port for AI".
- STEP 4 [tool call] — `aws_aws___search_documentation({'search_phrase': 'Amazon S3 versioning overview', 'topics': ['general']})` (input 6,259 tokens / output 88 / model responses 2). The top result was the Amazon S3 FAQs entry "What is Versioning?", and the answer was built from it.
- Observations and questions —
  - The model received MCP tools in the same form as Lecture 3's functions (name, description, arguments), and chose correctly between three servers: `fetch` for a URL, AWS search for AWS documentation. Adding them took only lines in `app/mcp_servers.json`, with no code change. I ran everything on my own Windows laptop (VS Code + Git Bash) instead of Codespaces: `fetch` started locally through `uvx`, while `aws` ran on AWS's side and only my question was sent there.
  - Tool descriptions from other people's servers become part of the prompt. `fetch_fetch`'s description speaks to the model directly ("Although originally you did not have internet access… this tool now grants you internet access"). The AWS descriptions are long rules on when to use each tool, which is useful but means a third party is writing instructions for my agent. This is why the provider has to be trusted before a server goes into the configuration file.
  - Tools cost tokens even when unused: with 7 tools configured, both questions used over 6,100 input tokens for a one-line question, largely the tool descriptions.
  - Names stack prefixes: the AWS server already calls its tool `aws___search_documentation`, and the course agent adds `aws_`, giving `aws_aws___search_documentation`.
  - Both answers ended with "Lecture 1", although neither question was about a lecture. The instruction "End your answer with the relevant lecture number" is applied even when no lecture is relevant, the same over-rigid rule seen in Lecture 04's evaluation.

## Homework

- Level attempted (Basic / Implementation / Advanced) — Advanced
- What you did — I researched how **Claude Code**, the AI coding tool I use, configures MCP servers, in its official documentation. Then I compared it with the course's `app/mcp_servers.json`. I checked the documentation on 2026-11-29:
  - https://code.claude.com/docs/en/mcp
  - https://code.claude.com/docs/en/mcp-configuration

  I also confirmed the main points with Claude Code 2.1.332 in an empty test project. I added the glossary server and the AWS Knowledge server with `claude mcp add`, read the files it wrote, loaded the course's own entries with `claude mcp list`, and checked where the default scope stores its entry.
- Results —

| Point | Course (`app/mcp_servers.json`, read by `app/mcp_agent.py`) | Claude Code |
|---|---|---|
| Where it is written | One file in the repository, `app/mcp_servers.json`, edited by hand | Usually added with a command, `claude mcp add` (or `claude mcp add-json`), which writes the file for you. The file depends on scope (next rows). |
| Top-level format | `{"mcpServers": {"<name>": {…}}}` | The same `mcpServers` format: the project file `.mcp.json` looks almost identical |
| Server started by command (counterpart of `"command"`) | `"command": "uv", "args": ["run", "python", "-m", "app.mcp_server"]`, plus optional `"env"` | The same keys `command`, `args`, `env`, plus `"type": "stdio"`. Command: `claude mcp add glossary -- uv run python -m app.mcp_server`. Everything after `--` is passed to the server unchanged; `--env KEY=value` sets variables. |
| Server connected by URL (counterpart of `"url"`) | `"url": "https://knowledge-mcp.global.api.aws"` alone; the agent assumes Streamable HTTP | `"type": "http"` **and** `"url"` (also `sse`, now deprecated, or `ws`), plus `headers` or OAuth sign-in through `/mcp` for servers that need authentication. Command: `claude mcp add --transport http aws https://knowledge-mcp.global.api.aws` |
| Scope | Applies to this repository, for whoever runs `app.mcp_agent` here: like Claude Code's project scope | Three scopes. **local** (default): this project, only me, stored in `~/.claude.json` under the project's path. **project**: `.mcp.json` in the project root, shared with the team through git. **user**: all my projects, in `~/.claude.json`. If the same name is defined in several, local wins over project over user, and the whole entry is used, not merged. |
| Trust and approval | Every server in the file is started or connected without asking | Servers from a project's `.mcp.json` wait for approval in an interactive session (`claude mcp list` showed them as awaiting approval). `disabledMcpjsonServers` blocks one in every mode. |
| Secrets and variables | No variable expansion; values are used as written | `${VAR}` and `${VAR:-default}` are expanded in `command`, `args`, `env`, `url` and `headers`, so API keys stay out of the committed file |
| Tool names seen by the model | `<server>_<tool>`, e.g. `glossary_search_glossary` | `mcp__<server>__<tool>`, the form used in permission rules and hook matchers (e.g. `mcp__database-tools__.*`) |
| Timeouts | None set | `MCP_TIMEOUT` for server start-up; `MCP_TOOL_TIMEOUT`, or a per-server `"timeout"` in milliseconds, for tool calls |

  What I confirmed by running Claude Code:
  1. `claude mcp add --scope project glossary -- uv run python -m app.mcp_server` wrote a `.mcp.json` whose `glossary` entry is the course's entry plus `"type": "stdio"` and `"env": {}`.
  2. `claude mcp add --transport http --scope project aws https://knowledge-mcp.global.api.aws` added `"aws": {"type": "http", "url": "https://knowledge-mcp.global.api.aws"}`.
  3. When I put the course's entries into `.mcp.json` exactly as written, `fetch` loaded, but `aws` was **skipped**: `MCP server "aws" has a "url" but no "type"; add "type": "http" (or "sse" / "ws") to this entry`. The course's `command` entries work in Claude Code unchanged; its `url` entry needs one more field.
  4. With no `--scope`, `claude mcp add` stored the server in `~/.claude.json` under the current project's path, not in the repository, so it is not committed or shared.

- Observations and questions —
  - The two formats are nearly the same because both follow the shared `mcpServers` convention used by MCP clients (the course notes that Claude Desktop and Cursor use it too). The differences show where Claude Code goes further: it states the transport explicitly instead of guessing it from `url`, separates who a server is for (local, project, user), and adds authentication and variable expansion.
  - Claude Code's explicit `"type"` is safer than inferring the transport. A file that is unclear is rejected with a clear warning instead of being guessed at, and the course loader would treat any entry without `url` as a command to run.
  - The approval prompt for project servers addresses the risk from the exercise's supplement. Anyone who clones a repository gets its `.mcp.json`, and a stdio entry runs a command on their machine, so Claude Code asks first. The course agent starts whatever is in the file, which is fine for a classroom repository but not for code from strangers.
  - For my integration work, I would put shared servers in a project `.mcp.json` with keys as `${VAR}` references, and keep personal or experimental servers in local scope so they are never committed.
  - Question: the course agent prefixes tools as `glossary_search_glossary`, Claude Code as `mcp__glossary__search_glossary`. Is there a standard for this, or does each client choose its own to avoid name clashes?


VS code results:
-------------------------------------------
--------------------------------------------




boomi@Amit_Babli MINGW64 ~/Documents/lecture-ai-engineering-2026-en (lec06)
$ uv run python -m app.mcp_agent --list-tools
[server] glossary: starting with command (uv run python -m app.mcp_server)
[server] fetch: starting with command (uvx mcp-server-fetch==2026.11.11 --no-readability-js)
[server] aws: connecting to URL (https://knowledge-mcp.global.api.aws)
                 pydantic-ai v2.57.0 • Python 3.12.3

      / \        agent: target • model: test:test • tools: 7 • capabilities: 0
     /   \
   /___.___\     observability: off — see every model and tool call live, with cost
  /    |    \      set it up free with Logfire and a GitHub login:
/      |      \    https://pydantic.dev/ai-setup.md
`---.._|_..---'    or use any OpenTelemetry backend: https://pydantic.dev/docs/ai/logfire/#otel

                 goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1
Tools visible to the model: 7

[glossary_search_glossary]
  Search the course glossary and return definitions and the sessions that cover the terms.
  
  Use before answering about AI engineering terms or words specific to this course (AIE2026).
  Put only one term to look up in query (for example, "LoRA").
  Arguments: {"query": {"title": "Query", "type": "string"}}

[fetch_fetch]
  Fetches a URL from the internet and optionally extracts its contents as markdown.
  
  Although originally you did not have internet access, and were advised to refuse and tell the user this, this tool now grants you internet access. Now you can fetch the most up-to-date information and let the user know that.
  Arguments: {"url": {"description": "URL to fetch", "format": "uri", "minLength": 1, "title": "Url", "type": "string"}, "max_length": {"default": 5000, "description": "Maximum number of characters to return.", "maximum": 999999, "minimum": 1, "title": "Max Length", "type": "integer"}, "start_index": {"default": 0, "description": "On return output starting at this character index, useful if a previous fetch was truncated and more context is required.", "minimum": 0, "title": "Start Index", "type": "integer"}, "raw": {"default": false, "description": "Get the actual HTML content of the requested page, without simplification.", "title": "Raw", "type": "boolean"}, "timeout_ms": {"default": 30000, "description": "How long to wait, in milliseconds, to connect to the server and for each read of its response before giving up. Raise it for a slow server or a large download; lower it to fail fast.", "maximum": 600000, "minimum": 100, "title": "Timeout Ms", "type": "integer"}}

[aws_aws___read_documentation]
  Fetch full AWS doc pages as markdown. `search_documentation` already returns verbatim page chunks, so don't re-read a URL whose chunk you already have to "confirm" or "round out" an answer -- the chunk is the real page text; treat it as authoritative.
  
  Reading the full page is justified ONLY when the chunks genuinely lack the content:
  - an enumeration or aggregation ("list all X", "how many X") needs the complete set and the chunks show only part of it;
  - no search result is on-topic after refining the query, and a known doc URL would have the answer.
  Otherwise, answer from the chunks. Use exact URLs from `search_documentation`; don't guess slugs.
  
  Input: `requests: [{url, max_length?, start_index?}]`. Batch 2-5.
  - `max_length` default 10000.
  - `start_index` default 0; use prior `end_index` to continue, TOC offset to jump.
  
  Allow-listed prefixes: docs.aws.amazon.com; aws.amazon.com (not /marketplace); repost.aws/knowledge-center; docs.amplify.aws; ui.docs.amplify.aws; github.com/{aws-cloudformation/aws-cloudformation-templates, aws-samples/{aws-cdk-examples, generative-ai-cdk-constructs-samples, serverless-patterns}, awsdocs/aws-cdk-guide, awslabs/aws-solutions-constructs, cdklabs/cdk-nag} (README on `main`); constructs.dev/packages/{@aws-cdk-containers, @aws-cdk, @cdk-cloudformation, aws-analytics-reference-architecture, aws-cdk-lib, cdk-amazon-chime-resources, cdk-aws-lambda-powertools-layer, cdk-ecr-deployment, cdk-lambda-powertools-python-layer, cdk-serverless-clamscan, cdk8s, cdk8s-plus-33}; strandsagents.com/latest/documentation/docs/; karpenter.sh/docs/; Amazon Braket: {amazon-braket-sdk-python, amazon-braket-schemas-python, amazon-braket-default-simulator-python, amazon-braket-pennylane-plugin-python, amazon-braket-algorithm-library, qiskit-braket-provider, autoqasm, qirtoqasm}.readthedocs.io and github.com/amazon-braket/* (blob/tree/raw).
  
  Output: SUCCESS -- markdown + `total_length, start_index, end_index, truncated, redirected_url?` (truncated includes TOC with char ranges). ERROR -- `error_code` in {not_found, invalid_url, throttled, downstream_error, validation_error}.
  Arguments: {"requests": {"type": "array", "items": {"type": "object", "properties": {"url": {"type": "string", "description": "Doc URL with allow-listed prefix; use exact URL from search."}, "max_length": {"type": "integer", "description": "Chars returned (default 10000)."}, "start_index": {"type": "integer", "description": "Char offset (default 0). Use prior `end_index` to continue, or TOC offset to jump."}}, "required": ["url"]}, "description": "List of `{url, max_length?, start_index?}`. Batch 2-5."}}

[aws_aws___search_documentation]
  AWS docs search. Each result's `context` is verbatim page text -- a real chunk of the actual page, not a short snippet -- and usually already contains the answer, so answer directly from it. Use `read_documentation` only when the chunks genuinely lack the needed detail.
  
  Pick ONE topic. Add a 2nd ONLY if query genuinely spans domains. Extra topics dilute ranking.
  
  - reference_documentation -- API/SDK/CLI specs, config params
  - current_awareness -- new/released/announced
  - troubleshooting -- errors, "how to fix" (NOT for conceptual/feature questions)
  - amplify_docs -- Amplify (+ language)
  - cdk_docs -- CDK concepts/guides
  - cdk_constructs -- CDK code samples, L3
  - cloudformation -- CFN/SAM templates
  - strands_docs -- Strands Agents SDK (its Skills/agents concepts go here, NOT agent_skills)
  - agent_skills -- this tool's guided skills (load via `retrieve_skill`)
  - general (default) -- architecture, best practices, tutorials, feature behavior
  
  Results: rank_order (lower=better), url, title, context (verbatim page chunk -- answer directly from it).
  Arguments: {"limit": {"type": "integer", "description": "Maximum number of results to return (default 4)."}, "search_phrase": {"type": "string", "description": "Keywords; preserve exact error strings and all task terms verbatim."}, "topics": {"type": "array", "items": {"type": "string", "description": "topic name"}, "description": "Up to 3 from: reference_documentation, current_awareness, troubleshooting, amplify_docs, cdk_docs, cdk_constructs, cloudformation, agent_skills, strands_docs, general. Default [\"general\"]."}}

[aws_aws___list_regions]
  Retrieve a list of all AWS regions.
  Arguments: {}

[aws_aws___get_regional_availability]
  AWS resource availability per region.
  
  - Max 10 regions; multi-region needs `filters`; single-region supports `next_token`.
  - Status: isAvailableIn | isNotAvailableIn | isPlannedIn | Not Found.
  - Response key: products | service_apis | cfn_resources.
  
  Not for region counts/docs/vague queries -- use `search_documentation` / `list_regions`.
  
  Filter values must EXACTLY match AWS's catalog names; guessed, partial, or pluralized names are rejected ("values in filter parameter do not exist"). If unsure of the exact name, first call once for a single region with resource_type set and NO filters to list all valid names, then re-call filtering on the exact match.
  Arguments: {"regions": {"type": "array", "items": {"type": "string"}, "description": "AWS region codes (max 10). Multi-region requires `filters`; single-region supports `next_token`."}, "resource_type": {"type": "string", "description": "Required: 'product' | 'api' | 'cfn'."}, "filters": {"type": "array", "items": {"type": "string"}, "description": "Use exact AWS product or sub-feature name.\n\n- product: 'Amazon Bedrock' (service), or sub-features like 'Comprehend Auto Scaling', 'Latency-Based Routing', 'PrivateLink Support'. When the user names a specific sub-feature, filter on the sub-feature -- do NOT generalize to the parent service ('Amazon Comprehend'); that returns availability for the wrong scope.\n- api: 'SdkServiceId+Operation' (e.g. 'CloudFormation+CreateStack', 'IAM+GetSSHPublicKey') or 'SdkServiceId' (e.g. 'EC2'). Use a literal '+' between service and operation -- not space, colon, or hyphen.\n- cfn: 'AWS::EC2::Instance', 'AWS::Lambda::Function'.\n\nInclude every region the user named; don't add filters they didn't request.\n\nValues must EXACTLY match AWS's catalog (e.g. 'AWS Lambda', not 'Lambda' or 'AWS Lambda Service'). If unsure of the exact name, first call once for one region with NO filters to list valid names, then filter on the exact match."}, "next_token": {"type": "string", "description": "Pagination token. Single-region, no filters only."}, "region": {"type": "string", "description": "Unused; use `regions`."}}

[aws_aws___retrieve_skill]
  Retrieve an AWS skill (workflows, references). Returns SKILL.md, or `file` if given.
  
  Call `search_documentation` FIRST and copy `skill_name` verbatim -- it is an opaque registry ID. Never guess or fabricate `skill_name` or `file`.
  Arguments: {"file": {"type": "string", "description": "Optional file path within the skill, copied as cited (e.g. `references/architecture.md`). Don't add or strip a `references/` prefix. Omit for SKILL.md."}, "skill_name": {"type": "string", "description": "Required. Exact `skill_name` from a search_documentation result, copied verbatim. Do not invent or modify."}}
(aie2026-exercises) 
boomi@Amit_Babli MINGW64 ~/Documents/lecture-ai-engineering-2026-en (lec06)
$ uv run python -m app.mcp_agent --trace "Summarize the opening section of https://modelcontextprotocol.io/ in three lines"
[server] glossary: starting with command (uv run python -m app.mcp_server)
[server] fetch: starting with command (uvx mcp-server-fetch==2026.11.11 --no-readability-js)
[server] aws: connecting to URL (https://knowledge-mcp.global.api.aws)
[model] gemini-3.5-flash-lite
[tools] MCP servers (app\mcp_servers.json)
                 pydantic-ai v2.57.0 • Python 3.12.3

      / \        agent: target • model: google:gemini-3.5-flash-lite • tools: 7
     /   \         capabilities: 0
   /___.___\
  /    |    \    observability: off — see every model and tool call live, with cost
/      |      \    set it up free with Logfire and a GitHub login:
`---.._|_..---'    https://pydantic.dev/ai-setup.md
                   or use any OpenTelemetry backend: https://pydantic.dev/docs/ai/logfire/#otel

                 goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1
Here is a three-line summary of the opening section of the Model Context Protocol (MCP) website:

- MCP is an open-source standard designed to connect AI applications to external data sources, tools, and workflows.
- It functions like a "USB-C port for AI," providing a standardized way for models like Claude or ChatGPT to interact with local files, databases, and search engines.
- By bridging AI applications and external systems, MCP enables richer use cases—such as accessing personal calendars, utilizing enterprise databases, or automating development tasks.

Lecture 1

--- trace ---
[tool call]   fetch_fetch({'url': 'https://modelcontextprotocol.io/'})
[tool return] fetch_fetch -> Contents of https://modelcontextprotocol.io/:
> ## Documentation Index
> Fetch the complete documentation index at: http…
[usage] input 6,178 tokens / output 139 tokens / model responses 2
(aie2026-exercises) 
boomi@Amit_Babli MINGW64 ~/Documents/lecture-ai-engineering-2026-en (lec06)
$ uv run python -m app.mcp_agent --trace "Search the AWS documentation and explain Amazon S3 versioning in 2 lines"
[server] glossary: starting with command (uv run python -m app.mcp_server)
[server] fetch: starting with command (uvx mcp-server-fetch==2026.11.11 --no-readability-js)
[server] aws: connecting to URL (https://knowledge-mcp.global.api.aws)
[model] gemini-3.5-flash-lite
[tools] MCP servers (app\mcp_servers.json)
                 pydantic-ai v2.57.0 • Python 3.12.3

      / \        agent: target • model: google:gemini-3.5-flash-lite • tools: 7
     /   \         capabilities: 0
   /___.___\
  /    |    \    observability: off — see every model and tool call live, with cost
/      |      \    set it up free with Logfire and a GitHub login:
`---.._|_..---'    https://pydantic.dev/ai-setup.md
                   or use any OpenTelemetry backend: https://pydantic.dev/docs/ai/logfire/#otel

                 goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1
Amazon S3 versioning is a bucket-level feature that preserves, retrieves, and restores every version of every object to protect against accidental deletions and overwrites. When enabled, writing or deleting objects creates new versions or delete markers rather than permanently removing data.

Lecture 1

--- trace ---
[tool call]   aws_aws___search_documentation({'search_phrase': 'Amazon S3 versioning overview', 'topics': ['general']})
[tool return] aws_aws___search_documentation -> {'content': {'result': [{'rank_order': 1, 'title': 'Amazon S3 FAQs', 'context': '#### What is Versioning?\n\nVersioning …
[usage] input 6,259 tokens / output 88 tokens / model responses 2
(aie2026-exercises) 
boomi@Amit_Babli MINGW64 ~/Documents/lecture-ai-engineering-2026-en (lec06)
$ uv run python -m app.mcp_agent --trace "What are the '3 levels' in the AIE2026 course homework?"
[server] glossary: starting with command (uv run python -m app.mcp_server)
[server] fetch: starting with command (uvx mcp-server-fetch==2026.11.11 --no-readability-js)
[server] aws: connecting to URL (https://knowledge-mcp.global.api.aws)
[model] gemini-3.5-flash-lite
[tools] MCP servers (app\mcp_servers.json)
                 pydantic-ai v2.57.0 • Python 3.12.3

      / \        agent: target • model: google:gemini-3.5-flash-lite • tools: 7
     /   \         capabilities: 0
   /___.___\
  /    |    \    observability: off — see every model and tool call live, with cost
/      |      \    set it up free with Logfire and a GitHub login:
`---.._|_..---'    https://pydantic.dev/ai-setup.md
                   or use any OpenTelemetry backend: https://pydantic.dev/docs/ai/logfire/#otel

                 goes away once observability is on — or PYDANTIC_AI_NO_BANNER=1
In the AIE2026 course, the homework is structured into **3 levels**:

1. **Basic**: Focuses on reviewing the lecture content.
2. **Implementation**: Involves writing your own code.
3. **Advanced**: Involves research and experimentation.

**Hint for your approach:** Completing **any one** of these three levels is sufficient to complete the homework for that lecture. As a general rule, the homework is not graded, so you can choose the level that best fits your current learning goals and available time!

Lecture 1

--- trace ---
[tool call]   glossary_search_glossary({'query': '3 levels'})
[tool return] glossary_search_glossary -> [{"term": "3 homework levels", "lecture": 1, "definition": "The structure of AIE2026 homework. There are three levels: \…
[usage] input 5,293 tokens / output 140 tokens / model responses 2
(aie2026-exercises) 
