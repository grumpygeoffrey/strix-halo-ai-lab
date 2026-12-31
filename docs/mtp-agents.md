# Faster tokens, better agents? Testing speculative decoding and structured output on AMD Strix Halo

31 December 2026 · Strix Halo AI Lab · One Windows machine, two Strata releases

Turning on multi-token prediction (MTP) took Qwen4 from **63.95 to 97.90 tokens/s** on Strata 0.2.48. But across six tool-using tasks that succeeded both ways, it saved **less than a second in total**. For a different problem, getting usable JSON back, changing the request mattered more than changing the decoder.

![Strata 0.2.48: median decode rose 53.1%, direct requests took 33.6% less time and matched agent runs took 1.9% less time.](mtp-agents.png)

## Three clocks, three answers

MTP lets the engine propose several tokens and check them together. Stock here means **MTP off**, not all speculation off: Strata could still use lookup drafting. We changed the setting within each release. The 53.1% gain is **not** the gain from upgrading Strata.

| Expanded comparison | 0.2.47 stock → MTP | 0.2.48 stock → MTP |
|---|---:|---:|
| Median decode, tokens/s | 66.40 → 93.65 | 63.95 → 97.90 |
| Median prompt processing, ms | 283.4 → 293.8 | 283.1 → 285.5 |
| Median first streamed content or reasoning, ms | 334 → 343 | 333 → 335 |
| Direct requests, total seconds incl. errors | 68.963 → 45.856 | 73.541 → 48.804 |
| Strict agent passes, all attempts | 7/10 → 6/10 | 6/10 → 7/10 |
| Agent seconds, only pairs passing both ways | 37.536 → 33.537 (5 pairs) | 42.219 → 41.421 (6 pairs) |

**Generation.** Each launch got three numbered variants of a request to explain why the sky is blue. Each used 42 prompt tokens, zero reported cached tokens and 96 generated tokens. We took the median of six engine-reported decode rates per setting. First streamed output includes reasoning, so it need not be the first word the user sees. Neither startup nor model loading is in these timings.

**Direct requests.** We sent 12 short prompts about Python output, disk capacity and Dutch extraction at two reasoning settings, twice: 48 requests per setting of MTP. Prompts occupied 59–77 tokens. We summed client times, including wrong answers. On 0.2.48 the batch took 33.6% less time. Both modes scored 4/12 with reasoning off and 10/12 on low in each repeat. On 0.2.47 those scores were 4/12 and 8/12. Matching totals on these prompts do not establish general equivalence.

**Agents.** A Hermes agent had to call a local source tool in the right order, return the correct JSON, then recall the country and deadline from conversation history without another call. Three of the five cases required following an index through four documents, including a correction. We counted a pass only when the path, answer and follow-up passed without a failed run. We timed the main conversation plus the follow-up, not the tool function alone.

A quick wrong answer should not win a speed test. We paired each case by release and repeat, then compared times only if both modes passed. On 0.2.48 that left A, E and J in both repeats. MTP cut their total time by **1.9%**. The different five-pair subset on 0.2.47 took 10.7% less time. Those subsets omit hard failures and cannot rank the releases. The one-pass differences in opposite directions are too small to call a reliability improvement.

An earlier pilot suggested about **7%** less agent time. That was case A alone, twice per mode: 7.2% on 0.2.47 and 6.6% on 0.2.48. We changed the iteration limit from six to nine and expanded the workload, so we kept the pilot separate. Restricting the expanded test to A and E, which always passed, gives 12.8% and 1.0% less time respectively. The choice of tasks matters. We did not isolate how much time went to repeated prompt processing, tool handling or client overhead.

## A valid object can still be wrong

In the pilot we also compared ordinary JSON instructions with a strict `response_format` JSON schema. We matched nine short prompts at two reasoning settings by prompt hash and effort. We excluded the long ledger prompt because it had no schema counterpart. The 18 comparisons covered source citations, storage decisions and an ordered list (57–157 input tokens).

**Ordinary instructions passed 10/18; the schema passed 17/18.** That tally repeated in all eight Qwen launches across both versions and both decoding modes. These were the same questions repeated, not eight independent datasets. Ordinary requests ran first, so order may have helped. We measured the API request option, not whether a particular grammar engine ran. The agent test above did not use this option.

The remaining miss was a Dutch disk-space question with reasoning off. A 16 GiB file on a disk with 19 GiB free leaves 3 GiB, below the required 5 GiB reserve. The model returned `FIT`. The schema required a string called `decision`; it couldn't check the arithmetic. For an automated download, have code check the reserve before acting.

## What we would use

For batches of direct requests, we would try MTP first. For an interactive agent, measure time to a correct result on its actual tools before changing the default. For structured replies, request the schema and still validate the values. A faster parser-friendly mistake is still a mistake.

## Setup and evidence

- GMKtec EVO-X2, Ryzen AI MAX+ PRO 395, Radeon 8060S, 128 GiB unified memory with 64 GiB reserved for graphics. Windows 11 build 26300, AMD driver 32.0.32031.5009, HIP.
- [Strata 0.2.47](https://github.com/Niko1221/Strata/releases/tag/v0.2.47) and [0.2.48](https://github.com/Niko1221/Strata/releases/tag/v0.2.48), Q4 Lite 0.1.99 and 0.1.100 respectively. `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS`, FP16 KV, 131,072 context, prefill 2,048, one active request, conversation cache and disk spill set to zero. Temperature 0, seed 17, 512-token answer cap except the speed probe.
- Two launches per release and mode, reversing launch order on the second pass. Isolated local Hermes client, no cloud fallback, reasoning off for agent calls. Exact per-turn agent prompt lengths, power limits, thermals, background load and OS cache state were not controlled or fully recorded. No independent replication.

Run `python tools/replay_mtp.py` from the extracted root with Python 3.9+ and no extra packages. The [replay](../tools/replay_mtp.py) checks the expected rows and paired prompt hashes and recalculates the figures from [speed](../results/mtp-speed.csv), [direct tasks](../results/mtp-tasks.csv), [agent attempts](../results/mtp-agents.csv) and [structured replies](../results/mtp-structured.csv). It checks the arithmetic, not the original grading. The export omits raw conversations, local paths and the private agent harness. It cannot rerun inference.

Related: [machine and protocol](https://github.com/grumpygeoffrey/strix-halo-ai-lab/blob/1a963898646077660807e390488766af5e7d9fda/docs/method.md) · [adaptive reasoning](https://github.com/grumpygeoffrey/strix-halo-ai-lab/blob/1a963898646077660807e390488766af5e7d9fda/docs/adaptive-reasoning.md) · [pilot prompt generator](https://github.com/grumpygeoffrey/strix-halo-ai-lab/blob/1a963898646077660807e390488766af5e7d9fda/tools/adaptive-reasoning-router/benchmark.py).

© 2026 Strix Halo AI Lab contributors. Article, chart and data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Replay: [MIT](../LICENSE).
