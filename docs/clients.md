# When four requests share the 8060S

At four clients the two servers delivered nearly the same **combined** rate. That is not 100 tokens/s for each user. A chat may still feel slower as other users arrive.

| Simultaneous clients | Strata HIP | llama.cpp Vulkan |
|---:|---:|---:|
| 1 | 49.38 | 46.77 |
| 2 | 76.32 | 69.16 |
| 4 | 100.15 | 98.90 |

[Three batches per cell](../results/clients.csv). Each client requested a water-cycle explanation starting with its own ID, 49 input and 96 output tokens. We synchronised starts, divided total output by elapsed wall time through the last response, then took the median in tokens/s. This includes prompt handling and scheduling. Configured 8,192 tokens per slot; MTP off. The test stops at the token cap, not a finished essay.

Every response started with the correct ID and excluded the other simultaneous IDs. That is a simple mix-up check, not a privacy guarantee or a test of four autonomous agents. For a shared server, measure individual waiting times on your workload before increasing slots. [Try the non-streaming companion](toolkit.md).

### Test conditions · 18 December 2026

One EVO-X2, Ryzen AI Max+ PRO 395, Radeon 8060S, Windows 11 build 26300, driver 32.0.31007.1017, Balanced (power cap unknown). Qwen4-35B-A3B GSQ-RCO IQ3_XXS, same source weights. `hip` = Strata 0.2.34 / HIP 0.1.84 Q4 Lite, direct PLE reads; `vk` = llama.cpp b12969 Vulkan, lazy loading, batch/microbatch 2048/512. FP16 KV, streamed, temperature 0, seed 17 requested, thinking and prompt reuse requested off. Engine defaults and storage paths differ. Compare these stacks, not GPU APIs in isolation. Historical, not independently replicated.
