from __future__ import annotations

BASE_IMAGE = "tapeout-toolchain:20261123"
AGENT_IMAGE = "scoreboardbench-agent:20261124"

PROMPT = ("You are in /work. Read TASK.md and WORKSPACE.md and carry out the task. Use the files and tools of this "
          "workspace only. Write your submission into /work/submission exactly as TASK.md specifies, then stop.")


class Adapter:
    name = "base"
    image = BASE_IMAGE
    api_key_env: list = []
    allow_hosts: list = []
    dummy = False
    extra_mounts: list = []          # (host path, container path); organiser-declared, recorded in the run record

    def command(self, setup, prompt):
        raise NotImplementedError

    def env(self, setup):
        return {}

    def parse_usage(self, transcript):
        return {}

    def prepare(self, inst, run_dir):
        """Hook before the container starts (dummy agents stage their stored submission here)."""


class NotImplementedAdapter(Adapter):
    def __init__(self, name):
        self.name = name

    def command(self, setup, prompt):
        raise SystemExit(f"scaffold {self.name!r} is declared and not implemented: its CLI is not in the agent image and its usage "
                         "report has no parser here. Write bench/runner/adapters/<name>.py against the Adapter interface and test it.")
