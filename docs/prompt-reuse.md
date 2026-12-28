# Where the time went: prompt reuse, drafting and an interrupted agent run

**On this EVO-X2, reusing repeated input saved more time than predicting extra output tokens.** With both features off, the Vulkan stack finished the direct suite sooner even though its decode rate was lower. Under a longer tool workload the same Vulkan build sometimes exited unexpectedly, including with lazy loading enabled.

Measured 28 December 2026 on [one Windows machine](../results/iq3-system.toml). Qwen4 35B-A3B GSQ-RCO IQ3_XXS, same source shards, one slot, 131,072-token allocation, temperature 0, seed 17 and low reasoning effort requested. These are local observations, not independent replication. [Protocol and scoring](method.md) · [Earlier working-stack comparison](stacks.md).

## Direct calls: keep the prompt workload in view

Nine synthetic Dutch research cases, repeated three times. Each attempt required three ordered source reads and an exact JSON answer with citations. The clarified prompt used a 1,024-token allowance per request. Actual direct prompts ranged from 347 to 613 tokens. Each row covers 108 requests, not 108 distinct questions. Seconds sum all requests, not server startup. Cold means **zero observed prompt reuse**, not a flushed OS cache. Decode means generated tokens per second, not correct answers per second.

| Configuration | Strict | Seconds | Reused tokens | Decode | Median response start (s) |
|---|---:|---:|---:|---:|---:|
| direct-cold-vk | 27/27 | 190.858 | 0 | 54.4 | 1.359 |
| direct-cold-hip | 24/27 | 265.185 | 0 | 60.44 | 2.039 |
| direct-suffix-hip | 24/27 | 252.0 | 0 | 71.81 | 2.032 |
| direct-cache-hip | 21/27 | 133.391 | 45822 | 61.45 | 0.781 |
| direct-default-hip | 21/27 | 106.142 | 45822 | 73.63 | 0.617 |

[CSV with startup, input, proposal, acceptance and output counts](../results/reuse.csv). Response start measures the first visible content or tool delta. We timed to nonempty content or a tool name or argument, not necessarily the first generated token.

- **Vulkan**: llama.cpp b12969 (`74e7f4465`), Q8_0 KV, batch 2048 / microbatch 128, flash attention, direct I/O. No draft model requested; blank proposal counts mean unavailable, not measured zero.
- **HIP**: Strata 0.2.36 with HIP engine 0.1.85, prepared weights, FP16 KV, prefill 2048. No MTP file. Following the [Strata discussion](https://github.com/Niko1221/Strata/issues/12055#issuecomment-8133134723), cold used `--prompt-cache 0 --suffix-draft 0 --lookup-chain 0`. Cache-only disabled suffix and lookup; suffix-only disabled prompt caching; default omitted all three overrides. We checked native counters rather than treating a client flag as proof.
- Of 52,317 prompt tokens per row, caching left only 6,495 to process on HIP. Against cold HIP, cache alone cut elapsed time **49.7%**; suffix drafting alone cut it **5.0%**. With caching already on, enabling the default drafting settings cut a further **20.4%**. These changes do not add linearly. Output lengths varied with cache settings. Repeated prefixes favour reuse; unrelated questions may not.
- Cold Vulkan processed prompt tokens at 616.79 tokens/s versus 297.04 for cold HIP, outweighing its decode disadvantage here. These are different stacks and KV formats, not isolated graphics APIs.

All rows matched the expected citations in all 27 attempts. HIP returned `12 august` rather than Dutch `12 augustus` on one case in all repetitions. With caching, one more case returned the correct day and month in an object instead of a string. Accepting just that equivalent representation post hoc moves both cached HIP rows to 24/27. The strict scores above stand. Toggling drafting within each HIP cache state left all 27 final strings unchanged. A schema miss can break a parser without implying a wrong date.

## Hermes: only compare tasks both completed

A separate uncached Hermes 1.1.1 test required the right tool path, exact response and history-based follow-up without an extra lookup. Initial output allowance 512, adaptive increases allowed. Vulkan used explicit lazy reads; HIP disabled prompt reuse, suffix drafting and lookup. No cached input tokens were recorded in the complete rounds.

- Round 1: both passed 5/9. Across the same five successes, Vulkan took 206.760 seconds and HIP 301.495 seconds, including follow-ups. All attempts took 487.121 and 597.878 seconds respectively. Vulkan finished all nine before a post-stop memory check delayed verification; the original logs and a later idle check were reconciled separately.
- Round 2, reversed order: Vulkan stopped during case C after two complete cases. HIP passed 6/9, giving it 11/18 overall. **No comparable Vulkan score out of 18.** Other readiness tests intervened during recovery. The failed run is a stability result, not a set of wrong answers.

## Lazy loading is not a crash fix

In two earlier automatic-loading attempts the same IQ3 server exited during case F. In the later lazy run it failed during C with 29,162 MiB of physical memory still available at the lowest sample. All three exits were Windows `0xC0000005` (access violation), not our memory guard. Last logged operation: sampler initialization, with 3,334, 3,206 and 3,206 input tokens. This does not locate the fault. The model, driver and application were not independently isolated. Context checkpoints were already disabled.

### Side-by-side check, not an upgrade recommendation

We checked [b13743](https://github.com/ggml-org/llama.cpp/releases/tag/b13743) (`7635c1fd4`) separately, using the Windows x64 Vulkan archive verified against the release SHA-256. It includes [changes to AMD flash attention](https://github.com/ggml-org/llama.cpp/pull/35074) and [RDNA3 mat-vec work](https://github.com/ggml-org/llama.cpp/pull/35000). Neither establishes a fix for these exits. The driver remained unchanged. [A similar hardware report](https://github.com/ggml-org/llama.cpp/issues/33827) has a different exit code and workload.

One fresh lazy-loading process completed the two problem cases and two nearby controls (B, C, E, F) without a server exit. All 23 prompts were processed without reuse, ranging from 2,456 to 3,920 tokens. None reproduced the precise lengths seen at failure. Only E passed all task gates. C missed the lookup path; F reached the right sources but missed the strict answer and follow-up. This small, deliberately difficult subset is not a regression comparison or a stability certificate.

The [startup and memory measurements](lazy-loading.md) remain useful, but they do not predict sustained tool reliability. Test your own multi-turn workload with the actual cache policy and keep a rollback path. Do not infer a general intelligence or hardware ranking from these fixtures.
