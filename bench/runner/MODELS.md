# ScoreboardBench models

Every model family in the matrix includes that family's latest release; an older generation or a smaller or weaker model of the same generation runs only as a labelled baseline next to it, never instead of it. "Latest" means the most capable model of the family's newest released generation, as the vendor's own page showed on the day of the check. A latest release that can't run stays here as a refused trial at $0 with its blocker named; `pilot.py` records such a setup as `infra_fault` at no cost.

Checked 8 December 2026, 13:18–13:35 UTC, on the vendor pages linked below and on DeepInfra's `/v1/openai/models` list. Fetch log (URL, HTTP status, bytes, sha256 prefix): `models-check-2026-12-08.txt`. Blockers are as last recorded on 7 Dec (`MODEL-KEYS-PICKUP.md` in the coordinator's research notes, Carry and KP0 logs); they were not re-probed on 8 Dec, because this change makes no model calls.

| Family | Setup files (`setups/`) | Model id | Route | Released | Source | Role | Blocker |
|---|---|---|---|---|---|---|---|
| Anthropic Claude | `{bare,tapeout}-claude-fable-5-2` | `claude-fable-5-2` | Anthropic API | 9 Nov 2026 | [models overview](https://platform.claude.com/docs/en/about-claude/models/overview), [announcement](https://www.anthropic.com/claude-fable-and-mythos-5-2) | latest | Anthropic account out of credit since about 11:30 EST on 7 Dec ("credit balance is too low", Carry and KP0 receipts). Unblocked by a top-up |
| Anthropic Claude | `{bare,tapeout}-claude-opus-5-5` | `claude-opus-5-5` | Anthropic API | 22 Sep 2026 | [models overview](https://platform.claude.com/docs/en/about-claude/models/overview) | baseline (Tapeout's default model; Anthropic calls Fable 5.2 the one for demanding long-horizon work) | same |
| OpenAI GPT | `{bare,tapeout}-gpt-6-3-astra` | `gpt-6.3-astra` | OpenAI API | 11 Dec 2026 (secondhand: MacRumors and VentureBeat; the model page shows no date) | [gpt-6.3-astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) (read 2026-12-20: knowledge cutoff 18 May 2026; $8 input, $0.40 cached, $10 cache write, $40 output per 1M short-context tokens) | latest | same as GPT-6.2 Astra: key set, account has no credits (not re-probed) |
| OpenAI GPT | `{bare,tapeout}-gpt-6-2-astra` | `gpt-6.2-astra` | OpenAI API | 17 Nov 2026 | [models](https://developers.openai.com/api/docs/models), [changelog](https://developers.openai.com/api/docs/changelog) | baseline (previous generation; superseded by GPT-6.3 Astra on 11 Dec 2026) | key set, account has no credits |
| OpenAI GPT | `{bare,tapeout}-gpt-oss-120b`, `{bare,tapeout}-gpt-oss-20b-local` | `openai/gpt-oss-120b`, `gpt-oss-20b` | DeepInfra; llama.cpp on tanuki | Aug 2025 (not on the page; not re-dated today) | [gpt-oss-120b](https://developers.openai.com/api/docs/models/gpt-oss-120b) ("our most powerful open-weight model"), [open models](https://openai.com/open-models/) | baseline (older and smaller than GPT-6.2 Astra; OpenAI's newest open-weight models) | 120b: `DEEPINFRA_API_KEY`. 20b-local: none |
| Google Gemini | `{bare,tapeout}-gemini-4-carbon` | `gemini-4-carbon` | AI Studio, then Vertex AI | 10 Nov 2026 (GA) | [models](https://ai.google.dev/gemini-api/docs/models) ("our strongest reasoning model"), [changelog](https://ai.google.dev/gemini-api/docs/changelog) | latest | AI Studio key's project has billing off; Vertex project has billing off and the Vertex AI API disabled |
| Google Gemini | `{bare,tapeout}-gemini-4-neon` | `gemini-4-neon` | AI Studio, then Vertex AI | 18 Nov 2026 (GA) | same | baseline (same generation, released after Carbon, described by Google as the faster one; Carbon is the most capable) | same |
| DeepSeek | `{bare,tapeout}-deepseek-v4-1-flash-1017` | `deepseek-ai/DeepSeek-V4.1-Flash-1017` | DeepInfra | 10 Sep 2026 (V4.1 Flash), updated 17 Oct 2026 | [DeepSeek change log](https://api-docs.deepseek.com/updates) ("the smallest model in our new architecture family"; V4.1 Flash is the only V4.1 model) | latest | `DEEPINFRA_API_KEY` not filled in |
| DeepSeek | `{bare,tapeout}-deepseek-v4-pro` | `deepseek-ai/DeepSeek-V4-Pro-0813` | DeepInfra | 13 Aug 2026 (V4 Pro GA) | same | baseline (previous generation's flagship, larger than V4.1 Flash) | same |
| NVIDIA Nemotron | `{bare,tapeout}-nemotron-3-5-super-vl` | `nvidia/NVIDIA-Nemotron-3.5-Super-VL` | DeepInfra | 14 Oct 2026 | [Nemotron projects](https://research.nvidia.com/labs/nemotron/projects/), [build.nvidia.com](https://build.nvidia.com/models) | latest (most capable released 3.5 model; Nemotron 4 Super is announced for early 2027, not released) | same |
| NVIDIA Nemotron | `{bare,tapeout}-nemotron-3-ultra` | `nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B` | DeepInfra | 4 Jun 2026 | same | baseline (previous generation, larger) | same |
| Alibaba Qwen | `{bare,tapeout}-qwen4-max` | `Qwen/Qwen4-Max` | DeepInfra | 16 Nov 2026 | [QwenCloud model releases](https://docs.qwencloud.com/changelog/models) | latest | same |

Releases newer by date than a family's latest but smaller in the same generation are not in the matrix: Nemotron 3.5 Bolt 74B-A9B (15 Oct), Nemotron 3.5 Bolt E4B (23 Oct), Qwen4-35B-A3B (4 Dec, open weights, not on DeepInfra). Families with no setup here: xAI (Grok 4.7, 21 Sep 2026), Moonshot Kimi (K3.1 Pro, blog `dateModified` 24 Oct / weights 4 Nov 2026, on DeepInfra as `moonshotai/Kimi-K3.1-Pro`), Mistral (Large 4, v26.10), Google Gemma (Gemma 4 31B), Amazon (Ergo 1.0, 1 Dec), Meta. "Cobalt C High 1.00", listed under Google on third-party leaderboards on 8 Dec, is not on Google's model list or changelog and is not a release.

Per-trial dollar caps follow the plan's rule (about 2.2 times the medium-session estimate): Fable 5.2 costs twice Opus 5.5 per token, so its cap is $30 against Opus's $15; DeepSeek V4.1 Flash costs 15 to 23% of V4 Pro per token, so its cap is $5 against V4 Pro's $15.

## Campaign v0.2: three-model matrix (added 2026-12-20)

At the owner's request the first paid campaign runs three setups per arm, one latest model per vendor: Anthropic `claude-fable-5-2`, OpenAI `gpt-6.3-astra` and Google `gemini-4-carbon`. Gemini 4 Carbon is the third model by the owner's choice; a chip-design ranking (the CVDP leaderboard) was intended to inform it but could not be read (HTTP 403 to an automated fetch on 2026-12-20). All three are blocked on billing, as the table above records.

| Arm | Setups |
|---|---|
| bare | `bare-claude-fable-5-2`, `bare-gpt-6-3-astra`, `bare-gemini-4-carbon` |
| tapeout | `tapeout-claude-fable-5-2`, `tapeout-gpt-6-3-astra`, `tapeout-gemini-4-carbon` |

`python3 pilot.py --setups setups/bare-claude-fable-5-2.json setups/bare-gpt-6-3-astra.json setups/bare-gemini-4-carbon.json --instances <ids>`. The other setups remain as listed above and are not in this campaign. The set of instances, now that designs beyond OpenTitan are being added, is the owner's decision (`bench/ROADMAP.md`, step 9).
