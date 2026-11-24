"""Agent adapters of the ScoreboardBench runner.

An adapter turns a setup into a container invocation and reads usage out of the transcript.

  class Adapter:
      name: str                      # scaffold name written into the run record
      image: str                     # container image (must exist locally)
      api_key_env: list[str]         # environment variables that carry credentials; read from the host
                                     # environment at run time, passed by name, never written to disk
      allow_hosts: list[str]         # host:port pairs the egress proxy admits ("" = no network)
      def command(self, setup, prompt) -> list[str]     # argv inside the container, cwd = /work
      def env(self, setup) -> dict                       # further environment (no secrets)
      def parse_usage(self, transcript: str) -> dict     # tokens and cost as reported by the CLI, or {}

Implemented and tested: `dummy-reference`, `dummy-garbage` (no model, no cost), `nettest` (isolation
probe). Implemented, not run against a model (no paid evaluation was made): `claude-code`.
Declared, not implemented: `codex`, `gemini-cli`, `opencode`; each needs its CLI in the agent image and
a parser for its usage report, and is refused until someone who can test it writes the adapter.
"""
from .base import Adapter, NotImplementedAdapter           # noqa: F401
from .dummy import DummyReference, DummyGarbage, NetTest    # noqa: F401
from .claude_code import ClaudeCode                          # noqa: F401

REGISTRY = {"dummy-reference": DummyReference, "dummy-garbage": DummyGarbage, "nettest": NetTest, "claude-code": ClaudeCode,
            "codex": lambda: NotImplementedAdapter("codex"), "gemini-cli": lambda: NotImplementedAdapter("gemini-cli"),
            "opencode": lambda: NotImplementedAdapter("opencode")}


def get(name):
    if name not in REGISTRY:
        raise SystemExit(f"unknown scaffold {name!r}; known: {', '.join(sorted(REGISTRY))}")
    return REGISTRY[name]()
