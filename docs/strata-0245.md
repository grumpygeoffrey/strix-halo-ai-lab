# Qwen4 on Strix Halo: when an old AMD workaround costs time

On one Windows Radeon 8060S machine, the median request time for a 122,850-token prompt went from 262.3 seconds to 107.8 seconds with [Strata 0.2.45](https://github.com/Niko1221/Strata/releases/tag/v0.2.45) and its defaults. Keeping `STRATA_IGPU_PROMPT_SET=0` on the new build took 200.5 seconds. The comparison within the new build isolates the setting; comparing releases also changes Control and the engine.

## Median end-to-end seconds, not decode speed

| Actual input tokens | HIP 0.1.85 override | HIP 0.1.97 override | HIP 0.1.97 default | Old / default |
|---:|---:|---:|---:|---:|
| 8,155 | 17.4 | 14.0 | 7.8 | 2.22× |
| 16,352 | 34.1 | 26.1 | 13.8 | 2.47× |
| 32,732 | 68.0 | 52.4 | 27.3 | 2.49× |
| 65,505 | 136.7 | 106.1 | 55.3 | 2.47× |
| 98,273 | 207.3 | 159.9 | 84.4 | 2.46× |
| 122,850 | 262.3 | 200.5 | 107.8 | 2.43× |

Each cell is the median of three process launches. At the longest depth the old range was 262.1–262.6 s and the new default range was 107.4–108.2 s. [All 54 observations](../results/strata-0245.csv) separate elapsed time, first visible token, engine prefill rate and output length. Every depth reported zero reused prompt tokens. No OS cache flush; not cold disk tests.

Short-output generation changed less: 61.1 versus 65.7 tokens/s (median of three per-launch medians, five 96-token outputs each). Faster ingestion does not establish better recall. The compound retrieval probe passed the strict four-field check in 0 of 54 requests. Its wording makes literal A,B,C answers possible. Treat this as a timing workload, not a model ranking.

## Method and limitations

Ryzen AI Max+ PRO 395, Radeon 8060S (gfx1151), 128 GiB unified, 64 GiB graphics reservation. Windows 11 build 26300, AMD driver 32.0.31007.1017, Balanced plan; package power cap and thermals not controlled. Qwen4-35B-A3B GSQ-RCO IQ3_XXS, Strata 0.2.36 vs 0.2.45, HIP, one slot, 131072 context, FP16 KV, prefill 2048, spec 2, MTP and thinking off. Temperature 0, seed 17, streaming, 64 output token cap. Default means the variable was absent, not forced on. Kernel choice was not independently traced.

First sweep per arm reused earlier same-day runs. Two further sets rotated arm order (default/old/override, then override/default/old). Within a launch, warm-up, short generation and quality tasks preceded increasing depths. Use the [synthetic context generator](https://github.com/grumpygeoffrey/strix-halo-ai-lab/blob/d2d4f970f6b91e425d8478e373cb68581849dddf/tools/kv_probes.py) with 8, 16, 32, 64, 96 and 120. Repetitive synthetic text is not a real document collection. These are local measurements, not independent replication across systems.
