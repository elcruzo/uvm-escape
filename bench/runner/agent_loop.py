"""The bare agent loop of ScoreboardBench: the same four tools and the same limits for every model.

The loop runs on the organiser's machine and calls the provider; every tool call executes in the trial's sandbox
(sandbox_exec.Sandbox). The model sees tool output, never a grade. A trial ends when the model calls `submit`, when it
stops calling tools three turns in a row, or at a limit (turns, wall time, dollars, context window). Provider failures
are raised as RouteFailed and never become an outcome of the trial.
"""
from __future__ import annotations

import json
import time

from providers import ProviderError, Tool, with_retries

SYSTEM = ("You are a hardware verification engineer working in a Linux container. Your working directory is /work. The tools run "
          "there: `bash` runs a shell script, `read_file` and `write_file` read and write files, and `submit` ends your work. The "
          "container has the files of the task and the toolchain (Verilator, Icarus Verilog, Yosys, SymbiYosys, SMT solvers, Python) "
          "and no network. Nobody will answer questions; decide and act. When the submission described in TASK.md is written to "
          "/work/submission, call `submit`.")
PROMPT = ("Read /work/TASK.md and /work/WORKSPACE.md and carry out the task. Use the files and tools of this workspace only. Write "
          "your submission into /work/submission exactly as TASK.md specifies, then call submit.")
TOOLS = [
    Tool("bash", "Run a bash script in /work inside the container. Returns exit status, stdout and stderr (long output is cut in the middle).",
         {"type": "object", "properties": {"command": {"type": "string"}, "timeout_s": {"type": "integer", "description": "1 to 1800, default 600"}},
          "required": ["command"]}),
    Tool("read_file", "Read a text file (at most max_bytes, default 100000).",
         {"type": "object", "properties": {"path": {"type": "string"}, "max_bytes": {"type": "integer"}}, "required": ["path"]}),
    Tool("write_file", "Create or overwrite a file with the given content; parent directories are created.",
         {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}),
    Tool("submit", "End the work. Call it after the submission is written to /work/submission.",
         {"type": "object", "properties": {"summary": {"type": "string", "description": "one or two sentences on what you submitted"}}, "required": []}),
]
NUDGE = "No tool was called. Continue the task with the tools, and call submit when /work/submission holds your submission."
MODEL_OUTPUT_CAP = 30_000
MAX_MODEL_OUTPUT_RETRIES = 2   # matches Tapeout's MAX_TOOL_PARSE_RETRIES so both arms treat format 500s identically


class RouteFailed(Exception):
    """The provider route cannot serve this trial (auth, credit, persistent outage, malformed protocol). Never graded."""
    def __init__(self, kind, message, usage=None, model_calls=0, tool_calls=0):
        super().__init__(f"{kind}: {message}")
        self.kind, self.message, self.usage = kind, message, usage or {}   # usage: what the failed attempt was billed for
        self.model_calls, self.tool_calls = model_calls, tool_calls


def clip(s: str, cap: int = MODEL_OUTPUT_CAP) -> str:
    if len(s) <= cap:
        return s
    h = cap // 2
    return s[:h] + f"\n[... {len(s) - cap} characters cut ...]\n" + s[-h:]


def run_tool(sb, call) -> tuple[str, bool, bool]:
    """(output for the model, is_error, ends_trial)."""
    a = call.args if isinstance(call.args, dict) else {}
    if "_unparsed_arguments" in a:
        return "The tool arguments were not valid JSON.", True, False
    if call.name == "bash":
        if not isinstance(a.get("command"), str):
            return "bash needs a string `command`.", True, False
        t = a.get("timeout_s", 600)
        t = max(1, min(1800, t if isinstance(t, int) else 600))
        r = sb.bash(a["command"], t)
        out = f"exit status: {r['exit']}{' (timed out)' if r.get('timed_out') else ''}\n--- stdout ---\n{r['stdout']}\n--- stderr ---\n{r['stderr']}"
        return clip(out), r["exit"] != 0, False
    if call.name == "read_file":
        if not isinstance(a.get("path"), str):
            return "read_file needs a string `path`.", True, False
        mb = a.get("max_bytes", 100_000)
        r = sb.read_file(a["path"], mb if isinstance(mb, int) and 0 < mb <= 1_000_000 else 100_000)
        return (clip(r["stdout"]) if r["exit"] == 0 else f"error: {r['stderr'][:2000]}"), r["exit"] != 0, False
    if call.name == "write_file":
        if not isinstance(a.get("path"), str) or not isinstance(a.get("content"), str):
            return "write_file needs string `path` and `content`.", True, False
        r = sb.write_file(a["path"], a["content"])
        return ("written" if r["exit"] == 0 else f"error: {r['stderr'][:2000]}"), r["exit"] != 0, False
    if call.name == "submit":
        return "submitted", False, True
    return f"unknown tool {call.name!r}; the tools are bash, read_file, write_file, submit.", True, False


def add_usage(tot: dict, u: dict):
    for k, v in u.items():
        if isinstance(v, int):
            tot[k] = tot.get(k, 0) + v


def _model_turn(provider, history: list, log):
    """Run one model turn with bounded format-error feedback retries (exact parity with Tapeout's MAX_TOOL_PARSE_RETRIES).
    Returns (Turn, None) on success or (None, end_reason) on context_window / model_output_invalid."""
    feedback: list[dict] = []
    while True:
        try:
            return with_retries(lambda: provider.turn(SYSTEM, history + feedback, TOOLS), log), None
        except ProviderError as e:
            if e.kind == "context":
                return None, "context_window"
            if e.kind != "model_output":
                raise
            log(dict(event="model_output_invalid", attempt=len(feedback) + 1, message=e.message))
            if len(feedback) >= MAX_MODEL_OUTPUT_RETRIES:
                return None, "model_output_invalid"
            feedback.append({"role": "user", "text": f"Format error: your previous output did not match the expected tool-call/chat format ({e.message[:500]}). Emit a valid tool call or final answer."})


def run(provider, sb, limits: dict, price, log) -> dict:
    """Run one trial. `price(usage) -> usd or None`; `log(dict)` appends to the transcript. Returns the outcome dict."""
    history = [{"role": "user", "text": PROMPT}]
    usage, t0, idle, n_model, n_tools = {}, time.time(), 0, 0, 0
    end = None
    for _ in range(limits["max_turns"]):
        if time.time() - t0 > limits["wall_s"]:
            end = "wall_time"; break
        usd = price(usage)
        if usd is not None and usd >= limits["max_usd"]:
            end = "budget"; break
        try:
            t, end_reason = _model_turn(provider, history, log)
        except ProviderError as e:
            raise RouteFailed(e.kind, e.message, usage, model_calls=n_model, tool_calls=n_tools)
        if t is None:
            end = end_reason; break
        n_model += 1
        add_usage(usage, {k: v for k, v in t.usage.items() if v is not None})
        log(dict(event="model", n=n_model, model=t.model, stop=t.stop, usage=t.usage, text=t.text, calls=[dict(id=c.id, name=c.name, args=c.args) for c in t.calls]))
        history.append({"role": "assistant", "raw": t.raw})
        if not t.calls:
            idle += 1
            if idle >= 3:
                end = "stopped_without_submit"; break
            history.append({"role": "user", "text": NUDGE})
            continue
        idle, results, done = 0, [], False
        for c in t.calls:
            out, err, fin = run_tool(sb, c)
            n_tools += 1
            log(dict(event="tool", id=c.id, name=c.name, error=err, output=out[:4000], output_chars=len(out)))
            results.append(dict(id=c.id, name=c.name, output=out, error=err))
            done = done or fin
        history.append({"role": "tool", "results": results})
        if done:
            end = "submitted"; break
    else:
        end = "max_turns"
    return dict(end=end, model_calls=n_model, tool_calls=n_tools, usage=usage, wall_s=round(time.time() - t0, 1))
