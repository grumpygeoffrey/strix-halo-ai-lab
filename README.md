# Strix Halo AI Lab

**Can your local model finish the job?** A Windows 11 case study on the GMKtec EVO-X2. December 2026 measurements on one machine. Selected tests repeated on the same hardware. Not independently replicated.

When a Dutch date came back as a JSON object instead of text, the calendar was right but the parser rejected it. On a second model, a single instruction to omit Markdown turned 9 strict passes into 27. Test the interface before buying more memory or switching models.

- [Start here: machine and protocol](docs/method.md)
- [Faster tokens, better agents? Speculative decoding and structured output](docs/mtp-agents.md)
- [When less thinking is better](docs/adaptive-reasoning.md) — Qwen4 tied overall but failed different tasks. Includes a local router and Dutch/English tests.
- [Qwen4 Vulkan crashes on Windows: 26.5.1 vs 26.12.1](docs/qwen4-vulkan-crashes.md) — both failure cases passed on the newer driver without a llama.cpp upgrade.
- [Local AI Token Meter: offline Windows widget](docs/token-meter.md) · [Theme gallery](tools/token-meter/gallery/)
- [Faster at 120K, slower in a tool loop: Qwen4 on the Radeon 8060S](docs/qwen4-prompt-cache.md) — llama.cpp prompt reuse, crashes and Strata comparisons
- [Qwen4 on Strix Halo: when an old AMD workaround costs time](docs/strata-0245.md)
- [KV cache: less memory, faster generation, or both?](docs/kv-cache-comparison.md)
- [When is a sleeping model really out of the way?](docs/sleep-memory.md)
- [Dense versus MoE at Q8: startup and response speed](docs/dense-moe.md)
- [Duplicate models: 86 GiB case study and read-only scanner](docs/duplicate-models.md)
- [Run the community toolkit](docs/toolkit.md)
- [One, two and four simultaneous clients](docs/clients.md)
- [Time to retrieve a label through 256K](docs/retrieval.md)
- [Windows RAM, graphics memory and commit](docs/windows-memory.md)
- [MTP speed, draft counts and stability](docs/mtp.md)
- [NemoChonk Compact versus Ultra](docs/nemochonk.md)
- [Ornith: speed versus usable answers](docs/ornith.md)
- [Abliterated: two sleep/wake cycles, vision and GPU handoff](docs/abliterated-endurance.md)
- [Windows lazy loading: startup, available RAM and the first request](docs/lazy-loading.md)
- [Qwen4 IQ3 versus Abliterated: prompt processing and generation through 128K](docs/qwen4-comparison.md)
- [Context depth on Qwen4 IQ3: graph, timings and raw samples](docs/context-depth.md)
- [Run the new portable probe and read the replication protocol](docs/replication.md)
- [Prompt reuse, speculative decoding and a Vulkan reliability check](docs/prompt-reuse.md)
- [Which stack finished the same work sooner?](docs/stacks.md)
- [What failed: retrieval, formatting, or the date?](docs/output.md)
- [Model trade-offs](docs/models.md) and [historical measurements](results/baseline.csv)

These are small, repeated, synthetic tests. They do not measure unrestricted web research, general intelligence or safety. No weights, vendor software, live tools or private session records are included.

## What you can reproduce

The [repeat measurements](results/repeat.csv) cover the historical IQ3 and Abliterated tests, plus a separate [portable probe](tools/bench.py). The probe runs against your own local server. It tests a new set of Dutch tasks, not the private historical suite. See the [run instructions](docs/replication.md) before comparing results. When sharing a run, include the model, quantisation, engine build, OS, driver, RAM split and cache settings. Do not post credentials, private prompts or raw logs.

## Licence and attribution

Copyright 2026 Strix Halo AI Lab contributors. The code and tests in `tools/` are available under the [MIT License](LICENSE). The README, original documentation in `docs/` and benchmark data in `results/` are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Please credit [Strix Halo AI Lab](https://github.com/grumpygeoffrey/strix-halo-ai-lab), link the licence and indicate changes. These terms do not cover third-party models, software or linked material.
