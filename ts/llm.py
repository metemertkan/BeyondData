"""Episode 8: the local models (EdgeLLM's llama.cpp server, OpenAI-style API), PLAN §3.

One client for every design and model: temperature 0, JSON enforced by schema, a cap on tokens written, a per-call
timeout, and one log line per call (tokens read and written as the server reports them, seconds, errors). The run
steps aside while JobImporter's 20:00 digest and 09:30 tracking use the same server (D4).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
from pathlib import Path

import httpx

URL = os.environ.get("BD8_LLM", "http://127.0.0.1:8091/v1")
MODELS = {
    "qwen": "writer-qwen3.5-35b-a3b",      # thinking off in the server's preset (reasoning-budget = 0)
    "gptoss": "writer-gpt-oss-20b",        # reasoning effort low in the preset
    "gemma": "writer-gemma4-26b-a4b",      # the recall probe only
}
MAX_WRITE = {"qwen": 700, "gptoss": 1500, "gemma": 700}   # gpt-oss writes its reasoning first
TIMEOUT = 1800
QUIET = [((19, 55), (20, 55)), ((9, 25), (9, 55))]       # JobImporter's digest and tracking (Europe/Amsterdam)

_http = httpx.Client(timeout=TIMEOUT)


def wait_for_quiet_hours(log=print) -> None:
    while True:
        now = dt.datetime.now()
        hm = (now.hour, now.minute)
        busy = [end for start, end in QUIET if start <= hm < end]
        if not busy:
            return
        end = dt.datetime.combine(now.date(), dt.time(*busy[0]))
        log(f"stepping aside for JobImporter until {end:%H:%M}")
        time.sleep(max(30.0, (end - now).total_seconds()))


def chat(model: str, system: str, user: str, schema: dict | None, log_path: Path, meta: dict) -> tuple[dict | None, dict]:
    """One call. Returns (parsed JSON or None, the log record)."""
    wait_for_quiet_hours()
    body = {"model": MODELS[model], "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0, "max_tokens": MAX_WRITE[model], "cache_prompt": True, "stream": False}
    if schema is not None:
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}}
    t0 = time.time()
    rec = {"t": round(t0, 3), "model": model, **meta, "error": None}
    out = None
    try:
        r = _http.post(f"{URL}/chat/completions", json=body)
        rec["status"] = r.status_code
        data = r.json()
        if r.status_code >= 300:
            rec["error"] = str(data)[:300]
        else:
            msg = data["choices"][0]["message"]
            text = msg.get("content") or ""
            rec["text"] = text
            rec["finish"] = data["choices"][0].get("finish_reason")
            u = data.get("usage") or {}
            tm = data.get("timings") or {}
            rec.update(read=u.get("prompt_tokens"), written=u.get("completion_tokens"), cached=tm.get("cache_n"),
                       reasoning=len(msg.get("reasoning_content") or ""))
            try:
                out = json.loads(text)
            except ValueError:
                rec["error"] = "unparseable"
    except Exception as e:  # noqa: BLE001 - logged and counted as a failure
        rec["error"] = f"{type(e).__name__}: {e}"[:300]
    rec["s"] = round(time.time() - t0, 2)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    return out, rec


def quantile_schema(horizons: list[int]) -> dict:
    q = {"type": "object", "properties": {"p10": {"type": "number"}, "p50": {"type": "number"}, "p90": {"type": "number"}},
         "required": ["p10", "p50", "p90"], "additionalProperties": False}
    props = {f"h{h}": q for h in horizons}
    props["reason"] = {"type": "string", "maxLength": 400}
    return {"type": "object", "properties": props, "required": [f"h{h}" for h in horizons] + ["reason"],
            "additionalProperties": False}


KINDS = ["supply disruption", "supply restored", "weather outage", "demand shock", "central bank or reserve policy",
         "executive or governance", "product or pricing", "earnings or guidance", "security or hack", "forced selling",
         "macro risk-off", "other"]

READER_SCHEMA = {
    "type": "object",
    "properties": {
        "relevant": {"type": "boolean"},
        "kind": {"type": "string", "enum": KINDS},
        "direction": {"type": "string", "enum": ["up", "down", "none"]},
        "severity": {"type": "string", "enum": ["minor", "major", "extreme"]},
        "duration": {"type": "string", "enum": ["days", "weeks", "months"]},
        "quote": {"type": "string", "maxLength": 600},
    },
    "required": ["relevant", "kind", "direction", "severity", "duration", "quote"],
    "additionalProperties": False,
}
