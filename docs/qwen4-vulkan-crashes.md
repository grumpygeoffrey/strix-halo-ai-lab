# Qwen4 on Windows: two Vulkan failures in a multi-turn tool workload

Follow-up to [our Qwen4 prompt-cache comparison](qwen4-prompt-cache.md). [26.5.1 baseline CSV](../results/qwen4-vulkan-crashes.csv) · [26.12.1 retest CSV](../results/qwen4-vulkan-driver-retest.csv)

## Driver retest: 30 December 2026

**Both crashes stopped reproducing after the driver update, without changing llama.cpp builds.** On the same Radeon 8060S, we replaced the AMD 26.5.1 display driver with 26.12.1 (Windows 32.0.32031.5009). Vulkan reported 2.0.424 instead of 2.0.388. We also observed `amdvlk64.dll` 9.2.10.424 loaded in a fresh llama-server process. We did not reboot between driver versions.

We replayed the two original uninstrumented `base` configurations, not the nightly or the checkpoint workarounds. The server arguments matched the originals. Each formerly failing turn followed three lookups and reached the original input length. A pass here means that the exact answer and citations were correct, not just that the process survived.

| Workload | 26.5.1 baseline | 26.12.1 fresh starts | 26.12.1 endurance: target passes | Requests completed in endurance | Strict research passes in endurance |
|---|---|---:|---:|---:|---:|
| b12969 IQ3, microbatch 512 | Exit on I, 522 tokens | 2/2 | 6/6 | 282 | 36/54 |
| b13368 Abliterated, microbatch 128 | Exit on G, 519 tokens | 2/2 | 6/6 | 219 | 24/54 |

**No native exits in 501 endurance requests.** Each endurance run repeated the workload six times in one process. Request totals include auxiliary probes and individual tool turns, not 501 separate research tasks. The 501 requests on b13833 in the baseline below were a different experiment on the older driver.

**Stability and answer format are separate.** The IQ3 microbatch 256 control went from 9/9 strict passes once on 26.5.1 to 5/9 on 26.12.1. In the new run, three answers returned the right date as an object rather than a string; one enclosed an otherwise exact JSON object in Markdown. All four failed the original contract. Two further IQ3 sweeps in opposite orders reproduced the same strict scores each time: 8/9 at 64, 5/9 at 128, 5/9 at 256 and 6/9 at 512. All misses in those sweeps were the same two kinds of formatting error. That explanation does not cover every Abliterated miss: that model also made an extra lookup and cited retrieval IDs instead of source codes.

The retest CSV lists one row per verified server session in run order. `replay` includes the 256 control; `sweep` is separate from the fresh starts above. `target_passes` counts strict passes at the specified length. One sweep attempt failed a configuration-integrity check after shutdown. We excluded it and repeated that condition after confirming the change was unrelated to inference.

**Practical takeaway:** if you see this pattern, check which Vulkan driver the server actually loads and retest the same workload before changing builds. This is a before/after observation on one machine, with no rollback comparison or independent replication. It does not establish a driver-only cause, a universal fix or a general loss of model accuracy.

## Original 26.5.1 test environment

One Ryzen AI MAX+ PRO 395 / Radeon 8060S, Windows 11 build 26300, AMD display driver 32.0.31007.1017. 128 GiB unified, 64 GiB graphics reservation. No driver change. Balanced power plan, watt limit unknown. Synthetic Dutch lookups only; no external tools, no user conversations. Fresh llama-server per condition. One slot, 2048 batch, flash attention, greedy sampling, seed 17, MTP off, prompt reuse requested off. Research cap 256 tokens per request. A strict pass requires the lookup path and exact answer including citations. Timing is secondary to survival.

- IQ3: Qwen4-35B-A3B GSQ-RCO IQ3_XXS, b12969, 8192 context, FP16 KV, prior fixed test suite followed by research A–I. Original failure: I after three lookups, 522 input tokens, microbatch 512.
- Abl: Qwen4-35B-A3B Abliterated UD-Q4_K_XL, b13368, 131072 context, Q8_0 KV, BF16 vision projector, two synthetic colour probes after warm-up then research A–I. Original failure: G after three lookups, 519 input tokens, microbatch 128.
- Nightly b13833 uses the respective workload at the previously affected microbatch. Repeated fixtures within one process test endurance, not general intelligence or independent replication.

## What changed the outcome

On 30 December 2026 both instrumented replays produced a read access violation in `amdvlk64.dll` (dump version metadata 32.0.31007.1017). The relative fault locations differed. Module identification comes from the exception record and loaded-module ranges, not a symbolised stack. We have no proof of a shared root cause. The other seven native exits were not instrumented.

The b12969 IQ3 run completed at 64, 128 and 256, but failed at 512. The 256 run passed all nine cases once. The b13368 Abliterated run failed at every tested microbatch. In separate trials **disabling** checkpoints on IQ3 and **enabling** them on Abliterated let the affected cases complete. Neither is a general recommendation: the two workloads differ in build, weights, precision, context and image history. Requesting cooperative matrices off did not prevent either failure. Eager loading was not tested: available RAM was below the safety gates (46,000 MiB IQ3, 51,000 MiB Abliterated).

Across two b13833 processes, 501 requests completed without a crash. Both formerly affected cases passed six times each. Overall strict results were 30/54 and 12/54, so survival is not evidence of reliable tool use. The repeated cases are not independent. First-ten outputs differed across configurations; no isolated speed penalty can be inferred. The same-machine driver comparison above followed these baseline runs.

## Original 26.5.1 results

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

The module containing the faulting instruction is not necessarily the component that caused the invalid state. The earlier cases completed on other builds or settings; these are not hard prompt-length limits. These results do not cover other systems. See [server options](https://github.com/ggml-org/llama.cpp/blob/b13833/tools/server/README.md) and [ProcDump](https://learn.microsoft.com/en-us/sysinternals/downloads/procdump).

© 2026 Strix Halo AI Lab contributors. Original text and measurements: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).