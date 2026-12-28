# Can a sleeping model give the GPU back and still read an image after waking?

**Yes, twice in the same process on this EVO-X2.** Qwen4 35B-A3B Abliterated UD-Q4_K_XL served 95 Hermes agent requests without a server exit. Both times, ComfyUI could initialise the Radeon 8060S while the model slept. After the handoff the model answered from resubmitted history and read a new synthetic invoice ID. The main cost was waiting about 29 seconds for the first text reply after sleep.

This was a bounded test on 28 December 2026, not an overnight soak. [Machine details](../results/iq3-system.toml) · [Weights](qwen4-comparison.md) · [Cycle measurements](../results/abliterated-endurance.csv)

| Cycle | Agent requests | Full tasks | GPU before sleep (MiB) | GPU asleep (MiB) | Time to sleep (s) | Wake reply (s) |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 45 | 8/9 | 25806.008 | 476.754 | 309.7 | 29.328 |
| 2 | 50 | 7/9 | 24776.699 | 480.102 | 309.28 | 29.125 |

GPU columns are **system-wide dedicated usage** sampled on Windows, not model size, total unified memory or allocation peaks. The baseline and final readings were both 419.062 MiB. Shared graphics usage overlaps Windows RAM. Minimum sampled available physical memory was 17,967 MiB. The initial server readiness interval was 28.72 s, including launcher checks. Wake reply measures a whole short request, not time to first token.

## Serving reliably and answering correctly are separate tests

The model passed **15 of 18 attempts** on nine repeated synthetic Dutch tasks; six passed in both cycles. In cycle one, C made the expected lookups but returned invalid JSON and missed the follow-up. In cycle two, A and B returned the expected answers and follow-ups but made five and six lookups rather than the prescribed three. We kept both as failures. No worker-reported execution failures occurred.

The 95 requests include the agents’ tool loops and follow-ups. Eight separate text and vision probes brought the native total to 103. We allocated 131,072 tokens; observed inputs ranged from 34 to 2,851 tokens. These results do not establish full-window performance.

## How to repeat the operational check

Use one loopback-only process on an idle machine. We used llama.cpp Vulkan b12969 (`74e7f4465`), Windows 11 build 26300, AMD driver 32.0.31007.1017, one slot, a matching BF16 vision projector and the [server sleep API](https://github.com/ggml-org/llama.cpp/blob/74e7f4465/tools/server/README.md). Key settings, in addition to the model and projector paths:

```text
-c 131072 -np 1 -ngl 99 -ctk q8_0 -ctv q8_0 -fa on --cache-ram 0
--load-mode auto --lazy-mode on --no-warmup --sleep-idle-seconds 300
--reasoning off --jinja --image-min-tokens 1024
```

1. Check the effective context. Send a short code-word task and an image of a synthetic invoice. Save the conversation on the client.
2. Run nine [fixture tasks](method.md) with a read-only source tool. Our isolated Hermes 1.1.1 worker used 512 output tokens per request and temperature zero. The launcher forced non-thinking mode. Score tool sequence, answer and history follow-up separately.
3. Stop submitting work. Confirm `is_sleeping`, unchanged listener ownership and a drop in dedicated GPU usage close to baseline. Do not rely on the timer alone.
4. Under a shared GPU lock, start a local ComfyUI session and verify its selected device. A competing chat should receive HTTP 429 **from the coordinating launcher**, not wake the worker. We tested admission and exclusion, not an image render. Native sleep alone does not provide that lock.
5. Close ComfyUI, release the lock, resend the conversation and check the code word. Read a different invoice ID and confirm the same server process is awake. Repeat the cycle without restarting. Logs showed on-demand reads and 42/42 layers offloaded at initial load and both wakes.

This extends the [startup comparison](lazy-loading.md), but does not measure a speedup over automatic loading: the vision, warm-up and serving conditions differ. It also does not resolve the [IQ3 access violations](prompt-reuse.md). These are different model variants and workflows. The synthetic probes and workload description are provided for comparison; private launcher code and raw traces are not part of this dataset.
