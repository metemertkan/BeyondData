# Episode 8 validation: which forecast is `stat`

50 random origins per series in 2023-2025 (seed 8), horizons 1, 5 and 20 observations. Quantile loss in % of the origin's close (mean over p10/p50/p90 and the three horizons); coverage of the 80% interval; median's absolute error in %.

| Method | mean quantile loss (series weighted equally) | 80% coverage | median abs. error % | per series (loss) |
| :--- | ---: | ---: | ---: | :--- |
| naive | 1.313 | 85.1% | 3.87 | brent 1.066, wti 1.133, btc 1.845, gold 0.576, aapl 1.067, nvda 2.189 |
| rw_drift | 1.329 | 85.9% | 3.91 | brent 1.084, wti 1.167, btc 1.900, gold 0.557, aapl 1.089, nvda 2.178 |
| ets | 1.353 | 84.8% | 3.96 | brent 1.069, wti 1.152, btc 1.914, gold 0.572, aapl 1.093, nvda 2.317 |
| arima | 1.338 | 86.0% | 3.95 | brent 1.073, wti 1.152, btc 1.935, gold 0.553, aapl 1.100, nvda 2.214 |
| garch | 1.347 | 86.3% | 3.87 | brent 1.076, wti 1.145, btc 1.892, gold 0.597, aapl 1.066, nvda 2.306 |
| chronos2 | 1.356 | 79.4% | 3.92 | brent 1.041, wti 1.095, btc 1.975, gold 0.583, aapl 1.087, nvda 2.353 |
| timesfm25 | 1.392 | 82.3% | 4.02 | brent 1.049, wti 1.144, btc 2.030, gold 0.593, aapl 1.117, nvda 2.418 |
| timesfm3 (exploratory, not eligible) | 1.361 | 80.2% | 4.03 | brent 1.034, wti 1.173, btc 2.015, gold 0.602, aapl 1.116, nvda 2.230 |

**`stat` = naive** (lowest mean quantile loss among the eligible methods: 1.313).
