"""Local AI Token Meter. Only explicit sources; no request payloads in state."""

from pathlib import Path
import contextlib
import datetime as dt
import hashlib
import json
import math
import os
import re
import sqlite3
import time
from collections import defaultdict
from urllib.parse import urlsplit

D = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "LocalAITokenMeter"
view = D / "usage.json"
ENGINES = ("llama.cpp", "Strata", "Ollama", "LM Studio")
WORK = ("Lab", "Everyday", "Mixed")


def atomic(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, allow_nan=False), encoding="utf8")
    os.replace(tmp, p)


def load(p, default):
    return json.loads(p.read_bytes()) if p.is_file() else default


def digest(b):
    return hashlib.sha256(b).hexdigest()


def date(t):
    return dt.datetime.fromtimestamp(t).date().isoformat()


def clean(model):
    name = re.split(r"[\\/]", str(model))[-1]
    return re.sub(r"[^a-zA-Z0-9._ :+-]", "", name)[:64] or "Unknown"


LL = re.compile(
    rb"(?:^|\s)slot +print_timing[s]?:.*?task\s+(\d+)\s*\|\s*(prompt )?eval time\s*=\s*([\d.]+) ms /\s*(\d+) tokens?\b"
)
STR = re.compile(rb"^\[strata\] done: (\d+) tokens? in ([\d.]+) s")
MODEL = re.compile(rb"(?:loading model |srv +load: +).*?([^\\/\n]+)\.gguf", re.I)


def parse(b, engine, day, model):
    pending = {}
    detected = {}
    complete = b"[strata] done:" in b
    for raw in b.splitlines():
        if engine == "llama.cpp":
            pid = raw.split(b"]")[0] if raw.startswith(b"[") else b""
            if (
                b".gguf" in raw
                and b"mmproj" not in raw
                and (found := MODEL.search(raw))
            ):
                detected[pid] = clean(found[1].decode(errors="ignore").strip("' "))
            x = LL.search(raw)
            if not x:
                continue
            key = (raw.split(b"]")[0] if raw.startswith(b"[") else b"", x[1])
            seconds = float(x[3]) / 1000
            n = int(x[4])
            if x[2]:
                pending[key] = (n, seconds)
                continue
            inp, start = pending.pop(key, (None, 0))
            yield (
                day,
                detected.get(pid, model) if model == "Unknown" else model,
                inp,
                n,
                start + seconds,
                True,
            )
        elif engine == "Strata":
            if not complete:
                stats = re.search(
                    rb"^strata serve: prompt \d+ tokens = \d+ reused \+ (\d+) read in (\d+) ms .*?, (\d+) generated in (\d+) ms",
                    raw,
                )
                if stats:
                    inp, a, out, z = map(int, stats.groups())
                    yield day, model, inp, out, (a + z) / 1000, True
                continue
            x = STR.match(raw)
            if x:
                stamp = re.search(rb"\[request [\w-]+, (\d{4}-\d\d-\d\d) ", raw)
                yield (
                    stamp[1].decode() if stamp else day,
                    model,
                    None,
                    int(x[1]),
                    float(x[2]),
                    not stamp,
                )
        elif engine in ("Ollama", "LM Studio"):
            try:
                obj = json.loads(raw)
                if engine == "Ollama":
                    if obj.get("done") is not True:
                        continue
                    i = obj.get("prompt_eval_count")
                    o = obj["eval_count"]
                    t = obj.get("total_duration", 0) / 1e9
                else:
                    stats = obj["stats"]
                    i = stats.get("input_tokens")
                    o = stats["total_output_tokens"]
                    t = 0
                if (
                    not all(
                        type(v) is int and v >= 0
                        for v in (o, i if i is not None else 0)
                    )
                    or not math.isfinite(t)
                    or t < 0
                ):
                    continue
                stamp = None
                if engine == "Ollama" and obj.get("created_at"):
                    with contextlib.suppress(
                        ValueError, TypeError, OverflowError, OSError
                    ):
                        stamp = (
                            dt.datetime.fromisoformat(obj["created_at"])
                            .astimezone()
                            .date()
                            .isoformat()
                        )
                yield (
                    stamp or day,
                    model if model != "Unknown" else clean(obj.get("model", "Unknown")),
                    i,
                    o,
                    t,
                    not stamp,
                )
            except (ValueError, TypeError, AttributeError, KeyError, OverflowError):
                continue


def ingest(j, p, s):
    b = p.read_bytes()
    end = b.rfind(b"\n") + 1
    b = b[:end]
    if not b:
        return
    eng = s["engine"]
    kind = s.get("workload", "Mixed")
    model = clean(s.get("model", "Unknown"))
    if eng not in ENGINES or kind not in WORK:
        raise ValueError("unsupported engine or workload")
    h = digest(b)
    seen = j.setdefault("seen", {})
    key = digest(str(p).casefold().encode())
    files = j.setdefault("files", {})
    length, old = files.get(key, [0, ""])
    if h in seen:
        files[key] = [end, h]
        return seen[h]
    offset = seen.get(old, 0) if length <= end and digest(b[:length]) == old else 0
    parsed = list(parse(b, eng, date(p.stat().st_mtime), model))
    for stamp, name, i, o, t, approx in parsed[offset:]:
        j["rows"].append(
            [stamp, eng, name, kind, i or 0, o, t, 1, int(i is None), int(approx)]
        )
    if parsed:
        files[key] = [end, h]
        seen[h] = len(parsed)
    return len(parsed)


def cloud(j, profile, r):
    sid, model, provider, url, mode, task, calls, inp, out, first, last, source = r
    host = urlsplit(url or "").hostname
    if host in ("localhost", "::1", "127.0.0.1") or provider in (
        "local",
        "llama.cpp",
        "ollama",
    ):
        return
    if not first or not last:
        return
    key = digest(json.dumps([profile, *r[:6]]).encode())
    hist = j.setdefault("cloud", {})
    prior = hist.get(key)
    values = [inp or 0, out or 0, calls or 0]
    if prior == values:
        return
    delta = [max(0, n - o) for n, o in zip(values, prior or [0] * 3)]
    hist[key] = [max(a, b) for a, b in zip(values, prior or [0] * 3)]
    if not any(delta):
        return
    day = date(last)
    spans = not prior and date(first) != day
    if spans and date(first)[:7] != day[:7]:
        day = "unallocated"
    typ = (
        "Everyday"
        if source
        in ("telegram", "desktop", "local", "cli", "webui", "cron", "subagent")
        else "Mixed"
    )
    engine = {
        "nous": "Nous",
        "openrouter": "OpenRouter",
        "openai-codex": "Codex",
        "openai": "OpenAI",
        "anthropic": "Anthropic",
    }.get(provider, "Unclassified")
    j.setdefault("rows", []).append(
        [day, engine, clean(model), typ, delta[0], delta[1], 0, delta[2], 0, int(spans)]
    )


SQL = "select u.session_id,u.model,u.billing_provider,u.billing_base_url,u.billing_mode,u.task,u.api_call_count,u.input_tokens,u.output_tokens,u.first_seen,u.last_seen,s.source from session_model_usage u left join sessions s on s.id=u.session_id where u.last_seen>=?"


def collect(root=D, config=None):
    root.mkdir(parents=True, exist_ok=True)
    config = load(root / "config.json", {}) if config is None else config
    j = load(root / "ledger.json", {"rows": []})
    warnings = []
    profiles = 0
    for idx, s in enumerate(config.get("sources", []), 1):
        p = Path(s["path"]).expanduser()
        if not p.is_absolute() or str(p).startswith("\\\\"):
            raise ValueError("local absolute paths required")
        if not p.is_file() or p.stat().st_size > 128 * 1024**2:
            warnings.append(idx)
            continue
        if not ingest(j, p, s):
            warnings.append(idx)
    for idx, path in enumerate(dict.fromkeys(config.get("hermes", [])), 1):
        p = Path(path).expanduser()
        if not p.is_absolute() or str(p).startswith("\\\\"):
            raise ValueError("local database required")
        try:
            with contextlib.closing(
                sqlite3.connect(p.as_uri() + "?mode=ro", uri=True, timeout=2)
            ) as c:
                c.execute("pragma trusted_schema=OFF")
                for r in c.execute(SQL, (0,)):
                    cloud(j, str(p).casefold(), r)
            profiles += 1
        except sqlite3.Error:
            warnings.append("DB " + str(idx))
    sums = defaultdict(lambda: [0] * 6)
    for r in j["rows"]:
        a = sums[tuple(r[:4])]
        for k, x in enumerate(r[4:]):
            a[k] += x
    result = {
        "time": time.time(),
        "profiles": profiles,
        "warnings": warnings,
        "rows": [[*k, *v] for k, v in sorted(sums.items())],
    }
    atomic(root / "ledger.json", j)
    atomic(root / "usage.json", result)
    return result


def period(today, kind, back):
    step = dt.timedelta
    if kind == "Month":
        k = today.year * 12 + today.month - 1 - back
        a = dt.date(k // 12, k % 12 + 1, 1)
        z = dt.date((k + 1) // 12, (k + 1) % 12 + 1, 1) - step(days=1)
    elif kind == "Week":
        a = today - step(days=today.weekday() + 7 * back)
        z = a + step(days=6)
    else:
        a = z = today - step(days=back)
    return a.isoformat(), z.isoformat()


def cost(i, o, s, r):
    return ((i * r[0] + o * r[1]) / 1e6, s / 3600 * r[2] / 1000 * r[3])


def select(rows, model, kind):
    return [
        r
        for r in rows
        if (model == "All models" or r[2] == model)
        and (kind == "All workloads" or r[3] == kind)
    ]


def demo(today=None):
    rows = []
    for i in range(28):
        day = ((today or dt.date.today()) - dt.timedelta(days=i)).isoformat()
        for j, (engine, name, role) in enumerate(
            [
                ("Strata", "Quartz", "Lab"),
                ("llama.cpp", "Willow", "Everyday"),
                ("Example cloud", "Cirrus", "Everyday"),
            ]
        ):
            out = 640 + ((i + 7) * (i + 13) * (j + 3) * 811) % 12456
            rows.append([day, engine, name, role, 6 * out, out, out / 40, 12, 0, 0])
    return {"time": time.time(), "profiles": 0, "warnings": [], "rows": rows}
