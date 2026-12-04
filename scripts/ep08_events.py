"""Episode 8: candidate events for the scored set (PLAN §2).

For each series, the largest one-day moves of 2026, each with the news that was published before the move's session:
Wikipedia's daily news pages from the previous close's day to the move's day, as they stood at 06:00 UTC on the move's
day. The selection itself (which moves have findable pre-move news, and which items are about the event) is made by hand
from this listing and written to ts/events.py with the item ids, so it can be reviewed.

    uv run python -m scripts.ep08_events --top 8 > results/ep08/event_candidates.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import math

from ts import db, news
from ts.data import ASSETS

KEYWORDS = {
    "brent": r"oil|crude|opec|hormuz|iran|tanker|refiner|pipeline|saudi|russia|sanction|storm|freeze|ceasefire|strait|shipping",
    "wti": r"oil|crude|opec|hormuz|iran|tanker|refiner|pipeline|saudi|russia|sanction|storm|freeze|ceasefire|strait|shipping",
    "gold": r"gold|central bank|federal reserve|interest rate|inflation|dollar|tariff|war|china|reserve",
    "btc": r"bitcoin|crypto|stablecoin|exchange|sec\b|etf|federal reserve|tariff|strategy|mt\. gox",
    "aapl": r"apple|iphone|mac|tariff|china|antitrust|smartphone|federal reserve",
    "nvda": r"nvidia|chip|semiconductor|ai\b|artificial intelligence|export|china|tariff|federal reserve",
}


def moves(asset: str, start: str = "2026-01-01", end: str = "2026-11-30") -> list[dict]:
    rows = db.history(asset, end)
    out = []
    for (d0, v0), (d1, v1) in zip(rows, rows[1:]):
        if start <= d1 <= end:
            out.append({"asset": asset, "origin": d0, "date": d1, "close0": v0, "close1": v1,
                        "ret": math.log(v1 / v0)})
    return out


def window(origin: str, date: str) -> list[dict]:
    """The news pages from the origin's day to the move's day, as they stood at 06:00 UTC on the move's day."""
    d0, d1 = dt.date.fromisoformat(origin), dt.date.fromisoformat(date)
    cut = f"{date}T06:00:00Z"
    return [news.day_news(d0 + dt.timedelta(days=i), cut) for i in range((d1 - d0).days + 1)]


def main() -> None:
    import re
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--assets", nargs="*", default=list(ASSETS))
    a = ap.parse_args()
    print("# Episode 8: candidate events (largest one-day moves of 2026)\n")
    print("News: Wikipedia's daily news pages from the previous close's day to the move's day, as of 06:00 UTC on the "
          "move's day. Items shown: those matching the series' keywords (all items go to the reviewer's check).\n")
    for asset in a.assets:
        ms = sorted(moves(asset), key=lambda m: -abs(m["ret"]))[: a.top]
        print(f"## {asset} ({ASSETS[asset]['name']})\n")
        kw = re.compile(r"\b(" + KEYWORDS[asset] + r")", re.I)
        for m in ms:
            print(f"### {asset} {m['date']} ({100 * (math.exp(m['ret']) - 1):+.1f}%; {m['close0']:.2f} -> {m['close1']:.2f}; "
                  f"origin {m['origin']})\n")
            for dn in window(m["origin"], m["date"]):
                for i, it in enumerate(dn["items"]):
                    text = (it["topic"] + ": " if it["topic"] else "") + " ".join(it["lines"])
                    if kw.search(text):
                        print(f"- [{dn['date']}#{i}] {text[:400]}")
            print()


if __name__ == "__main__":
    main()
