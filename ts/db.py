"""Episode 8: the time-series database (InfluxDB 3 Core, docker-compose.ep08.yml) over its HTTP API.

Writes are line protocol (`/api/v3/write_lp`), reads are SQL (`/api/v3/query_sql`). Every design reads history and news
through `history()` and `news_before()`, the as-of queries: nothing stamped after the forecast's origin can reach a
model (PLAN §3, target 1).
"""
from __future__ import annotations

import datetime as dt
import os

import httpx

URL = os.environ.get("BD8_INFLUX", "http://127.0.0.1:8187")
DB = os.environ.get("BD8_DB", "ep08")
_client = httpx.Client(timeout=120)


def _escape_tag(v: str) -> str:
    return str(v).replace("\\", "\\\\").replace(",", "\\,").replace(" ", "\\ ").replace("=", "\\=")


def _field(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return f"{v}i"
    if isinstance(v, float):
        return repr(v)
    s = str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{s}"'


def line(table: str, tags: dict, fields: dict, ts: dt.datetime) -> str:
    """One line of line protocol; `ts` is a UTC datetime (seconds precision)."""
    t = ",".join(f"{_escape_tag(k)}={_escape_tag(v)}" for k, v in sorted(tags.items()) if v not in (None, ""))
    f = ",".join(f"{_escape_tag(k)}={_field(v)}" for k, v in fields.items() if v is not None)
    secs = int(ts.replace(tzinfo=dt.timezone.utc).timestamp()) if ts.tzinfo is None else int(ts.timestamp())
    return f"{table}{',' + t if t else ''} {f} {secs}"


def write(lines: list[str], batch: int = 5000) -> int:
    for i in range(0, len(lines), batch):
        r = _client.post(f"{URL}/api/v3/write_lp", params={"db": DB, "precision": "second"},
                         content="\n".join(lines[i:i + batch]).encode())
        if r.status_code >= 300:
            raise RuntimeError(f"write failed {r.status_code}: {r.text[:300]}")
    return len(lines)


def sql(q: str, params: dict | None = None) -> list[dict]:
    body = {"db": DB, "q": q, "format": "json"}
    if params:
        body["params"] = params
    r = _client.post(f"{URL}/api/v3/query_sql", json=body)
    if r.status_code >= 300:
        raise RuntimeError(f"query failed {r.status_code}: {r.text[:300]}")
    return r.json() if r.content else []


def day(d: str | dt.date) -> dt.datetime:
    d = dt.date.fromisoformat(d) if isinstance(d, str) else d
    return dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc)


def history(asset: str, as_of: str, n: int | None = None) -> list[tuple[str, float]]:
    """Closes of `asset` up to and including the origin day `as_of` (YYYY-MM-DD), oldest first."""
    q = ("SELECT time, close FROM prices WHERE asset = $asset AND time <= $as_of ORDER BY time DESC"
         + (f" LIMIT {int(n)}" if n else ""))
    rows = sql(q, {"asset": asset, "as_of": f"{as_of}T00:00:00Z"})
    return [(r["time"][:10], float(r["close"])) for r in reversed(rows)]


def after(asset: str, origin: str, n: int) -> list[tuple[str, float]]:
    """The next `n` closes after the origin: the truth the forecasts are scored against (never shown to a model)."""
    rows = sql("SELECT time, close FROM prices WHERE asset = $asset AND time > $o ORDER BY time LIMIT " + str(int(n)),
               {"asset": asset, "o": f"{origin}T00:00:00Z"})
    return [(r["time"][:10], float(r["close"])) for r in rows]


def news_before(cutoff: str, ids: list[str] | None = None) -> list[dict]:
    """News published strictly before `cutoff` (an ISO UTC timestamp); optionally only the given ids."""
    rows = sql("SELECT time, id, kind, source, url, revision, title, text FROM news WHERE time < $c ORDER BY time",
               {"c": cutoff})
    return [r for r in rows if ids is None or r["id"] in ids]
