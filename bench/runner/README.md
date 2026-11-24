# ScoreboardBench agent runner

Date: 2026-11-24. Status: implemented; verified end to end with dummy agents (no model, no cost).
**No agent, model or scaffold has been evaluated.** The Claude Code adapter has never been run
against a model. Nothing here is audited.

## 1. What one run does

```
python3 bench/runner/run.py --instance <id> --setup bench/runner/setups/<setup>.json --attempt <n>
```

| Step | Action | Code |
|---|---|---|
| 1 | Build the task bundle into a fresh workspace: allow-listed files only, sanitised tool sources, leak check. | `bundle.py` |
| 2 | Start the agent in a container that mounts only the workspace. | `run.py`, `adapters/` |
| 3 | Collect `workspace/submission`: top-level regular files, at most 16 files and 4 MiB; symlinks are skipped. | `run.py: collect` |
| 4 | Grade on the organiser side: `python3 bench/graders/grade.py <id> <submission>`. The grader process never receives a credential. | `run.py` |
| 5 | Write `runs/<run-id>/record.json`. | `run.py` |

Run record fields: run id, runner version, instance, family, IP, version, split, open-book flag,
setup (name, scaffold, model, effort, training cutoff, data retention), attempt, dummy flag, image
and image id, network mode, mounts, limits, names of the environment variables passed, allow-list,
bundle hash and size, wall time, agent exit status, timeout flag, usage as reported by the CLI
(tokens, turns), cost and its basis, transcript path and hash, proxy log path, submission notes,
grader JSON, grader exit status, pass, reward, status, exclusion reason, start and end time.

Status values: `completed`; `completed_agent_timeout` (scored on what was submitted);
`infra_fault` (bundle not built, container not started, grader exit status 2), which is an
exclusion with a reason and is re-run.

## 2. Isolation

Verified on 2026-11-24 by `python3 bench/runner/selftest.py` (record: `VERIFICATION.json`).

| Property | Enforced by | Verified |
|---|---|---|
| Only the bundle is visible: `/work` (read-write), a tmpfs at `/tmp`, a read-only root. | `docker run --read-only -v <workspace>:/work --tmpfs /tmp` | Probe: `/work` lists the bundle only; `host_repo_visible` false; root not writable. |
| No capability, no privilege gain, non-root, memory, CPU and process limits, wall-clock limit. | `--cap-drop ALL`, `no-new-privileges`, `--user`, `--memory`, `--cpus`, `--pids-limit`; host timeout and `docker kill` | By construction of the command; not attacked. |
| Network `none`: loopback only. | `--network none` | Probe: every connection and name lookup fails. |
| Network `proxy`: HTTPS to the model API host only. | Docker `--internal` network; sidecar `proxy.py` admits `CONNECT` to the adapter's allow-list; container DNS forwarder set to an unroutable address | Probe: external name not resolved; direct TCP to 1.1.1.1:443 blocked; `CONNECT api.anthropic.com:443` tunnels and the TLS certificate verifies (unauthenticated `GET /` answered 404); `CONNECT example.com:443` and `github.com:443` answered 403. The proxy log shows one ALLOW and two DENY lines. |
| No hidden material in the bundle. | `bundle.py: leak_check`: withheld path patterns; byte equality with any file of the withheld trees, the hidden directory or the secret seed; hidden reference material and answer-bearing phrases in text files | A planted mutant file and a planted hidden reference are detected (`VERIFICATION.json`). Two false alarms of the check were found by the dummy runs and corrected. |
| No credential in an image, a file or a record. | The adapter names environment variables; `docker run -e NAME` takes the value from the runner's environment; the record stores names only | By reading; no key was used. |

**Not enforced.**

1. What the agent sends through the allowed host. TLS is not inspected. Bundle content can leave
   that way, and anything the provider returns can enter. A provider-side tool (web search, code
   execution), if the model is given one by the provider, is outside this control.
2. Kernel and container-runtime escapes; side channels. Docker's default seccomp profile is used.
3. The agent can read its own API key.
4. The image is `linux/arm64` only.
5. A disk quota on the workspace: an agent can fill the host volume through `/work`.
6. Dummy agents receive one extra read-only mount, `/dummy`, with a stored submission. A real agent
   run has no such mount; the record lists every mount.

**Not verified.**

1. `Dockerfile.agent` has not been built (disk at 98 % on the reference workstation on
   2026-11-24). The Claude Code CLI has not been started inside a container.
2. Whether the Claude Code CLI works through the proxy with `--bare` and a read-only root.
3. Whether an agent can build the replay engine inside the container within the memory limit.
   The UVM build needs several GiB (`bench/STATUS.md`). Verified for the RTL harness only: in the
   bundle of `f2-pwm-master-plain`, inside the container with `--network none` and a read-only
   root, `python3 rtl_harness/run_rtl.py --variant master ...` built and ran in 40 s (2026-11-24).
4. Tool sources in the bundle were sanitised of four answer-bearing comments (`bundle.py: SANITISE`).
   No systematic search for further hints in the vendored sources was made.

## 3. Adapters

| Scaffold | State |
|---|---|
| `dummy-reference`, `dummy-garbage`, `nettest` | Implemented, run. No model. |
| `claude-code` | Implemented against `claude --help` of version 2.1.331: `claude -p <prompt> --model <id> --effort <level> --output-format stream-json --verbose --dangerously-skip-permissions --bare --no-session-persistence [--max-budget-usd N]`. Usage is read from the final `result` event. Parser tested on a synthetic transcript only. **Never run against a model.** |
| `codex`, `gemini-cli`, `opencode` | Declared; refused with a message. Interface: `adapters/__init__.py`. |

## 4. What the owner must provide to run real agents

1. **An API key per vendor**, exported in the shell that starts the runner: `ANTHROPIC_API_KEY` for
   `claude-code`. A key created for the campaign with a spend limit; not the owner's personal
   session. The runner does not read a keychain, an OAuth login or a file.
2. **The agent image**: `docker build -f bench/runner/Dockerfile.agent -t scoreboardbench-agent:20261124 bench/runner`
   (needs network and about 0.5 GiB of disk; estimate).
3. **The list of setups**: one JSON file per setup under `setups/` (scaffold, model id, effort,
   limits, `max_budget_usd`, training cutoff, whether the provider retains inputs). An example is
   `setups/claude-code-opus-5-5-high.example.json`.
4. **A budget** and a wall-clock limit per attempt, fixed before the first run and published.
5. **A secret seed** (`python3 bench/gen/generate.py --init-secret`), the hidden split generated
   and validated from it, and the published commitment.
6. **A decision** on whether the public (open-book) instances are run at all.
7. Docker with at least 8 GiB for the VM, and the simulator caches under `build/` built by their
   owning components.

## 5. Cost estimate per attempt

**These are estimates. No agent has been run; no token count has been measured.**

Measured input: the bundle is 4.4 MB in 450 to 480 files, of which 0.37 MB (PATTGEN) to 0.60 MB
(PWM) are documentation, checker sources, written requirements and tools outside the vendored UVM
library. At four bytes per token (assumption) that is 90,000 to 150,000 tokens if read in full.

Prices (`prices.json`; source: the claude-api skill bundled with Claude Code 2.1.331, table
cached 2026-11-03; US dollars per million tokens): Claude Fable 5.2 8 / 40, cache read 0.20;
Claude Opus 5.5 4 / 20, cache read 0.20; Claude Sonnet 5.5 2 / 10, cache read 0.10; Claude Haiku
5.5 0.10 / 0.50 for prompts up to 100,000 tokens. No cache-write price was verified; uncached
input is priced at the input rate, which understates a cache write. No price of another vendor
was verified.

Assumed sessions (assumptions, not measurements): light = 40 turns at a mean context of 60,000
tokens; medium = 120 turns at 120,000; heavy = 300 turns at 200,000. The context of each turn
after the first is billed as a cache read.

| Session (assumed) | Uncached input | Cache read | Output | Fable 5.2 | Opus 5.5 | Sonnet 5.5 |
|---|---|---|---|---|---|---|
| light | 0.15 M | 2.4 M | 0.03 M | $2.9 | $1.7 | $0.8 |
| medium | 0.30 M | 14.4 M | 0.10 M | $9.3 | $6.1 | $3.0 |
| heavy | 0.60 M | 60 M | 0.25 M | $26.8 | $19.4 | $9.7 |

Campaign size: 55 public instances plus the hidden split, three attempts each. For 110 instances
and one setup: 330 attempts; at the medium assumption about $2,000 on Claude Opus 5.5, with a
range of about $550 (light) to $6,400 (heavy). `--max-budget-usd` caps one attempt.

Organiser-side grading cost is machine time only: 0.1 to 45 s per grade for families F1, F2, F5,
F6 and F7; 30 to 230 s for F3 (one sandbox build per distinct submission); F4 needs one UVM build
of several minutes per distinct scoreboard.
