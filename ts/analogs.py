"""Episode 8: what similar past events did, measured from the same database (Act 3, PLAN §4 step 4).

Fixed before any 2026 result, from events up to 2024. Each analog is a series, the last close before the news
(`origin`), the event's kind, direction and severity (the same lists the reader uses), and a note. Its moves are
measured, not written down: log(close h observations after the origin / close at the origin), for h = 1, 5, 20.
`check()` flags an analog whose first day moved less than half a one-day standard deviation: a wrong date or a
non-event, to review by hand.

Asset classes: oil (Brent and WTI are measured on Brent; WTI for US weather events), gold, btc, stock (Apple and Nvidia
take the moves of any stock's analog, in percent).
"""
from __future__ import annotations

import math

from ts import db, score

CLASS = {"brent": "oil", "wti": "oil", "gold": "gold", "btc": "btc", "aapl": "stock", "nvda": "stock"}

# (class, series, origin, kind, direction, severity, note)
ANALOGS = [
    # oil: supply disruption (and cuts)
    ("oil", "brent", "1990-08-01", "supply disruption", "up", "extreme", "Iraq invades Kuwait (2 Aug 1990)"),
    ("oil", "brent", "2019-09-13", "supply disruption", "up", "major", "Abqaiq and Khurais attacked (Sat 14 Sep 2019)"),
    ("oil", "brent", "2022-02-23", "supply disruption", "up", "major", "Russia invades Ukraine (24 Feb 2022)"),
    ("oil", "brent", "2023-03-31", "supply disruption", "up", "major", "OPEC+ surprise output cut (Sun 2 Apr 2023)"),
    ("oil", "brent", "2019-06-12", "supply disruption", "up", "minor", "tankers attacked in the Gulf of Oman (13 Jun 2019)"),
    ("oil", "brent", "2020-01-02", "supply disruption", "up", "minor", "US kills Qasem Soleimani (3 Jan 2020)"),
    ("oil", "brent", "2024-01-11", "supply disruption", "up", "minor", "US and UK strike the Houthis (night of 11 Jan 2024)"),
    ("oil", "brent", "2024-04-12", "supply disruption", "up", "minor", "Iran's drone and missile attack on Israel (Sat 13 Apr 2024)"),
    # oil: supply restored / de-escalation / more supply
    ("oil", "brent", "1991-01-16", "supply restored", "down", "extreme", "Desert Storm begins (night of 16 Jan 1991)"),
    ("oil", "brent", "2020-03-06", "supply restored", "down", "extreme", "OPEC+ talks collapse, Saudi price war (Sat 7 Mar 2020)"),
    ("oil", "brent", "2022-03-08", "supply restored", "down", "major", "UAE backs higher OPEC output (9 Mar 2022)"),
    # oil: weather
    ("oil", "wti", "2021-02-12", "weather outage", "up", "major", "Winter Storm Uri freezes Texas wells (13-17 Feb 2021)"),
    ("oil", "wti", "2024-01-12", "weather outage", "up", "minor", "Arctic blast cuts Bakken output (13-16 Jan 2024)"),
    ("oil", "wti", "2005-08-26", "weather outage", "up", "major", "Hurricane Katrina shuts Gulf of Mexico output (29 Aug 2005)"),
    ("oil", "wti", "2017-08-25", "weather outage", "down", "major", "Hurricane Harvey shuts Gulf Coast refineries (25-29 Aug 2017)"),
    # oil: demand shocks
    ("oil", "brent", "2020-01-22", "demand shock", "down", "major", "Wuhan locked down (23 Jan 2020)"),
    ("oil", "brent", "2020-03-11", "demand shock", "down", "major", "WHO declares a pandemic; US travel ban (11 Mar 2020)"),
    ("oil", "brent", "2008-09-12", "demand shock", "down", "major", "Lehman Brothers files for bankruptcy (Mon 15 Sep 2008)"),
    ("oil", "brent", "2015-08-21", "demand shock", "down", "minor", "China market rout (Mon 24 Aug 2015)"),
    # gold: reserve policy
    ("gold", "gold", "2024-12-06", "central bank or reserve policy", "up", "minor", "PBoC resumes gold buying (Sat 7 Dec 2024)"),
    ("gold", "gold", "2022-12-06", "central bank or reserve policy", "up", "minor", "PBoC reports its first gold addition in three years (7 Dec 2022)"),
    ("gold", "gold", "2024-06-06", "central bank or reserve policy", "down", "minor", "PBoC pauses its gold buying (7 Jun 2024)"),
    # gold: risk-off and war
    ("gold", "gold", "2016-06-23", "macro risk-off", "up", "major", "UK votes to leave the EU (night of 23 Jun 2016)"),
    ("gold", "gold", "2022-02-23", "macro risk-off", "up", "major", "Russia invades Ukraine (24 Feb 2022)"),
    ("gold", "gold", "2019-08-02", "macro risk-off", "up", "minor", "China lets the yuan fall past 7 (Mon 5 Aug 2019)"),
    ("gold", "gold", "2024-08-02", "macro risk-off", "up", "minor", "yen carry-trade unwind (Mon 5 Aug 2024)"),
    # bitcoin: hacks, failures, forced selling
    ("btc", "btc", "2016-08-01", "security or hack", "down", "major", "Bitfinex hacked (2 Aug 2016)"),
    ("btc", "btc", "2022-11-07", "security or hack", "down", "extreme", "FTX halts withdrawals and collapses (8 Nov 2022)"),
    ("btc", "btc", "2018-01-25", "security or hack", "down", "minor", "Coincheck hacked (26 Jan 2018)"),
    ("btc", "btc", "2022-06-12", "forced selling", "down", "major", "Celsius freezes withdrawals (Sun 12 Jun 2022)"),
    ("btc", "btc", "2022-05-08", "forced selling", "down", "major", "TerraUSD loses its peg (9 May 2022)"),
    ("btc", "btc", "2024-07-04", "forced selling", "down", "minor", "Mt. Gox repayments begin; German government sells (5 Jul 2024)"),
    # stocks: executive exits (any stock's own move)
    ("stock", "mcd", "2019-11-01", "executive or governance", "down", "minor", "McDonald's fires its CEO over a relationship (Sun 3 Nov 2019)"),
    ("stock", "intc", "2018-06-20", "executive or governance", "down", "minor", "Intel's CEO resigns over a relationship (21 Jun 2018)"),
    ("stock", "bp", "2023-09-12", "executive or governance", "down", "minor", "BP's CEO resigns over undisclosed relationships (12 Sep 2023)"),
    ("stock", "cboe", "2023-09-19", "executive or governance", "down", "minor", "Cboe's CEO resigns over undisclosed relationships (20 Sep 2023)"),
    # stocks: earnings and guidance
    ("stock", "aapl", "2019-01-02", "earnings or guidance", "down", "major", "Apple cuts its revenue forecast (after the close, 2 Jan 2019)"),
    ("stock", "aapl", "2016-04-26", "earnings or guidance", "down", "minor", "Apple's first iPhone sales decline (after the close, 26 Apr 2016)"),
    ("stock", "nvda", "2018-11-15", "earnings or guidance", "down", "major", "Nvidia misses on crypto-chip glut (after the close, 15 Nov 2018)"),
    ("stock", "aapl", "2020-07-30", "earnings or guidance", "up", "major", "Apple beats in the pandemic (after the close, 30 Jul 2020)"),
    ("stock", "nvda", "2023-05-24", "earnings or guidance", "up", "extreme", "Nvidia's AI guidance (after the close, 24 May 2023)"),
    ("stock", "nvda", "2024-02-21", "earnings or guidance", "up", "major", "Nvidia beats again (after the close, 21 Feb 2024)"),
    ("stock", "aapl", "2024-05-02", "earnings or guidance", "up", "minor", "Apple's record buyback (after the close, 2 May 2024)"),
    # stocks: macro risk-off
    ("stock", "aapl", "2020-03-13", "macro risk-off", "down", "major", "Fed cuts to zero on a Sunday (15 Mar 2020)"),
    ("stock", "aapl", "2024-08-02", "macro risk-off", "down", "minor", "yen carry-trade unwind (Mon 5 Aug 2024)"),
]

H = [1, 5, 20]
_cache: dict[tuple[str, str], dict] = {}


def moves(series: str, origin: str) -> dict:
    """{h: log return} from the origin's close, and the origin's one-day standard deviation."""
    key = (series, origin)
    if key not in _cache:
        hist = db.history(series, origin, 260)
        fut = db.after(series, origin, max(H))
        last = hist[-1][1]
        _cache[key] = {"origin_date": hist[-1][0], "last": last, "s1": score.sigma1([v for _, v in hist]),
                       **{str(h): math.log(fut[h - 1][1] / last) for h in H}}
    return _cache[key]


def lookup(asset: str, kind: str, direction: str, severity: str) -> tuple[dict[str, list[float]], list[tuple], str]:
    """The analogs' moves per horizon for this asset's class, kind and direction: the same severity if at least 3, else
    every severity of that kind and direction ('widened'); none -> ({}, [], 'unsized')."""
    cls = CLASS[asset]
    same = [a for a in ANALOGS if a[0] == cls and a[3] == kind and a[4] == direction]
    exact = [a for a in same if a[5] == severity]
    chosen, how = (exact, "exact") if len(exact) >= 3 else (same, "widened")
    if not chosen:
        return {}, [], "unsized"
    rets = {str(h): [moves(a[1], a[2])[str(h)] for a in chosen] for h in H}
    return rets, chosen, how


def check() -> list[str]:
    """Every analog with its measured moves; a flag when its first day moved less than half a standard deviation."""
    out = []
    for cls, series, origin, kind, direction, sev, note in ANALOGS:
        m = moves(series, origin)
        z = m["1"] / m["s1"]
        flag = "  <-- check: small first-day move" if abs(z) < 0.5 else ""
        flag += "  <-- check: moved against its direction" if (direction == "up" and m["5"] < 0) or (direction == "down" and m["5"] > 0) else ""
        out.append(f"{cls:5} {series:5} {origin} ({m['origin_date']}) {kind:30} {direction:4} {sev:7} "
                   f"1d {100 * m['1']:+6.1f}% ({z:+.1f} sd) 5d {100 * m['5']:+6.1f}% 20d {100 * m['20']:+6.1f}% | {note}{flag}")
    return out


if __name__ == "__main__":
    print("\n".join(check()))
