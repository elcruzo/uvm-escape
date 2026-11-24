"""Claude Code CLI in headless mode. Flags checked against `claude --help` of version 2.1.331 on
2026-11-24: -p/--print, --model, --effort, --output-format stream-json, --verbose,
--dangerously-skip-permissions, --bare, --no-session-persistence, --max-budget-usd.

Not run against a model in this repository: no paid evaluation was made. The command line, the
usage parser and the image are therefore untested against a live session; the parser is tested on
a synthetic transcript (bench/runner/selftest.py)."""
from __future__ import annotations
import json
from .base import Adapter, AGENT_IMAGE


class ClaudeCode(Adapter):
    name = "claude-code"
    image = AGENT_IMAGE
    api_key_env = ["ANTHROPIC_API_KEY"]
    allow_hosts = ["api.anthropic.com:443"]

    def command(self, setup, prompt):
        cmd = ["claude", "-p", prompt, "--model", setup["model"], "--output-format", "stream-json", "--verbose",
               "--dangerously-skip-permissions", "--bare", "--no-session-persistence"]
        if setup.get("effort"):
            cmd += ["--effort", setup["effort"]]
        if setup.get("max_budget_usd") is not None:
            cmd += ["--max-budget-usd", str(setup["max_budget_usd"])]
        return cmd

    def env(self, setup):
        # --bare: authentication is strictly ANTHROPIC_API_KEY; no keychain, no OAuth, no CLAUDE.md discovery.
        return {"HOME": "/tmp/home", "DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}

    def parse_usage(self, transcript):
        """The last `result` event of the stream-json output carries usage and total_cost_usd."""
        out = {}
        for line in transcript.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "result":
                u = ev.get("usage") or {}
                out = dict(input_tokens=u.get("input_tokens"), output_tokens=u.get("output_tokens"),
                           cache_creation_input_tokens=u.get("cache_creation_input_tokens"), cache_read_input_tokens=u.get("cache_read_input_tokens"),
                           cost_usd_reported_by_cli=ev.get("total_cost_usd"), num_turns=ev.get("num_turns"), duration_ms=ev.get("duration_ms"),
                           is_error=ev.get("is_error"), stop_subtype=ev.get("subtype"))
        return {k: v for k, v in out.items() if v is not None}
