# Qwen4 on Windows: two Vulkan failures in a multi-turn tool workload

Follow-up to [our Qwen4 prompt-cache comparison](qwen4-prompt-cache.md). [Download the measurements](../results/qwen4-vulkan-crashes.csv). This is the Adrenalin 26.5.1 baseline on one machine, not independently replicated. No raw dumps, paths or prompts included.

## Test environment

One Ryzen AI MAX+ PRO 395 / Radeon 8060S, Windows 11 build 26300, AMD display driver 32.0.31007.1017. 128 GiB unified, 64 GiB graphics reservation. No driver change. Balanced power plan, watt limit unknown. Synthetic Dutch lookups only; no external tools, no user conversations. Fresh llama-server per condition. One slot, 2048 batch, flash attention, greedy sampling, seed 17, MTP off, prompt reuse requested off. Research cap 256 tokens per request. A strict pass requires the lookup path and exact answer including citations. Timing is secondary to survival.

- IQ3: Qwen4-35B-A3B GSQ-RCO IQ3_XXS, b12969, 8192 context, FP16 KV, prior fixed test suite followed by research A–I. Original failure: I after three lookups, 522 input tokens, microbatch 512.
- Abl: Qwen4-35B-A3B Abliterated UD-Q4_K_XL, b13368, 131072 context, Q8_0 KV, BF16 vision projector, two synthetic colour probes after warm-up then research A–I. Original failure: G after three lookups, 519 input tokens, microbatch 128.
- Nightly b13833 uses the respective workload at the previously affected microbatch. Repeated fixtures within one process test endurance, not general intelligence or independent replication.

## What changed the outcome

On 30 December 2026 both instrumented replays produced a read access violation in `amdvlk64.dll` (dump version metadata 32.0.31007.1017). The relative fault locations differed. Module identification comes from the exception record and loaded-module ranges, not a symbolised stack. We have no proof of a shared root cause. The other seven native exits were not instrumented.

The b12969 IQ3 run completed at 64, 128 and 256, but failed at 512. The 256 run passed all nine cases once. The b13368 Abliterated run failed at every tested microbatch. In separate trials **disabling** checkpoints on IQ3 and **enabling** them on Abliterated let the affected cases complete. Neither is a general recommendation: the two workloads differ in build, weights, precision, context and image history. Requesting cooperative matrices off did not prevent either failure. Eager loading was not tested: available RAM was below the safety gates (46,000 MiB IQ3, 51,000 MiB Abliterated).

Across two b13833 processes, 501 requests completed without a crash. Both formerly affected cases passed six times each. Overall strict results were 30/54 and 12/54, so survival is not evidence of reliable tool use. The repeated cases are not independent. First-ten outputs differed across configurations; no isolated speed penalty can be inferred. No same-machine driver comparison was performed. A useful next check is an exact repeat on a separately validated newer driver.

## Results

| Build / model | Microbatch | Condition | Process outcome | Completed requests | Strict / completed research cases | First 10 requests (s) |
|---|---:|---|---|---:|---:|---:|
| b12969 iq3 | 512 | capture | native-exit (read, amdvlk64.dll) | 46 | 8/8 | 18.64 |
| b13368 abl | 128 | capture | native-exit (read, amdvlk64.dll) | 30 | 1/6 | 13.12 |
| b12969 iq3 | 64 | base | finished | 47 | 7/9 | 27.05 |
| b12969 iq3 | 128 | base | finished | 47 | 8/9 | 24.13 |
| b12969 iq3 | 256 | base | finished | 47 | 9/9 | 20.05 |
| b12969 iq3 | 512 | base | native-exit | 46 | 8/8 | 18.51 |
| b13368 abl | 64 | base | native-exit | 30 | 2/6 | 15.54 |
| b13368 abl | 128 | base | native-exit | 30 | 1/6 | 13.27 |
| b13368 abl | 256 | base | native-exit | 30 | 2/6 | 11.89 |
| b13368 abl | 512 | base | native-exit | 30 | 3/6 | 10.85 |
| b12969 iq3 | 512 | cp | finished | 47 | 7/9 | 21.66 |
| b13368 abl | 128 | cp | finished | 39 | 3/9 | 15.39 |
| b12969 iq3 | 512 | coop | native-exit | 44 | 6/8 | 27.51 |
| b13368 abl | 128 | coop | native-exit | 30 | 2/6 | 22.51 |
| b12969 iq3 | 512 | eager | RAM hold | — | — | — |
| b13368 abl | 128 | eager | RAM hold | — | — | — |
| b13833 iq3 | 512 | long | finished | 282 | 30/54 | 38.73 |
| b13833 abl | 128 | long | finished | 219 | 12/54 | 13.83 |

`capture` = original settings with Microsoft ProcDump watching only that test PID. `base` = uninstrumented microbatch sweep. `cp` = toggle context checkpoints (IQ3 default to zero, Abl zero to 32). `coop` = request cooperative matrix path off via GGML_VK_DISABLE_COOPMAT=1 in the child process only. This flag does not by itself prove a particular shader ran. `eager` = lazy loading off if the memory gate admits it. `long` = nightly endurance. Native exit means 0xC0000005. Interrupted cases and unattempted cases are excluded from the strict denominator, not counted as passes. Each ordinary run schedules nine cases; each endurance run schedules six passes. A finished process can still give incorrect answers. First-ten times sum completed request wall times without launch, and are comparable only within one workload when outputs match. Not a fixed-token speed benchmark.

The module containing the faulting instruction is not necessarily the component that caused the invalid state. The earlier cases completed on other builds or settings; these are not hard prompt-length limits. No conclusion about other drivers or operating systems. See [server options](https://github.com/ggml-org/llama.cpp/blob/b13833/tools/server/README.md) and [ProcDump](https://learn.microsoft.com/en-us/sysinternals/downloads/procdump).

© 2026 Strix Halo AI Lab contributors. Original text and measurements: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
