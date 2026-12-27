# Two checks, two different questions

## Same-machine results

[Repeat measurements](../results/repeat.csv). The reversed run reproduced both direct scores and the split of three date-object and three language misses. Agent success remained 11/18 per stack, but only eight case/repetition pairs passed on both this time. Those eight took 112.715 s HIP and 157.603 s Vulkan. Paired rows are a selected subset, not extra attempts. The original run had eleven pairs. Compare within each run. Cache, KV and recovery differences prevent a backend-only conclusion.

Abliterated again went from 9/27 to 27/27. On the separate portable probe, all nine baseline attempts returned correct objects wrapped in Markdown, versus nine strict passes with explicit wording. This tests formatting on three new cases, not a general reasoning improvement. No second machine was tested.

## Historical repeat (private fixtures)

Before the new run: freeze the nine original synthetic cases and grader, templates/settings as far as the runtimes expose them, source weights, request budgets and safety limits. Reverse the original run order: IQ3 agents HIP then Vulkan, direct Vulkan then HIP, agents Vulkan then HIP, then Abliterated explicit and baseline on Vulkan. Each agent session gets nine attempts; each direct session gets three passes through the nine cases. No stock IQ4 rerun. Check each release before the next load. Failed transport is incomplete, not a bad answer.

Compare agent times on the intersection of full passes by case and repetition, not just totals. Replaying the historical grades against the fixture keys gave 11 such pairs: 188.497 s HIP vs 297.968 s Vulkan, 36.7% less elapsed time on these successes. This excludes failed work and is not a hardware speed ratio. Keep both views. The isolated Windows worker emitted an asyncio cleanup warning in the original run; check the recorded calls and exits separately.

Historical direct diagnostics: keep exact JSON, exact source sequence and citation rules. Separately test a single enclosing Markdown block and a narrowly defined post hoc date check for A–C only: an object with exactly integer dag and Dutch string maand must yield the entire expected record after conversion. No alternative spellings or numeric months. Only three of the six old HIP misses meet this rule (24/27 diagnostic vs 21/27 strict). Unit tests and offline regrading are not fresh inference.

## Portable probe v1 (new fixtures)

Use a dedicated local, single-model, OpenAI-compatible server with native tools, JSON replies and no authentication. It must serve the actual model locally; do not use a forwarding gateway. The script starts no server. It never runs generated code or accesses external documents. No package install is needed (Python 3.10+). From the repository root in PowerShell:

```powershell
python -B -m unittest discover -s tools -v
python -B tools/bench.py --port 8080 --model YOUR_LOCAL_ALIAS
```

Substitute the local port and exact model ID. Check the exit code and require 18 unique (rep,case,bare) rows. Three new Dutch records, three repetitions, two instructions with alternating first condition. The requests use low reasoning via template options, seed 17, temperature zero, 1024 per turn and request no prompt reuse. Unsupported controls may be ignored; verify runtime logs. Record build, weight and template hashes, driver, KV and power policy separately. Only the local server receives fixture text. The output contains counters and grades, not replies. Missing token counters mean unknown. Calls use non-streaming HTTP, so seconds are entire requests, not first-token latency.

Each step allows exactly one new lookup with the correct ID. A final must follow three successful lookups. Only `strict` passes: exact types and fields, no duplicate keys or surrounding text. `date-object` and `fenced` are separate diagnostic misses, never passes. `path`, `extra-call`, `length`, `syntax` and `mismatch` cover other misses. Stop on transport errors and do not pool partial attempts. No live web or Hermes session is involved. These new tasks test transfer, not reproduction of the private historical scores.

Implementation references: [Python JSON](https://docs.python.org/3/library/json.html) and [HTTP client](https://docs.python.org/3/library/http.client.html).
