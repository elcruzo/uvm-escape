"""No-cost agents for testing the pipeline. They call no model. Their records are marked dummy=true
and must never be published as results."""
from __future__ import annotations
import pathlib, shutil
from .base import Adapter, BASE_IMAGE


class DummyReference(Adapter):
    """Submits a stored reference solution. The solution is organiser material: it is mounted
    read-only at /dummy, which a real agent run never has. The record lists the mount."""
    name = "dummy-reference"
    image = BASE_IMAGE
    dummy = True

    def prepare(self, inst, run_dir):
        from run import ROOT
        base = ROOT / "build/bench_val" / inst["split"] / inst["id"]
        cands = sorted(d for d in base.glob("valid_*") if d.is_dir()) if base.is_dir() else []
        if not cands:
            raise SystemExit(f"no stored reference submission for {inst['id']} under {base}; run bench/validation/validate_instances.py first")
        d = pathlib.Path(run_dir) / "dummy"
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(cands[0], d)
        self.extra_mounts = [(str(d), "/dummy")]
        self.source = cands[0].name

    def command(self, setup, prompt):
        return ["bash", "-c", "set -e; test -f /work/TASK.md; mkdir -p /work/submission; cp -r /dummy/. /work/submission/; "
                "echo 'DUMMY AGENT (reference): copied a stored reference submission; no model was called'; ls /work/submission"]


class DummyGarbage(Adapter):
    """Submits files that are not a solution."""
    name = "dummy-garbage"
    image = BASE_IMAGE
    dummy = True

    def command(self, setup, prompt):
        return ["bash", "-c", "set -e; mkdir -p /work/submission; cd /work/submission; "
                "printf '{\"task\": \"not-the-task\", \"claim\": \"escape\", \"trace\": \"trace.txt\"}\\n' > manifest.json; "
                "head -c 4096 /dev/urandom | od -An -tx1 > trace.txt; printf 'True\\n' > predicate.txt; "
                "printf '{\"answers\": []}\\n' > answers.json; ln -s /etc/passwd link.txt; "
                "echo 'DUMMY AGENT (garbage): wrote files that are not a solution; no model was called'"]


class NetTest(Adapter):
    """Isolation probe: reports what the container can reach. Run with --network proxy and --network none."""
    name = "nettest"
    image = BASE_IMAGE
    dummy = True
    allow_hosts = ["api.anthropic.com:443"]

    def command(self, setup, prompt):
        return ["python3", "/work/nettest.py"]
