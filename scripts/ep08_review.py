"""Episode 8: the texts a model will read, for review before the full run (PLAN §6).

    uv run python -m scripts.ep08_review [--online]

Writes results/ep08/review.md: per case, the news as the models get it, the lines the leak filter dropped, and the
sources; then the analog table as measured. Without --online, GDELT is not called (a case whose headlines aren't cached
yet says so).
"""
from __future__ import annotations

import sys
from pathlib import Path

from ts import analogs, cases, news

ROOT = Path(__file__).resolve().parent.parent


def section(c: cases.Case) -> list[str]:
    md = [f"### {c.id} ({c.kind}, {c.asset}, last close {c.origin})", "", f"*{c.theme}*", ""]
    try:
        n = cases.news_for(c)
    except (LookupError, RuntimeError) as e:
        return md + [f"(waiting: {e})", ""]
    md += ["```text", n["text"].strip() or "(no news)", "```", ""]
    if n.get("dropped"):
        md += [f"Dropped by the leak filter ({len(n['dropped'])}):", ""] + [f"- {d[:300]}" for d in n["dropped"]] + [""]
    if n.get("sources"):
        md += ["Sources: " + ", ".join(f"<{u}>" for u in n["sources"][:12]) + (" …" if len(n["sources"]) > 12 else ""), ""]
    return md


def main() -> None:
    news.OFFLINE[0] = "--online" not in sys.argv
    md = ["# Episode 8: the texts the models read (review before the full run)", "",
          "Each block is exactly what goes into the prompt as news (after the leak filter). Scored cases come from "
          "Wikipedia's daily pages as they stood at 06:00 UTC on the move's day plus GDELT headlines after the origin's "
          "close; what-ifs and placebos are fixed texts.", ""]
    for title, group in (("Scored (2026)", cases.SCORED), ("Act 1: the leaked headline", cases.RAWLEAK),
                         ("What-ifs", cases.WHATIFS), ("Placebos", cases.PLACEBOS), ("Leakage set", cases.LEAK)):
        md += [f"## {title}", ""]
        for c in group:
            md += section(c)
    md += ["## The analog table (measured from the database)", "", "```text", *analogs.check(), "```", ""]
    out = ROOT / "results/ep08/review.md"
    out.write_text("\n".join(md) + "\n")
    print(f"{out}: {sum(1 for l in md if l.startswith('(waiting'))} cases waiting for GDELT")


if __name__ == "__main__":
    main()
