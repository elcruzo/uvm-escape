"""The OpenAI fallback route: the Codex CLI on the user's ChatGPT login, driving the trial sandbox through mcp_sandbox.py.

A throwaway CODEX_HOME holds a copy of ~/.codex/auth.json (deleted after the trial) and a config that turns off every
built-in tool that could act on this machine (shell, unified exec, image viewer, web search) and every user extension
(plugins, hooks, memories, skills, MCP servers other than the sandbox's). Codex runs in an empty directory with a
read-only sandbox. The model therefore has the four tools of the bare loop and no other; the scaffold around them is
Codex's, which the record states (`route.scaffold`).

Usage comes from Codex's JSON events (tokens; no dollar price on a plan login: "plan, not metered").
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

import agent_loop as AL

CODEX = ["pnpm", "dlx", "@openai/codex@0.174.0"]
AUTH = pathlib.Path(os.environ.get("SBB_CODEX_AUTH", pathlib.Path.home() / ".codex/auth.json"))
HERE = pathlib.Path(__file__).resolve().parent
LIMIT_TEXT = ("usage limit", "rate limit", "quota", "try again later", "unauthorized", "401", "403", "auth")


def config(route, host, container, toollog, marker, limits) -> str:
    args = [str(HERE / "mcp_sandbox.py"), "--host", host, "--container", container, "--log", str(toollog), "--marker", str(marker)]
    return "\n".join([
        f'model = "{route["model"]}"',
        f'model_reasoning_effort = "{route.get("reasoning", "high")}"',
        'approval_policy = "never"', 'sandbox_mode = "read-only"', 'web_search = "disabled"',
        "[features]", "shell_tool = false", "unified_exec = false", "view_image = false", "plugins = false", "hooks = false",
        "memories = false", "remote_plugin = false", "tool_suggest = false",
        "[mcp_servers.sbb]", f'command = "{sys.executable}"', "args = " + json.dumps(args),
        f"tool_timeout_sec = {1900}", "startup_timeout_sec = 60", ""])


def run(route, sb, limits, log) -> dict:
    if not AUTH.is_file():
        raise AL.RouteFailed("no_key", "no Codex login (~/.codex/auth.json)")
    home = pathlib.Path(tempfile.mkdtemp(prefix="sbb-codex-home-", dir=pathlib.Path.home() / "agent-work/sbb-run"))
    cwd = home / "empty"; cwd.mkdir()
    toollog, marker = home / "tools.jsonl", home / "submitted"
    try:
        shutil.copyfile(AUTH, home / "auth.json"); os.chmod(home / "auth.json", 0o600)
        (home / "config.toml").write_text(config(route, sb.host, sb.name, toollog, marker, limits))
        env = {k: v for k, v in os.environ.items() if not k.endswith(("_API_KEY", "_TOKEN")) and not k.startswith(("AWS_", "OPENAI", "ANTHROPIC"))}
        env.update(CODEX_HOME=str(home), NO_COLOR="1")
        t0 = time.time()
        try:
            p = subprocess.run([*CODEX, "exec", "--json", "--skip-git-repo-check", "-C", str(cwd), AL.SYSTEM + "\n\n" + AL.PROMPT],
                               env=env, capture_output=True, text=True, timeout=limits["wall_s"])
            stdout, stderr, timed_out = p.stdout, p.stderr, False
        except subprocess.TimeoutExpired as e:
            stdout, stderr, timed_out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "", True
        usage = dict(input=0, cached_input=0, output=0, reasoning=0)
        turns, errors, builtin = 0, [], []
        for line in stdout.splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            kind, item = ev.get("type", ""), ev.get("item") or {}
            if kind == "turn.completed":
                turns += 1
                u = ev.get("usage") or {}
                usage["input"] += u.get("input_tokens") or 0; usage["cached_input"] += u.get("cached_input_tokens") or 0
                usage["output"] += u.get("output_tokens") or 0; usage["reasoning"] += u.get("reasoning_output_tokens") or 0
            elif kind in ("error", "turn.failed") or item.get("type") == "error":
                errors.append(str(ev.get("message") or ev.get("error") or item.get("message"))[:300])
            if item.get("type") in ("command_execution", "file_change", "web_search"):
                builtin.append(item.get("type"))
            log(dict(event="codex", type=kind, item_type=item.get("type"), text=(item.get("text") or "")[:2000]))
        tools = [json.loads(l) for l in toollog.read_text().splitlines()] if toollog.exists() else []
        for t in tools:
            log(t)
        if builtin:
            raise AL.RouteFailed("isolation", f"Codex used built-in tool(s) {sorted(set(builtin))}; the route is not isolated")
        if not usage["output"]:
            kind = "plan_limit" if any(any(s in e.lower() for s in LIMIT_TEXT) for e in errors) else "no_output"
            raise AL.RouteFailed(kind, "; ".join(errors)[:400] or (stderr or "")[-400:])
        end = "submitted" if marker.exists() else ("wall_time" if timed_out else "stopped_without_submit")
        return dict(end=end, model_calls=turns, tool_calls=len(tools), usage=usage, wall_s=round(time.time() - t0, 1),
                    scaffold="codex-cli 0.174.0 exec (ChatGPT login) with the sandbox tools over MCP", errors=errors[:5])
    finally:
        shutil.rmtree(home, ignore_errors=True)
