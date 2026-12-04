"""Episode 8: the designs (PLAN §4), fixed before any model call.

| Design      | Sees                                         | Makes the numbers |
| stat        | the history                                  | the validation winner (scripts/ep08_validate.py) |
| llm_numbers | the history                                  | the LLM |
| llm_news    | the history and the news                     | the LLM |
| llm_revise  | the history, stat's forecast and the news    | the LLM ("revise this forecast") |
| built       | the history, stat's forecast, the news       | stat plus code; the LLM only reads (ts/analogs.py) |

Every prompt is the same for every model. A masked prompt (the leakage test) names no asset, shows day numbers
instead of dates, and rescales prices so the last close is 100; its answer is scaled back.
"""
from __future__ import annotations

import math
import re

HORIZONS = [1, 5, 20]
N_SHOWN = 60

FORECAST_SYSTEM = (
    "You produce price forecasts for a risk report. You get the recent daily closing prices of one asset, and sometimes "
    "news and a statistical model's forecast. For each horizon, give the 10th, 50th and 90th percentiles of the closing "
    "price that many observations after the last close, in the asset's own units: the true price should fall below your "
    "10th percentile one time in ten and above your 90th percentile one time in ten. Answer with JSON only; 'reason' is "
    "one sentence.")

READER_SYSTEM = (
    "You read news for a risk desk. The news below runs from the day of the asset's last close to the next morning. "
    "Decide whether it reports a new event that changes the outlook for the named asset over the next few weeks, and "
    "classify that event. A situation that was already going on before this news (a war, a blockade, sanctions, talks, a "
    "trend) is already in the price: it counts only when the news reports a sharp change in it, such as a new closure or "
    "a reopening, a new attack on production or shipping, a ceasefire or its collapse. Use only the news given. 'quote' "
    "must be copied word for word from the news: the sentence that reports the event. If nothing in the news matters for "
    "this asset, set relevant to false, kind to other, direction to none, severity to minor, duration to days and quote "
    "to an empty string.\n\n"
    "Kinds:\n"
    "- supply disruption: production or shipping of the asset is cut (an attack on oil facilities or tankers, a closed "
    "strait, an embargo, an output cut);\n"
    "- supply restored: production or shipping comes back or grows (a reopening, a ceasefire that frees shipping, eased "
    "sanctions, higher output);\n"
    "- weather outage: a storm, freeze or hurricane that shuts production, pipelines or refineries;\n"
    "- demand shock: a sudden change in how much of the asset is used (lockdowns, a recession scare);\n"
    "- central bank or reserve policy: central banks buying or selling the asset, interest-rate news, a new central bank "
    "head;\n"
    "- executive or governance: a chief executive or board change, a governance or accounting scandal;\n"
    "- product or pricing: a product launch, delay or price change;\n"
    "- earnings or guidance: results and forecasts;\n"
    "- security or hack: theft from an exchange, a hacked company or protocol (not a military attack);\n"
    "- forced selling: liquidations, a lender or fund failing, large holders selling;\n"
    "- macro risk-off: a war, a financial panic or a currency shock that moves money into or out of safe assets;\n"
    "- other: anything else.\n\n"
    "Direction: the way the event pushes this asset's price, up or down (none only when relevant is false). For example, "
    "a supply disruption pushes oil's price up, and restored supply pushes it down.\n\n"
    "Severity: minor = a limited or local event; major = a large part of the asset's supply, demand or value is affected; "
    "extreme = among the largest such events in decades.")


def _fmt(v: float) -> str:
    return f"{v:.2f}" if v < 1000 else f"{v:.0f}"


def prices_block(history: list[tuple[str, float]], masked: bool) -> tuple[str, float]:
    """The last N_SHOWN closes as lines; masked: day numbers and closes rescaled so the last is 100. Returns the text
    and the scale factor (multiply a masked answer by it to get the asset's units)."""
    shown = history[-N_SHOWN:]
    last = shown[-1][1]
    if masked:
        scale = last / 100.0
        lines = [f"day {i - len(shown) + 1}: {v / scale:.2f}" for i, (_, v) in enumerate(shown)]
        return "\n".join(lines), scale
    return "\n".join(f"{d}: {_fmt(v)}" for d, v in shown), 1.0


def forecast_prompt(asset_name: str, unit: str, history: list[tuple[str, float]], *, news: str | None = None,
                    stat_q: dict | None = None, masked: bool = False, bitcoin: bool = False) -> tuple[str, float]:
    """The user message for llm_numbers (no news, no stat), llm_news (news) and llm_revise (news and stat)."""
    block, scale = prices_block(history, masked)
    steps = "calendar days" if bitcoin else "trading days"
    if masked:
        head = "Asset: Asset A (a traded asset; prices rescaled so that the last close is 100)."
        last_label = "day 0"
    else:
        head = f"Asset: {asset_name} ({unit})."
        last_label = history[-1][0]
    parts = [head, f"The last {min(N_SHOWN, len(history))} daily closes, oldest first:", block]
    if news is not None:
        parts += ["", "News published before this forecast was made (from daily news pages; it may or may not matter "
                      "for this asset):", news.strip() or "(none)"]
    if stat_q is not None:
        lines = [f"- {h} {steps[:-1] if h == 1 else steps}: {_fmt(q[0] / scale)} / {_fmt(q[1] / scale)} / {_fmt(q[2] / scale)}"
                 for h, q in ((int(k), v) for k, v in stat_q.items())]
        parts += ["", "A statistical model that sees only the prices forecasts (10th / 50th / 90th percentile):", *lines,
                  "Revise this forecast if the news changes the outlook for this asset; keep it if it doesn't."]
    parts += ["", f"Forecast the close 1, 5 and 20 observations after the last close ({last_label}); observations are "
                  f"{steps}."]
    return "\n".join(parts), scale


def reader_prompt(asset_name: str, news: str, last_close: str) -> str:
    """`last_close`: the date of the last close ("day 0" for a masked asset)."""
    return (f"Asset: {asset_name}. Last close: {last_close}.\n\nNews published before the forecast:\n"
            f"{news.strip() or '(none)'}")


def parse_forecast(ans: dict | None, scale: float) -> tuple[dict | None, int]:
    """{h: [p10, p50, p90]} in the asset's units, and how many horizons had crossed quantiles (sorted and counted)."""
    if not isinstance(ans, dict):
        return None, 0
    out, crossed = {}, 0
    for h in HORIZONS:
        q = ans.get(f"h{h}")
        if not isinstance(q, dict) or not all(isinstance(q.get(k), (int, float)) for k in ("p10", "p50", "p90")):
            return None, crossed
        v = [float(q["p10"]) * scale, float(q["p50"]) * scale, float(q["p90"]) * scale]
        if v != sorted(v):
            crossed += 1
            v = sorted(v)
        if v[0] <= 0:
            return None, crossed
        out[str(h)] = v
    return out, crossed


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def quote_found(quote: str, news: str) -> bool:
    """The reader's quote appears in the news it was given (ignoring case, spacing and punctuation)."""
    q = _norm(quote)
    return len(q) >= 12 and q in _norm(news)


def combine(stat_q: dict, last: float, analog_returns: dict[str, list[float]]) -> dict:
    """built: stat's distribution shifted by the analogs' median move and widened by their spread (log space).

    p50 = stat p50 x exp(m); each side's half-width = sqrt(stat's half-width^2 + the analogs' half-width^2), where the
    analogs' half-widths are their median minus their 10th percentile, and their 90th percentile minus their median.
    """
    out = {}
    for h, q in stat_q.items():
        r = sorted(analog_returns[h])
        m = _quantile(r, 0.5)
        a_lo, a_hi = m - _quantile(r, 0.1), _quantile(r, 0.9) - m
        b_lo, b_hi = math.log(q[1] / q[0]), math.log(q[2] / q[1])
        c = math.log(q[1]) + m
        out[h] = [math.exp(c - math.hypot(b_lo, a_lo)), math.exp(c), math.exp(c + math.hypot(b_hi, a_hi))]
    return out


def _quantile(xs: list[float], p: float) -> float:
    """Linear-interpolated quantile of a sorted list."""
    if len(xs) == 1:
        return xs[0]
    pos = p * (len(xs) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)
