"""Episode 8: pick "the statistical forecast" on validation data (2023-2025; no LLM, nothing from 2026), PLAN §3.

50 random origins per series (seed 8), every statistical method and time-series foundation model, scored at 1, 5 and
20 observations ahead. The rule, fixed before any 2026 result: the method with the lowest mean quantile loss over all
cases (each series weighted the same) is `stat`. TimesFM 3.0 is shown but not eligible (it may have seen the data).

    uv run python -m scripts.ep08_validate
"""
from __future__ import annotations

import json
import random
import statistics
import subprocess
from pathlib import Path

from ts import db, score
from ts.data import ASSETS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "ep08" / "validation"
METHODS = ["naive", "rw_drift", "ets", "arima", "garch", "chronos2", "timesfm25", "timesfm3"]
ELIGIBLE = METHODS[:-1]
H = [1, 5, 20]


def run_method(method: str, tasks: list[dict]) -> dict:
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "ts" / "forecasters"), "python",
                        str(ROOT / "ts" / "forecasters" / "run.py"), "--method", method],
                       input="\n".join(json.dumps({k: t[k] for k in ("id", "values", "horizons")}) for t in tasks),
                       capture_output=True, text=True, cwd=ROOT, env={**__import__("os").environ, "BD8_THREADS": "6"})
    if p.returncode != 0:
        raise RuntimeError(f"{method}: {p.stderr[-800:]}")
    return {d["id"]: d for d in map(json.loads, p.stdout.splitlines())}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(8)
    tasks = []
    for asset in ASSETS:
        rows = db.history(asset, "2026-01-31")
        idx = [i for i, (d, _) in enumerate(rows) if "2023-01-01" <= d <= "2025-12-31" and i + 20 < len(rows) and i >= 1000]
        for i in sorted(rng.sample(idx, 50)):
            hist = [v for _, v in rows[max(0, i - 1000): i + 1]]
            tasks.append({"id": f"{asset}:{rows[i][0]}", "asset": asset, "values": hist, "horizons": H,
                          "truth": {str(h): rows[i + h][1] for h in H}, "last": hist[-1], "s1": score.sigma1(hist)})
    results = {}
    for m in METHODS:
        out = run_method(m, tasks)
        results[m] = out
        print(m, len(out), "forecasts", flush=True)
    lines, table = [], {}
    for t in tasks:
        for m in METHODS:
            s = score.score(results[m][t["id"]]["q"], t["truth"], t["last"], t["s1"])
            lines.append({"id": t["id"], "asset": t["asset"], "method": m, "q": results[m][t["id"]]["q"], "scores": s})
            for h, v in s.items():
                table.setdefault((m, t["asset"]), []).append(v)
    (OUT / "scores.jsonl").write_text("\n".join(json.dumps(l) for l in lines) + "\n")
    md = ["# Episode 8 validation: which forecast is `stat`", "",
          "50 random origins per series in 2023-2025 (seed 8), horizons 1, 5 and 20 observations. Quantile loss in % of "
          "the origin's close (mean over p10/p50/p90 and the three horizons); coverage of the 80% interval; median's "
          "absolute error in %.", "",
          "| Method | mean quantile loss (series weighted equally) | 80% coverage | median abs. error % | per series (loss) |",
          "| :--- | ---: | ---: | ---: | :--- |"]
    ranking = []
    for m in METHODS:
        per = {a: statistics.mean(x["pinball"] for x in table[(m, a)]) for a in ASSETS}
        allv = [x for a in ASSETS for x in table[(m, a)]]
        loss = statistics.mean(per.values())
        cov = sum(x["covered"] for x in allv) / len(allv)
        err = statistics.mean(x["abs_pct"] for x in allv)
        ranking.append((loss, m))
        md.append(f"| {m}{'' if m in ELIGIBLE else ' (exploratory, not eligible)'} | {loss:.3f} | {cov:.1%} | {err:.2f} | "
                  + ", ".join(f"{a} {v:.3f}" for a, v in per.items()) + " |")
    best = min((l, m) for l, m in ranking if m in ELIGIBLE)
    md += ["", f"**`stat` = {best[1]}** (lowest mean quantile loss among the eligible methods: {best[0]:.3f})."]
    (OUT / "summary.md").write_text("\n".join(md) + "\n")
    (OUT / "stat.json").write_text(json.dumps({"stat": best[1], "loss": best[0]}))
    print("\n".join(md))


if __name__ == "__main__":
    main()
