# When Less Thinking Is Better: Adaptive Reasoning with Qwen4 on AMD Strix Halo

With 19 GiB free, can you save a 16 GiB file and still keep 5 GiB in reserve? The file fits. The reserve does not. In our disk tests, Qwen4 with reasoning off made six false FIT decisions. Low reasoning made none. Yet **both settings finished with 22 strict passes in 30 attempts**. They failed on different jobs.

![Strict passes: source chains OFF 16/18 vs LOW 10/18; disk reserve OFF 6/12 vs LOW 12/12](effort.png)

## What the tie hides

On 31 December 2026 we ran 15 synthetic Dutch cases twice through Hermes Agent 1.1.1 on one machine. Each case got both settings, with the order reversed on the second launch. We held the initial task prompt fixed within a pair. Repeating cases checks consistency; it does not give us 30 independent tasks.

* **A–I, research.** Follow a chain of local sources, apply updates and return typed fields with the required citations in order. A lookup key is not necessarily the ID printed in the source. We checked the tool path, the answer and a follow-up that had to use history without another lookup. OFF passed 16/18; LOW passed 10/18.
* **J–O, reserve.** Compare space left after writing with a minimum reserve, including boundary cases. OFF passed 6/12; LOW passed 12/12. For a real write, enforce `free - size >= reserve` in code against current measurements. Do not let a model authorise it.

OFF and LOW describe the **initial** request. We used temperature 0, seed 17 and a 512-token starting allowance. Hermes could retry at 1,024. In 11 of 18 LOW research attempts we saw both a length limit and a change of effort. Five of those still passed. This measures the agent and its recovery behaviour, not just model weights.

## What if we knew the task family?

| Initial policy | Strict passes | Completion tokens | Sum of task seconds |
|---|---:|---:|---:|
| Always OFF | 22/30 | 2,571 | 100.21 |
| Always LOW | 22/30 | 19,248 | 363.44 |
| OFF for research, LOW for reserve (post hoc) | 28/30 | 4,728 | 132.64 |

The last row selects already measured attempts by family from the [paired grades](../results/effort-pairs.csv). It includes failures and retries, but **no classifier ran to produce that score**. The rule uses 75.4% fewer completion tokens than always LOW, but more than always OFF. Selector overhead, misclassification and different cache histories could change the result. These are elapsed task sums, not model load times, throughput or electricity measurements.

## Was the output budget too small?

A [separate control](../results/effort-budget.csv) started seven source tasks at LOW on each of two stacks: Strata 0.2.45 with FP16 KV and 0.2.47 with K8V4. Each stack passed 4/7 at each starting cap. Across both, going from 512 to 1,024 removed all six length hits but left the score at 8/14. At 2,048 it was still 8/14. Completion totals were 13,410, 13,105 and 17,763 respectively. More room did not fix missed updates or confusion between lookup keys and citation IDs. Both runtime and cache format differed between stacks; this is not a version comparison.

## A result that did not transfer

In the [original direct ledger test](../results/effort-ledger.csv), the model needed three distant amounts: 97 + 34 − 17 = 114. OFF returned 80 twice; LOW returned 114 twice. Prompts were 16,351 and 16,350 tokens respectively, with zero reported cached tokens.

We then wrote a [portable test kit](../tools/adaptive-reasoning-router/README.md) with new direct prompts rather than the Hermes tool loop. In [one live run](../results/effort-demo.csv), **both** aliases passed the new ledger at 16,312 and 16,311 prompt tokens. OFF passed 5/10 overall and LOW 7/10. Both missed the ordered citation case. Neither passed every Dutch disk prompt. Strict JSON failures count even when the underlying decision might be right. We cannot infer a general language or long-context advantage from these cases.

## Reproduction notes

GMKtec EVO-X2, Ryzen AI MAX+ PRO 395, Radeon 8060S, 128 GiB unified memory with 64 GiB reserved for graphics, Windows 11 build 26300, AMD 26.12.1. Main paired run: [Strata 0.2.47](https://github.com/Niko1221/Strata/releases/tag/v0.2.47), HIP 0.1.99, Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS, FP16 KV, 131,072 context, MTP off, SSD conversation parking off. Live prefix reuse remained possible. Power limits, batch size, per-turn agent prompt lengths and continuous background load are not established in the public data.

Run `python -B replay.py` from the kit to recalculate the tables from the four CSVs. The paired CSV records binary checks, not raw transcripts. The public prompts test transfer, not byte-for-byte reproduction of the private agent run. There is no independent hardware replication. Our practical choice is to expose both settings, choose explicitly for known workflows, and check the result. The next test is a frozen chooser on unseen tasks, charging it for every decision.

© 2026 Strix Halo AI Lab contributors. Article, chart and results: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
