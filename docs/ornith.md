# Ornith: fast decoding did not translate into reliable tool use

We did not keep Ornith-1.5-35B-A3B Q4_K_M for this workload. Plain generation reached **72.44 tokens/s**, and native MTP2 reached **91.57** (median of three 96-token outputs). Only one paired output was byte-identical. Different output is not itself a quality score.

| Separate quality tests | Thinking off | Thinking on |
|---|---:|---:|
| Exact objective answers | 10/24 | 21/24 |
| Strict structured research | 0/27 | 0/27 |
| Full isolated agent scenarios | 1/9 | 4/9 |

Thinking helped on short exact questions. In the strict research task, the non-thinking arm completed the lookups but failed the raw JSON contract; the thinking arm hit the length limit 15 times. A separate clarified 1,024-token thinking run passed 4/9. Both the instructions and the allowance changed. A formatting failure is not proof of missing knowledge.

These are **not** MTP-on versus MTP-off quality scores. On this machine, 27 December 2026: Radeon 8060S, driver 32.0.31007.1017, Balanced, power cap unknown, llama.cpp Vulkan b12969, FP16 KV, batch/microbatch 2048/128, one slot. Direct: 8,192 context, three repeats, temperature 0, seed 17 requested, prompt reuse off, objective cap 512, strict research cap 256. Agent: isolated Hermes 1.1.1, 65,536 configured, nine synthetic scenarios once per mode, including follow-ups, 1,024 tokens per turn initially; thinking included two 2,048-token continuations. Different tasks from the [Nemo comparison](nemochonk.md). Excluded an interrupted run with competing activity. No live web or HIP inference claim.

For automation, test the actual schema, lookup sequence and recovery budget before ranking by generation speed. For a different use case, grade different outputs.
