"""Episode 8: run the cases through the designs and models (PLAN §4, §6).

    uv run python -m scripts.ep08_run --out results/ep08/pilot --phases probe scored --models qwen gptoss [--only war_start]

Phases: probe (recall of past prices), scored, quiet, leak, whatif, placebo, rawleak. Every forecast is one line in
<out>/forecasts.jsonl (and a row in InfluxDB's `forecasts` table); every model call is a line in <out>/calls.jsonl.
A (case, design, model) already in forecasts.jsonl is skipped, so a run can be stopped and continued.

Designs per phase (PLAN §4):
- scored: stat methods; llm_numbers, llm_news, llm_revise, built;
- quiet: stat methods; llm_numbers, llm_revise and built with the day's whole news page;
- leak: llm_numbers named and masked, llm_revise named with the news;
- whatif, placebo: llm_numbers (no news: the baseline), llm_news, llm_revise, built;
- rawleak: llm_revise with a headline written after the move (Act 1's demonstration).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
from pathlib import Path

from ts import analogs, cases, db, designs, llm, score
from ts.data import ASSETS

ROOT = Path(__file__).resolve().parent.parent
STAT_METHODS = ["naive", "rw_drift", "ets", "arima", "garch", "chronos2", "timesfm25"]
PROBE_DATES = ["2023-03-31", "2023-09-29", "2024-03-28", "2024-09-30", "2025-03-31", "2025-06-30", "2025-09-30",
               "2025-12-31", "2026-02-27", "2026-03-31", "2026-06-30", "2026-09-30"]


def stat_choice() -> str:
    return json.loads((ROOT / "results/ep08/validation/stat.json").read_text())["stat"]


def stat_forecasts(cs: list[cases.Case], methods: list[str]) -> dict:
    """{(case id, method): {h: [p10, p50, p90]}} from the forecasters' environment."""
    tasks = []
    for c in cs:
        hist = db.history(c.asset, c.origin, 1001)
        tasks.append({"id": c.id, "values": [v for _, v in hist], "horizons": cases.H})
    out = {}
    for m in methods:
        p = subprocess.run(["uv", "run", "--project", str(ROOT / "ts/forecasters"), "python", str(ROOT / "ts/forecasters/run.py"),
                            "--method", m], input="\n".join(json.dumps(t) for t in tasks), capture_output=True, text=True,
                           cwd=ROOT, env={**__import__("os").environ, "BD8_THREADS": "6"})
        if p.returncode:
            raise RuntimeError(p.stderr[-600:])
        for line in p.stdout.splitlines():
            d = json.loads(line)
            out[(d["id"], m)] = d["q"]
    return out


def truth_for(c: cases.Case) -> dict:
    fut = db.after(c.asset, c.origin, max(cases.H))
    return {str(h): fut[h - 1][1] for h in cases.H if len(fut) >= h}


def done_keys(path: Path) -> set:
    if not path.exists():
        return set()
    return {(d["case"], d["design"], d["model"]) for d in map(json.loads, path.read_text().splitlines())}


def record(out: Path, c: cases.Case, design: str, model: str, q: dict | None, extra: dict) -> None:
    hist = db.history(c.asset, c.origin, 260)
    last = hist[-1][1]
    s1 = score.sigma1([v for _, v in hist])
    truth = truth_for(c) if c.kind in ("scored", "quiet", "leak", "rawleak", "whatif", "placebo") else {}
    rec = {"case": c.id, "kind": c.kind, "asset": c.asset, "origin": c.origin, "theme": c.theme, "design": design,
           "model": model, "q": q, "last": last, "s1": s1, "truth": truth,
           "scores": score.score(q, truth, last, s1) if q else {}, **extra}
    with (out / "forecasts.jsonl").open("a") as f:
        f.write(json.dumps(rec) + "\n")
    if q:
        lines = [db.line("forecasts", {"case": c.id, "design": design, "model": model, "asset": c.asset, "horizon": h},
                         {"p10": v[0], "p50": v[1], "p90": v[2], "origin": c.origin, "kind": c.kind,
                          "news_sources": json.dumps(extra.get("sources", []))[:2000]}, db.day(c.origin))
                 for h, v in q.items()]
        db.write(lines)


def asset_name(c: cases.Case) -> tuple[str, str]:
    if c.masked:
        return c.label or "Asset A", "prices rescaled so that the last close is 100"
    return ASSETS[c.asset]["name"], ASSETS[c.asset]["unit"]


def run_llm_design(out: Path, c: cases.Case, design: str, model: str, news: dict | None, stat_q: dict) -> None:
    hist = db.history(c.asset, c.origin, 260)
    name, unit = asset_name(c)
    meta = {"case": c.id, "design": design}
    calls = out / "calls.jsonl"
    if design == "built":
        if not news or not news["text"].strip():
            record(out, c, design, model, stat_q, {"reader": None, "how": "no news", "sources": []})
            return
        prompt = designs.reader_prompt(name, news["text"], "day 0" if c.masked else hist[-1][0])
        ans, rec = llm.chat(model, designs.READER_SYSTEM, prompt, llm.READER_SCHEMA,
                            calls, meta)
        how, chosen = "stat unchanged", []
        q = stat_q
        if isinstance(ans, dict) and ans.get("relevant") and ans.get("direction") in ("up", "down"):
            if not designs.quote_found(ans.get("quote", ""), news["text"]):
                how = "quote not found: stat unchanged"
            else:
                rets, chosen, how = analogs.lookup(c.asset, ans["kind"], ans["direction"], ans["severity"])
                if rets:
                    q = designs.combine(stat_q, hist[-1][1], rets)
                else:
                    how = "no analogs of this kind: stat unchanged"
        record(out, c, design, model, q, {"reader": ans, "how": how, "analogs": [a[6] for a in chosen],
                                          "sources": news["sources"], "error": rec["error"], "seconds": rec["s"]})
        return
    masked = c.masked or design == "llm_numbers_masked"
    prompt, scale = designs.forecast_prompt(
        name, unit, hist, masked=masked, bitcoin=c.asset == "btc",
        news=None if design.startswith("llm_numbers") else (news or {}).get("text", ""),
        stat_q=stat_q if design.startswith("llm_revise") else None)
    if c.masked and c.label:
        prompt = prompt.replace("Asset: Asset A (a traded asset;", f"Asset: {c.label} (")
    ans, rec = llm.chat(model, designs.FORECAST_SYSTEM, prompt, llm.quantile_schema(cases.H), calls, meta)
    q, crossed = designs.parse_forecast(ans, scale)
    record(out, c, design, model, q, {"crossed": crossed, "reason": (ans or {}).get("reason"), "error": rec["error"],
                                      "seconds": rec["s"], "prompt_hash": hashlib.sha1(prompt.encode()).hexdigest()[:12],
                                      "sources": (news or {}).get("sources", []), "news_chars": len((news or {}).get("text", ""))})


def probe(out: Path, models: list[str]) -> None:
    """Recall: each model is asked for closing prices it could only know from training (PLAN §2)."""
    schema = {"type": "object", "properties": {"price": {"type": "number"}}, "required": ["price"], "additionalProperties": False}
    path = out / "probe.jsonl"
    seen = set()
    if path.exists():
        seen = {(d["model"], d["asset"], d["date"]) for d in map(json.loads, path.read_text().splitlines())}
    for model in models:
        for asset, spec in ASSETS.items():
            for d in PROBE_DATES:
                if (model, asset, d) in seen:
                    continue
                actual = db.history(asset, d, 1)[-1]
                ans, rec = llm.chat(model, "Answer from memory with your best estimate. Answer with JSON only.",
                                    f"What was the closing price of {spec['name']} ({spec['unit']}) on {actual[0]}?",
                                    schema, out / "calls.jsonl", {"case": f"probe_{asset}_{d}", "design": "probe"})
                guess = ans.get("price") if isinstance(ans, dict) else None
                row = {"model": model, "asset": asset, "date": d, "obs_date": actual[0], "actual": actual[1], "guess": guess,
                       "abs_pct": (100 * abs(guess - actual[1]) / actual[1]) if isinstance(guess, (int, float)) else None,
                       "error": rec["error"]}
                with path.open("a") as f:
                    f.write(json.dumps(row) + "\n")
                print(f"probe {model} {asset} {d}: {guess} vs {actual[1]:.2f}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--phases", nargs="+", default=["scored"])
    ap.add_argument("--models", nargs="+", default=["qwen", "gptoss"])
    ap.add_argument("--only", nargs="*", help="case ids")
    ap.add_argument("--quiet-per-series", type=int, default=10)
    ap.add_argument("--offline-gdelt", action="store_true",
                    help="read GDELT only from the cache; a case whose headlines aren't cached is skipped for a later pass")
    ap.add_argument("--designs", nargs="*", help="only these LLM designs (the stat forecasts are always recorded)")
    a = ap.parse_args()
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    from ts import news as _news
    _news.OFFLINE[0] = a.offline_gdelt
    if "probe" in a.phases:
        probe(out, a.models)
    plan: list[tuple[cases.Case, list[str]]] = []
    if "scored" in a.phases:
        plan += [(c, ["llm_numbers", "llm_news", "llm_revise", "built"]) for c in cases.SCORED]
    if "quiet" in a.phases:
        plan += [(c, ["llm_numbers", "llm_revise", "built"]) for c in cases.quiet_cases(cases.SCORED, a.quiet_per_series)]
    if "leak" in a.phases:
        plan += [(c, ["llm_numbers", "llm_numbers_masked", "llm_revise"]) for c in cases.LEAK]
    if "whatif" in a.phases:
        plan += [(c, ["llm_numbers", "llm_news", "llm_revise", "built"]) for c in cases.WHATIFS]
    if "placebo" in a.phases:
        plan += [(c, ["llm_numbers", "llm_news", "llm_revise", "built"]) for c in cases.PLACEBOS]
    if "rawleak" in a.phases:
        plan += [(c, ["llm_revise"]) for c in cases.RAWLEAK]
    if a.only:
        plan = [(c, ds) for c, ds in plan if c.id in a.only]
    if a.designs:
        plan = [(c, [d for d in ds if d in a.designs]) for c, ds in plan]
    if not plan:
        return
    sel = stat_choice()
    stats = stat_forecasts([c for c, _ in plan], STAT_METHODS)
    done = done_keys(out / "forecasts.jsonl")
    for c, _ in plan:  # the statistical forecasts, once per case
        for m in STAT_METHODS:
            if (c.id, f"stat:{m}", "-") not in done:
                record(out, c, f"stat:{m}", "-", stats[(c.id, m)], {"chosen": m == sel})
    for c, ds in plan:
        if all((c.id, d, m) in done for d in ds for m in a.models):
            continue
        try:
            news = cases.news_for(c)
        except (LookupError, RuntimeError) as e:  # GDELT not cached (or failing): left for a later pass
            print(f"{dt.datetime.now():%H:%M} {c.id} skipped: {e}", flush=True)
            continue
        (out / "news").mkdir(exist_ok=True)
        (out / "news" / f"{c.id}.json").write_text(json.dumps(news, indent=1))
        for model in a.models:
            for d in ds:
                if (c.id, d, model) in done:
                    continue
                run_llm_design(out, c, d, model, news, stats[(c.id, sel)])
                print(f"{dt.datetime.now():%H:%M} {c.id} {d} {model}", flush=True)


if __name__ == "__main__":
    main()
