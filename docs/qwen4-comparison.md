# Qwen4 35B-A3B: IQ3 versus Abliterated on the EVO-X2

**IQ3 generated faster at every depth we tested up to 32K.** Abliterated processed the next block of input faster through 16K. At 32K, the prefill difference was just 4.19 tokens/s, small relative to the variation in these short runs. These are different model variants, not an isolated test of quantisation or a measure of answer quality.

## Prompt processing

![Abliterated leads PP512 at 0, 8192 and 16384 prior tokens. The variants are nearly tied at 32768.](compare-prefill.png)

## Generation

![IQ3 leads TG128 at each measured depth, with 50.80 versus 46.46 tokens per second at 32768.](compare-decode.png)

## What the bars measure

Each value is the mean ± sample standard deviation in tokens/s across three timed repetitions. PP512 measures the **next** 512 input tokens; TG128 measures 128 generated tokens. Depth is the number of tokens already in context. Neither includes loading the weights or building the initial context.

| Prior tokens | IQ3 PP512 | Abliterated PP512 | IQ3 TG128 | Abliterated TG128 |
|---:|---:|---:|---:|---:|
| 0 | 1213.00 ± 5.03 | 1313.41 ± 3.52 | 56.15 ± 0.10 | 50.25 ± 0.06 |
| 8192 | 992.94 ± 26.57 | 1068.67 ± 21.27 | 53.37 ± 0.04 | 47.86 ± 0.06 |
| 16384 | 818.34 ± 6.64 | 873.31 ± 15.66 | 51.63 ± 0.02 | 46.42 ± 0.07 |
| 32768 | 654.27 ± 3.72 | 650.08 ± 2.74 | 50.80 ± 2.34 | 46.46 ± 0.55 |

The 32K IQ3 generation mean includes a 48.10 tokens/s sample. Do not infer a precise slowdown from just three repetitions. The measured adapter-wide dedicated GPU peaks were 14.93 GiB for IQ3 and 24.11 GiB for Abliterated. Both offloaded 42/42 layers but retained CPU-side model buffers. These peaks are not total memory requirements.

## How to reproduce

28 December 2026, Windows 11 build 26300, Ryzen AI MAX+ PRO 395, Radeon 8060S driver 32.0.31007.1017, 128 GiB RAM with 64 GiB graphics reservation. Balanced power plan, power cap and thermals unknown. One sweep per variant, IQ3 first, same [llama.cpp revision](https://github.com/ggml-org/llama.cpp/blob/74e7f4465/tools/llama-bench/llama-bench.cpp), Vulkan b12969, flash attention, direct I/O, Q8_0 KV, batch 2048 / microbatch 512, 16 threads and warmup on. No speculative decoder. Use the same command with the first shard of each model and its companion shard in place:

```text
llama-bench.exe -m FIRST_SHARD.gguf -ngl 99 -fa on -lm dio -ctk q8_0 -ctv q8_0 -p 512 -n 128 -d 0,8192,16384,32768 -r 3 -o json -v
```

- [GSQ-RCO IQ3_XXS weights and setup](context-depth.md) · [Raw IQ3 samples](../results/iq3-depth.json)
- [Abliterated UD-Q4_K_XL weights](https://huggingface.co/mrfakename/Qwen4-35B-A3B-abliterated-GGUF/tree/7a50b8a1760eae9aa93269d309c1f199e142656a/UD-Q4_K_XL) · [Raw Abliterated samples](../results/abliterated-depth.json)
- [Shared machine details](../results/iq3-system.toml)

Both Abliterated shards matched the linked revision by SHA-256. The local filenames include Abliterated; the runtime describes the model type as Q4_K - Medium. We preserved both labels and omitted local directory prefixes.
