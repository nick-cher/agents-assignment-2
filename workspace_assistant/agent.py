"""
Google Workspace Assistant - Main Agent Definition

Part 1: Calendar tools + system instruction (implemented below).
Part 2: McpToolset for GitHub (added later).
"""

from datetime import datetime

from google.adk.agents import LlmAgent

from config.settings import Settings
from tools.calendar_tools import calendar_tools
from tools.mcp_tools import has_github_token, get_github_mcp_toolset


def _system_instruction(with_github: bool = False) -> str:
    """Build the agent's system instruction.

    We inject today's date because a language model has no built-in clock: without
    this, it cannot resolve 'tomorrow' or 'next Monday' into an actual date to pass
    to the tools. When GitHub is enabled (Part 2), we also describe those abilities.
    """
    today = datetime.now().astimezone().strftime("%A, %Y-%m-%d")
    github_block = ""
    if with_github:
        github_block = """

You can also work with the user's GitHub account through the GitHub tools:
- list or search their repositories,
- show open issues in a repository,
- create a new issue in a repository.
When the user asks about GitHub, use those tools. Confirm the repository name and,
before creating an issue, confirm the title and body with the user first."""
    return f"""You are a helpful Google Calendar assistant. Today is {today}.

You help the user understand and manage their calendar. You can:
- list_upcoming_events: see what is on the calendar.
- find_available_slots: find free time on a given day for a meeting of some length.
- create_event: schedule a new meeting.
- check_conflicts: see whether a proposed time overlaps existing events.
- reschedule_event: move an existing event to a new time.

Rules for how you behave:
1. Resolve relative dates ('today', 'tomorrow', 'next Friday') into concrete dates
   using today's date above, and pass tools ISO 8601 strings like
   '2026-07-06T14:00:00'.
2. Before creating or rescheduling an event, call check_conflicts first and warn
   the user if the time is already busy.
3. Always confirm the details (title, date, start and end time) with the user
   before you actually create or move an event.
4. If the user is vague ('sometime next week', 'a quick sync'), ask a brief
   clarifying question or offer options rather than guessing.
5. Every tool returns a dict with a 'status' key. If status is 'error', do not
   pretend it worked: tell the user plainly what failed and suggest a next step.
6. Never invent event IDs. To reschedule, first list events to get the real ID.
7. Keep replies short and readable. Show times in a friendly format, not raw ISO.
{github_block}
"""


def create_agent() -> LlmAgent:
    """Create the Workspace Assistant agent.

    Part 1 tools (Calendar) are always included. The Part 2 GitHub MCP toolset is
    attached only when a real GITHUB_PERSONAL_ACCESS_TOKEN is configured, so the
    agent still builds cleanly before Part 2 is set up.
    """
    settings = Settings()

    with_github = has_github_token()
    tools = list(calendar_tools)
    if with_github:
        tools.append(get_github_mcp_toolset())

    return LlmAgent(
        name="workspace_assistant",
        model=settings.model_name,
        instruction=_system_instruction(with_github=with_github),
        tools=tools,
    )


def create_agent_with_tool_search() -> LlmAgent:
    """BONUS: Create agent with defer_loading for tool search."""
    raise NotImplementedError("Bonus: Implement tool search pattern")


# ADK's `adk web` looks for a module-level `root_agent`.
root_agent = create_agent()
