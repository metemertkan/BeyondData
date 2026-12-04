"""Episode 8: news, point-in-time (PLAN §2).

The feed is Wikipedia's daily *Portal:Current events/<date>* page, read as it stood at a given moment (the MediaWiki API
returns the newest revision before a timestamp), so later edits written with hindsight never reach a forecast.
Each page is cut into its bullet items and turned into plain text. The leak filter then drops every sentence that
reports a market's reaction (a price level or move, "surged", "plunged", "sell-off", ...), and keeps what it dropped.
Pages are cached under data/ep08/news/.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "ep08" / "news"
API = "https://en.wikipedia.org/w/api.php"
_http = httpx.Client(timeout=60, headers={"User-Agent": "BeyondData/0.1 (research; episode 8)"})


def portal_title(d: dt.date) -> str:
    return f"Portal:Current events/{d.year} {d.strftime('%B')} {d.day}"


def revision_as_of(title: str, as_of: str) -> dict | None:
    """The newest revision of `title` saved before `as_of` (ISO UTC), with its wikitext."""
    CACHE.mkdir(parents=True, exist_ok=True)
    key = re.sub(r"[^A-Za-z0-9]+", "_", f"{title}_{as_of}")
    path = CACHE / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text()) or None
    params = {"action": "query", "prop": "revisions", "titles": title, "rvlimit": 1, "rvdir": "older", "rvstart": as_of,
              "rvprop": "ids|timestamp|content", "rvslots": "main", "format": "json", "formatversion": 2, "maxlag": 5}
    for attempt in range(8):  # polite: one request a second, and wait when asked to
        time.sleep(1.0)
        r = _http.get(API, params=params)
        if r.status_code == 429 or (r.status_code == 200 and "maxlag" in r.text[:200]):
            time.sleep(float(r.headers.get("Retry-After") or 30) * (attempt + 1))
            continue
        r.raise_for_status()
        break
    page = r.json()["query"]["pages"][0]
    out = {}
    if "revisions" in page:
        rev = page["revisions"][0]
        out = {"title": title, "as_of": as_of, "revid": rev["revid"], "saved": rev["timestamp"],
               "wikitext": rev["slots"]["main"]["content"]}
    path.write_text(json.dumps(out))
    return out or None


def _plain(s: str) -> str:
    s = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    for _ in range(3):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[https?://[^\s\]]+(?:\s[^\]]*)?\]", "", s)      # external links: the source names
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", s)        # [[target|text]] -> text
    s = s.replace("'''", "").replace("''", "")
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", s).strip()


def items(wikitext: str) -> list[dict]:
    """The page's news items: each top-level bullet with its sub-bullets, under its section heading."""
    out, section, cur = [], "", None
    for raw in wikitext.splitlines():
        line = raw.rstrip()
        m = re.match(r"^'''(.+?)'''\s*$", line)
        if m:
            section = _plain(m.group(1))
            continue
        m = re.match(r"^(\*+)\s*(.*)$", line)
        if not m:
            continue
        depth, text = len(m.group(1)), _plain(m.group(2))
        if not text:
            continue
        if depth == 1:
            cur = {"section": section, "topic": text, "lines": []}
            out.append(cur)
        elif cur is not None:
            cur["lines"].append(text)
    for it in out:
        if not it["lines"]:  # a single-level item is its own text
            it["lines"] = [it["topic"]]
            it["topic"] = ""
    return out


# A sentence reports a market's reaction if it names a market (stock market, futures, traders, a sell-off, a record
# high...), or if it puts a move or a price next to the forecast asset ("Brent rose to $77", "Apple shares fell 6%").
# A product's price ("Apple raises the MacBook's price to $699") is news, not a reaction, and stays. Kept broad on
# markets: a dropped sentence costs a little context; a kept one hands the model the answer (PLAN target 1).
_MARKET = re.compile(
    r"\b(stock markets?|stock exchanges?|equit(?:y|ies)|futures|stock ind(?:ex|ices)|benchmark ind(?:ex|ices)|"
    r"dow jones|s&p|nasdaq|nikkei|ftse|hang seng|market capitali[sz]ation|market value|traders?|investors?|"
    r"sell[- ]?offs?|bond yields?|record highs?|all-time highs?|markets? (?:fell|rose|plunged|surged|rallied|tumbled)|"
    r"wall street(?! journal| expectations| estimates| forecasts?| analysts?)|(?:asia|asian|europe|european|us|u\.s\.|global|world|japanese|chinese|hong kong|tech|chip) "
    r"(?:stocks|shares|markets?|equities|indexes)|"
    r"(?:dollar|yen|euro|yuan|sterling|pound|treasur(?:y|ies))(?:\W+\w+){0,2}?\W+(?:gains?|falls?|fell|rises?|rose|slides?|"
    r"slid|jumps?|jumped|steady|steadies|weakens?|weakened|strengthens?|strengthened|firms?|firmed|dips?|dipped))\b", re.I)
_MOVE = re.compile(r"\b(surg(?:e|ed|es|ing)|plung(?:e|ed|es|ing)|soar(?:s|ed|ing)?|tumbl(?:e|ed|es|ing)|slump(?:s|ed)?|"
                   r"jump(?:s|ed)?|skyrocket(?:s|ed)?|crash(?:es|ed)?|rall(?:y|ies|ied)|fell|falls?|rose|rises?|"
                   r"climb(?:s|ed)?|drop(?:s|ped)?|gain(?:s|ed)?|los(?:es|t)|spik(?:e|ed|es)|hits?|reach(?:es|ed)?)\b", re.I)
_MONEY = re.compile(r"(US\$|\$|€|£)\s?\d|\d+(?:\.\d+)?\s?(?:%|per ?cent)")
_ASSET = {
    "brent": r"oil|crude|brent|wti|barrel|petroleum|fuel|gasoline|petrol|diesel|energy",
    "wti": r"oil|crude|brent|wti|barrel|petroleum|fuel|gasoline|petrol|diesel|energy",
    "gold": r"gold|bullion|ounce",
    "btc": r"bitcoin|btc|crypto(?:currenc(?:y|ies))?",
    "aapl": r"apple(?:'s)? (?:shares|stock)|shares|stocks?",
    "nvda": r"nvidia(?:'s)? (?:shares|stock)|shares|stocks?",
}


_STRONG = (r"surg(?:e|ed|es|ing)|plung(?:e|ed|es|ing)|soar(?:s|ed|ing)?|tumbl(?:e|ed|es|ing)|slump(?:s|ed)?|jump(?:s|ed)?|"
           r"skyrocket(?:s|ed)?|crash(?:es|ed)?|rall(?:y|ies|ied)|fell|falls?|rose|rises?|climb(?:s|ed)?|drop(?:s|ped)?|"
           r"gain(?:s|ed)?|los(?:es|t)|spik(?:e|ed|es)|dip(?:s|ped)?|slid(?:es?)?|slip(?:s|ped)?|sinks?|sank|cracks?|"
           r"retreat(?:s|ed)?|rebound(?:s|ed)?|recover(?:s|ed)?|bounce[sd]?|plummet(?:s|ed)?|sheds?|pummell?ed|hammered|"
           r"chops?|little changed|unchanged|steady|steadies|flat|holds?|higher|lower|"
           r"edges? (?:up|down|higher|lower)")
_WEAK = r"hits?|reach(?:es|ed)?|touch(?:es|ed)?"  # a move only before a level: "hits a record", "reached $100"
_LEVEL = r"(?:\W+\w+){0,3}?\W+(?:record|highs?|lows?|highest|lowest|peak)\b|(?:\W+\w+){0,3}?\W+(?:US\$|\$|€|£)\s?\d"
# a noun between the asset and the verb makes it the subject: "oil production falls", "an oil tanker is hit", "gold
# reserves rose" are events, not prices
_THING = re.compile(r"\b(?:output|production|supply|supplies|exports?|imports?|inventor(?:y|ies)|demand|flows?|"
                    r"shipments?|reserves|holdings|purchases|buying|sales|tankers?|refiner(?:y|ies)|pipelines?|fields?|"
                    r"facilit(?:y|ies)|terminals?|depots?|storage|wells?|platforms?|ships?|vessels?|workers|companies|"
                    r"firms?|miners?|reactors?|revenues?|earnings|profits?|results|margins?|guidance|orders|deliveries|bookings|"
                    r"users|subscribers)\b", re.I)
_PRICE = r"(?:US\$|\$|€|£)\s?\d[\d,]*(?:\.\d+)?(?!\d|,\d|\.\d|\s?(?:billion|million|trillion|bn|mn)\b)"


# A company's own name moves only as its stock ("Apple tumbles on China"), so it counts as the subject of a move; it is not
# used for prices, where "Apple raises the MacBook's price to $699" is news.
_NAME = {"aapl": r"apple", "nvda": r"nvidia|nvda"}


def _moves_as_subject(sent: str, words: str) -> bool:
    """The asset, then within three words a move or level word, with no noun in between that takes the verb."""
    rx = re.compile(r"\b(?:" + words + r")\b((?:\W+[\w']+){0,3}?)\W+(?:(?:" + _STRONG + r")\b|(?:" + _WEAK + r")\b(?=" +
                    _LEVEL + "))", re.I)
    return any(not _THING.search(m.group(1)) for m in rx.finditer(sent))


def tidy_headline(t: str) -> str:
    """GDELT's titles come tokenised ("U . S .", "$204 . 1M", "Bitcoin , Ethereum", "All - in - One"): put them back."""
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"(\d) ?([.,]) ?(\d)", r"\1\2\3", t)
    t = re.sub(r" ([,.;:!?%)\]])", r"\1", t)
    t = re.sub(r"([($\[]) ", r"\1", t)
    t = re.sub(r"\b([A-Z])\. (?=[A-Z]\.)", r"\1.", t)
    t = re.sub(r"(\w|\.) ?- ?(\w)", r"\1-\2", t)
    t = re.sub(r"\b([A-Z]) & ([A-Z])\b", r"\1&\2", t)
    return re.sub(r" ' ?s\b", "'s", t)


def leak_filter(text: str, asset: str | None = None) -> tuple[str, list[str]]:
    """The text without sentences about market reactions to the forecast asset (or any market), and what was dropped.

    Dropped: market context (markets, futures, investors, record highs...); the asset as the subject of a move ("bitcoin
    drops", "Apple shares fell", "oil little changed", "gold hits a record"); the asset's price ("prices" with a move or
    an amount; a price near the asset, not a sum like "$300 billion"). The asset being hit ("a missile hit an oil
    refinery"), its output falling or a central bank's gold reserves rising are news, not reactions, and stay."""
    words = _ASSET.get(asset) or "|".join(sorted(set(_ASSET.values())))
    pat = re.compile(r"\b(" + words + r")\b", re.I)
    near_price = re.compile(r"\b(?:" + words + r")\b(?:\W+[\w']+){0,6}?\W+" + _PRICE + "|" + _PRICE +
                            r"(?:\W+[\w']+){0,6}?\W+(?:" + words + r")\b", re.I)
    kept, dropped = [], []
    for sent in re.split(r"(?<=[.!?])\s+", text):
        prices = re.search(r"\bprices?\b", sent, re.I) and (_MOVE.search(sent) or _MONEY.search(sent))
        subject_words = words + ("|" + _NAME[asset] if asset in _NAME else "")
        if (_MARKET.search(sent) or _moves_as_subject(sent, subject_words) or near_price.search(sent)
                or (prices and pat.search(sent))):
            dropped.append(sent)
        else:
            kept.append(sent)
    return " ".join(kept).strip(), dropped


def day_news(d: dt.date, as_of: str) -> dict:
    """One day's items as they stood at `as_of`, as plain text (unfiltered: `render` filters per asset)."""
    rev = revision_as_of(portal_title(d), as_of)
    if not rev:
        return {"date": d.isoformat(), "as_of": as_of, "revid": None, "items": []}
    return {"date": d.isoformat(), "as_of": as_of, "revid": rev["revid"], "saved": rev["saved"],
            "url": f"https://en.wikipedia.org/w/index.php?oldid={rev['revid']}", "items": items(rev["wikitext"])}


def render(days: list[dict], asset: str | None = None, only: list[tuple[str, int]] | None = None) -> tuple[str, list[str]]:
    """Plain text for a prompt: each day's items (or only the chosen (date, item index) pairs), dated, through the
    leak filter for `asset`; and the sentences the filter dropped."""
    out, dropped = [], []
    for dn in days:
        lines = []
        for i, it in enumerate(dn["items"]):
            if only is not None and (dn["date"], i) not in only:
                continue
            kept = []
            for ln in it["lines"]:
                k, gone = leak_filter(ln, asset)
                dropped += gone
                if k:
                    kept.append(k)
            if kept:
                lines.append("- " + (f"{it['topic']}: " if it["topic"] else "") + " ".join(kept))
        if lines:
            out += [f"{dn['date']}:"] + lines
    return "\n".join(out), dropped


# GDELT's DOC API: headlines with the time GDELT first saw them (UTC), keyless, one request per 5 seconds. Used where
# Wikipedia's daily pages don't cover a company or crypto (amendment 1, PLAN §6).
GDELT = "https://api.gdeltproject.org/api/v2/doc/doc"
_last_gdelt = [0.0]
OFFLINE = [False]  # True: only cached GDELT answers (a review that must not touch the API)
GDELT_PACE = [6.0]  # seconds between requests


def gdelt(query: str, start: str, end: str, n: int = 40) -> list[dict]:
    """Headlines matching `query` first seen between `start` and `end` (UTC, 'YYYY-MM-DDTHH:MM:SSZ'), oldest first,
    duplicates (same title) removed. Cached."""
    CACHE.mkdir(parents=True, exist_ok=True)
    key = re.sub(r"[^A-Za-z0-9]+", "_", f"gdelt_{query}_{start}_{end}_{n}")
    path = CACHE / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text())
    if OFFLINE[0]:
        raise LookupError(f"not cached: GDELT {query} {start}..{end}")
    fmt = lambda s: s.replace("-", "").replace(":", "").replace("T", "").replace("Z", "")
    params = {"query": f"{query} sourcelang:english", "mode": "artlist", "maxrecords": n, "sort": "dateasc",
              "startdatetime": fmt(start), "enddatetime": fmt(end), "format": "json"}
    for attempt in range(20):
        wait = GDELT_PACE[0] - (time.time() - _last_gdelt[0])
        if wait > 0:
            time.sleep(wait)
        _last_gdelt[0] = time.time()
        try:
            r = _http.get(GDELT, params=params)
        except httpx.HTTPError:
            time.sleep(min(120, 15 * (attempt + 1)))
            continue
        if r.status_code == 429 or "limit requests" in r.text[:200]:
            time.sleep(min(120, 15 * (attempt + 1)))
            continue
        r.raise_for_status()
        break
    else:
        raise RuntimeError(f"GDELT kept failing for {query} {start}..{end}")
    try:
        arts = r.json().get("articles", [])
    except ValueError:
        arts = []
    seen, out = set(), []
    for a in arts:
        t = re.sub(r"\s+", " ", a.get("title") or "").strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append({"seen": a.get("seendate"), "title": t, "url": a.get("url"), "domain": a.get("domain")})
    path.write_text(json.dumps(out))
    return out
