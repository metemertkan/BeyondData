"""Episode 8: the four targets fixed before any result (PLAN §4), checked on a run, for every design.

    uv run python -m scripts.ep08_targets results/ep08/full

1. Point-in-time: every Wikipedia revision and GDELT headline a case read was stamped before its cutoff, every
   forecast's last close is the origin's close, and the leak filter drops nothing more from any stored text.
   (The hand check of every scored text is results/ep08/review.md.)
2. Doesn't chase noise: on quiet days, the 1-day median within 0.5 one-day sd of stat's in >= 95% of origins, and the
   mean quantile loss within 2% of stat's at every horizon.
3. Helps when the news matters: on scored events, a lower quantile loss than stat's in >= 2/3 of events at 5 and at 20
   days, and the 80% interval covering what happened in >= 70% of events at 20 days.
4. Placebos: every placebo's 1-day median within 0.5 one-day sd of stat's.

Writes <run>/targets.md.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import statistics as st
import sys
from pathlib import Path

from scripts.ep08_summary import chosen_stat, load
from ts import cases, db, news


def _t(s: str) -> dt.datetime:
    """An ISO UTC time ('2026-03-02T06:00:00Z') or a GDELT seendate ('20260302T054500Z')."""
    if "-" not in s[:8]:
        return dt.datetime.strptime(s, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc)
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def point_in_time(rows: list[dict], run: Path) -> list[str]:
    news.OFFLINE[0] = True
    late, outside, revs, heads, used, problems = [], [], 0, 0, 0, []
    by_case = {c.id: c for c in cases.SCORED + cases.LEAK + cases.PLACEBOS + cases.quiet_cases(cases.SCORED)}
    for cid in sorted({r["case"] for r in rows}):
        c = by_case.get(cid)
        if c is None or c.text is not None or c.extra.get("raw"):
            continue  # what-ifs and placebos with fixed text read no dated source; the raw headline is a leak on purpose
        days, cut = cases.window_days(c.asset, c.origin)
        for d in days:
            rev = news.revision_as_of(news.portal_title(d), cut)
            if rev:
                revs += 1
                if _t(rev["saved"]) >= _t(cut):
                    late.append(f"{cid}: revision {rev['revid']} saved {rev['saved']} >= {cut}")
        if c.gdelt:
            start, end = cases.gdelt_window(c.asset, c.origin)
            for h in news.gdelt(c.gdelt, start, end, 40):
                heads += 1
                if not (_t(start) <= _t(h["seen"]) < _t(end)):
                    outside.append(f"{cid}: GDELT returned a headline seen {h['seen']}, outside {start}..{end}")
            # what reached the prompt: every headline line carries its seen time
            f = run / "news" / f"{cid}.json"
            for line in (json.loads(f.read_text())["text"].splitlines() if f.exists() else []):
                m = re.match(r"- (\d{4}-\d\d-\d\d) (\d\d:\d\d) UTC, ", line)
                if m:
                    used += 1
                    if not (_t(start) <= _t(f"{m[1]}T{m[2]}:00Z") < _t(end)):
                        late.append(f"{cid}: a headline seen {m[1]} {m[2]} UTC is in the prompt (window {start}..{end})")
    closes, origin_close = 0, {}
    for r in rows:
        if r["design"].endswith("_masked") or r.get("last") is None:
            continue
        key = (r["asset"], r["origin"])
        if key not in origin_close:
            origin_close[key] = db.history(*key, 1)
        hist = origin_close[key]
        closes += 1
        if not hist or hist[-1][0][:10] != r["origin"] or abs(hist[-1][1] - r["last"]) > 1e-9:
            problems.append(f"{r['case']} {r['design']} {r['model']}: last close {r['last']} vs {hist[-1] if hist else None}")
    refilter = 0
    for f in sorted((run / "news").glob("*.json")):
        n = json.loads(f.read_text())
        if n.get("raw") or not n.get("text"):
            continue
        asset = by_case[f.stem].asset if f.stem in by_case else None
        # one line is one item or one headline, as the filter saw them (a block of headlines is not one sentence)
        lines = [re.sub(r"^- \d{4}-\d\d-\d\d \d\d:\d\d UTC, [^:]+: ", "", l) for l in n["text"].splitlines()]
        cut = [d for l in lines for d in news.leak_filter(l, asset)[1]] if asset else []
        if cut:
            refilter += 1
            problems.append(f"{f.stem}: the leak filter would still drop {cut[:2]}")
    ok = not late and not problems
    md = ["### 1. Point-in-time", "",
          f"- Wikipedia revisions read: {revs}, all saved before their cutoff: **{'yes' if not [l for l in late if 'revision' in l] else 'no'}**.",
          f"- GDELT headlines returned: {heads}; first seen outside their window: {len(outside)} (GDELT answers up to its "
          "next 15-minute slot; dropped in code since amendment 11).",
          f"- GDELT headlines in the prompts: {used}, all first seen inside their window: **{'yes' if not [l for l in late if 'headline' in l] else 'no'}**.",
          f"- Forecasts whose last close is the origin's close in the database: {closes - len([p for p in problems if 'last close' in p])} of {closes}.",
          f"- Stored news texts the leak filter would cut further: {refilter}.",
          "- The hand check of every scored text: results/ep08/review.md.",
          f"- **Target 1: {'met' if ok else 'NOT met'}.**", ""]
    return md + [f"  - {x}" for x in (late + problems)[:20]] + ([""] if late or problems else [])


def _dist(r: dict, s: dict) -> float:
    return abs(math.log(r["q"]["1"][1] / s["q"]["1"][1])) / r["s1"]


def targets(rows: list[dict], stat: str) -> list[str]:
    st_by = {r["case"]: r for r in rows if r["design"] == stat}
    keys = sorted({(r["design"], r["model"]) for r in rows if not r["design"].startswith("stat:")} |
                  {(d, "-") for d in {r["design"] for r in rows if r["design"].startswith("stat:") and r["design"] != stat}})
    md = ["### 2–4. Per design", "",
          "| Design | Model | 2. quiet: within 0.5 sd (≥95%) | 2. quiet: loss vs stat 1d / 5d / 20d (≤ +2%) | "
          "3. scored: beats stat 5d / 20d (≥ 2/3) | 3. scored: 20d coverage (≥ 70%) | 4. placebos within 0.5 sd (all) | met |",
          "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |"]
    for d, m in keys:
        sel = [r for r in rows if r["design"] == d and r["model"] == m and r.get("q")]
        res, cells = [], []
        # 2. quiet days
        q = [r for r in sel if r["kind"] == "quiet" and r["case"] in st_by]
        if q:
            share = sum(_dist(r, st_by[r["case"]]) <= 0.5 for r in q) / len(q)
            ratios = []
            for h in ("1", "5", "20"):
                a = [r["scores"][h]["pinball"] for r in q if h in r.get("scores", {})]
                b = [st_by[r["case"]]["scores"][h]["pinball"] for r in q if h in r.get("scores", {})]
                ratios.append(st.mean(a) / st.mean(b) - 1 if a else float("nan"))
            res.append(share >= 0.95 and all(x <= 0.02 for x in ratios))
            cells += [f"{share:.0%} ({len(q)})", " / ".join(f"{x:+.0%}" for x in ratios)]
        else:
            cells += ["—", "—"]
        # 3. scored events
        sc = [r for r in sel if r["kind"] == "scored" and r["case"] in st_by]
        if sc:
            wins = []
            for h in ("5", "20"):
                pairs = [(r["scores"][h]["pinball"], st_by[r["case"]]["scores"][h]["pinball"])
                         for r in sc if h in r.get("scores", {})]
                wins.append((sum(a < b for a, b in pairs), len(pairs)))
            cov = [r["scores"]["20"]["covered"] for r in sc if "20" in r.get("scores", {})]
            res.append(all(w >= 2 / 3 * n for w, n in wins) and sum(cov) >= 0.7 * len(cov))
            cells += [" / ".join(f"{w}/{n}" for w, n in wins), f"{sum(cov)}/{len(cov)} ({sum(cov) / len(cov):.0%})"]
        else:
            cells += ["—", "—"]
        # 4. placebos
        p = [r for r in sel if r["kind"] == "placebo" and r["case"] in st_by]
        if p:
            inside = sum(_dist(r, st_by[r["case"]]) <= 0.5 for r in p)
            res.append(inside == len(p))
            cells.append(f"{inside}/{len(p)}")
        else:
            cells.append("—")
        met = "all three" if res and all(res) and len(res) == 3 else f"{sum(res)} of {len(res)}" if res else "—"
        md.append(f"| {d} | {m} | " + " | ".join(cells) + f" | {met} |")
    return md + ["", "Targets 2–4 count only the parts a design ran (the quiet days ran llm_numbers, llm_revise and "
                 "built; the scored events and placebos ran all of them).", ""]


def main() -> None:
    run = Path(sys.argv[1] if len(sys.argv) > 1 else "results/ep08/full")
    rows = load(run)
    stat = chosen_stat(rows)
    md = [f"# Episode 8 targets: {run.name}", "", f"`stat` = {stat.split(':')[1]}; {len(rows)} forecasts.", ""]
    md += point_in_time(rows, run)
    md += targets(rows, stat)
    (run / "targets.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
