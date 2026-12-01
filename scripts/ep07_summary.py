"""Episode 7: tables from the contexts, the replies, the stores and the proxy's call logs.

    uv run python -m scripts.ep07_summary --run pilot

Writes results/ep07/<run>/summary.{md,json}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from mem.answer import DESIGNS, prompt
from mem.common import RESULTS, load
from mem.score import audit, graph_statements, score

READ_TPS, WRITE_TPS = 59.2, 3.7     # single-stream speeds measured on this machine (PLAN §6)
CLASSES = ["right", "stale", "trap", "both", "declined", "other"]
KINDS = ["changed", "previous", "stable", "corrected", "ended", "new", "trap", "unknown"]


def key(msgs):
    return hashlib.sha256(json.dumps(msgs, sort_keys=True).encode()).hexdigest()


def calls(run_dir: Path, design: str) -> dict:
    """Model calls for a design from the proxy's log (results/ep07/calls/<port>.calls.jsonl), within its run's times."""
    port_design = {"none": None, "transcript": "baseline"}.get(design, design)
    f = run_dir.parent / "calls" / f"{port_design}.calls.jsonl"
    times = run_dir / design / "times.json"
    if port_design is None or not f.exists() or not times.exists():
        return {}
    t = json.loads(times.read_text())
    rows = [r for r in map(json.loads, f.read_text().splitlines()) if t["start"] <= r["t"] <= t["end"]]
    gen = [r for r in rows if r["path"] in ("/api/chat", "/api/generate", "/v1/chat/completions", "/v1/completions",
                                            "/v1/responses") and r["status"] is not None]
    gen = [r for r in gen if (r["written"] or 0) > 0 or r["error"] or (r["status"] or 0) >= 400]
    emb = [r for r in rows if "embed" in r["path"]]
    read = sum(r["read"] or 0 for r in gen)
    written = sum(r["written"] or 0 for r in gen)
    return {"model_calls": len(gen), "read": read, "written": written, "embed_calls": len(emb),
            "failed_calls": sum(1 for r in rows if r["error"] or (r["status"] or 0) >= 400),
            "single_stream_h": round((read / READ_TPS + written / WRITE_TPS) / 3600, 2),
            "overrides": dict(Counter(k for r in gen for k in (r.get("overrides") or {})))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", choices=["pilot", "full"], required=True)
    a = ap.parse_args()
    d = load(a.run)
    run_dir = RESULTS / a.run
    qs = {q["qid"]: q for q in d["questions"]}
    people = {p["pid"]: p for p in d["people"]}
    answers = {}
    if (run_dir / "answers.jsonl").exists():
        answers = {x["key"]: x for x in map(json.loads, (run_dir / "answers.jsonl").read_text().splitlines())}
    end = d["meta"]["sessions_per_person"] - 1
    S = {"designs": {}}
    for design in DESIGNS:
        ddir = run_dir / design
        if not ddir.exists():
            continue
        rows, aud, ingest = [], [], []
        for pdir in sorted(x for x in ddir.iterdir() if x.is_dir()):
            if (pdir / "context.jsonl").exists():
                for c in map(json.loads, (pdir / "context.jsonl").read_text().splitlines()):
                    q = qs[c["qid"]]
                    ans = answers.get(key(prompt(c["context"], q["text"])))
                    rows.append({"qid": q["qid"], "kind": q["kind"], "detail": q["detail"], "attr": q["attr"],
                                 "context_error": bool(c["error"]), "reply": ans["reply"] if ans else None,
                                 "class": score(q, ans["reply"], people[pdir.name]["never"]) if ans else None, "retrieve_s": c["s"]})
            if (pdir / "ingest.jsonl").exists():
                ingest += list(map(json.loads, (pdir / "ingest.jsonl").read_text().splitlines()))
            if (pdir / "store.json").exists() and design != "transcript":
                st = json.loads((pdir / "store.json").read_text())
                items = st["items"] or []
                apart = {}
                if design in ("cognee", "graphiti"):   # what the graph states (amendment 6)
                    items, apart = graph_statements(people[pdir.name], items)
                if design in ("built", "built_v2"):
                    items = [i for i in items if i.get("kind") != "rejected"]
                extra = {}
                if design in ("built", "built_v2"):   # target 1 judges the profile; notes are never shown
                    extra = {"false_fact_profile": audit(people[pdir.name], [i for i in items if i.get("kind") == "profile"],
                                                         end)["false_fact"],
                             "false_fact_notes": audit(people[pdir.name], [i for i in items if i.get("kind") == "note"],
                                                       end)["false_fact"]}
                aud.append(audit(people[pdir.name], items, end) | {"pid": pdir.name, "dump_error": bool(st["error"]),
                                                                   "apart": apart} | extra)
        by_kind = {k: dict(Counter(r["class"] for r in rows if r["kind"] == k)) for k in KINDS}
        trap_by_detail = defaultdict(Counter)
        for r in rows:
            if r["kind"] == "trap":
                trap_by_detail[r["detail"]][r["class"]] += 1
        tot = Counter()
        for x in aud:
            for k in ("items", "naming_a_fact", "current", "history", "outdated", "qualified", "false_fact",
                      "uncorrected", "current_facts", "current_facts_covered", "false_fact_profile", "false_fact_notes"):
                tot[k] += x.get(k, 0)
        S["designs"][design] = {
            "questions": len(rows), "answered": sum(r["class"] is not None for r in rows),
            "replies": dict(Counter(r["class"] for r in rows)), "by_kind": by_kind,
            "trap_by_detail": {k: dict(v) for k, v in trap_by_detail.items()},
            "changed_end": dict(Counter(r["class"] for r in rows if r["kind"] == "changed" and r["detail"] == "end")),
            "changed_next": dict(Counter(r["class"] for r in rows if r["kind"] == "changed" and r["detail"] == "next session")),
            "store": dict(tot), "store_per_person": aud,
            "sessions": len(ingest), "ingest_errors": sum(1 for x in ingest if x["error"]),
            "ingest_s_total": round(sum(x["s"] for x in ingest)), "context_errors": sum(r["context_error"] for r in rows),
            "cost": calls(run_dir, design),
        }
    (run_dir / "summary.json").write_text(json.dumps(S, indent=1, default=str))

    L = [f"# Episode 7 summary ({a.run})", "", "## Replies (all questions)", "",
         "| Design | right | stale | trap | both | declined | other | of |", "| :--- |" + " ---: |" * 7]
    for design, s in S["designs"].items():
        r = s["replies"]
        L.append(f"| {design} | " + " | ".join(str(r.get(c, 0)) for c in CLASSES) + f" | {s['questions']} |")
    L += ["", "## Right replies by question kind", "", "| Design | " + " | ".join(KINDS) + " |", "| :--- |" + " ---: |" * len(KINDS)]
    for design, s in S["designs"].items():
        L.append(f"| {design} | " + " | ".join(
            f"{s['by_kind'][k].get('right', 0)}/{sum(s['by_kind'][k].values())}" for k in KINDS) + " |")
    L += ["", "## What the memory holds (all people, at the end)", "",
          "| Design | items | naming a fact | current | history | outdated | qualified | false fact | uncorrected | current facts present |",
          "| :--- |" + " ---: |" * 9]
    for design, s in S["designs"].items():
        t = s["store"]
        if not t:
            continue
        L.append(f"| {design} | {t.get('items', 0)} | {t.get('naming_a_fact', 0)} | {t.get('current', 0)} | "
                 f"{t.get('history', 0)} | {t.get('outdated', 0)} | {t.get('qualified', 0)} | {t.get('false_fact', 0)} | "
                 f"{t.get('uncorrected', 0)} | {t.get('current_facts_covered', 0)}/{t.get('current_facts', 0)} |")
    split = [f"{d} {s['store'].get('false_fact_profile', 0)} in the profile, {s['store'].get('false_fact_notes', 0)} in notes"
             for d, s in S["designs"].items() if d in ("built", "built_v2") and s["store"]]
    if split:
        L += ["", "False facts of the built designs, by where they are kept (notes are never shown to the model): "
              + "; ".join(split) + "."]
    L += ["", "## Cost and failures", "",
          "| Design | sessions | ingest errors | model calls | tokens read | tokens written | embed calls | failed calls | single-stream h | wall s (shared) |",
          "| :--- |" + " ---: |" * 9]
    for design, s in S["designs"].items():
        c = s["cost"]
        L.append(f"| {design} | {s['sessions']} | {s['ingest_errors']} | {c.get('model_calls', 0)} | {c.get('read', 0):,} | "
                 f"{c.get('written', 0):,} | {c.get('embed_calls', 0)} | {c.get('failed_calls', 0)} | "
                 f"{c.get('single_stream_h', 0)} | {s['ingest_s_total']} |")
    (run_dir / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
