# The wait for a label in a 256K window

Both stacks found every label. At 261,981 input tokens the first visible answer took **307.35 s on HIP and 542.23 s on Vulkan**. Neither figure is a generation rate.

| Actual input tokens | HIP seconds | Vulkan seconds |
|---:|---:|---:|
| 8,034 | 9.33 | 16.57 |
| 32,608 | 35.26 | 35.91 |
| 65,377 | 72.05 | 86.63 |
| 130,915 | 147.35 | 222.44 |
| 261,981 | 307.35 | 542.23 |

[Configured windows and samples](../results/retrieval.csv). One request per size and stack, one slot, MTP off, output cap 64. Insert one unique colour-number label about a third of the way through repetitive library notes. Ask for the label alone and compare after trimming whitespace. Time starts at the request, excluding model startup. No confidence intervals are justified.

This is deliberately easy retrieval. It says nothing about resolving contradictions in a long document. The [depth test](context-depth.md) instead measures processing and decoding with an existing context. Do not substitute those timings for empty-to-first-answer latency.

### Test conditions · 18 December 2026

One EVO-X2, Ryzen AI Max+ PRO 395, Radeon 8060S, Windows 11 build 26300, driver 32.0.31007.1017, Balanced (power cap unknown). Qwen4-35B-A3B GSQ-RCO IQ3_XXS, same source weights. `hip` = Strata 0.2.34 / HIP 0.1.84 Q4 Lite, direct PLE reads; `vk` = llama.cpp b12969 Vulkan, lazy loading, batch/microbatch 2048/512. FP16 KV, streamed, temperature 0, seed 17 requested, thinking and prompt reuse requested off. Engine defaults and storage paths differ. Compare these stacks, not GPU APIs in isolation. Historical, not independently replicated.
