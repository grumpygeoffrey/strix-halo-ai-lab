# Multi-token prediction: faster decoding, not proof of better answers

| Stack | MTP off → on, decode tok/s | Request seconds off → on | Dedicated peak MiB off → on |
|---|---:|---:|---:|
| Strata HIP | 60.90 → 83.90 | 1.842 → 1.386 | 16,475 → 17,352 |
| llama.cpp Vulkan | 54.91 → 68.27 | 2.002 → 1.694 | 14,808 → 15,540 |

[Three timed requests per setting](../results/mtp.csv); medians, one slot, 8,192 context, 42 input and 96 generated tokens, zero cached tokens reported. Peak dedicated use is sampled across each session, not a model weight size. Decoding omits prompt work; wall time includes it.

MTP proposes tokens for verification. Both enabled runs recorded accepted drafts. HIP reported zero proposals on all three off samples. Vulkan used `--spec-type none` in the off arm and omitted draft counters (blank, not measured zeros). We cannot attribute every accepted proposal to a particular mechanism. Do not generalise this audit to [later suffix drafting](prompt-reuse.md).

A separate Vulkan MTP quality run lost its connection; another at microbatch 512 exited with `0xC0000005`. A 128 retry finished. This is not a proven cure or proof that MTP caused the crash. Before adopting the faster setting repeat real tool calls and compare strict answers, failures and wall time.

### Test conditions · 18 December 2026

One EVO-X2, Ryzen AI Max+ PRO 395, Radeon 8060S, Windows 11 build 26300, driver 32.0.31007.1017, Balanced (power cap unknown). Qwen4-35B-A3B GSQ-RCO IQ3_XXS, same source weights. `hip` = Strata 0.2.34 / HIP 0.1.84 Q4 Lite, direct PLE reads; `vk` = llama.cpp b12969 Vulkan, lazy loading, batch/microbatch 2048/512. FP16 KV, streamed, temperature 0, seed 17 requested, thinking and prompt reuse requested off. Engine defaults and storage paths differ. Compare these stacks, not GPU APIs in isolation. Historical, not independently replicated.
