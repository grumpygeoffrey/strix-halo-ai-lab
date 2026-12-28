# The first drop in GPU memory was not a safe handoff

Would you start another workload when a server's dedicated GPU reading falls from 26,191 to 59 MiB? On this Windows APU, that would have been early. The reading climbed above 21,000 MiB again before the server confirmed sleep.

## One transition, four samples

Seconds from the start of the experiment. All memory figures in MiB.

| Seconds | Process dedicated GPU | Process shared GPU | System modified list | System available RAM |
|---:|---:|---:|---:|---:|
| 48.735 | 26,191 | 401 | 4 | 38,277 |
| 55.828 | 59 | 401 | 25,913 | 12,402 |
| 80.141 | 21,703 | 346 | 1,484 | 47,133 |
| 82.297 | 57 | 74 | 4 | 49,958 |

[Download the sampled windows](../results/sleep-transition.csv) around both transitions (46–84 s and 172 s to the last sample at 205.438 s). Sleep checks succeeded at 81.157 and 206.219 s via the server state and an adapter-memory guard. The second series ends **before** its confirmation. These are irregular samples, not peaks. The first low GPU reading coincided with *less* available RAM, not more.

The modified list tracks Windows pages that need writing before reuse. It is **system-wide**, unlike the two process graphics counters. Their opposing movements are consistent with changes in memory residency, not proof that the same bytes moved, that the page file was responsible, or that a driver malfunctioned. Do not sum those counters. [Microsoft RAMMap](https://learn.microsoft.com/en-us/sysinternals/downloads/rammap) can help inspect the memory lists.

## What the next request cost

After an intervening GPU job, the same server process returned the correct answer with conversation history supplied again. That request took 49.953 s end to end (60 prompt tokens). Across nearby samples at 121.610 and 170.985 s, the machine read about 34.1 GiB from disk. This is not a measurement of model-only I/O or proof that the server retained conversation state.

**For a shared workstation:** block new requests while switching workloads. Check the server's sleep state, adapter use, available RAM and commit together. Check again before admitting the next job. If the readings disagree, defer rather than relying on a timer. See the [Windows memory guide](windows-memory.md).

Historical prototype, 26 December 2026: GMKtec EVO-X2, Radeon 8060S, Windows 11, llama.cpp b12969 Vulkan, Qwen4 35B-A3B Abliterated UD-Q4_K_XL, automatic loading, 131,072 context, Q8 KV, BF16 vision, one slot, six-second idle setting. The timer was not a release guarantee. No controlled disk cache, power or background I/O. Not the [later lazy-loading endurance test](abliterated-endurance.md).
