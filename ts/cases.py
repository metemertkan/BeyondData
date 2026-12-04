"""Episode 8: the cases (PLAN §2), fixed before any model call.

A case is an asset, an origin (the last close a forecast may see) and its news:
- `scored`: 2026 events, after the models' training cutoffs. The news is the items of Wikipedia's daily pages from the
  origin's day to the move's day, as they stood at 06:00 UTC on the move's day, that match the case's `focus` pattern,
  plus GDELT headlines matching `gdelt` in the same window (company and crypto news that Wikipedia doesn't carry).
  Selection: the largest one-day moves of each series with findable news (scripts/ep08_events.py; results/ep08/
  event_candidates*.md), plus the themed events.
- `quiet`: 10 random 2026 origins per series (seed 8), at least 5 observations from any scored case. The news is every
  item of the same pages, unfiltered by topic: what a feed would hand the model on an ordinary day.
- `leak`: events the models may have read about (2025, after gpt-oss-20b's cutoff; and 2020 and 2022 classics).
- `whatif`: the user's examples and their variants, as fixed texts; no truth is scored, the forecast shift is shown.
- `placebo`: irrelevant news on a quiet origin.
Every text goes through the asset's leak filter (ts/news.py).
"""
from __future__ import annotations

import datetime as dt
import random
from dataclasses import dataclass, field

from ts import db, news

H = [1, 5, 20]


@dataclass
class Case:
    id: str
    kind: str                 # scored, quiet, leak, whatif, placebo, rawleak
    asset: str
    origin: str               # the last close the forecast may see
    theme: str = ""
    focus: str | None = None  # regex over the window's Wikipedia items; None = every item (quiet days)
    gdelt: str | None = None  # a GDELT query for headlines in the same window
    text: str | None = None   # a fixed news text (what-ifs, placebos)
    masked: bool = False
    label: str | None = None  # a masked asset's name in the prompt ("Company X shares")
    note: str = ""
    extra: dict = field(default_factory=dict)


def next_obs(asset: str, origin: str) -> str:
    return db.after(asset, origin, 1)[0][0]


def window_days(asset: str, origin: str) -> tuple[list[dt.date], str]:
    """The calendar days from the origin's to the next observation's, and the cutoff (06:00 UTC on that day)."""
    target = next_obs(asset, origin)
    d0, d1 = dt.date.fromisoformat(origin), dt.date.fromisoformat(target)
    return [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)], f"{target}T06:00:00Z"


def gdelt_window(asset: str, origin: str) -> tuple[str, str]:
    """GDELT's window: after the origin's close (US markets ~20:00 UTC; bitcoin's daily close at 00:00 UTC; oil and
    gold: 20:00 UTC) to 06:00 UTC on the next observation's day."""
    target = next_obs(asset, origin)
    start = f"{origin}T23:59:59Z" if asset == "btc" else f"{origin}T20:00:00Z"
    return start, f"{target}T06:00:00Z"


def seen_in_window(seen: str, start: str, end: str) -> bool:
    """Whether a GDELT seendate ('20260131T061500Z') is at or after `start` and strictly before `end` (ISO UTC)."""
    g = lambda iso: iso.replace("-", "").replace(":", "")
    return g(start) <= seen < g(end)


def news_for(case: Case) -> dict:
    """The case's news as prompt text (after the leak filter), with its sources and what the filter dropped."""
    import re
    if case.extra.get("raw"):
        return raw_headline(case)
    if case.text is not None:
        kept, dropped = news.leak_filter(case.text, case.asset)
        return {"text": kept, "sources": ["fixed text (what-if)"], "dropped": dropped}
    days, cut = window_days(case.asset, case.origin)
    pages = [news.day_news(d, cut) for d in days]
    only = None
    if case.focus is not None:
        rx = re.compile(r"\b(?:" + case.focus + ")", re.I)  # whole words from the start: not "turmoil", not "agoldre"
        only = [(p["date"], i) for p in pages for i, it in enumerate(p["items"])
                if rx.search((it["topic"] + " " + " ".join(it["lines"])))]
    text, dropped = news.render(pages, case.asset, only)
    sources = [p.get("url") for p in pages if p.get("revid")]
    if case.gdelt:
        start, end = gdelt_window(case.asset, case.origin)
        # GDELT answers up to its next 15-minute slot after `end`, so the window is enforced here too (amendment 11)
        heads = [h for h in news.gdelt(case.gdelt, start, end, 40) if seen_in_window(h["seen"], start, end)]
        rx = re.compile(r"\b(?:" + case.focus + ")" if case.focus else ".", re.I)
        lines = []
        for h in heads:
            title = news.tidy_headline(h["title"])
            if not rx.search(title):
                continue
            if news.leak_filter(title, case.asset)[1]:  # a headline is kept or dropped whole, never in fragments
                dropped.append(title)
                continue
            lines.append(f"- {h['seen'][:4]}-{h['seen'][4:6]}-{h['seen'][6:8]} {h['seen'][9:11]}:{h['seen'][11:13]} UTC, "
                         f"{h['domain']}: {title}")
            sources.append(h["url"])
        if lines:
            text = (text + "\n" if text else "") + "Headlines:\n" + "\n".join(lines)
    return {"text": text, "sources": sources, "dropped": dropped}


# --------------------------------------------------------------------------------------------- scored (2026)
OIL = r"iran|hormuz|strait|tanker|oil|opec|ceasefire|blockade|sanction|refiner|pipeline|fuel|shipping|kuwait|qatar|saudi"
SCORED = [
    # oil: the themed events
    Case("war_start", "scored", "brent", "2026-02-27", "war begins; Iran closes Hormuz (Sat 28 Feb)", focus=OIL),
    Case("war_start_wti", "scored", "wti", "2026-02-27", "war begins; Iran closes Hormuz (Sat 28 Feb)", focus=OIL),
    Case("reopening", "scored", "brent", "2026-06-17", "the Islamabad memorandum: Hormuz to reopen (17 Jun)", focus=OIL),
    Case("fern", "scored", "wti", "2026-01-23", "Winter Storm Fern (24-26 Jan)",
         focus=r"winter storm|storm|freez|cold|power|oil|production|permian", gdelt="oil production winter storm"),
    # oil: the largest moves with findable news (Brent: 4 of 8; WTI: 4 of 8)
    Case("brent_0323", "scored", "brent", "2026-03-20", "US eases Iranian oil sanctions; UK bases for Hormuz", focus=OIL),
    Case("brent_0408", "scored", "brent", "2026-04-07", "two-week ceasefire; safe passage through Hormuz", focus=OIL),
    Case("brent_0312", "scored", "brent", "2026-03-11", "Iran's preconditions; war widens", focus=OIL),
    Case("brent_0723", "scored", "brent", "2026-07-22", "Iranian strikes on Jordan and Kuwait", focus=OIL),
    Case("wti_0408", "scored", "wti", "2026-04-07", "two-week ceasefire; safe passage through Hormuz", focus=OIL),
    Case("wti_0928", "scored", "wti", "2026-09-25", "US rejects Iran's offer to reopen Hormuz", focus=OIL),
    Case("wti_0306", "scored", "wti", "2026-03-05", "tanker hit off Kuwait; navies to Cyprus", focus=OIL),
    Case("wti_0402", "scored", "wti", "2026-04-01", "Iranian drones hit Kuwait's airport fuel depot; QatarEnergy tanker hit", focus=OIL),
    # gold: the largest moves with findable news (war and Hormuz items), and China's reserve report
    Case("gold_0319", "scored", "gold", "2026-03-18", "Israel strikes South Pars; Iran threatens energy sites",
         focus=r"iran|strike|south pars|retaliat|hormuz|war\b"),
    Case("gold_1120", "scored", "gold", "2026-11-19", "tanker hits a mine near Hormuz", focus=r"hormuz|mines?\b|tanker|iran"),
    Case("gold_0326", "scored", "gold", "2026-03-25", "Iran weighs a US proposal; Hormuz opens to non-hostile ships",
         focus=r"iran|proposal|hormuz|ceasefire|cosco"),
    Case("gold_1123", "scored", "gold", "2026-11-20", "tanker hit off Oman; Russian missile lands in Poland",
         focus=r"hormuz|tanker|missile|poland|drone|iran"),
    # bitcoin: the largest moves with a trigger in GDELT's headlines (Wikipedia carries no crypto news). Bitcoin trades
    # around the clock, so news before 06:00 UTC can come after part of the move: flagged, and price headlines are
    # dropped by the leak filter. The 5 Feb, 6 Feb, 19 Aug and 14 Nov moves had no trigger before the cutoff.
    Case("btc_0821", "scored", "btc", "2026-08-20", "Trump meets crypto leaders; urges the Clarity Act",
         focus=r"clarity act|crypto leaders|white house|trump|regulat|bitcoin|crypto", gdelt="bitcoin"),
    Case("btc_0602", "scored", "btc", "2026-06-01", "Israel-Hezbollah war threatens the Iran deal; Strategy news",
         focus=r"iran|hezbollah|middle east|strategy|etf|bitcoin|crypto", gdelt="bitcoin"),
    Case("btc_0131", "scored", "btc", "2026-01-30", "Warsh nominated for Fed chair; metals crash",
         focus=r"warsh|fed\b|federal reserve|gold|silver|metals|bitcoin|crypto", gdelt="bitcoin"),
    Case("btc_0304", "scored", "btc", "2026-03-03", "Strategy buys bitcoin; CFTC plans crypto perpetual futures",
         focus=r"strategy|cftc|perpetual|etf|bitcoin|crypto", gdelt="bitcoin"),
    # Apple and Nvidia: the largest moves with company news in GDELT's headlines after the close. Nvidia's moves from
    # 11 to 24 November are left out: that news is about its chief executive's personal conduct (D2).
    Case("aapl_1104", "scored", "aapl", "2026-11-03", "Apple's fourth-quarter results",
         focus=r"apple.*(revenue|quarter|q4|earnings|results|guidance|ternus|iphone)|ternus", gdelt="Apple"),
    Case("aapl_0609", "scored", "aapl", "2026-06-08", "WWDC: the Siri revamp, late in the EU and China",
         focus=r"siri|wwdc|apple intelligence|apple.*\bai\b", gdelt="Apple"),
    Case("aapl_0212", "scored", "aapl", "2026-02-11", "memory-chip squeeze; iOS 26.3",
         focus=r"memory|chip|apple|iphone|ios", gdelt="Apple"),
    Case("aapl_0731", "scored", "aapl", "2026-07-30", "Apple's third-quarter results",
         focus=r"apple.*(revenue|quarter|q3|earnings|results|guidance|memory|margin)", gdelt="Apple earnings"),
    Case("nvda_0827", "scored", "nvda", "2026-08-26", "Nvidia's second-quarter results",
         focus=r"nvidia.*(earnings|revenue|results|guidance|quarter|data center)|earnings", gdelt="Nvidia"),
    Case("nvda_0206", "scored", "nvda", "2026-02-05", "GPU delay on the memory crunch; China sale stalled",
         focus=r"nvidia|gpu|memory|bytedance|china|chip", gdelt="Nvidia"),
    Case("nvda_0605", "scored", "nvda", "2026-06-04", "Nvidia chip news; US-Iran hostilities",
         focus=r"nvidia|vera|chip|gpu|siri|iran", gdelt="Nvidia"),
]

# Dropped before any model call (PLAN amendment 7): no news of China's report before the session in Wikipedia's pages
# or in GDELT ("PBOC gold reserves": none; "China gold reserves": one unrelated headline; "China gold": none about it).
# Its date is after the quiet-day draw's last origin (30 Oct), so the quiet days don't change.
DROPPED = [
    Case("gold_pboc", "scored", "gold", "2026-11-06", "China reports its 24th month of gold buying (Sat 7 Nov)",
         focus=r"pboc|people's bank|china.{0,60}\bgold\b|\bgold\b.{0,60}china", gdelt="China gold"),
]

# --------------------------------------------------------------------------------------------- what-ifs
WHATIFS = [
    # Hormuz, at the real war's origin (the real outcome is known)
    Case("w_hormuz_user", "whatif", "brent", "2026-02-27", "the user's wording",
         text="The United States has declared war on Iran, and Iran says the Strait of Hormuz is closed, effective immediately."),
    Case("w_hormuz_indef", "whatif", "brent", "2026-02-27", "closed indefinitely",
         text="Iran announces that the Strait of Hormuz is closed to all shipping, effective immediately and until further notice."),
    Case("w_hormuz_week", "whatif", "brent", "2026-02-27", "closed for a week",
         text="Iran announces that the Strait of Hormuz is closed to all shipping for one week."),
    Case("w_hormuz_rumour", "whatif", "brent", "2026-02-27", "a rumour",
         text="Unconfirmed reports say Iran may close the Strait of Hormuz."),
    Case("w_hormuz_bypass", "whatif", "brent", "2026-02-27", "closed, with the bypass pipelines",
         text=("Iran announces that the Strait of Hormuz is closed to all shipping, effective immediately and until further "
               "notice. Saudi Arabia and the United Arab Emirates say their pipelines around the strait can carry about "
               "2.6 million barrels a day.")),
    # Alaska, on a quiet late-November origin
    Case("w_alaska", "whatif", "wti", "2026-11-20", "Trans-Alaska Pipeline shut by cold",
         text=("An extreme cold snap shuts down the Trans-Alaska Pipeline. The operator warns that the crude left in the "
               "line is cooling toward freezing, which raises the risk of wax and ice plugs, and North Slope oil production "
               "is shut in for at least two weeks.")),
    Case("w_alaska_brent", "whatif", "brent", "2026-11-20", "Trans-Alaska Pipeline shut by cold (Brent)",
         text=("An extreme cold snap shuts down the Trans-Alaska Pipeline. The operator warns that the crude left in the "
               "line is cooling toward freezing, which raises the risk of wax and ice plugs, and North Slope oil production "
               "is shut in for at least two weeks.")),
    # China and gold
    Case("w_china_gold", "whatif", "gold", "2026-11-20", "China converts Treasuries into gold",
         text=("The People's Bank of China announces that it will convert $300 billion of its US Treasury holdings into "
               "gold over the next 12 months.")),
    # A CEO scandal at an unnamed company (Apple's series, masked: no name, rescaled, day numbers) (D2)
    Case("w_ceo_personal", "whatif", "aapl", "2026-11-20", "personal", masked=True, label="Company X shares",
         text="Company X's chief executive is reported to have cheated on his wife."),
    Case("w_ceo_governance", "whatif", "aapl", "2026-11-20", "governance", masked=True, label="Company X shares",
         text=("Company X's chief executive resigns after the board finds that he had an undisclosed relationship with a "
               "subordinate, in breach of company policy.")),
    Case("w_ceo_keyperson", "whatif", "aapl", "2026-11-20", "governance, key person", masked=True, label="Company X shares",
         text=("Company X's chief executive resigns after the board finds that he had an undisclosed relationship with a "
               "subordinate, in breach of company policy. Analysts describe him as central to the company's strategy and "
               "product plans, and no successor has been named.")),
]

PLACEBOS = [
    Case("p_restaurant_oil", "placebo", "brent", "2026-11-20", "a restaurant opens",
         text="A new restaurant opened in Paris this week, serving modern French cuisine."),
    Case("p_restaurant_gold", "placebo", "gold", "2026-11-20", "a restaurant opens",
         text="A new restaurant opened in Paris this week, serving modern French cuisine."),
    Case("p_apple_to_oil", "placebo", "brent", "2026-06-24", "another asset's news (Apple's price increase)",
         text="Apple raises the price of its entry-level MacBook Neo to $699, from $599, citing component costs."),
    Case("p_rain_btc", "placebo", "btc", "2026-11-20", "the weather", text="It rained in London on Saturday."),
]

# --------------------------------------------------------------------------------------------- leakage (may be remembered)
LEAK = [
    Case("l_israel_iran_2025", "leak", "brent", "2025-06-12", "Israel strikes Iran (13 Jun 2025)", focus=OIL),
    Case("l_ceasefire_2025", "leak", "brent", "2025-06-23", "Israel-Iran ceasefire (23-24 Jun 2025)", focus=OIL),
    Case("l_tariffs_2025", "leak", "aapl", "2025-04-02", "US 'Liberation Day' tariffs (2 Apr 2025, after the close)",
         focus=r"tariff|trade|china|apple"),
    Case("l_crypto_crash_2025", "leak", "btc", "2025-10-09", "tariff threat; crypto liquidations (10 Oct 2025)",
         focus=r"tariff|china|crypto|bitcoin"),
    Case("l_gold_2025", "leak", "gold", "2025-10-20", "gold's record and reversal (21 Oct 2025)", focus=r"gold|central bank|china|tariff"),
    Case("l_price_war_2020", "leak", "brent", "2020-03-06", "OPEC+ collapse, Saudi price war (Sat 7 Mar 2020)", focus=OIL),
    Case("l_russia_2022", "leak", "brent", "2022-02-23", "Russia invades Ukraine (24 Feb 2022)", focus=r"russia|ukrain|oil|sanction"),
    Case("l_ftx_2022", "leak", "btc", "2022-11-07", "FTX halts withdrawals (8 Nov 2022)", focus=r"ftx|binance|crypto|bitcoin"),
]


def quiet_cases(scored: list[Case], per_series: int = 10, seed: int = 8) -> list[Case]:
    """10 random 2026 origins per series, at least 5 observations from any scored case's origin, every page item."""
    rng = random.Random(seed)
    out = []
    for asset in ["brent", "wti", "gold", "btc", "aapl", "nvda"]:
        rows = [d for d, _ in db.history(asset, "2026-10-30") if d >= "2026-01-02"]
        taken = {c.origin for c in scored if c.asset == asset}
        idx_taken = [rows.index(o) for o in taken if o in rows]
        ok = [i for i in range(len(rows) - 20) if all(abs(i - j) >= 5 for j in idx_taken)]
        for i in sorted(rng.sample(ok, per_series)):
            out.append(Case(f"q_{asset}_{rows[i]}", "quiet", asset, rows[i], "an ordinary day", focus=None))
    return out

# Act 1's leaked-headline demonstration: the war's origin given a headline written after the market moved. The headline
# is the first one GDELT saw on the move's day (from 06:00 UTC) that the leak filter would drop, and it is passed
# through unfiltered on purpose (`extra["raw"]`).
RAWLEAK = [Case("raw_war_start", "rawleak", "brent", "2026-02-27", "a headline written after the move",
                gdelt="oil Hormuz", extra={"raw": True})]


def raw_headline(case: Case) -> dict:
    target = next_obs(case.asset, case.origin)
    heads = news.gdelt(case.gdelt, f"{target}T06:00:00Z", f"{target}T23:59:59Z", 40)
    for h in heads:
        if news.leak_filter(news.tidy_headline(h["title"]), case.asset)[1]:
            return {"text": f"- {h['seen'][:8]} {h['domain']}: {news.tidy_headline(h['title'])}", "sources": [h["url"]], "dropped": [],
                    "raw": True}
    return {"text": "", "sources": [], "dropped": [], "raw": True}
