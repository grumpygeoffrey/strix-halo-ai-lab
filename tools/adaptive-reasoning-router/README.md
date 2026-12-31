# Two effort settings, one local model

Choose `fast` (OFF) or `reason` (LOW) as the model name. The router maps both to one already running chat server. **The caller chooses**; this is not a classifier or a model launcher. See [the experiment](../../docs/adaptive-reasoning.md).

## Offline first

Python 3.11+, standard library only. From this directory:

```sh
python -B -m unittest -q
python -B replay.py
```

Tests use loopback and no model. Replay checks the case grids and sums published grades; it cannot regrade private conversations.

## Run locally

Use a trusted single-user machine. Start your own direct, unauthenticated chat-completions backend on IPv4 loopback only. Verify the listening process and make sure it does not relay requests elsewhere. Copy `config.example.json` to `local.json`, set `upstream_port` and replace `model` with the exact served ID. Choose an unused `port` for the router. Keep local settings and outputs out of Git.

PowerShell, from this directory after editing the copy:

```powershell
$env:ADAPTIVE_BEARER = python -c "import secrets; print(secrets.token_urlsafe(32))"
$router = Start-Process python -ArgumentList '-B','router.py','local.json' -PassThru -NoNewWindow
```

Wait for the listening message. If startup fails, stop here. In the **same shell**, with enough context for prompt plus generation:

```powershell
python -B benchmark.py local.json run.csv --depth 16
python -B benchmark.py local.json reverse.csv --depth 16 --reverse
```

After requests finish, stop only this router: `if (!$router.HasExited) { $router.Kill(); $router.WaitForExit() }` then `Remove-Item Env:ADAPTIVE_BEARER`. The backend is separate. On POSIX, use `export ADAPTIVE_BEARER="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"` then `python3 -B router.py local.json & pid=$!`; run the probes with `python3` in that shell, then stop the still-running job with `kill "$pid"` and `unset ADAPTIVE_BEARER`.

## What the probes measure

Nine synthetic prompts per alias: Dutch and English source updates and disk decisions, plus ordered source IDs. Optional `--depth 8`, `16`, `32`, `64`, `96` or `120` adds one ledger per alias. Depth is approximate in thousands of tokens; check actual usage and available memory. Default `--cap 512`, seed 17, temperature 0. Alias order alternates; `--reverse` flips the starting order. Use a new filename each time. Interrupted runs can leave a partial CSV.

`passed` requires a single stopped answer with exact typed JSON, no duplicate keys or tool calls. Object order is irrelevant; list order matters. `seconds` is client elapsed time; `prompt`, `cached`, `generated` and `reasoning` are backend token counters (blank if absent); `sha256` identifies the user prompt. A missing reasoning count is not evidence that thinking is off. Check telemetry for both aliases before interpreting scores. No tools or history are simulated. Record backend build, model, template, cache, load and hardware alongside your own results.

## Interface and limits

Use `http://127.0.0.1:8765/v1` with `Authorization: Bearer <value of ADAPTIVE_BEARER>` at the example port. `GET /v1/models` lists configuration, not readiness. `POST /v1/chat/completions` takes JSON with `model`, `messages` and optional parameters in `router.py` (`FIELDS`). No browser Origin, chunked uploads or requests over 8 MiB. Overlapping generation returns 429. Set `max_tokens` no higher than the configured ceiling. Socket timeouts are not total time limits. Require complete JSON or a final `[DONE]` on streams; disconnects can truncate output.

Exactly two aliases with different effort values (`none`, `low`, `high`; high not tested). The router replaces model, reasoning_effort, chat_template_kwargs (enable_thinking) and cache_prompt (false). Backend support is required. This does not disable engine prefix reuse, disk caching or logging. Responses pass through and may name the upstream model. The bearer is not forwarded. Local processes can reach the backend directly. Never expose this development server to the network or feed untrusted tool definitions or remote media to the backend.

[Hermes example](examples/hermes-config.yaml): illustrative YAML merge fragment, not a tested profile. Check [delegation](https://hermesagent.com/docs/user-guide/features/delegation) and the [provider plugin](https://hermesagent.com/docs/developer-guide/delegation-provider-plugin) for your version. Preserve existing options, match context and output caps to your server, supply the same secret to the client process and verify route, retries and fallback policy in isolation before using private data. No gateway changes are needed for the standalone probes.

Code, examples and this guide: [MIT](../../LICENSE). No models or runtimes included.
