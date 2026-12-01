"""Episode 7: what every design's adapter shares. Standard library only, so each layer's own environment can import it.

An adapter takes one person through their sessions in order. After each session it answers the retrieval for the
questions due then (what its memory returns for the question, not the reply), and at the end it dumps everything
its memory holds. The reply comes later, from the same model and prompt for every design (`mem/answer.py`).

Output, in results/ep07/<run>/<design>/<pid>/:
  ingest.jsonl     one line per session: seconds, error (if any)
  context.jsonl    one line per question: the context the memory returned, seconds, error
  store.json       everything the memory holds at the end, as items {text, ...}
"""
from __future__ import annotations

import json
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "ep07"
RESULTS = ROOT / "results" / "ep07"
PORTS = {"mem0": 11500, "graphiti": 11501, "letta": 11502, "cognee": 11503, "built": 11504, "baseline": 11505,
         "answers": 11506, "built_v2": 11507, "smoke": 11509}
MODEL = "qwen3:8b"
EMBED_MODEL = "nomic-embed-text"
EMBED_DIM = 768


def url(design: str, path: str = "") -> str:
    return f"http://127.0.0.1:{PORTS[design]}{path}"


def load(run: str) -> dict:
    d = DATA / run
    return {k: json.loads((d / f"{k}.json").read_text()) for k in ("meta", "people", "sessions", "questions")}


def person_data(run: str, pid: str) -> tuple[list[dict], dict[int, list[dict]]]:
    d = load(run)
    sessions = sorted((s for s in d["sessions"] if s["pid"] == pid), key=lambda s: s["idx"])
    due: dict[int, list[dict]] = {}
    for q in d["questions"]:
        if q["pid"] == pid:
            due.setdefault(q["after"], []).append(q)
    return sessions, due


def transcript(session: dict, roles=("user", "assistant")) -> str:
    return "\n".join(f"{m['role']}: {m['text']}" for m in session["messages"] if m["role"] in roles)


def out_dir(run: str, design: str, pid: str) -> Path:
    p = RESULTS / run / design / pid
    p.mkdir(parents=True, exist_ok=True)
    return p


class Log:
    def __init__(self, path: Path):
        self.path = path
        path.write_text("")

    def write(self, rec: dict) -> None:
        with self.path.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")


def timed(fn, *a, **k):
    """(result, seconds, error): a failure is a result, recorded, and the run goes on."""
    t = time.time()
    try:
        return fn(*a, **k), round(time.time() - t, 2), None
    except Exception as e:  # noqa: BLE001
        return None, round(time.time() - t, 2), f"{type(e).__name__}: {e}"[:2000] + "\n" + traceback.format_exc()[-1500:]


async def atimed(coro):
    t = time.time()
    try:
        return await coro, round(time.time() - t, 2), None
    except Exception as e:  # noqa: BLE001
        return None, round(time.time() - t, 2), f"{type(e).__name__}: {e}"[:2000] + "\n" + traceback.format_exc()[-1500:]


def run_person(run: str, design: str, pid: str, ingest, retrieve, dump) -> None:
    """The loop every synchronous adapter uses: ingest(session), retrieve(question) -> str, dump() -> list[dict]."""
    out = out_dir(run, design, pid)
    sessions, due = person_data(run, pid)
    ilog, clog = Log(out / "ingest.jsonl"), Log(out / "context.jsonl")
    for s in sessions:
        r, sec, err = timed(ingest, s)
        ilog.write({"idx": s["idx"], "date": s["date"], "s": sec, "error": err, "result": r})
        print(f"{design} {pid} session {s['idx']:2d} {sec:7.1f}s{'  ERROR ' + err.splitlines()[0] if err else ''}",
              flush=True)
        for q in due.get(s["idx"], []):
            ctx, sec, err = timed(retrieve, q)
            clog.write({"qid": q["qid"], "after": s["idx"], "context": ctx, "s": sec, "error": err})
    items, sec, err = timed(dump)
    (out / "store.json").write_text(json.dumps({"items": items, "s": sec, "error": err}, ensure_ascii=False,
                                               indent=1, default=str))
    print(f"{design} {pid} done: {len(items or [])} items", flush=True)


async def arun_person(run: str, design: str, pid: str, ingest, retrieve, dump) -> None:
    """The same loop for async adapters (Graphiti, Cognee)."""
    out = out_dir(run, design, pid)
    sessions, due = person_data(run, pid)
    ilog, clog = Log(out / "ingest.jsonl"), Log(out / "context.jsonl")
    for s in sessions:
        r, sec, err = await atimed(ingest(s))
        ilog.write({"idx": s["idx"], "date": s["date"], "s": sec, "error": err, "result": r})
        print(f"{design} {pid} session {s['idx']:2d} {sec:7.1f}s{'  ERROR ' + err.splitlines()[0] if err else ''}",
              flush=True)
        for q in due.get(s["idx"], []):
            ctx, sec, err = await atimed(retrieve(q))
            clog.write({"qid": q["qid"], "after": s["idx"], "context": ctx, "s": sec, "error": err})
    items, sec, err = await atimed(dump())
    (out / "store.json").write_text(json.dumps({"items": items, "s": sec, "error": err}, ensure_ascii=False,
                                               indent=1, default=str))
    print(f"{design} {pid} done: {len(items or [])} items", flush=True)


def args() -> tuple[str, str]:
    """`adapter.py <run> <pid>`"""
    if len(sys.argv) != 3:
        sys.exit(f"usage: {sys.argv[0]} <pilot|full> <pid>")
    return sys.argv[1], sys.argv[2]
