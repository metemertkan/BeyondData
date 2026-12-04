"""Episode 8: daily prices of six series from public sources without accounts, cached under data/ep08/ and loaded into
InfluxDB (PLAN §2).

- Brent and WTI spot: FRED (EIA), keyless CSV.
- Bitcoin: FRED's Coinbase series (CBBTCUSD).
- Gold (COMEX front-month futures), Apple, Nvidia: Yahoo's chart endpoint (no account; unofficial, personal use). The
  repo ships this script, not the data.
Stooq now answers scripts with a browser check, and LBMA's gold JSON answers 403 (checked 2026-12-02).

    uv run python -m ts.data            # fetch (cached) and load into InfluxDB
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from ts import db

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "ep08" / "prices"
START = "2015-01-01"

# Analog-only series (ts/analogs.py): past executive exits measured on the company's own shares. Never forecast.
ANALOG_SERIES = {
    "mcd": {"source": "yahoo", "id": "MCD", "name": "McDonald's shares", "unit": "USD"},
    "intc": {"source": "yahoo", "id": "INTC", "name": "Intel shares", "unit": "USD"},
    "bp": {"source": "yahoo", "id": "BP", "name": "BP shares (NYSE ADR)", "unit": "USD"},
    "cboe": {"source": "yahoo", "id": "CBOE", "name": "Cboe Global Markets shares", "unit": "USD"},
}
# Oil goes back to the start of FRED's Brent series (1987), for the 1990-91 Gulf War analogs.
START_BY_ASSET = {"brent": "1987-01-01", "wti": "1987-01-01"}

ASSETS = {
    "brent": {"source": "fred", "id": "DCOILBRENTEU", "name": "Brent crude oil, spot price", "unit": "USD per barrel"},
    "wti": {"source": "fred", "id": "DCOILWTICO", "name": "WTI crude oil, spot price (Cushing)", "unit": "USD per barrel"},
    "btc": {"source": "fred", "id": "CBBTCUSD", "name": "Bitcoin (Coinbase)", "unit": "USD"},
    "gold": {"source": "yahoo", "id": "GC=F", "name": "Gold, COMEX front-month futures", "unit": "USD per troy ounce"},
    "aapl": {"source": "yahoo", "id": "AAPL", "name": "Apple Inc. shares", "unit": "USD"},
    "nvda": {"source": "yahoo", "id": "NVDA", "name": "Nvidia Corp. shares", "unit": "USD"},
}

# FRED stalls on unfamiliar User-Agents (curl's and httpx's defaults work); Yahoo wants a browser-like one.
_fred = httpx.Client(timeout=60, follow_redirects=True)
_yahoo = httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})


def fetch_fred(series: str) -> list[tuple[str, float]]:
    r = _fred.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": series})
    r.raise_for_status()
    out = []
    for row in csv.reader(io.StringIO(r.text)):
        if len(row) == 2 and row[0][:1] in "12" and row[0][4:5] == "-" and row[1] not in ("", "."):
            out.append((row[0], float(row[1])))
    return out


def fetch_yahoo(symbol: str, start: str = START) -> list[tuple[str, float]]:
    """Daily closes (split-adjusted, not dividend-adjusted), dated in the exchange's own time zone."""
    p1 = int(dt.datetime.fromisoformat(start).replace(tzinfo=dt.timezone.utc).timestamp())
    p2 = int(time.time()) + 86400
    r = _yahoo.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
                  params={"period1": p1, "period2": p2, "interval": "1d", "events": "split"})
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    tz = ZoneInfo(res["meta"].get("exchangeTimezoneName") or "America/New_York")
    closes = res["indicators"]["quote"][0]["close"]
    out = {}
    for t, c in zip(res["timestamp"], closes):
        if c is None:
            continue
        out[dt.datetime.fromtimestamp(t, tz).date().isoformat()] = float(c)
    return sorted(out.items())


def fetch(asset: str, refresh: bool = False) -> list[tuple[str, float]]:
    spec = ASSETS.get(asset) or ANALOG_SERIES[asset]
    start = START_BY_ASSET.get(asset, START)
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{asset}.json"
    if path.exists() and not refresh:
        return [tuple(x) for x in json.loads(path.read_text())["rows"]]
    rows = fetch_fred(spec["id"]) if spec["source"] == "fred" else fetch_yahoo(spec["id"], start)
    rows = [(d, v) for d, v in rows if d >= start]
    path.write_text(json.dumps({"asset": asset, "source": f"{spec['source']}:{spec['id']}",
                                "fetched": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "rows": rows}))
    return rows


def _cached_from(asset: str, start: str) -> bool:
    path = CACHE / f"{asset}.json"
    return path.exists() and json.loads(path.read_text())["rows"][0][0] <= start[:4] + "-12-31"


def load(asset: str, rows: list[tuple[str, float]]) -> int:
    spec = ASSETS.get(asset) or ANALOG_SERIES[asset]
    lines = [db.line("prices", {"asset": asset}, {"close": float(v), "source": f"{spec['source']}:{spec['id']}"}, db.day(d))
             for d, v in rows]
    return db.write(lines)


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="download again instead of using the cache")
    a = ap.parse_args()
    for asset in list(ASSETS) + list(ANALOG_SERIES):
        rows = fetch(asset, a.refresh or asset in START_BY_ASSET and not _cached_from(asset, START_BY_ASSET[asset]))
        n = load(asset, rows)
        print(f"{asset:6} {n:5} rows {rows[0][0]} .. {rows[-1][0]} last {rows[-1][1]}")


if __name__ == "__main__":
    main()
