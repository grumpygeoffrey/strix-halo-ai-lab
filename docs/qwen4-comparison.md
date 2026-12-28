# Qwen4 35B-A3B: IQ3 versus Abliterated on the EVO-X2

**IQ3 generated faster at every tested depth on this EVO-X2.** Abliterated processed the next block of input faster through 16K. From 32K on, prefill rates were close. At 128K, the two runs used different embedding-loading policies, so the results compare working configurations rather than isolating model or quantisation effects.

## Prompt processing

![Abliterated leads PP512 at 0, 8192 and 16384 prior tokens. Rates converge at longer depths; IQ3 at 128K uses on-demand embedding reads.](compare-prefill.png)

## Generation

![IQ3 leads TG128 at each measured depth, with 45.46 versus 41.68 tokens/s at 128K under different loading policies.](compare-decode.png)

## What the bars measure

Each value is the mean ± sample standard deviation in tokens/s across three timed repetitions. PP512 measures the **next** 512 input tokens; TG128 measures 128 generated tokens. Depth is the number of tokens already in context. Neither includes loading the weights or building the initial context.

| Prior tokens | IQ3 PP512 | Abliterated PP512 | IQ3 TG128 | Abliterated TG128 |
|---:|---:|---:|---:|---:|
| 0 | 1213.00 ± 5.03 | 1313.41 ± 3.52 | 56.15 ± 0.10 | 50.25 ± 0.06 |
| 8192 | 992.94 ± 26.57 | 1068.67 ± 21.27 | 53.37 ± 0.04 | 47.86 ± 0.06 |
| 16384 | 818.34 ± 6.64 | 873.31 ± 15.66 | 51.63 ± 0.02 | 46.42 ± 0.07 |
| 32768 | 654.27 ± 3.72 | 650.08 ± 2.74 | 50.80 ± 2.34 | 46.46 ± 0.55 |
| 65536 | 472.05 ± 1.16 | 475.79 ± 2.67 | 49.93 ± 0.03 | 45.03 ± 0.01 |
| 131072 | 318.20 ± 7.09⁎ | 313.33 ± 4.71 | 45.46 ± 0.18⁎ | 41.68 ± 0.03 |

⁎ **128K IQ3 retry only:** `-lzm on`. The other points used the default `auto` policy. Three repeats test short-run consistency, not independent replication. This measures throughput, not comprehension. A depth of 131,072 means the prefix alone is that long; the benchmark allocates extra room for the timed block. It is not a request that would fit unchanged in a 131,072-token chat window.

## Why the 128K IQ3 point is different

The first IQ3 run at that depth finished its prefill measurement but stopped before a complete generation result. Available physical RAM hit 8,125 MiB, below our 8,192 MiB guard. Commit headroom was still 44,969 MiB. Over the final sampled interval of about seven seconds, available RAM fell by 13,327 MiB and dedicated GPU usage by 13,341 MiB, while committed memory fell slightly. The drop is consistent with a change in residency; these counters cannot prove a particular Windows driver or cache mechanism. We excluded the entire interrupted attempt.

The retry changed one benchmark option. The [Qwen4 implementation](https://github.com/ggml-org/llama.cpp/blob/74e7f4465/src/models/qwen4exp.cpp#L217-L218) lets the [loader](https://github.com/ggml-org/llama.cpp/blob/74e7f4465/src/llama-model-loader.cpp#L1185-L1210) read the large embedding table on demand. The log confirmed a 20,752 MiB mapped table instead of the earlier CPU buffer. Both timed blocks then completed with the same physical and commit guards; minimum available RAM in the fast sampler was 35,639 MiB. This is a single successful retry, not proof of a universal fix or a speed benefit. No live agent settings were changed.

The 32K IQ3 generation mean includes a 48.10 tokens/s sample. Do not infer a precise slowdown from just three repetitions. For the original 0–32K sweeps, the measured adapter-wide dedicated GPU peaks were 14.93 GiB for IQ3 and 24.11 GiB for Abliterated. Both offloaded 42/42 layers but retained CPU-side model buffers. These peaks are not total memory requirements.

## How to reproduce

28 December 2026, Windows 11 build 26300, Ryzen AI MAX+ PRO 395, Radeon 8060S driver 32.0.31007.1017, 128 GiB RAM with 64 GiB graphics reservation. Balanced power plan, power cap and thermals unknown. For 0–32K we ran one sweep per variant, IQ3 first. All tests used the same [llama.cpp revision](https://github.com/ggml-org/llama.cpp/blob/74e7f4465/tools/llama-bench/llama-bench.cpp), Vulkan b12969, flash attention, direct I/O, Q8_0 KV, batch 2048 / microbatch 512, 16 threads and warmup on. No speculative decoder. Use the same command with the first shard of each model and its companion shard in place:

```text
llama-bench.exe -m FIRST_SHARD.gguf -ngl 99 -fa on -lm dio -ctk q8_0 -ctv q8_0 -p 512 -n 128 -d 0,8192,16384,32768 -r 3 -o json -v
```

For the two longer depths use the command above in separate launches, replacing the list with `-d 65536` and `-d 131072`. Append `-lzm on` only to IQ3 at 131072. At 64K we ran IQ3 first; at 128K we ran Abliterated first. The [benchmark source](https://github.com/ggml-org/llama.cpp/blob/74e7f4465/tools/llama-bench/llama-bench.cpp#L2434-L2505) can restore prefix state outside the timed interval. The rates are not cold time-to-first-token measurements.

- Long-depth samples: [IQ3](../results/iq3-long.json) · [Abliterated](../results/abliterated-long.json)
- [GSQ-RCO IQ3_XXS weights and setup](context-depth.md) · [Raw IQ3 samples](../results/iq3-depth.json)
- [Abliterated UD-Q4_K_XL weights](https://huggingface.co/mrfakename/Qwen4-35B-A3B-abliterated-GGUF/tree/7a50b8a1760eae9aa93269d309c1f199e142656a/UD-Q4_K_XL) · [Raw Abliterated samples](../results/abliterated-depth.json)
- [Shared machine details](../results/iq3-system.toml)

Both Abliterated shards matched the linked revision by SHA-256. The local filenames include Abliterated; the runtime describes the model type as Q4_K - Medium. We preserved both labels and omitted local directory prefixes.
