# KV cache on Strix Halo: when is smaller useful?

**On this 128 GiB machine I would keep FP16 unless memory is tight.** With Qwen4, growing the FP16 cache on demand reduced the median sampled dedicated peak by 2.07 GiB versus preallocation. It did not raise median generation throughput. With Inkling, the difference appeared in *shared* memory at depth, not dedicated usage at startup.

![Dedicated memory and decode rates by mode](kv-memory-vs-speed.svg)

## Repeated measurements

Windows 11 build 26300, GMKtec EVO-X2, Ryzen AI MAX+ PRO 395, Radeon 8060S 32.0.31007.1017, 64 GiB graphics reservation. Balanced, actual wattage limit unknown. Pre-run CPU readings 0–8%; background activity and OS file caching not controlled. One machine, 29 December 2026. No independent replication. These are Strata HIP tests, **not** tests of [LastKV](https://github.com/Zefan-Cai/LastKV).

Values are median (min–max) across **three fresh starts** per mode, rotating order. Each speed statistic first takes the median of five short requests per start, each generating 96 tokens after a fixed warm-up. Load ends at local health readiness; TTFT is wall time to first visible content. Prefill and decode rates come from engine counters. System-wide Windows GPU memory sampled roughly twice per second, in GiB here; peak spans startup through the common quality battery, not the extra depth pass. Shared memory overlaps physical RAM. Don't add the counters to installed RAM.

| Model / KV | Load s | Ready GiB | Peak GiB | Prefill tok/s | TTFT ms | Decode tok/s |
|---|---:|---:|---:|---:|---:|---:|
| Qwen4 FP16 | 12.56 (11.55–12.57) | 18.36 (18.36–18.49) | 18.54 (18.54–18.56) | 161.50 (161.00–161.80) | 298.00 (291.20–302.00) | 61.90 (61.50–61.90) |
| Qwen4 GROW | 12.59 (12.55–13.07) | 16.23 (16.23–16.33) | 16.46 (16.34–16.46) | 169.10 (168.60–169.30) | 284.00 (281.80–284.60) | 61.60 (61.20–61.60) |
| Qwen4 INT8 | 11.57 (11.56–13.06) | 17.25 (17.25–17.34) | 17.42 (17.32–17.44) | 165.80 (165.60–166.00) | 290.20 (289.30–294.00) | 61.50 (61.00–62.00) |
| Qwen4 K8V4 | 11.58 (11.56–11.59) | 16.96 (16.91–16.97) | 17.04 (17.04–17.15) | 166.10 (165.30–166.70) | 291.00 (289.30–293.60) | 61.40 (61.10–61.40) |
| Qwen4 Q4_0 | 11.59 (11.58–11.59) | 16.66 (16.66–16.72) | 16.74 (16.74–16.74) | 167.40 (167.10–168.10) | 289.30 (288.20–292.80) | 61.60 (61.10–61.80) |
| Inkling FP16 | 13.56 (13.56–15.58) | 19.50 (19.50–19.51) | 24.79 (24.79–24.80) | 143.60 (143.60–144.60) | 249.50 (247.20–253.90) | 32.70 (32.60–33.10) |
| Inkling FP8 | 13.56 (13.56–13.57) | 19.50 (19.50–19.50) | 24.85 (24.79–24.89) | 143.40 (139.90–144.40) | 255.00 (253.40–257.90) | 32.20 (32.00–32.20) |

Qwen4-35B-A3B GSQ-RCO IQ3_XXS, engine 0.1.85, 2,048 prefill, expert cache auto, direct PLE, MTP off but suffix proposals enabled. GROW uses FP16. K8V4 uses 8-bit keys and 4-bit values. Inkling-2-Mini UD-Q4_K_XL, 0.1.83, draft off, prefill limit 2,048. Native templates produced 42 and 32 prompt tokens respectively on speed tests. Compare **within** model. One slot, 131,072 configured, seed 17 requested, temperature zero, conversation caching off, no prompt reuse measured on speed or depth. Multi-turn lookups did reuse prefixes. Although requests disabled thinking, Inkling emitted reasoning on some turns; compare working configurations, not isolated kernels.

[Dynamic growth and depth results](dynamic-kv-growth.md) · [Inkling FP8](inkling-fp8.md) · [Speed samples](../results/kv-performance.csv) · [Memory and background load](../results/kv-memory.csv)

## Does the answer fit the interface?

Counts below repeat the same cases three times. They are not independent questions. Typed JSON requires exact fields and types; duplicate keys fail. Removing a surrounding Markdown fence is diagnostic only. The six cases include nested records, leading zeroes, Dutch eligibility, French corrections, sentiment and missing evidence. Exact tests use eight short answer checks including two follow-ups and a padded retrieval case. Lookup uses synthetic documents and three ordered calls per case, then a strict final answer. A–C and D–I differ in how they describe citation codes, so keep them separate.

| Mode | Typed raw | After unfencing | Exact text | Lookup A–C | Lookup D–I |
|---|---:|---:|---:|---:|---:|
| Qwen4 FP16 | 0/18 | 12/18 | 9/24 | 6/9 | 18/18 |
| Qwen4 GROW | 0/18 | 12/18 | 9/24 | 6/9 | 18/18 |
| Qwen4 INT8 | 0/18 | 12/18 | 15/24 | 6/9 | 18/18 |
| Qwen4 K8V4 | 0/18 | 12/18 | 9/24 | 9/9 | 18/18 |
| Qwen4 Q4_0 | 0/18 | 12/18 | 12/24 | 9/9 | 15/18 |
| Inkling FP16 | 15/18 | 15/18 | 18/24 | 0/9 | 18/18 |
| Inkling FP8 | 15/18 | 15/18 | 18/24 | 0/9 | 12/18 |

All recorded lookup attempts completed three validated tool steps. Final responses still failed. For example, the Qwen4 Q4_0 runs returned invalid JSON on G. The K8V4 result on this tiny task set is not evidence that compression generally improves reasoning. [Per-case scores](../results/kv-quality.csv) · [prior interface study](output.md)

Separately, a model-label-hidden read of the coding answers found a stable first-occurrence algorithm and correct empty/duplicate examples across all 21 attempts. This was a narrow rubric, not execution or a correctness guarantee: one answer included an additional incorrect expectation treating Python’s `1` and `1.0` as distinct. The Dutch writing task preserved the requested actions but missed the explicit pronoun requirement. These observations are not part of the automatic scores.

## Replay the portable subset

Start your own dedicated, trusted loopback server first, with one matching model. Set KV mode, context, reasoning and drafting **in the engine**. Use only a server you know does not forward prompts. From the repository root, substitute your port and model ID:

```text
python tools/kv_replay.py --port 8080 --model MODEL_ID
python tools/kv_replay.py --port 8080 --model MODEL_ID --depth 8 16 32 64 96 120
```

Start small. Tokenisation varies. Check output reserve, actual prompt lengths, memory and zero reuse before comparing. `--grow` adds short resets after each depth; it does not change server flags. The [client](../tools/kv_replay.py) replays the [original speed, typed and depth fixtures](../tools/kv_probes.py), not the separate exact/lookup suites, private launcher or Windows counters. It omits those intervening prompts and therefore does not reproduce the full memory history. The samples were collected with a separate local driver. Test the portable components with `python -B -m unittest discover -s tools`.
