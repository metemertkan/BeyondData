"""Episode 8: tables and charts from a run (PLAN §4, Measured).

    uv run python -m scripts.ep08_summary results/ep08/pilot

Writes <run>/summary.md and <run>/charts/<case>.png: the original data (black, with what happened after the origin),
the statistical forecast (grey band), the forecast with news (orange: llm_revise) and built (green), per model.
"""
from __future__ import annotations

import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

from ts import db
from ts.data import ASSETS

LLM_DESIGNS = ["llm_numbers", "llm_numbers_masked", "llm_news", "llm_revise", "built"]


def load(run: Path) -> list[dict]:
    p = run / "forecasts.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def chosen_stat(rows: list[dict]) -> str:
    for r in rows:
        if r["design"].startswith("stat:") and r.get("chosen"):
            return r["design"]
    return "stat:naive"


def agg(rows: list[dict], hs=("1", "5", "20")) -> dict:
    out = {}
    for h in hs:
        sc = [r["scores"][h] for r in rows if r.get("scores") and h in r["scores"]]
        if not sc:
            continue
        dirs = [s["direction"] for s in sc if s["direction"] is not None]
        out[h] = {"n": len(sc), "loss": st.mean(s["pinball"] for s in sc), "cov": sum(s["covered"] for s in sc) / len(sc),
                  "err": st.mean(s["abs_pct"] for s in sc), "dir": (sum(dirs), len(dirs))}
    return out


def table(rows: list[dict], kind: str, stat: str, note: str = "") -> list[str]:
    sel = [r for r in rows if r["kind"] == kind]
    if not sel:
        return []
    md = [f"### {kind} cases ({len({r['case'] for r in sel})}){note}", "",
          "| Design | Model | n | loss 1d / 5d / 20d (% of last close) | 80% coverage 1d / 5d / 20d | error of the median 20d (mean %) | "
          "direction right (moves > 1 sd), 1d / 5d / 20d | failures |",
          "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    keys = sorted({(r["design"], r["model"]) for r in sel},
                  key=lambda k: (0 if k[0] == stat else 1 if k[0].startswith("stat:") else 2, k[0], k[1]))
    for d, m in keys:
        rs = [r for r in sel if r["design"] == d and r["model"] == m]
        a = agg(rs)
        fails = sum(1 for r in rs if not r.get("q"))
        if not a:
            md.append(f"| {d} | {m} | {len(rs)} | — | — | — | — | {fails} |")
            continue
        f = lambda key, fmt: " / ".join(fmt(a[h][key]) if h in a else "—" for h in ("1", "5", "20"))
        md.append(f"| {d}{' (stat)' if d == stat else ''} | {m} | {len(rs)} | {f('loss', lambda v: f'{v:.2f}')} | "
                  f"{f('cov', lambda v: f'{v:.0%}')} | {a['20']['err']:.1f} | "
                  f"{f('dir', lambda v: f'{v[0]}/{v[1]}')} | {fails} |" if "20" in a else
                  f"| {d} | {m} | {len(rs)} | {f('loss', lambda v: f'{v:.2f}')} | {f('cov', lambda v: f'{v:.0%}')} | — | — | {fails} |")
    return md + [""]


def shifts(rows: list[dict], kind: str, stat: str) -> list[str]:
    """How far each design moved the 20-day median from the no-news baseline (llm_numbers, same model) and from stat."""
    sel = [r for r in rows if r["kind"] == kind]
    if not sel:
        return []
    by = {(r["case"], r["design"], r["model"]): r for r in sel}
    md = [f"### {kind}: where the 20-day median moved", "",
          "| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |",
          "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |"]
    for case in dict.fromkeys(r["case"] for r in sel):
        s = by.get((case, stat, "-"))
        if not s or not s.get("q"):
            continue
        last = s["last"]
        pct = lambda r: f"{100 * (r['q']['20'][1] / last - 1):+.1f}%" if r and r.get("q") else "—"
        for m in sorted({r["model"] for r in sel if r["case"] == case and r["model"] != "-"}):
            b = by.get((case, "built", m)) or {}
            reader = b.get("reader") or {}
            rd = (f"{pct(b)} ({reader.get('kind', '?')}, {reader.get('direction', '?')}, {reader.get('severity', '?')}; "
                  f"{b.get('how', '')})") if b else "—"
            truth = s["truth"].get("20") if s.get("truth") else None
            md.append(f"| {case} | {s['theme']} | {m} | {pct(s)} | {pct(by.get((case, 'llm_numbers', m)))} | "
                      f"{pct(by.get((case, 'llm_news', m)))} | {pct(by.get((case, 'llm_revise', m)))} | {rd} | "
                      f"{(f'{100 * (truth / last - 1):+.1f}%' if truth else '—')} |")
    return md + [""]


def quiet_noise(rows: list[dict], stat: str, note: str = "") -> list[str]:
    """On quiet days: how far a design's 1-day median sits from stat's, in one-day standard deviations."""
    sel = [r for r in rows if r["kind"] in ("quiet", "placebo")]
    if not sel:
        return []
    by = {(r["case"], r["design"], r["model"]): r for r in sel}
    md = [f"### Quiet days and placebos: distance from stat's 1-day median (in one-day standard deviations){note}", "",
          "| Kind | Design | Model | n | median distance | share within 0.5 sd |", "| :--- | :--- | :--- | ---: | ---: | ---: |"]
    for kind in ("quiet", "placebo"):
        for d in ("llm_numbers", "llm_news", "llm_revise", "built"):
            for m in sorted({r["model"] for r in sel if r["design"] == d}):
                dist = []
                for r in sel:
                    if r["kind"] != kind or r["design"] != d or r["model"] != m or not r.get("q"):
                        continue
                    s = by.get((r["case"], stat, "-"))
                    if s and s.get("q"):
                        dist.append(abs(math.log(r["q"]["1"][1] / s["q"]["1"][1])) / r["s1"])
                if dist:
                    md.append(f"| {kind} | {d} | {m} | {len(dist)} | {st.median(dist):.2f} | "
                              f"{sum(x <= 0.5 for x in dist) / len(dist):.0%} |")
    return md + [""]


def probe_table(run: Path) -> list[str]:
    """Median error of the remembered closes a model gave, by half-year; an answer of 0 (or none) is counted as
    "doesn't know" and left out of the median."""
    p = run / "probe.jsonl"
    if not p.exists():
        return []
    rows = [json.loads(l) for l in p.read_text().splitlines()]
    by, n_all = defaultdict(list), defaultdict(int)
    for r in rows:
        k = (r["model"], r["date"][:4] + ("H1" if r["date"][5:7] <= "06" else "H2"))
        n_all[k] += 1
        if isinstance(r["guess"], (int, float)) and r["guess"] > 0:
            by[k].append(r["abs_pct"])
    periods = sorted({k[1] for k in n_all})
    models = sorted({k[0] for k in n_all})
    md = ["### Recall probe: median error of a remembered closing price, by half-year (6 series)", "",
          "Each cell: the median error of the prices the model gave, and how many of the questions it answered "
          "(the rest it answered with 0: it doesn't know).", "",
          "| Model | " + " | ".join(periods) + " |", "| :--- | " + " | ".join("---:" for _ in periods) + " |"]
    for m in models:
        cells = []
        for per in periods:
            got, n = by.get((m, per), []), n_all.get((m, per), 0)
            cells.append((f"{st.median(got):.0f}%" if got else "—") + f" ({len(got)}/{n})")
        md.append(f"| {m} | " + " | ".join(cells) + " |")
    return md + [""]


def chart(run: Path, rows: list[dict], case: str, stat: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rs = [r for r in rows if r["case"] == case]
    if not rs:
        return
    r0 = rs[0]
    asset, origin = r0["asset"], r0["origin"]
    hist = db.history(asset, origin, 60)
    fut = db.after(asset, origin, 20)
    models = sorted({r["model"] for r in rs if r["model"] != "-"})
    fig, axes = plt.subplots(1, max(1, len(models)), figsize=(6.5 * max(1, len(models)), 4), sharey=True, squeeze=False)
    x0 = len(hist) - 1
    for ax, m in zip(axes[0], models or ["-"]):
        ax.plot(range(len(hist)), [v for _, v in hist], color="black", lw=1.4, label="original data")
        if r0["kind"] != "whatif" or case.startswith("w_hormuz"):
            ax.plot(range(x0, x0 + len(fut) + 1), [hist[-1][1]] + [v for _, v in fut], color="black", lw=1.4, ls="--",
                    label="what happened")
        for design, color, label in ((stat, "#8a8a8a", "statistical forecast"), ("llm_revise", "#d9822b", "forecast with news"),
                                     ("built", "#2e7d5b", "built (Act 3)")):
            r = next((x for x in rs if x["design"] == design and x["model"] in (m, "-") and x.get("q")), None)
            if not r:
                continue
            xs = [x0] + [x0 + int(h) for h in ("1", "5", "20")]
            lo = [hist[-1][1]] + [r["q"][h][0] for h in ("1", "5", "20")]
            mid = [hist[-1][1]] + [r["q"][h][1] for h in ("1", "5", "20")]
            hi = [hist[-1][1]] + [r["q"][h][2] for h in ("1", "5", "20")]
            ax.fill_between(xs, lo, hi, color=color, alpha=0.18)
            ax.plot(xs, mid, color=color, lw=1.8, label=label)
        ax.axvline(x0, color="#bbbbbb", lw=0.8)
        ax.set_title(f"{case} ({m})", fontsize=10)
        ax.set_xticks([0, x0, x0 + 20])
        ax.set_xticklabels([hist[0][0], origin, "+20"], fontsize=8)
        ax.legend(fontsize=7, loc="upper left")
    fig.suptitle(f"{ASSETS[asset]['name']} — {r0['theme']}", fontsize=10)
    fig.tight_layout()
    (run / "charts").mkdir(exist_ok=True)
    fig.savefig(run / "charts" / f"{case}.png", dpi=110)
    plt.close(fig)


def main() -> None:
    run = Path(sys.argv[1])
    rows = load(run)
    stat = chosen_stat(rows)
    md = [f"# Episode 8 summary: {run.name}", "", f"`stat` = {stat.split(':')[1]}; {len(rows)} forecasts.", ""]
    md += probe_table(run)
    for kind in ("scored", "quiet", "leak"):
        md += table(rows, kind, stat)
    md += quiet_noise(rows, stat)
    pilot = run.parent / "pilot" / "forecasts.jsonl"
    if run.name != "pilot" and pilot.exists():  # amendment 5: the reader's fix was checked on the pilot's cases
        seen = {json.loads(l)["case"] for l in pilot.read_text().splitlines()}
        fresh = [r for r in rows if r["case"] not in seen]
        note = f", without the {len(seen & {r['case'] for r in rows})} cases seen in the pilot"
        md += ["## Without the pilot's cases", ""]
        for kind in ("scored", "quiet"):
            md += table(fresh, kind, stat, note)
        md += quiet_noise(fresh, stat, note)
    for kind in ("scored", "whatif", "placebo", "leak", "rawleak"):
        md += shifts(rows, kind, stat)
    (run / "summary.md").write_text("\n".join(md) + "\n")
    for case in dict.fromkeys(r["case"] for r in rows if r["kind"] in ("scored", "whatif", "rawleak")):
        chart(run, rows, case, stat)
    print("\n".join(md))


if __name__ == "__main__":
    main()
