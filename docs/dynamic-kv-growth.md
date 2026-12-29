# Where the extra KV space came from

All Qwen4 variants started with 10,240 expert slots filled. Dynamic growth could not increase that count. At 131,072 allocated cells, the engine reported **8,112** resident slots. After the last short request it trimmed to 8,192 cells and reported returning **2,128** slots. These are engine bookkeeping events, not measured physical movement or a count of the experts used by one token.

![Dynamic allocation events](kv-expert-residency.svg)

[Expansion log extract](../results/kv-growth.csv) in event order, including growth outside the six probes. Between probes the dynamic run received short reset prompts, unlike the fixed caches. The longest Qwen4 prompt reached first visible output in 270.859 s with growth vs 262.454 s with FP16 preallocation. One sample, not a general slowdown estimate.

## Fetching the codes is not the whole job

The first repetition included one sweep for each of five selected modes. Each prompt placed three codes among repeated filler and asked for the city from the highest revision, which was not the last one. Codes, revision and formatting can fail independently. “First three” requires the three codes in order in the first three comma-separated fields. “Present” is a post-hoc check for the three codes as separate fields anywhere. “City” requires four fields ending with the right city. “Exact” requires the full ordered four-field list after trimming whitespace. Wrong format is not proof that the model forgot the data.

| Mode | First three | Present | City | Exact | Longest prompt, tokens | TTFT s |
|---|---:|---:|---:|---:|---:|---:|
| Qwen4 FP16 | 0/6 | 1/6 | 0/6 | 0/6 | 122850 | 262.454 |
| Qwen4 GROW | 0/6 | 2/6 | 0/6 | 0/6 | 122850 | 270.859 |
| Qwen4 Q4_0 | 0/6 | 2/6 | 0/6 | 0/6 | 122850 | 263.363 |
| Inkling FP16 | 6/6 | 6/6 | 3/6 | 3/6 | 122839 | 167.69 |
| Inkling FP8 | 6/6 | 6/6 | 1/6 | 1/6 | 122839 | 163.661 |

Qwen4 sometimes echoed the labels A, B and C or interleaved cities with codes. This harder combined task cannot be compared directly to a marker-only pass. Inkling returned the codes at every depth but still missed the revision. The filler is highly repetitive, and neither model has demonstrated general document comprehension here.

![First-token delay at the two endpoint depths, with separate scales](kv-context-scaling.svg)

[All 30 depth rows](../results/kv-retrieval.csv) · [Repeated comparison](kv-cache-comparison.md)
