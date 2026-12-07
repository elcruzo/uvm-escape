#!/usr/bin/env python3
"""MCP server (stdio, JSON-RPC 2.0, one message per line) that gives an agent CLI the four ScoreboardBench tools, executed
in an already running trial sandbox. Used by codex_route.py so that the Codex login route has exactly the tools of the
bare loop and none of its own.

  mcp_sandbox.py --host local|<ssh alias> --container NAME --log FILE --marker FILE
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agent_loop as AL                 # noqa: E402
from providers import ToolCall          # noqa: E402
from sandbox_exec import Sandbox        # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True); ap.add_argument("--container", required=True)
    ap.add_argument("--log", required=True); ap.add_argument("--marker", required=True)
    a = ap.parse_args()
    sb = Sandbox(a.host, image="", limits={})
    sb.name = a.container
    log = open(a.log, "a")
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        mid, method = msg.get("id"), msg.get("method")
        if mid is None:                       # a notification
            continue
        if method == "initialize":
            res = {"protocolVersion": (msg.get("params") or {}).get("protocolVersion", "2025-06-18"),
                   "capabilities": {"tools": {}}, "serverInfo": {"name": "sbb-sandbox", "version": "1"}}
        elif method == "tools/list":
            res = {"tools": [{"name": t.name, "description": t.description, "inputSchema": t.schema} for t in AL.TOOLS]}
        elif method == "tools/call":
            p = msg.get("params") or {}
            out, err, fin = AL.run_tool(sb, ToolCall(str(mid), p.get("name", ""), p.get("arguments") or {}))
            log.write(json.dumps(dict(event="tool", name=p.get("name"), error=err, output=out[:4000], output_chars=len(out))) + "\n"); log.flush()
            if fin:
                pathlib.Path(a.marker).write_text("submitted\n")
                out = "submitted. Your work is finished; end your turn now without further tool calls."
            res = {"content": [{"type": "text", "text": out}], "isError": bool(err)}
        else:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method {method} not supported"}}) + "\n")
            sys.stdout.flush(); continue
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": res}) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
