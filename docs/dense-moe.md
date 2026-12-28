# Which Q8 model feels faster? It depends when you start the clock

Arête reached server readiness first. Once loaded, Qwen4 started answering sooner and generated **5.79×** as many tokens per second on the short prompt. Both are Q8_0; they are not the same model with one setting changed.

| Median | Arête 27B (dense) | Qwen4 35B-A3B (MoE) |
|---|---:|---:|
| Launch to ready, seconds | 10.01 | 31.85 |
| Request to first visible text, seconds | 0.883 | 0.364 |
| Decode, tokens/s | 7.82 | 45.28 |

[Download the 18 samples](../results/dense-moe.csv). Three configured windows per model (8,192, 32,768 and 65,536). One launch per window, three short generations per launch. Count `session_ready_s` once per model and window; it repeats for convenience. First-text time is measured by the streaming client, decode by the server. Each output was 96 tokens. Same prompt text, **31 vs 42** input tokens after formatting. These are not filled-window speeds or controlled cold starts.

A mixture of experts (MoE) selects a subset of experts per token. Total parameter count alone is a poor speed prediction, but this comparison cannot separate expert routing from kernels, model design, tokenizer or prompt formatting. A token is not a fixed amount of text. For an always-on server, look at response latency and decoding; for occasional use, measure a complete launch and request together.

## Check the answer too

On the 8K facts probe, Arête returned a bare JSON object; Qwen4 wrapped its answer in Markdown. On a two-shape image at 8K, Arête returned an empty list and Qwen4 named both shapes. Both named them at 32K and 64K, where the minimum image budget also changed to 1,024 tokens. That is not evidence that context alone fixed vision. These are individual checks, not a quality ranking.

15 December 2026, EVO-X2, Windows 11 build 26300, Radeon 8060S 32.0.31007.1017. Bartowski Arête and Unsloth Qwen4 with matching BF16 projectors, llama.cpp Vulkan b12969, flash attention, one slot, temperature 0, seed 42 requested, thinking and prompt reuse off. Batch defaults not independently established. Desktop load and disk cache uncontrolled; no thermal or power measurements. No independent replication.
