"""Local-only Dutch output contract probe. Python 3.10+, standard library."""
import argparse
import hashlib
import http.client
import json
import re
import time


def reject(_):
    raise ValueError("invalid JSON constant or repeated key")


def decode(text):
    def unique(items):
        if len(dict(items)) != len(items):
            reject(items)
        return dict(items)
    return json.loads(text, object_pairs_hook=unique, parse_constant=reject)


def same(x, y):
    return json.dumps(x, sort_keys=True) == json.dumps(y, sort_keys=True)


def grade(text, key):
    block = re.fullmatch(r"```(?:json)?\s*([\s\S]*?)\s*```", text.strip(), re.I)
    try:
        obj = decode(block[1] if block else text)
    except ValueError:
        return "syntax"
    if same(obj, key):
        return "fenced" if block else "strict"
    if not block and isinstance(obj, dict):
        date = obj.get("datum")
        if isinstance(date, dict) and set(date) == {"dag", "maand"}:
            if type(date["dag"]) is int and type(date["maand"]) is str:
                value = str(date["dag"]) + " " + date["maand"]
                if same(dict(obj, datum=value), key):
                    return "date-object"
    return "mismatch"


CASES = [("kade", "riet", "maan", "8 april", 13, "B6"),
         ("werf", "ster", "vink", "21 juli", 0, "K3"),
         ("plein", "zink", "veer", "4 november", 72, "T8")]
TOOLS = [{"type": "function", "function": {"name": "lees", "description": "Lees een kaart.",
          "parameters": {"type": "object", "properties": {"id": {"type": "string"}},
                         "required": ["id"], "additionalProperties": False}}}]


def packet(i):
    a, b, c, date, count, source = CASES[i]
    return ([a, b, c], [f"Oud aantal: 91. Lees nu {b}.",
                        f"Definitieve datum: {date}. Lees nu {c}.",
                        f"Definitief aantal: {count}. Broncode: {source}. Klaar."],
            dict(datum=date, aantal=count, bron=source))


def attempt(send, i, bare):
    route, docs, key = packet(i)
    prompt = (f"Lees eerst {route[0]} via lees, volg steeds de volgende kaart, één per beurt. "
              "Geef daarna een JSON-object met alleen datum (tekst: dag en Nederlandse maand "
              "zoals op de kaart), aantal (definitief, geheel getal) en bron (broncode als tekst).")
    if bare:
        prompt += " Geef uitsluitend ruwe JSON zonder Markdown of codeblok."
    msg = [{"role": "user", "content": prompt}]
    result = dict(case=i, bare=bare, steps=0, grade="path",
                  prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest())
    seen = set()
    for turn in range(4):
        reply = send(msg)
        calls = reply.get("tool_calls") or []
        if reply.get("truncated"):
            return dict(result, grade="length")
        if turn == 3:
            if calls:
                return dict(result, grade="extra-call")
            return dict(result, grade=grade(reply.get("content") or "", key))
        if len(calls) != 1:
            return result
        call = calls[0]
        ident = call.get("id")
        fn = call.get("function") or {}
        if not ident or ident in seen or call.get("type") != "function" or fn.get("name") != "lees":
            return result
        try:
            if decode(fn.get("arguments")) != {"id": route[turn]}:
                return result
        except (ValueError, TypeError):
            return result
        seen.add(ident)
        result["steps"] += 1
        msg.extend([dict(role="assistant", content=reply.get("content"), tool_calls=calls),
                    dict(role="tool", tool_call_id=ident, content=docs[turn])])


def schedule():
    for rep in range(1, 4):
        for i in range(len(CASES)):
            first = (rep + i) % 2 == 0
            for bare in (first, not first):
                yield rep, i, bare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a local unprivileged port")

    def request(path, payload=None):
        conn = http.client.HTTPConnection("127.0.0.1", args.port, timeout=180)
        try:
            body = json.dumps(payload) if payload else None
            conn.request("POST" if body else "GET", "/v1/" + path, body,
                         {"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError(f"HTTP {response.status}; incomplete run")
            return decode(response.read(4_000_000))
        finally:
            conn.close()

    if [m["id"] for m in request("models")["data"]] != [args.model]:
        parser.error("Expected one matching model on a dedicated local server")
    for rep, i, bare in schedule():
        metrics = []

        def send(messages):
            start = time.monotonic()
            data = request("chat/completions", dict(
                messages=messages, tools=TOOLS, model=args.model, seed=17, temperature=0,
                stream=False, max_tokens=1024, cache_prompt=False,
                chat_template_kwargs=dict(enable_thinking=True, reasoning_effort="low")))
            if data.get("model") != args.model:
                raise RuntimeError("Unexpected model; incomplete run")
            choice = data["choices"][0]
            usage = data.get("usage") or {}
            metrics.append(dict(seconds=round(time.monotonic() - start, 4),
                                prompt=usage.get("prompt_tokens"), output=usage.get("completion_tokens"),
                                cached=(data.get("timings") or {}).get("cache_n"),
                                stop=choice["finish_reason"], cap=1024))
            return dict(choice["message"], truncated=choice["finish_reason"] == "length")

        result = attempt(send, i, bare)
        print(json.dumps(dict(result, rep=rep, calls=metrics)), flush=True)


if __name__ == "__main__":
    main()
