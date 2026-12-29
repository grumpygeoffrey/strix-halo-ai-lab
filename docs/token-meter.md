# Local AI Token Meter · Windows preview

How many tokens did your local models generate, and how much was benchmark traffic? This movable Windows desktop widget reads selected files, including logs from servers that have already stopped. It does not proxy requests, require API keys, or call a monitoring service. It is not a Windows Widgets Board plug-in.

![Compact widget with simulated daily output](token-meter-compact.png)

## Try it without any accounts

Use Windows 11 with a regular installation of [Python](https://www.python.org/downloads/windows/) 3.12+ including Tk and pythonw. No pip dependencies. Extract the whole archive to a permanent folder. In PowerShell from the extracted root:

```powershell
cd .\tools\token-meter
python -I -B widget.pyw --demo
```

This opens 28 days of **synthetic** activity in memory. It does not read your log configuration or save demo usage. Day shows the previous 14 days ending on that day; Week starts Monday. By default, mint is local output, amber cloud output. Use the arrows to go back, Pin to stay on top and Expand to filter by workload and model.

![Expanded demo with synthetic data](token-meter-expanded.png)

## Make your own theme

[Browse the theme gallery and submit a design](../tools/token-meter/gallery/README.md).

**Bridge** is an optional console layout with amber and lavender segmented graphics. The ring shows the local percentage of classified output. Select **Theme → Bridge → Apply** or use the layout selector to try it with your own colours. The default remains unchanged. Bahnschrift Condensed is recommended on Windows. The optional JSON field `"layout": "bridge"` requires this version; older eight-field themes still work.

![Bridge demo](../tools/token-meter/gallery/bridge.png)

Click **Theme** in the top right. Pick **Default** (the original dark palette), **Daylight**, or **Orchid** as a starting point. Click any colour swatch or type `#RRGGBB`. Choose a font and check the sample. **Apply** updates the widget and model breakdown without restarting. **Cancel** leaves the current theme alone. In real mode Apply saves the palette locally; in demo mode it lasts only until close. Use **Default → Apply** to reset.

![Theme studio with sample counters](token-meter-editor.png)

**Export** saves a JSON file with seven colours and a font, not usage data or paths. Name the file after your theme. To try a shared file, select **Import**, inspect the preview, then **Apply**. Export your work before switching to another theme. To edit by hand, copy [theme.example.json](../tools/token-meter/theme.example.json). Use only the listed keys; `local` is also the active control colour, `selected_text` is its foreground. Supported fonts: Segoe UI, Calibri, Arial, Consolas, Verdana, Tahoma and Bahnschrift Condensed. Fonts must be available locally.

Import accepts JSON data only (8 KiB maximum). Invalid fields, duplicate keys, identical chart colours and basic contrast failures are rejected. The 3:1 check is a guardrail, not an accessibility certification. No scripts, external resources or plug-ins. Native window borders and system dialogs follow Windows. The active palette lives in `%LOCALAPPDATA%\LocalAITokenMeter\theme.json`. An invalid saved palette falls back to Default.

![Daylight preset showing simulated usage](token-meter-daylight.png)

## Use real logs

Close the demo. From the same folder:

```powershell
python -I -B widget.pyw
```

Choose **Sources**, set the engine, optional model label and workload, then **Add file**. Repeat as needed and select **Save**. Use only trusted local files. Choose a separate file per workload if you want to distinguish benchmarks from everyday activity. Mixed is the default. Do not select multiple representations of the same stream. A label applies to the whole file; leave it blank for supported automatic model detection.

| Source | What to select | Limits |
|---|---|---|
| llama.cpp | Server text log with `slot print_timing` or `print_timings`, task IDs and `eval time` token lines | Prompt evaluation counted separately; not bench `runs`. Infers GGUF names from supported load lines. |
| Strata | Control log with `[strata] done:` lines **or** a compatible `strata serve: prompt … read in … generated in …` engine log | Control completions have unknown input. The engine format counts newly read tokens. Prefer one format per file; control wins in a mixed file. |
| Ollama (experimental) | Newline-delimited [final API responses](https://docs.ollama.com/api/generate) with `done: true`, `eval_count`, optionally `prompt_eval_count`, `total_duration` in ns | Not the default daemon log. Use local model responses only. |
| LM Studio (experimental) | One complete [native REST response](https://lmstudio.ai/docs/developer/rest/chat) per line with `stats.total_output_tokens` and optional `stats.input_tokens` | No duration, no separate addition of reasoning. No OpenAI stream parsing. |
| Hermes (optional) | Select each trusted profile's `state.db` once, with `session_model_usage` and `sessions` tables | Read-only SQLite. Known providers only in cloud totals; loopback excluded. Not a complete cloud bill. No Hermes installation needed for other sources. |

For JSONL you can save just the listed numeric fields, the final flag, model and timestamp, without any text. No automatic capture of HTTP responses. The widget treats these files as local, so do not feed it hosted calls. A `.json` file containing an array is not JSONL. Terminate each record with a newline.

**Example configuration:** [config.example.json](../tools/token-meter/config.example.json). Normally use the chooser; alternatively close the widget and edit `%LOCALAPPDATA%\LocalAITokenMeter\config.json` with absolute local paths or `~/` paths. Never put private configuration into the code folder. Only the files explicitly listed are read. Sources without readable records show a warning by list number. F5 rescans. Try a short request and check that output rises once and stays unchanged on a second refresh.

## Optional per-user installation

From `tools\token-meter`, choose one command:

```powershell
python -I -B shortcuts.py install
# Or desktop shortcut plus launch at Windows sign-in:
python -I -B shortcuts.py install --startup
```

These create shortcuts pointing to this folder, not a separate installation. Keep it in place. Requires Windows PowerShell and Windows Script Host COM for shortcuts only; no admin or execution-policy change. A second desktop-only install does not remove a previous startup shortcut. To disable startup, uninstall the shortcuts then reinstall without `--startup`.

```powershell
python -I -B shortcuts.py uninstall
```

Run uninstall **before** moving or deleting files. It removes only matching shortcuts, preserving history. Close the window and remove the extracted directory when done. To erase history, paths and preferences, separately remove `%LOCALAPPDATA%\LocalAITokenMeter` after backing up anything you need. Stop tracking removes a source from future scans, not its past records.

## Reading the numbers

- Refresh runs about every three minutes while open. No background service. On reopening, retained log lines are imported. Historical files may predate the widget. Dates are local calendar periods; Strata timestamps are assumed local; Ollama timestamps are converted. Undated rows use file modification day when imported, so multi-day files can bunch on one day.
- Files are rescanned, capped at 128 MiB each. Exact file snapshots and appended prefixes are checked by hash. Keep the same path for a growing file. Rewrites, overlapping rotations, identical independent logs, concurrent changes and deleted logs can cause misses or double counts. Unsupported lines are skipped. Log counters are **not** tamper-proof.
- The Hermes adapter uses changes in cumulative per-model counters. Historical sessions spanning months are unallocated, others use last activity. Known hosted providers are grouped by name; custom endpoints are not automatically treated as cloud. Session totals include background tasks and may include imported history. Local generation comes from engine logs, not the Hermes database.
- **Rates** sets hypothetical EUR per million input/output tokens, active watts and EUR/kWh. Initial values are examples. Missing input and duration contribute zero. Durations can overlap and need not include startup or idle. No power sensor, measured savings, subscription credit or invoice is implied.
- State is local, unencrypted, and includes source paths, model labels, hashed identifiers, usage and preferences. The collector does not save prompt or answer bodies. Raw logs can contain sensitive text. Keep state, screenshots of real data and source files private.

## Validation and licence

Run `python -B -m unittest discover -s tests -q` from the tool folder. Tests use synthetic records and temporary directories. The shortcut test creates and removes only a temporary link. Windows 11 with Python 3.14 was exercised; no claims about other machines or every log version. Ollama and LM Studio adapters were tested with fixtures, not a live installation. Report issues with a small **synthetic** example, engine build and expected counts, never a private log.

Code and tests: [MIT](../tools/token-meter/LICENSE). Guide and demo images: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Strix Halo AI Lab contributors.