# Same weights, different working stacks

[Follow-up: measured cache and drafting controls, plus incomplete agent runs](prompt-reuse.md). The historical timings below remain unchanged.

Qwen4 35B-A3B GSQ-RCO IQ3_XXS, same source shards. One slot, 131072 context limit, 347–613 direct prompt tokens across requests. Requested low effort, temperature zero, seed 17. This is not a full-window test.

| Stack | Direct exact | Agent full | All agent seconds | Direct peak dedicated GiB |
|---|---:|---:|---:|---:|
| llama.cpp b12969 Vulkan, Q8 KV | 27/27 | 11/18 | 725.724 | 15.70 |
| Strata 0.2.36 HIP, prepared weights, FP16 KV | 21/27 | 11/18 | 360.406 | 18.37 |

**Method correction (28 December 2026):** The original description said drafting was off. We did not enable MTP or supply an external draft model, but Strata Q4 Lite still used suffix drafting. In each direct run, the engine logged 1,088 accepted draft tokens out of 1,656 proposed across 108 requests. Request timing counters agreed with those logs. Both rounds of the HIP agent test also recorded suffix drafting in each run. The Vulkan launch did not request speculative decoding. This is a comparison of working configurations, not a matched test with speculation disabled. The measured scores and times are unchanged.

Vulkan used batch 2048 / microbatch 128. HIP batch equivalence unknown. Agent order reversed in round two. HIP completed 12 exact paths and 13 follow-ups; Vulkan 14 and 11. The equal totals hide different failure patterns.

HIP recorded 45,822 cached tokens on direct calls versus zero on Vulkan despite requesting no reuse. Agent cache equivalence unknown. The faster total is useful for capacity planning on this host, not proof of a backend-only effect. Dedicated GPU memory is not total RAM.

[llama.cpp server revision](https://github.com/ggml-org/llama.cpp/blob/74e7f4465/tools/server/README.md) · [Strata Windows notes](https://github.com/Niko1221/Strata/blob/464a7bde8c67caf98a65a971fa8bc9856720941c/docs/STRIX_HALO_WINDOWS.md)
