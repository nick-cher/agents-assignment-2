"""
Part 2: GitHub MCP Integration

Configure McpToolset to connect to the GitHub MCP server.

Unlike Part 1 (where tools are Python functions we wrote), here the tools live in
a SEPARATE process: the GitHub MCP server, launched with `npx`. McpToolset starts
that server over stdio and auto-imports whatever tools it advertises
(search_repositories, list_issues, create_issue, ...). That is the whole point of
MCP: a standard protocol so an agent can borrow tools it didn't author.
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

load_dotenv()

# Path to MCP server configuration (for the file-based option)
MCP_CONFIG_PATH = Path(__file__).parent.parent / "config" / "mcp_servers.json"

# The npm package that provides the GitHub MCP server.
GITHUB_MCP_ARGS = ["-y", "@modelcontextprotocol/server-github"]


def _require_token() -> str:
    """Return the GitHub token from the environment or raise a clear error."""
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
    if not token or token.startswith("ghp_your"):
        raise ValueError(
            "GITHUB_PERSONAL_ACCESS_TOKEN not set in .env "
            "(create a classic token with 'repo' + 'write:issues' scopes)."
        )
    return token


def has_github_token() -> bool:
    """True if a real GitHub token is configured. Used to decide whether to attach
    the GitHub toolset, so Part 1 keeps working before Part 2 is set up."""
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
    return bool(token) and not token.startswith("ghp_your")


# =============================================================================
# REQUIRED: Direct Configuration
# =============================================================================
def get_github_mcp_toolset() -> McpToolset:
    """Create the GitHub MCP toolset by configuring the server directly in code.

    Returns:
        An McpToolset that launches `npx @modelcontextprotocol/server-github`
        with the token in its environment and exposes its tools to the agent.
    """
    token = _require_token()

    server_params = StdioServerParameters(
        command="npx",
        args=GITHUB_MCP_ARGS,
        env={"GITHUB_PERSONAL_ACCESS_TOKEN": token},
    )

    return McpToolset(
        connection_params=StdioConnectionParams(server_params=server_params)
    )


# =============================================================================
# OPTIONAL: File-based Configuration
# =============================================================================
def load_mcp_config() -> dict:
    """Load MCP server configuration from JSON file."""
    if not MCP_CONFIG_PATH.exists():
        raise FileNotFoundError(f"MCP config not found: {MCP_CONFIG_PATH}")

    with open(MCP_CONFIG_PATH) as f:
        config = json.load(f)

    # Replace environment variable placeholders like "${GITHUB_PERSONAL_ACCESS_TOKEN}"
    github_config = config.get("mcpServers", {}).get("github", {})
    env = github_config.get("env", {})
    for key, value in env.items():
        if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
            env_var = value[2:-1]
            env[key] = os.getenv(env_var, "")

    return config


def get_github_mcp_toolset_from_config() -> McpToolset:
    """Same toolset, but built from config/mcp_servers.json instead of hard-coded
    values. Shows how MCP servers are usually declared in a shared config file."""
    config = load_mcp_config()
    github = config["mcpServers"]["github"]

    token = github["env"].get("GITHUB_PERSONAL_ACCESS_TOKEN")
    if not token:
        raise ValueError("GITHUB_PERSONAL_ACCESS_TOKEN not set in .env")

    server_params = StdioServerParameters(
        command=github["command"],
        args=github["args"],
        env=github["env"],
    )

    return McpToolset(
        connection_params=StdioConnectionParams(server_params=server_params)
    )


# =============================================================================
# BONUS (+25 points) - Tool Search Pattern (implemented later if we do the bonus)
# =============================================================================


# Built only when a real token is present, so importing this module during Part 1
# (no token yet) does not fail. The agent appends these to its tool list.
mcp_tools = [get_github_mcp_toolset()] if has_github_token() else []
