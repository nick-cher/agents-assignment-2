## Grade: 100 / 100

**Assignment:** Google Workspace Assistant + GitHub MCP (ADK)  
**Attempt:** 1 of 2  ·  **Graded:** 2026-07-11  ·  Commit `1f42ed5`

### Score breakdown
| Criterion | Max | Earned | Notes |
|-----------|-----|--------|-------|
| tool_design | 18 | 18 | Option A (calendar). Five plain-function tools (list_upcoming_events, find_available_slots, create_event, check_conflicts, reschedule_event) with action-verb names, complete Args/Returns docstrings, and fully typed parameters, collected into the calendar_tools list at line 270. Exceeds the 3+ requirement. (`workspace_assistant/tools/calendar_tools.py:270`) |
| agent_instructions | 14 | 14 | System instruction is clear and scoped: injects today's date, enumerates each tool, and gives 7 behavior rules including call check_conflicts before writes (rule 2), confirm details before create/reschedule (rule 3), honor error status (rule 5), and never invent event IDs (rule 6). (`workspace_assistant/agent.py:35`) |
| error_handling | 14 | 14 | Every tool wraps its API call in try/except and returns a user-friendly {status:'error', message} dict on failure (e.g. lines 82-83, 146-147, 191-192, 227-228, 266-267); success paths return {status:'success', ...}. Uniform contract the agent can reason over. (`workspace_assistant/tools/calendar_tools.py:82`) |
| functionality | 14 | 14 | All tools obtain the service via get_calendar_service() and call the correct Calendar API: events().list (line 71), events().insert (line 180), events().patch (line 254). Timezone resolved/cached via _timezone_name and RFC3339 conversion; find_available_slots gap-sweep and check_conflicts intersection logic are correct. Judged statically from code structure (no execution). (`workspace_assistant/tools/calendar_tools.py:59`) |
| code_quality | 10 | 10 | Readable, well-organized, thoroughly documented code with helper utilities (_timezone_name caching, _to_rfc3339). Tools wired into an LlmAgent via create_agent() (agent.py:62-81, tools=list(calendar_tools)); root_agent exported for adk web. (`workspace_assistant/agent.py:62`) |
| mcp_configured | 10 | 10 | get_github_mcp_toolset() builds an McpToolset with StdioConnectionParams/StdioServerParameters launching npx @modelcontextprotocol/server-github and the token in env (lines 52-69). Attached to the agent in agent.py:74. A file-based variant is also provided. (`workspace_assistant/tools/mcp_tools.py:52`) |
| github_queries | 15 | 15 | Server params (command/args/env) are correctly formed so McpToolset auto-imports the GitHub server tools (search_repositories, list_issues, create_issue) end-to-end; system instruction github_block (agent.py:27) guides their use. Judged from code correctness since grading is static; reflection reports the queries firing live. (`workspace_assistant/tools/mcp_tools.py:61`) |
| mcp_error_handling | 5 | 5 | _require_token() raises a clear, actionable ValueError when the token is missing or still the placeholder (lines 31-39); has_github_token() gates attachment so the agent builds cleanly without a token (agent.py:71-74). Reflection notes a create-issue failure (issues disabled) surfaced gracefully rather than crashing. (`workspace_assistant/tools/mcp_tools.py:31`) |
| Integrity deduction | — | 0 | Provided files unmodified |
| **Total** | **100** | **100** | |

### What went well
- Five well-designed calendar tools (exceeding the 3+ minimum) with action-verb names, complete Args/Returns docstrings, and full type hints, treating the docstring+signature as the model-facing contract (calendar_tools.py:41-276).
- Thoughtful system instruction that injects today's date and enforces a safe multi-tool flow: check conflicts before writes, confirm details, respect error status, never fabricate event IDs (agent.py:35-59).
- Consistent, defensive error handling: every tool returns a uniform {status, message} dict so failures become data the agent can explain rather than crashes (calendar_tools.py:82-83 and throughout).
- Clean MCP integration with token gating so Part 1 keeps working before Part 2 is configured, plus a clear, honest reflection (1008 words) that traces real debugging (stale model name, ADK session bug, missing defer_loading).

### What to improve (actionable)
- Have create_event call check_conflicts internally before writing, so conflict-avoidance does not depend on the model remembering the instruction (student already notes this).
- Handle all-day events and timezones more explicitly in check_conflicts/find_available_slots, which currently focus on timed events, to avoid edge-case false positives.
- Add a delete/cancel event tool to round out full calendar lifecycle management.
- Consider the tool_filter route to the defer_loading idea on ADK 2.3.0 to capture at least part of the bonus context-savings pattern.

### Automated checks
- ✅ All required files implemented
- ✅ Provided files unmodified
- ✅ 0/0 output artifacts committed
- ✅ Reflection 1008 words

### Resubmission
You may resubmit **once**. Push fixes to this repo, then notify the instructor; we'll re-grade as **Attempt 2 (final)**. This is attempt 1 of 2.

---
*Graded automatically with Claude Code against the course rubric. Questions → contact the instructor.*


---
<sub>🔎 **Autograder record** — attempt 1 of 2 · graded at commit `1f42ed5` · delivered 2026-07-11T18:01:23Z. Commits pushed to `main` after this timestamp are treated as a resubmission.</sub>
