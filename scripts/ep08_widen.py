"""Episode 8, exploratory (after the full run, not a pre-registered design): `built`, widened but not shifted.

    uv run python -m scripts.ep08_widen results/ep08/full

`built` shifts stat's median by the analogs' median move and widens each side by their spread. This variant keeps the
widening and drops the shift: the reader says *that* something happened, and history says how unsure to be, not which
way. No model call: built's stored quantiles times stat's median over built's median (combine() works in log space, so
the band's shape is unchanged). Scored and checked against the same targets. Writes <run>/widen.md.
"""
from __future__ import annotations

import statistics as st
import sys
from pathlib import Path

from scripts.ep08_summary import chosen_stat, load
from ts.score import score


def widened(rows: list[dict], stat: str) -> list[dict]:
    st_by = {r["case"]: r for r in rows if r["design"] == stat}
    out = []
    for r in rows:
        if r["design"] != "built" or not r.get("q") or r["case"] not in st_by:
            continue
        s = st_by[r["case"]]
        q = {h: [x * s["q"][h][1] / v[1] for x in v] for h, v in r["q"].items()}
        out.append({**r, "design": "built_widen", "q": q,
                    "scores": score({int(h): v for h, v in q.items()}, r["truth"], r["last"], r["s1"])})
    return out


def main() -> None:
    run = Path(sys.argv[1] if len(sys.argv) > 1 else "results/ep08/full")
    rows = load(run)
    stat = chosen_stat(rows)
    st_by = {r["case"]: r for r in rows if r["design"] == stat}
    rows_w = widened(rows, stat)
    md = ["# Episode 8, exploratory: built, widened but not shifted", "",
          "Not a pre-registered design: added after reading the full run. Same reader answers, same analogs, the median "
          "left on stat's.", "",
          "| Design | Model | scored: loss 1d / 5d / 20d | scored: 80% coverage 1d / 5d / 20d | scored: beats stat 5d / 20d | "
          "quiet: loss vs stat 1d / 5d / 20d | quiet: 80% coverage 1d / 5d / 20d |",
          "| :--- | :--- | ---: | ---: | ---: | ---: | ---: |"]
    for d in (stat, "built", "built_widen"):
        for m in (("-",) if d == stat else ("qwen", "gptoss")):
            src = rows_w if d == "built_widen" else rows
            sel = [r for r in src if r["design"] == d and r["model"] == m and r.get("scores")]
            cells = []
            for kind in ("scored", "quiet"):
                k = [r for r in sel if r["kind"] == kind]
                loss = [st.mean(r["scores"][h]["pinball"] for r in k if h in r["scores"]) for h in ("1", "5", "20")]
                cov = [sum(r["scores"][h]["covered"] for r in k if h in r["scores"]) /
                       max(1, sum(h in r["scores"] for r in k)) for h in ("1", "5", "20")]
                if kind == "scored":
                    wins = []
                    for h in ("5", "20"):
                        pairs = [(r["scores"][h]["pinball"], st_by[r["case"]]["scores"][h]["pinball"]) for r in k
                                 if h in r["scores"]]
                        wins.append(f"{sum(a < b for a, b in pairs)}/{len(pairs)}")
                    cells += [" / ".join(f"{x:.2f}" for x in loss), " / ".join(f"{x:.0%}" for x in cov),
                              " / ".join(wins) if d != stat else "—"]
                else:
                    base = [st.mean(st_by[r["case"]]["scores"][h]["pinball"] for r in k if h in r["scores"])
                            for h in ("1", "5", "20")]
                    cells += [" / ".join(f"{a / b - 1:+.0%}" for a, b in zip(loss, base)),
                              " / ".join(f"{x:.0%}" for x in cov)]
            md.append(f"| {d} | {m} | " + " | ".join(cells) + " |")
    md.append("")
    (run / "widen.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
