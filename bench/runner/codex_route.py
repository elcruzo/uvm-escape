"""The OpenAI fallback route: the Codex CLI on the user's ChatGPT login, driving the trial sandbox through mcp_sandbox.py.

BLOCKED (see BLOCKED below): it refuses every trial before a session starts; the refusal is recorded as a failed route and the
trial is never graded. `config()` is the configuration the probe (codex_probe.py) checks.

The configuration (`config()`) is the most closed one this Codex version allows: a throwaway CODEX_HOME with a copy of the login,
the shell, unified exec, image viewer, web search, browser and computer use, multi-agent, goals, plugins, hooks and memories
off, the sandbox's four tools auto-approved over MCP. It is not closed enough: the probe still lists the account's apps.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

import agent_loop as AL

CODEX = ["pnpm", "dlx", "@openai/codex@0.174.0"]
AUTH = pathlib.Path(os.environ.get("SBB_CODEX_AUTH", pathlib.Path.home() / ".codex/auth.json"))
HERE = pathlib.Path(__file__).resolve().parent


def config(route, host, container, toollog, marker, limits) -> str:
    args = [str(HERE / "mcp_sandbox.py"), "--host", host, "--container", container, "--log", str(toollog), "--marker", str(marker)]
    return "\n".join([
        f'model = "{route["model"]}"',
        f'model_reasoning_effort = "{route.get("reasoning", "high")}"',
        'approval_policy = "never"', 'sandbox_mode = "read-only"', 'web_search = "disabled"',
        "[features]", "shell_tool = false", "unified_exec = false", "view_image = false", "plugins = false", "hooks = false",
        "memories = false", "remote_plugin = false", "tool_suggest = false", "guardian_approval = false",
        # on by default in 0.174 and able to act on this machine or start other models: all off. The code-mode host stays on: it is the
        # only path by which this version calls MCP tools (probe: bench/runner/codex_probe.py checks what it can reach).
        "browser_use = false", "browser_use_external = false", "browser_use_full_cdp_access = false", "browser_annotation_api = false",
        "in_app_browser = false", "computer_use = false", "multi_agent = false", "goals = false",
        "[mcp_servers.sbb]", f'command = "{sys.executable}"', "args = " + json.dumps(args),
        'default_tools_approval_mode = "approve"', "enabled_tools = " + json.dumps([t.name for t in AL.TOOLS]),
        f"tool_timeout_sec = {1900}", "startup_timeout_sec = 60", ""])


BLOCKED = ("the ChatGPT login gives the Codex session the account's connected apps (codex_apps: Notion read and write, ChatGPT spaces, "
           "site deployment and its environment variables, parental-control settings, plugin management), plus apply_patch on this machine, "
           "image generation and sub-agent spawning; the probe of 2026-12-07 (bench/runner/codex_probe.py, record CODEX_PROBE.json) listed "
           "them with every documented switch off. A benchmark agent may not hold them, so this route serves no trial")


def run(route, sb, limits, log) -> dict:
    """Refuses: see BLOCKED. Reopening is a code change, made after codex_probe.py lists only the sandbox tools."""
    raise AL.RouteFailed("route_blocked", BLOCKED)
