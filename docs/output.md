# Test the parser before changing the model

On the IQ3 HIP direct run all 27 citation sets matched. The six strict misses were two repeated deadline representations: a day/month object instead of Dutch text and “12 august” instead of “12 augustus”. Neither moved the calendar date. A strict consumer can still fail.

On Vulkan, with the same 1024 cap, we added an explicit Dutch request for bare JSON without Markdown. Prompt lengths changed from 347–613 to 371–637 tokens.

| Qwen4 35B-A3B | Earlier | Explicit | Earlier after offline fence removal |
|---|---:|---:|---:|
| Abliterated UD-Q4_K_XL | 9/27 | 27/27 | 27/27 |
| Stock UD-IQ4_XS | 12/27 | 25/27 | 27/27 |

The last column is diagnostic only. Both revised stock misses encoded 10 March as an object. Preserve strict grades, specify required types, and test the actual consuming application. These historical passes were not a randomized trial.
