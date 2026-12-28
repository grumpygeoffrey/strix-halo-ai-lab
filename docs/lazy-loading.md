# Loading Qwen4 on Windows: what changes when embeddings are read on demand?

On one GMKtec EVO-X2, setting `--lazy-mode on` instead of `auto` left **20.02 GiB more RAM available to Windows** when Qwen4 GSQ-RCO IQ3_XXS was ready. With Abliterated UD-Q4_K_XL the difference was **10.45 GiB**. The server became ready sooner, too. This is system memory at a particular moment, not extra VRAM or a promise that the memory stays free.

## What the first request cost

Means of two launches per condition, 28 December 2026. Ready is seconds from process start to healthy. First content is seconds from sending the first 512-token request, excluding startup. PP and TG are server-reported tokens/s for processing a fresh 32,768-token input and generating 128 tokens after it.

| Variant | Lazy | Ready s | Available GiB at ready | First content s | PP | TG |
|---|---|---:|---:|---:|---:|---:|
| iq3 | auto | 18.485 | 24.563 | 0.773 | 554.312 | 50.361 |
| iq3 | on | 6.086 | 44.583 | 0.773 | 553.739 | 49.334 |
| abl | auto | 23.859 | 34.495 | 0.718 | 588.482 | 45.400 |
| abl | on | 8.336 | 44.946 | 0.688 | 585.036 | 45.366 |

The first short request did not absorb the startup savings. At 32K, mean generation fell by about 2% for IQ3 and less than 0.1% for Abliterated. With two launches, small differences are descriptive, not evidence of a stable penalty. The output hashes matched for each variant and length across both policies and both repetitions. That checks these strings only, not general model quality.

[All 24 requests, including 8K and individual launch results](../results/lazy-loading.csv). Launch-level values repeat across three rows; group by launch before counting. The minimum available memory is sampled, not an instantaneous hardware limit.

## Repeat the comparison

[Machine](../results/iq3-system.toml): Windows 11 build 26300, Ryzen AI MAX+ PRO 395, Radeon 8060S Vulkan, driver 32.0.31007.1017, 128 GiB installed with 64 GiB reserved for graphics. Shared GPU memory overlaps system RAM. Power cap, temperature and background traffic were not controlled. [Weight sources](qwen4-comparison.md) and [server protocol](https://github.com/ggml-org/llama.cpp/blob/74e7f4465/tools/server/README.md).

Use llama.cpp b12969 (`74e7f4465`). Set `$model` to the first shard with its companion alongside it and `$policy` to `auto` or `on`. Run one server at a time; stop it and check memory recovery before switching.

```powershell
.\llama-server.exe -m $model --host 127.0.0.1 --port 18790 --offline -ngl 99 -np 1 -c 131072 -b 2048 -ub 128 -fa on -ctk q8_0 -ctv q8_0 --jinja --reasoning-format deepseek --reasoning auto --no-context-shift --cache-ram 0 --ctx-checkpoints 0 -lv 4 --load-mode dio --lazy-mode $policy --no-warmup
```

1. Run IQ3 auto, IQ3 on, Abliterated on, Abliterated auto, then reverse that order. Fresh processes, no OS file-cache flush. Time to `/health` success and sample Windows `GlobalMemoryStatusEx` available physical bytes immediately. Check logs for DIO, 42/42 layers offloaded and flash attention. On this build only `on` logged `lazy read enabled`. Check rather than assuming auto always behaves this way.
2. POST each of the following three strings separately to `/tokenize` with `add_special: false` and use the returned token lists. This Python recipe defines the exact input; `tokens` denotes that call.

```python
prefix = tokens("Daily ledger.\n")
bank = tokens("".join(f"Record {j}: station {(j*233)%997}, quantity {(j*47)%811}, checked.\n" for j in range(3000)))
tail = tokens("\nContinue the ledger in the same format.\n")
for n in (512, 8192, 32768):
    ids = prefix + bank[:n-len(prefix)-len(tail)] + tail
    assert len(ids) == n
    # Send ids as the prompt for one streaming completion here.
```

3. POST to `/completion` using the integer list, `stream: true`, `cache_prompt: false`, `n_predict: 128`, `ignore_eos: true`, `temperature: 0`, `seed: 17`. No draft model or vision projector. Time to first nonempty content. Check final timings for zero reuse, exact input length and 128 generated tokens. Hash Python `json.dumps(ids)` and the concatenated content separately as UTF-8 with SHA-256.

## When to try it

[Follow-up: vision and GPU handoff over two sleep/wake cycles](abliterated-endurance.md).

Try it first on a spare local endpoint if Windows memory pressure or model switching is the problem. A repetitive ledger touches a narrow vocabulary. Different inputs can make on-demand reads costlier. A 131,072-token allocation is not a full-window test. This experiment does not establish stability with tools, vision, concurrent users or sleep/wake. Keep the original settings available for rollback.
