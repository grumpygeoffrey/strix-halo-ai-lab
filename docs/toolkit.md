# Local benchmark toolkit · marker-v1

Python 3.10+ standard library. Run from the repository root. Nothing is uploaded. Use a dedicated, trusted, already running OpenAI-compatible server on IPv4 loopback, without credentials, serving a single model. Do not use a production gateway. Stop other inference jobs. Check memory headroom before enabling more slots.

```sh
python -B -m unittest discover -s tools
python tools/lab.py --inventory
python tools/lab.py --port 8080 --model MODEL_ID --clients 1 --out run1
python tools/lab.py --port 8080 --model MODEL_ID --clients 2 --out run2
python tools/lab.py --port 8080 --model MODEL_ID --clients 4 --out run4
python tools/bench.py --port 8080 --model MODEL_ID
```

Replace the port and exact advertised ID. For each client count configure matching slots with 8,192 tokens **per slot** if supported. Use new output directories. Windows inventory assumes Windows PowerShell under the standard Windows installation on drive C; it records CPU, graphics names and driver versions, installed, visible and available RAM and commit headroom. Other platforms provide OS and architecture metadata only. Samples bracket the run; they are not peaks. Neither script starts models or changes server settings.

**Concurrency:** three synchronised batches of synthetic water-cycle prompts. `report.csv` contains one row per batch; `report.json` adds before/after metadata. Compare the median of `aggregate_tps` (sum of reported completion tokens divided by batch wall seconds). Check actual token totals and `marker_passes == clients` first. Mismatches remain in the data. A 96-token cap is intentional. Temperature 0, seed 17, thinking and cache off are requests, not guarantees. This non-streaming companion is not a replay of the [streaming measurements](clients.md). Server queues can serialise requests. Unsupported usage counts or mismatched model IDs abort the run. Only use complete report pairs.

**Synthetic research:** the separate [Dutch probe](replication.md) emits JSON lines with per-call timings, reported counts and grades; it uses fixture cards, not the web. Neither probe evaluates general intelligence.

**Contribute:** review metadata before sharing. Submit a pull request with the reports, commit, OS build, model and quantisation, runtime revision, backend, slots, context, batch, cache/drafting flags, power profile, concurrent load and any failed runs. Mark unknowns. Exclude hostnames, personal paths, server logs, credentials, raw conversations and weights. State whether this is an independent machine. Never substitute simulated responses for measurements.
