"""Where an agent's commands run: one container per trial, on this machine (docker) or on a remote host (podman over SSH).

The container holds the bundle and nothing else: no network (`--network none`), read-only root, no capabilities, no
privilege gain, memory/CPU/process limits, a tmpfs at /tmp, and no environment variable from the organiser. No
credential ever enters it; the model is called by the loop on the organiser's machine. Commands arrive on standard input
(`bash -s`), so no quoting of agent text through SSH or the container runtime is needed.
"""
from __future__ import annotations

import io
import os
import pathlib
import shlex
import shutil
import subprocess
import tarfile
import time
import uuid

SSH_OPTS = ["-o", "BatchMode=yes", "-o", "ServerAliveInterval=30", "-o", "ControlMaster=auto",
            "-o", "ControlPath=~/.ssh/cm-sbb-%r@%h:%p", "-o", "ControlPersist=15m"]
OUT_CAP = 200_000          # bytes of stdout/stderr kept per command before the loop's own truncation


def _docker_is_podman() -> bool:
    """`docker` on the GPU hosts is podman (its --version says so)."""
    try:
        return "podman" in subprocess.run(["docker", "--version"], capture_output=True, text=True, timeout=30).stdout.lower()
    except (OSError, subprocess.TimeoutExpired):
        return False


class SandboxError(Exception):
    """The sandbox itself failed (host unreachable, runtime error): an infrastructure fault, never an agent outcome."""


class Sandbox:
    def __init__(self, host: str, image: str, limits: dict, scratch: str = "agent-work/sbb-sandbox"):
        self.host, self.image, self.limits = host, image, limits
        self.name = "sbb-" + uuid.uuid4().hex[:12]
        self.remote = host != "local"
        self.runtime = "podman" if self.remote else "docker"
        self.podman = self.remote or _docker_is_podman()   # rootless podman needs keep-id for a writable /work
        self.dir = f"{scratch}/{self.name}" if self.remote else None
        self.local_dir: pathlib.Path | None = None
        self.tools: dict | None = None        # set by start(): the tool containers' pristine task and build cache

    # -- plumbing -------------------------------------------------------------------------------------------------
    def _cmd(self, argv: list[str]) -> list[str]:
        return ["ssh", *SSH_OPTS, self.host, shlex.join(argv)] if self.remote else argv

    def _run(self, argv, stdin: bytes | None = None, timeout: float | None = None):
        return subprocess.run(self._cmd(argv), input=stdin, capture_output=True, timeout=timeout)

    # -- lifecycle ------------------------------------------------------------------------------------------------
    def start(self, workspace: pathlib.Path):
        L = self.limits
        if self.remote:
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w") as tf:
                tf.add(workspace, arcname=".")
            r = self._run(["bash", "-c", f"mkdir -p {shlex.quote(self.dir)} && tar -C {shlex.quote(self.dir)} -xf -"], stdin=buf.getvalue(), timeout=600)
            if r.returncode:
                raise SandboxError("workspace upload failed: " + r.stderr.decode(errors="replace")[-300:])
            home, uid, gid = self._run(["bash", "-c", "echo $HOME $(id -u) $(id -g)"], timeout=60).stdout.decode().split()
            # keep-id maps the remote user into the container; the image's own user (uid 1000) could not write the mount
            mount, user = f"{home}/{self.dir}", ["--userns=keep-id", "--user", f"{uid}:{gid}"]
            # the task as given and a build cache for per-call tool containers; the agent's container mounts neither
            q = shlex.quote(self.dir)
            r = self._run(["bash", "-c", f"cp -a {q} {q}-pristine && mkdir -p {q}-cache"], timeout=600)
            if r.returncode:
                raise SandboxError("pristine copy failed: " + r.stderr.decode(errors="replace")[-300:])
            self.tools = dict(image=self.image, pristine=f"{mount}-pristine", cache=f"{mount}-cache", run_args=user)
        else:
            self.local_dir = workspace
            mount, user = str(workspace), [*(["--userns=keep-id"] if self.podman else []), "--user", f"{os.getuid()}:{os.getgid()}"]
            pristine, cache = workspace.parent / (workspace.name + "-pristine"), workspace.parent / (workspace.name + "-cache")
            shutil.rmtree(pristine, ignore_errors=True); shutil.copytree(workspace, pristine, symlinks=True); cache.mkdir(exist_ok=True)
            self.tools = dict(image=self.image, pristine=str(pristine), cache=str(cache), run_args=user)
        argv = [self.runtime, "run", "-d", "--name", self.name, "--network", "none", "--read-only", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges", "--memory", L["memory"], "--memory-swap", L["memory"], "--cpus", str(L["cpus"]),
                "--pids-limit", str(L.get("pids", 1024)), *user, "--tmpfs", "/tmp:rw,exec,size=2g,mode=1777",
                "-v", f"{mount}:/work", "--workdir", "/work", "-e", "HOME=/tmp/home", self.image, "sleep", "infinity"]
        r = self._run(argv, timeout=300)
        if r.returncode:
            raise SandboxError("container did not start: " + r.stderr.decode(errors="replace")[-400:])

    def stop(self):
        self._run([self.runtime, "rm", "-f", self.name], timeout=120)
        if self.remote and self.dir:
            q = shlex.quote(self.dir)
            self._run(["bash", "-c", f"rm -rf {q} {q}-pristine {q}-cache"], timeout=600)
        elif self.tools:
            for k in ("pristine", "cache"):
                shutil.rmtree(self.tools[k], ignore_errors=True)

    # -- the agent's tools ---------------------------------------------------------------------------------------
    def bash(self, script: str, timeout_s: int) -> dict:
        t0 = time.time()
        argv = [self.runtime, "exec", "-i", self.name, "timeout", "-k", "10", str(int(timeout_s)), "bash", "-s"]
        try:
            r = self._run(argv, stdin=script.encode(), timeout=timeout_s + 60)
        except subprocess.TimeoutExpired:
            return dict(exit=None, stdout="", stderr=f"command exceeded {timeout_s} s and was killed", seconds=round(time.time() - t0, 1), timed_out=True)
        if r.returncode in (125, 126) and b"no such container" in r.stderr.lower():
            raise SandboxError("container vanished: " + r.stderr.decode(errors="replace")[-200:])
        return dict(exit=r.returncode, stdout=r.stdout[:OUT_CAP].decode(errors="replace"), stderr=r.stderr[:OUT_CAP].decode(errors="replace"),
                    seconds=round(time.time() - t0, 1), timed_out=r.returncode == 124)

    def write_file(self, path: str, content: str) -> dict:
        p = shlex.quote(path)
        return self.bash_stdin(f'mkdir -p "$(dirname {p})" && cat > {p}', content.encode())

    def bash_stdin(self, cmd: str, data: bytes) -> dict:
        r = self._run([self.runtime, "exec", "-i", self.name, "bash", "-c", cmd], stdin=data, timeout=300)
        return dict(exit=r.returncode, stdout=r.stdout[:OUT_CAP].decode(errors="replace"), stderr=r.stderr[:OUT_CAP].decode(errors="replace"))

    def read_file(self, path: str, limit: int = 100_000) -> dict:
        return self.bash(f"head -c {int(limit)} -- {shlex.quote(path)}", 60)

    def pull(self, rel: str, dest: pathlib.Path):
        """Copy /work/<rel> out of the container to dest (a fresh directory): regular files at its top level only, read inside
        the container. A <rel> that is a symlink, or not a directory, yields nothing: following it on the host would grade
        host files the container never held (bench/AUDIT_05.md, correction 3)."""
        d = shlex.quote(f"/work/{rel}")
        script = f"[ -d {d} ] && [ ! -L {d} ] && cd {d} && find . -mindepth 1 -maxdepth 1 -type f -print0 | tar --null -T - -cf -"
        r = self._run([self.runtime, "exec", self.name, "bash", "-c", script], timeout=300)
        if r.returncode != 0 or not r.stdout:
            return                                  # no directory there: the record says no submission
        dest.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tf:
            for m in tf.getmembers():
                name = m.name[2:] if m.name.startswith("./") else m.name
                if m.isfile() and name and "/" not in name:
                    (dest / name).write_bytes(tf.extractfile(m).read())
