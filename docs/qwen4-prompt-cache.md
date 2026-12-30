# Faster at 120K, slower in a tool loop: Qwen4 on the Radeon 8060S

**Follow-up:** [Two Vulkan crashes: what the minidumps showed and which settings helped](qwen4-vulkan-crashes.md).

We had explicitly disabled prompt reuse in our llama.cpp test. Turning it back on made a Dutch agent workload 3.69× faster on shared successful tasks. Strata still finished sooner, but the original gap was partly a consequence of how we ran the test. Here's how we checked the token counts and the answers.

## The missing column in the benchmark

We ran an isolated [Hermes](https://hermesagent.com/docs/user-guide/local-models) agent with one local tool. Each task asked it in Dutch to open an index, follow two references, extract facts and return JSON with ordered citations. A follow-up asked for two fields without another lookup. No live search, external judge or cloud fallback. Nine synthetic cases, twice in opposite engine order, with fresh case histories. These are consistency checks, not 18 independent questions.

| Original IQ3 run | Strict passes | Model requests | Prompt tokens presented | Reused | Newly processed | Time on shared successes |
|---|---:|---:|---:|---:|---:|---:|
| llama.cpp b13833, Vulkan | 17/18 | 93 | 244,407 | 0 | 244,407 | 377.948 s |
| Strata 0.2.45, HIP 0.1.97 | 17/18 | 88 | 230,832 | 222,863 | 7,969 | 45.844 s |

Token totals cover all attempts, including misses, excluding warm-ups. Time includes the tool loop and follow-up, not startup, for the seven cases both engines passed on both runs (A, C, D, E, F, G, I). Across **all** attempts, the corresponding totals were 488.627 s and 56.235 s. The tie hides different failures: Vulkan got the answer right on B but made extra lookups; HIP stopped after the index on H and returned incorrect fields. A pass required the exact tool path, streamed output, strict JSON and a correct follow-up without further calls.

The original client explicitly sent `cache_prompt: false` to both endpoints. Vulkan evaluated the entire prompt each time. Strata's logs showed prefix reuse and suffix drafting even with MTP off. This is a comparison of two configurations, **not** an inherent HIP speed advantage. The original prompts were 2,445–2,862 tokens, not 120K. Both endpoints had one slot, 131,072 context, thinking off requested, seed 17, temperature zero and a 512-token cap per call. Vulkan used Q8_0 KV; HIP used FP16.

## Change the request before changing the engine

We repeated the same Hermes workflow on b13833 with a fresh process for each configuration, first off → on → cp and then in reverse. `off` explicitly disabled request reuse; `on` changed only `cache_prompt` to true. `cp` kept reuse on and allowed four context checkpoints with a minimum spacing of 256 tokens. All kept `--cache-ram 0`: the question was whether one live slot could reuse work, not whether to keep a separate archive of conversations. The checkpoint arm tests a configuration, not proof that each turn restored a checkpoint.

| Setting | Passes / 18 | Calls | Prompt tokens | Reused | Evaluated | All attempts (s) | Paired (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 18 | 90 | 236236 | 0 | 236236 | 471.454 | 376.115 |
| on | 16 | 93 | 245374 | 197502 | 47872 | 130.589 | 101.888 |
| cp | 16 | 96 | 252976 | 205055 | 47921 | 136.642 | 105.461 |

Paired times sum both repetitions for A, C, D, E, F, G, H, the cases passing every fresh configuration on both runs. Do not compare this column directly with a differently selected historical subset. Reuse here is full input length minus newly evaluated tokens from each completed server request. Generation and tool paths can change; this is not a replay of fixed outputs.

**Reuse cut paired time by 72.91% (3.69×), but did not close the gap.** With reuse on, the server skipped 80.49% of the input tokens across all attempts. Both strict misses involved extra lookups (I, then B); the final answers and follow-ups were correct. With checkpoints, B failed twice on the lookup path and once also returned incorrect citations. Both checkpoint runs created checkpoints, but we found no logged restores or additional speed benefit. This does not establish that caching caused the misses: the initial message hashes differed across launches even for the same fixture, and we had only two rounds. These are isolated harness settings, not measured Desktop defaults.

For a narrower comparison with the earlier HIP runs, take just A, C, D, E, F and G, passed by every fresh configuration and both historical HIP runs. Across both rounds, cache-off Vulkan took 327.680 seconds, cache-on 88.445, cache-on with checkpoints 91.334, and historical HIP 39.835. This post hoc comparison is not interleaved or matched for drafting and KV type. For this workload we'd keep Strata for agent loops and test ordinary slot reuse first on a dedicated llama.cpp instance. Do not assume safe cross-user isolation from a single-client test.

## What the release upgrade actually bought

Same Windows 11 build 26300 machine, Ryzen AI MAX+ PRO 395, Radeon 8060S, 128 GiB unified RAM with 64 GiB reserved for graphics, Adrenalin 26.5.1 (32.0.31007.1017), Balanced power plan. Watt limit and OS file-cache temperature unknown. Two fresh launches per model/build, reversing build order. Times below are medians at **122,880 actual input tokens**. Ready is process start to health; first token is measured from the warmed request to visible content.

| Qwen4 35B A3B weights | Vulkan build | Ready (s) | First token (s) | Prompt tok/s | Decode tok/s |
|---|---|---:|---:|---:|---:|
| IQ3 | b12969 | 5.67 | 317.19 | 387.48 | 45.58 |
| IQ3 | b13368 | 14.53 | 212.70 | 577.90 | 47.67 |
| IQ3 | b13833 | 35.01 | 210.86 | 582.93 | 53.05 |
| Abliterated | b12969 | 8.20 | 304.04 | 404.25 | 41.43 |
| Abliterated | b13368 | 16.27 | 203.65 | 603.56 | 42.81 |
| Abliterated | b13833 | 26.05 | 202.42 | 607.23 | 46.38 |

IQ3 means GSQ-RCO IQ3_XXS; Abliterated is UD-Q4_K_XL. These are different model variants; compare builds within each group. The nightly cut IQ3 first-token delay by 33.52% and raised decode rate by 16.39% versus b12969 at this length. Startup varied substantially. These timings do not predict short, cold sessions.

The [depth samples](../results/qwen4-depth.csv) cover 8,192, 32,768, 65,536 and 122,880 input tokens. We sent identical token IDs per variant and depth to `/completion`, asked for 128 tokens with EOS ignored and verified zero cached tokens. Repetitive ledger text measures processing speed, not comprehension. One slot, 131,072 context, Flash Attention, Q8_0 K/V, 2,048 batch, 128 microbatch, GPU offload, direct I/O, lazy loading on, no speculation. Peak GPU counters are sampled for each launch, not additive pools of physical RAM. An early monitor interruption due to an unrelated disappearing process was excluded and the full trial restarted.

## Where the servers stopped

- **[b12969](https://github.com/ggml-org/llama.cpp/releases/tag/b12969):** IQ3 lost the server on case I after the third lookup at microbatch 512, with MTP off and on. Both completed at 128.
- **[Stable v1.2.0 / b13368](https://github.com/ggml-org/llama.cpp/releases/tag/v1.2.0):** Abliterated identified both synthetic circles on Vulkan, then crashed during text tool case G. A fresh launch repeated the same failure. Both crashes and the b12969 exits returned Windows `0xC0000005`. We did not isolate a faulty module or establish that vision caused the crash.
- **[b13833](https://github.com/ggml-org/llama.cpp/releases/tag/b13833):** finished the tested matrix without those exits. That is not a general stability guarantee. All three builds identified both circles. The completed Abliterated tool suites managed only 0/9 on b12969 and 2/9 on b13833. Two simple images are a smoke test, not a vision benchmark.

The separate [IQ3 stress test](../results/qwen4-stress.csv) used 8,192 context, FP16 KV and three passes through nine research cases with a 256-token limit per request. At microbatch 128, nightly MTP improved strict research passes from 24/27 to 27/27 but reduced separate keyed exact answers from 15/24 to 12/24. At 512 the nightly passed only 15/27 research attempts with either setting. The CSV keeps incomplete runs separate; a connection reset isn't a wrong model answer. The keyed checks exclude manual rubric questions. These are not the Hermes workflow scores above.

## What to measure on your machine

Log the actual client request and match every request to the server's full prompt length and newly evaluated tokens. Don't add up intermediate batch progress lines: a server can show 2,048 tokens in its cache **while processing the same request**. Check exact tool paths as well as output formatting. Report shared-success latency alongside failures, and distinguish slot reuse from disk or host-memory caching.

See the [server options for this exact build](https://github.com/ggml-org/llama.cpp/blob/b13833/tools/server/README.md), [Strata release](https://github.com/Niko1221/Strata/releases/tag/v0.2.45) and [per-case timings and token counts](../results/qwen4-agents.csv). The CSV files support recalculation, not a full rerun: the harness and raw conversations are not part of this package. Measurements from one machine, 30 December 2026. No independent replication.

© 2026 [Strix Halo AI Lab contributors](https://github.com/grumpygeoffrey/strix-halo-ai-lab). Original article and measurements: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party software and weights excluded.
