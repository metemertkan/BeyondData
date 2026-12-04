"""Episode 8: scoring a forecast against what happened (PLAN §4, Measured).

A forecast is p10/p50/p90 per horizon; the truth is the close `h` observations after the origin.
- quantile (pinball) loss, averaged over the three quantiles, in percent of the origin's close (so series and price
  levels compare);
- coverage: the truth inside [p10, p90];
- the median's absolute error in percent;
- direction: the sign of p50 - last vs the sign of truth - last, counted only when the true move is larger than one
  one-day standard deviation (sigma1, from the 250 returns before the origin).
"""
from __future__ import annotations

import math

QS = (0.1, 0.5, 0.9)


def pinball(q: list[float], y: float, last: float) -> float:
    """Mean pinball loss of (p10, p50, p90) at truth y, in percent of the last close."""
    loss = 0.0
    for tau, x in zip(QS, q):
        d = y - x
        loss += max(tau * d, (tau - 1) * d)
    return 100 * loss / len(QS) / last


def covered(q: list[float], y: float) -> bool:
    return q[0] <= y <= q[2]


def abs_pct(q: list[float], y: float) -> float:
    return 100 * abs(q[1] - y) / y


def sigma1(closes: list[float]) -> float:
    """Standard deviation of the last 250 one-step log returns."""
    c = closes[-251:]
    r = [math.log(b / a) for a, b in zip(c, c[1:]) if a > 0 and b > 0]  # WTI closed at -37.63 on 20 Apr 2020
    m = sum(r) / len(r)
    return math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))


def direction(q: list[float], y: float, last: float, s1: float, h: int) -> bool | None:
    """True/False when the true move exceeds one standard deviation at this horizon; None otherwise."""
    move = math.log(y / last)
    if abs(move) <= s1 * math.sqrt(h):
        return None
    return (q[1] - last) * (y - last) > 0


def score(q_by_h: dict, truth: dict, last: float, s1: float) -> dict:
    """Scores per horizon: {h: {pinball, covered, abs_pct, direction}} for the horizons with a truth."""
    out = {}
    for h, q in q_by_h.items():
        y = truth.get(str(h)) if isinstance(truth, dict) else None
        if y is None:
            continue
        out[str(h)] = {"pinball": pinball(q, y, last), "covered": covered(q, y), "abs_pct": abs_pct(q, y),
                       "direction": direction(q, y, last, s1, int(h))}
    return out
