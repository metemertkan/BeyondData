"""Episode 8: the statistical forecasts and the time-series foundation models, in their own environment (CPU).

    uv run --project ts/forecasters python ts/forecasters/run.py --method chronos2 < tasks.jsonl > forecasts.jsonl

A task is {"id", "values": [closes, oldest first], "horizons": [1, 5, 20]}; the answer is
{"id", "method", "q": {"1": [p10, p50, p90], "5": [...], "20": [...]}, "seconds"} in the series' own units.
Horizons count observations (trading days; calendar days for bitcoin).

Methods (PLAN §3):
- naive: the last close; the 80% band from the last 750 observations' own h-step log returns (a random walk);
- rw_drift, ets, arima: statsforecast's RandomWalkWithDrift, AutoETS, AutoARIMA on log prices, 80% intervals;
- garch: the last close with a GARCH(1,1) (Student t) band from arch;
- chronos2: amazon/chronos-2 (Oct 2025), zero-shot, on the last 512 closes;
- timesfm25: google/timesfm-2.5-200m-pytorch (Sep 2025), zero-shot, on the last 512 closes;
- timesfm3: TimesFM 3.0 (Sep 2026; exploratory only, it may have seen 2026 prices).
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np

Q = (0.1, 0.5, 0.9)
Z80 = 1.2815515655446004
CONTEXT = 512


def _sorted(q):
    return [float(x) for x in sorted(q)]


def naive(values, horizons):
    v = np.asarray(values[-751:], dtype=float)
    lv = np.log(v)
    out = {}
    for h in horizons:
        r = lv[h:] - lv[:-h]
        lo, hi = np.quantile(r, [Q[0], Q[2]])
        out[str(h)] = _sorted([v[-1] * np.exp(lo), v[-1], v[-1] * np.exp(hi)])
    return out


def statsforecast_method(name, values, horizons):
    import pandas as pd
    from statsforecast import StatsForecast
    from statsforecast.models import AutoARIMA, AutoETS, RandomWalkWithDrift
    model = {"rw_drift": RandomWalkWithDrift(), "ets": AutoETS(season_length=1), "arima": AutoARIMA(season_length=1)}[name]
    y = np.log(np.asarray(values[-500:], dtype=float))
    df = pd.DataFrame({"unique_id": "s", "ds": np.arange(len(y)), "y": y})
    sf = StatsForecast(models=[model], freq=1, n_jobs=1)
    fc = sf.forecast(df=df, h=max(horizons), level=[80])
    col = [c for c in fc.columns if c not in ("unique_id", "ds") and "-lo-" not in c and "-hi-" not in c][0]
    out = {}
    for h in horizons:
        row = fc.iloc[h - 1]
        out[str(h)] = _sorted(np.exp([row[f"{col}-lo-80"], row[col], row[f"{col}-hi-80"]]))
    return out


def garch(values, horizons):
    from arch import arch_model
    v = np.asarray(values[-1001:], dtype=float)
    r = 100 * np.diff(np.log(v))
    res = arch_model(r, mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
    var = res.forecast(horizon=max(horizons), reindex=False).variance.values[-1]
    out = {}
    for h in horizons:
        s = np.sqrt(var[:h].sum()) / 100
        out[str(h)] = _sorted([v[-1] * np.exp(-Z80 * s), v[-1], v[-1] * np.exp(Z80 * s)])
    return out


class Chronos2:
    def __init__(self):
        import torch
        from chronos import Chronos2Pipeline
        torch.set_num_threads(int(__import__("os").environ.get("BD8_THREADS", "6")))
        self.p = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="cpu")

    def __call__(self, batch, horizons):
        H = max(horizons)
        inputs = [np.asarray(t["values"][-CONTEXT:], dtype=np.float32) for t in batch]
        quants, _ = self.p.predict_quantiles(inputs, prediction_length=H, quantile_levels=list(Q))
        outs = []
        for q in quants:  # (n_variates=1, H, 3)
            a = q[0].numpy() if hasattr(q, "numpy") else np.asarray(q)[0]
            outs.append({str(h): _sorted(a[h - 1]) for h in horizons})
        return outs


class TimesFM:
    def __init__(self, version="2.5"):
        import torch
        import timesfm
        torch.set_num_threads(int(__import__("os").environ.get("BD8_THREADS", "6")))
        if version == "2.5":
            self.m = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
            self.m.compile(timesfm.ForecastConfig(max_context=CONTEXT, max_horizon=128, normalize_inputs=True,
                                                  use_continuous_quantile_head=True, force_flip_invariance=True,
                                                  infer_is_positive=True, fix_quantile_crossing=True))
            self.v3 = False
        else:
            self.m = timesfm.TimesFM3Forecaster.from_pretrained(device="cpu")
            self.v3 = True

    def __call__(self, batch, horizons):
        H = max(horizons)
        inputs = [np.asarray(t["values"][-CONTEXT:], dtype=np.float32) for t in batch]
        if self.v3:  # quantiles (H, 9): the 10th..90th percentiles
            res = list(self.m.predict_batch(inputs, horizon=H, return_quantiles=True))
            return [{str(h): _sorted([r.quantiles[h - 1, 0], r.quantiles[h - 1, 4], r.quantiles[h - 1, 8]])
                     for h in horizons} for r in res]
        _, qf = self.m.forecast(horizon=H, inputs=inputs)  # (n, H, 10): mean, then the 10th..90th percentiles
        return [{str(h): _sorted([qf[i, h - 1, 1], qf[i, h - 1, 5], qf[i, h - 1, 9]]) for h in horizons}
                for i in range(len(batch))]


def positive(values: list[float]) -> list[float]:
    """Log-price methods need positive closes: WTI settled at -37.63 on 20 April 2020. A non-positive close takes the
    previous positive one (the only such day in the six series)."""
    out, prev = [], None
    for v in values:
        if v is None or v <= 0:
            v = prev if prev is not None else 0.01
        out.append(v)
        prev = v
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", required=True)
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args()
    tasks = [json.loads(l) for l in sys.stdin if l.strip()]
    for t in tasks:
        t["values"] = positive(t["values"])
    model = None
    if a.method == "chronos2":
        model = Chronos2()
    elif a.method == "timesfm25":
        model = TimesFM("2.5")
    elif a.method == "timesfm3":
        model = TimesFM("3")
    if model is not None:
        for i in range(0, len(tasks), a.batch):
            chunk = tasks[i:i + a.batch]
            t0 = time.time()
            outs = model(chunk, chunk[0]["horizons"])
            dt = (time.time() - t0) / len(chunk)
            for t, q in zip(chunk, outs):
                print(json.dumps({"id": t["id"], "method": a.method, "q": q, "seconds": round(dt, 3)}), flush=True)
        return
    fn = {"naive": naive, "garch": garch}.get(a.method)
    for t in tasks:
        t0 = time.time()
        q = fn(t["values"], t["horizons"]) if fn else statsforecast_method(a.method, t["values"], t["horizons"])
        print(json.dumps({"id": t["id"], "method": a.method, "q": q, "seconds": round(time.time() - t0, 3)}), flush=True)


if __name__ == "__main__":
    main()
