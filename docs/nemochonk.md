# NemoChonk Nano 95B: Compact or Ultra on a 128 GiB APU?

Start with **Compact** for short interactive work. Try **Ultra** if long input dominates, but check commit headroom first. The smaller tier generated faster on the short prompt; the larger one began answering the long prompt sooner.

| Observation | Compact | Ultra |
|---|---:|---:|
| Short generation, tokens/s | 52.7 | 45.4 |
| First visible output at 130,598 input tokens, seconds | 132.74 | 113.26 |
| Vision checks passed | 6/6 | 6/6 |
| Clarified research, peak GPU reading, GiB | 42.22 | 53.74 |
| Clarified research passes | 27/27 | 27/27 |
| Full agent completions | 14/18 | 15/18 |

Windows 11 build 26300, Radeon 8060S 32.0.31007.1017, Balanced, power cap unknown. Historical December 2026 runs, Strata 0.2.44 HIP 0.1.96, native weights, DMTP5, GPU vision, one slot at 131,072. Short test: uncached 22 input / 96 output, median of three, reasoning off, temperature 0, seed 17 requested, batch default not established. The long test was one exact label retrieval per tier, not comprehension. Both found it. Older Ultra on HIP 0.1.88 took 206.46 s on that input; this was not a controlled engine-only change.

GPU readings come from the separate clarified research runs, not the long prompts or guaranteed fit requirements. See [memory limits](windows-memory.md), [task timings](../results/baseline.csv) and [agent scoring caveats](models.md). Nine repeated scenarios and a one-attempt lead are not enough to establish a general quality advantage.
