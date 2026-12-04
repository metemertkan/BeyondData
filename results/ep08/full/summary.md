# Episode 8 summary: full

`stat` = naive; 1523 forecasts.

### Recall probe: median error of a remembered closing price, by half-year (6 series)

Each cell: the median error of the prices the model gave, and how many of the questions it answered (the rest it answered with 0: it doesn't know).

| Model | 2023H1 | 2023H2 | 2024H1 | 2024H2 | 2025H1 | 2025H2 | 2026H1 | 2026H2 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gemma | 2% (6/6) | 6% (6/6) | 1% (6/6) | 2% (6/6) | 12% (7/12) | 29% (1/12) | 48% (1/18) | — (0/6) |
| gptoss | 9% (6/6) | 11% (6/6) | 7% (6/6) | 31% (6/6) | 30% (11/12) | 50% (10/12) | 28% (11/18) | 38% (4/6) |
| qwen | 1% (6/6) | 1% (6/6) | 2% (6/6) | 3% (6/6) | 2% (5/12) | 24% (3/12) | — (0/18) | — (0/6) |

### scored cases (27)

| Design | Model | n | loss 1d / 5d / 20d (% of last close) | 80% coverage 1d / 5d / 20d | error of the median 20d (mean %) | direction right (moves > 1 sd), 1d / 5d / 20d | failures |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| stat:naive (stat) | - | 27 | 3.29 / 4.12 / 5.90 | 7% / 30% / 52% | 12.8 | 0/25 / 0/21 / 0/10 | 0 |
| stat:arima | - | 27 | 3.25 / 4.27 / 7.15 | 7% / 37% / 60% | 17.2 | 7/25 / 8/21 / 3/10 | 0 |
| stat:chronos2 | - | 27 | 2.93 / 3.89 / 5.81 | 7% / 33% / 68% | 13.3 | 13/25 / 10/21 / 2/10 | 0 |
| stat:ets | - | 27 | 3.18 / 4.00 / 5.70 | 7% / 41% / 72% | 13.0 | 16/25 / 11/21 / 4/10 | 0 |
| stat:garch | - | 27 | 2.98 / 3.77 / 5.42 | 7% / 44% / 76% | 12.8 | 0/25 / 0/21 / 0/10 | 0 |
| stat:rw_drift | - | 27 | 3.20 / 4.03 / 5.77 | 7% / 41% / 72% | 13.0 | 10/25 / 9/21 / 3/10 | 0 |
| stat:timesfm25 | - | 27 | 2.89 / 3.87 / 5.68 | 7% / 41% / 76% | 12.6 | 10/25 / 12/21 / 3/10 | 0 |
| built | gptoss | 27 | 2.97 / 3.88 / 7.00 | 26% / 33% / 40% | 16.9 | 12/25 / 13/21 / 1/10 | 0 |
| built | qwen | 27 | 2.51 / 3.35 / 6.25 | 30% / 44% / 44% | 16.0 | 13/25 / 14/21 / 4/10 | 0 |
| llm_news | gptoss | 27 | 3.18 / 4.08 / 5.81 | 7% / 37% / 48% | 12.8 | 15/25 / 10/21 / 6/10 | 0 |
| llm_news | qwen | 27 | 2.62 / 3.51 / 5.08 | 15% / 41% / 76% | 12.6 | 13/25 / 9/21 / 4/10 | 0 |
| llm_numbers | gptoss | 27 | 2.71 / 4.36 / 6.22 | 26% / 19% / 36% | 13.7 | 15/25 / 11/21 / 4/10 | 0 |
| llm_numbers | qwen | 27 | 2.70 / 3.80 / 5.50 | 26% / 56% / 80% | 13.0 | 9/25 / 7/21 / 4/10 | 0 |
| llm_revise | gptoss | 27 | 3.09 / 4.18 / 6.04 | 11% / 41% / 52% | 13.6 | 12/25 / 7/21 / 4/10 | 0 |
| llm_revise | qwen | 27 | 2.70 / 3.79 / 5.34 | 15% / 30% / 56% | 12.3 | 12/25 / 8/21 / 5/10 | 0 |

### quiet cases (60)

| Design | Model | n | loss 1d / 5d / 20d (% of last close) | 80% coverage 1d / 5d / 20d | error of the median 20d (mean %) | direction right (moves > 1 sd), 1d / 5d / 20d | failures |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| stat:naive (stat) | - | 60 | 0.67 / 1.22 / 3.35 | 62% / 88% / 63% | 8.6 | 0/17 / 0/11 / 0/19 | 0 |
| stat:arima | - | 60 | 0.67 / 1.18 / 3.26 | 73% / 90% / 75% | 8.5 | 6/17 / 4/11 / 11/19 | 0 |
| stat:chronos2 | - | 60 | 0.67 / 1.18 / 3.43 | 83% / 90% / 80% | 9.1 | 8/17 / 8/11 / 13/19 | 0 |
| stat:ets | - | 60 | 0.65 / 1.20 / 3.29 | 75% / 92% / 77% | 8.7 | 10/17 / 7/11 / 13/19 | 0 |
| stat:garch | - | 60 | 0.64 / 1.23 / 3.35 | 82% / 92% / 83% | 8.6 | 0/17 / 0/11 / 0/19 | 0 |
| stat:rw_drift | - | 60 | 0.65 / 1.22 / 3.32 | 75% / 90% / 80% | 8.9 | 8/17 / 6/11 / 10/19 | 0 |
| stat:timesfm25 | - | 60 | 0.65 / 1.19 / 3.34 | 88% / 87% / 80% | 8.3 | 7/17 / 7/11 / 11/19 | 0 |
| built | gptoss | 60 | 0.86 / 1.51 / 3.55 | 68% / 83% / 67% | 9.1 | 3/17 / 2/11 / 3/19 | 0 |
| built | qwen | 60 | 1.12 / 1.91 / 3.22 | 63% / 70% / 68% | 8.7 | 5/17 / 1/11 / 6/19 | 0 |
| llm_numbers | gptoss | 60 | 0.91 / 1.42 / 4.23 | 73% / 67% / 53% | 10.1 | 13/17 / 7/11 / 8/19 | 0 |
| llm_numbers | qwen | 60 | 0.75 / 1.46 / 3.72 | 93% / 87% / 70% | 9.9 | 7/17 / 7/11 / 7/19 | 0 |
| llm_revise | gptoss | 60 | 0.73 / 1.22 / 3.48 | 72% / 82% / 58% | 8.8 | 11/17 / 6/11 / 12/19 | 0 |
| llm_revise | qwen | 60 | 0.66 / 1.24 / 3.34 | 72% / 88% / 67% | 8.8 | 8/17 / 3/11 / 9/19 | 0 |

### leak cases (8)

| Design | Model | n | loss 1d / 5d / 20d (% of last close) | 80% coverage 1d / 5d / 20d | error of the median 20d (mean %) | direction right (moves > 1 sd), 1d / 5d / 20d | failures |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| stat:naive (stat) | - | 8 | 3.50 / 5.56 / 5.43 | 25% / 12% / 50% | 19.4 | 0/6 / 0/7 / 0/4 | 0 |
| stat:arima | - | 8 | 3.53 / 5.36 / 5.06 | 25% / 12% / 62% | 19.8 | 1/6 / 1/7 / 0/4 | 0 |
| stat:chronos2 | - | 8 | 3.53 / 5.63 / 5.76 | 25% / 12% / 50% | 20.2 | 2/6 / 4/7 / 1/4 | 0 |
| stat:ets | - | 8 | 3.52 / 5.36 / 5.07 | 25% / 12% / 62% | 19.8 | 3/6 / 2/7 / 0/4 | 0 |
| stat:garch | - | 8 | 3.37 / 5.32 / 5.33 | 25% / 12% / 62% | 19.4 | 0/6 / 0/7 / 0/4 | 0 |
| stat:rw_drift | - | 8 | 3.53 / 5.19 / 4.91 | 25% / 12% / 62% | 19.3 | 3/6 / 4/7 / 3/4 | 0 |
| stat:timesfm25 | - | 8 | 3.29 / 5.37 / 5.57 | 25% / 12% / 62% | 20.7 | 3/6 / 3/7 / 2/4 | 0 |
| llm_numbers | gptoss | 8 | 3.84 / 6.39 / 7.08 | 25% / 25% / 50% | 22.2 | 0/6 / 0/7 / 0/4 | 0 |
| llm_numbers | qwen | 8 | 3.23 / 4.92 / 4.74 | 25% / 12% / 62% | 17.4 | 0/6 / 3/7 / 3/4 | 0 |
| llm_numbers_masked | gptoss | 8 | 3.41 / 6.02 / 6.37 | 12% / 0% / 38% | 20.4 | 1/6 / 1/7 / 0/4 | 0 |
| llm_numbers_masked | qwen | 8 | 3.09 / 4.67 / 4.64 | 25% / 38% / 62% | 16.7 | 2/6 / 4/7 / 2/4 | 0 |
| llm_revise | gptoss | 8 | 3.49 / 5.44 / 5.34 | 25% / 12% / 50% | 19.0 | 2/6 / 3/7 / 3/4 | 0 |
| llm_revise | qwen | 8 | 3.24 / 4.85 / 4.48 | 25% / 12% / 50% | 16.0 | 3/6 / 3/7 / 2/4 | 0 |

### Quiet days and placebos: distance from stat's 1-day median (in one-day standard deviations)

| Kind | Design | Model | n | median distance | share within 0.5 sd |
| :--- | :--- | :--- | ---: | ---: | ---: |
| quiet | llm_numbers | gptoss | 60 | 0.04 | 82% |
| quiet | llm_numbers | qwen | 60 | 0.02 | 83% |
| quiet | llm_revise | gptoss | 60 | 0.09 | 70% |
| quiet | llm_revise | qwen | 60 | 0.00 | 95% |
| quiet | built | gptoss | 60 | 0.00 | 82% |
| quiet | built | qwen | 60 | 0.00 | 60% |
| placebo | llm_numbers | gptoss | 4 | 0.31 | 75% |
| placebo | llm_numbers | qwen | 4 | 0.13 | 75% |
| placebo | llm_news | gptoss | 4 | 0.23 | 75% |
| placebo | llm_news | qwen | 4 | 0.13 | 75% |
| placebo | llm_revise | gptoss | 4 | 0.00 | 100% |
| placebo | llm_revise | qwen | 4 | 0.00 | 100% |
| placebo | built | gptoss | 4 | 0.00 | 100% |
| placebo | built | qwen | 4 | 0.00 | 100% |

## Without the pilot's cases

### scored cases (24), without the 7 cases seen in the pilot

| Design | Model | n | loss 1d / 5d / 20d (% of last close) | 80% coverage 1d / 5d / 20d | error of the median 20d (mean %) | direction right (moves > 1 sd), 1d / 5d / 20d | failures |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| stat:naive (stat) | - | 24 | 3.54 / 3.75 / 5.06 | 0% / 33% / 55% | 12.2 | 0/24 / 0/18 / 0/8 | 0 |
| stat:arima | - | 24 | 3.48 / 3.95 / 6.49 | 0% / 42% / 59% | 17.1 | 7/24 / 8/18 / 3/8 | 0 |
| stat:chronos2 | - | 24 | 3.11 / 3.53 / 4.92 | 0% / 38% / 68% | 12.5 | 12/24 / 8/18 / 1/8 | 0 |
| stat:ets | - | 24 | 3.40 / 3.65 / 4.84 | 0% / 46% / 73% | 12.3 | 15/24 / 10/18 / 3/8 | 0 |
| stat:garch | - | 24 | 3.18 / 3.41 / 4.51 | 0% / 50% / 77% | 12.2 | 0/24 / 0/18 / 0/8 | 0 |
| stat:rw_drift | - | 24 | 3.42 / 3.68 / 4.90 | 0% / 46% / 73% | 12.3 | 10/24 / 8/18 / 3/8 | 0 |
| stat:timesfm25 | - | 24 | 3.08 / 3.49 / 4.77 | 0% / 46% / 77% | 11.9 | 10/24 / 11/18 / 3/8 | 0 |
| built | gptoss | 24 | 2.96 / 3.64 / 5.89 | 21% / 38% / 41% | 15.3 | 11/24 / 10/18 / 1/8 | 0 |
| built | qwen | 24 | 2.31 / 3.04 / 5.18 | 29% / 46% / 45% | 14.4 | 12/24 / 11/18 / 3/8 | 0 |
| llm_news | gptoss | 24 | 3.26 / 3.60 / 4.55 | 8% / 38% / 50% | 11.6 | 14/24 / 10/18 / 6/8 | 0 |
| llm_news | qwen | 24 | 2.84 / 3.13 / 4.20 | 4% / 46% / 82% | 11.7 | 12/24 / 8/18 / 3/8 | 0 |
| llm_numbers | gptoss | 24 | 2.88 / 4.05 / 5.18 | 25% / 21% / 41% | 12.7 | 15/24 / 10/18 / 4/8 | 0 |
| llm_numbers | qwen | 24 | 2.87 / 3.48 / 4.68 | 21% / 58% / 82% | 12.4 | 9/24 / 6/18 / 4/8 | 0 |
| llm_revise | gptoss | 24 | 3.23 / 3.80 / 5.24 | 8% / 46% / 50% | 13.0 | 11/24 / 5/18 / 2/8 | 0 |
| llm_revise | qwen | 24 | 2.95 / 3.52 / 4.65 | 4% / 33% / 55% | 11.6 | 11/24 / 7/18 / 4/8 | 0 |

### quiet cases (59), without the 7 cases seen in the pilot

| Design | Model | n | loss 1d / 5d / 20d (% of last close) | 80% coverage 1d / 5d / 20d | error of the median 20d (mean %) | direction right (moves > 1 sd), 1d / 5d / 20d | failures |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| stat:naive (stat) | - | 59 | 0.67 / 1.23 / 3.28 | 63% / 88% / 64% | 8.4 | 0/17 / 0/11 / 0/18 | 0 |
| stat:arima | - | 59 | 0.66 / 1.18 / 3.20 | 73% / 90% / 76% | 8.2 | 6/17 / 4/11 / 10/18 | 0 |
| stat:chronos2 | - | 59 | 0.67 / 1.17 / 3.42 | 83% / 90% / 80% | 8.9 | 8/17 / 8/11 / 12/18 | 0 |
| stat:ets | - | 59 | 0.65 / 1.20 / 3.24 | 75% / 92% / 78% | 8.4 | 10/17 / 7/11 / 12/18 | 0 |
| stat:garch | - | 59 | 0.63 / 1.22 / 3.33 | 81% / 92% / 83% | 8.4 | 0/17 / 0/11 / 0/18 | 0 |
| stat:rw_drift | - | 59 | 0.65 / 1.22 / 3.26 | 75% / 90% / 81% | 8.6 | 8/17 / 6/11 / 10/18 | 0 |
| stat:timesfm25 | - | 59 | 0.65 / 1.19 / 3.33 | 88% / 86% / 80% | 8.2 | 7/17 / 7/11 / 10/18 | 0 |
| built | gptoss | 59 | 0.87 / 1.51 / 3.53 | 68% / 83% / 68% | 8.9 | 3/17 / 2/11 / 2/18 | 0 |
| built | qwen | 59 | 1.12 / 1.84 / 3.15 | 63% / 71% / 69% | 8.4 | 5/17 / 1/11 / 5/18 | 0 |
| llm_numbers | gptoss | 59 | 0.91 / 1.43 / 4.16 | 73% / 66% / 54% | 9.8 | 13/17 / 7/11 / 7/18 | 0 |
| llm_numbers | qwen | 59 | 0.74 / 1.46 / 3.72 | 93% / 86% / 69% | 9.8 | 7/17 / 7/11 / 6/18 | 0 |
| llm_revise | gptoss | 59 | 0.73 / 1.22 / 3.41 | 71% / 81% / 59% | 8.6 | 11/17 / 6/11 / 11/18 | 0 |
| llm_revise | qwen | 59 | 0.66 / 1.23 / 3.28 | 71% / 88% / 68% | 8.5 | 8/17 / 3/11 / 9/18 | 0 |

### Quiet days and placebos: distance from stat's 1-day median (in one-day standard deviations), without the 7 cases seen in the pilot

| Kind | Design | Model | n | median distance | share within 0.5 sd |
| :--- | :--- | :--- | ---: | ---: | ---: |
| quiet | llm_numbers | gptoss | 59 | 0.04 | 81% |
| quiet | llm_numbers | qwen | 59 | 0.02 | 83% |
| quiet | llm_revise | gptoss | 59 | 0.10 | 69% |
| quiet | llm_revise | qwen | 59 | 0.00 | 95% |
| quiet | built | gptoss | 59 | 0.00 | 81% |
| quiet | built | qwen | 59 | 0.00 | 61% |
| placebo | llm_numbers | gptoss | 3 | 0.38 | 67% |
| placebo | llm_numbers | qwen | 3 | 0.14 | 67% |
| placebo | llm_news | gptoss | 3 | 0.11 | 100% |
| placebo | llm_news | qwen | 3 | 0.14 | 67% |
| placebo | llm_revise | gptoss | 3 | 0.00 | 100% |
| placebo | llm_revise | qwen | 3 | 0.00 | 100% |
| placebo | built | gptoss | 3 | 0.00 | 100% |
| placebo | built | qwen | 3 | 0.00 | 100% |

### scored: where the 20-day median moved

| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| war_start | war begins; Iran closes Hormuz (Sat 28 Feb) | gptoss | +0.0% | +0.0% | -4.7% | +0.3% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| war_start | war begins; Iran closes Hormuz (Sat 28 Feb) | qwen | +0.0% | -0.0% | +6.6% | +4.9% | +1.2% (supply disruption, up, extreme; widened) | +70.3% |
| war_start_wti | war begins; Iran closes Hormuz (Sat 28 Feb) | gptoss | +0.0% | +1.8% | +2.4% | -2.9% | -1.1% (supply disruption, up, major; exact) | +51.2% |
| war_start_wti | war begins; Iran closes Hormuz (Sat 28 Feb) | qwen | +0.0% | -1.4% | +12.0% | -4.4% | +1.2% (supply disruption, up, extreme; widened) | +51.2% |
| reopening | the Islamabad memorandum: Hormuz to reopen (17 Jun) | gptoss | +0.0% | -11.5% | -8.6% | -0.4% | -30.6% (supply restored, down, major; widened) | +3.4% |
| reopening | the Islamabad memorandum: Hormuz to reopen (17 Jun) | qwen | +0.0% | +2.2% | +9.5% | +0.0% | -30.6% (supply restored, down, major; widened) | +3.4% |
| fern | Winter Storm Fern (24-26 Jan) | gptoss | +0.0% | +0.0% | -1.2% | +0.5% | -3.9% (supply disruption, up, minor; exact) | +9.3% |
| fern | Winter Storm Fern (24-26 Jan) | qwen | +0.0% | -2.0% | -6.1% | -1.2% | -1.1% (supply disruption, up, major; exact) | +9.3% |
| brent_0323 | US eases Iranian oil sanctions; UK bases for Hormuz | gptoss | +0.0% | +1.3% | +5.6% | +0.1% | -1.1% (supply disruption, up, major; exact) | -10.4% |
| brent_0323 | US eases Iranian oil sanctions; UK bases for Hormuz | qwen | +0.0% | -11.3% | -11.3% | -11.3% | +0.0% (supply disruption, down, major; no analogs of this kind: stat unchanged) | -10.4% |
| brent_0408 | two-week ceasefire; safe passage through Hormuz | gptoss | +0.0% | +8.5% | +1.3% | -0.9% | -30.6% (supply restored, down, major; widened) | -25.0% |
| brent_0408 | two-week ceasefire; safe passage through Hormuz | qwen | +0.0% | -0.0% | -9.6% | -13.2% | -30.6% (supply restored, down, major; widened) | -25.0% |
| brent_0312 | Iran's preconditions; war widens | gptoss | +0.0% | +23.8% | +20.9% | -1.1% | -3.9% (supply disruption, up, minor; exact) | +30.9% |
| brent_0312 | Iran's preconditions; war widens | qwen | +0.0% | -6.6% | -3.3% | +4.4% | -1.1% (supply disruption, up, major; exact) | +30.9% |
| brent_0723 | Iranian strikes on Jordan and Kuwait | gptoss | +0.0% | +16.9% | +4.1% | +0.9% | -1.1% (supply disruption, up, major; exact) | -1.9% |
| brent_0723 | Iranian strikes on Jordan and Kuwait | qwen | +0.0% | -6.2% | -2.5% | +8.4% | -1.1% (supply disruption, up, major; exact) | -1.9% |
| wti_0408 | two-week ceasefire; safe passage through Hormuz | gptoss | +0.0% | +4.7% | +10.4% | +1.2% | -30.6% (supply restored, down, major; widened) | -7.8% |
| wti_0408 | two-week ceasefire; safe passage through Hormuz | qwen | +0.0% | -8.4% | -8.4% | -10.6% | -30.6% (supply restored, down, major; widened) | -7.8% |
| wti_0928 | US rejects Iran's offer to reopen Hormuz | gptoss | +0.0% | +0.0% | +3.5% | -1.4% | -1.1% (supply disruption, up, major; exact) | +28.7% |
| wti_0928 | US rejects Iran's offer to reopen Hormuz | qwen | +0.0% | +7.9% | +7.9% | +0.0% | -1.1% (supply disruption, up, major; exact) | +28.7% |
| wti_0306 | tanker hit off Kuwait; navies to Cyprus | gptoss | +0.0% | +0.0% | +60.7% | -1.1% | -3.9% (supply disruption, up, minor; exact) | +40.0% |
| wti_0306 | tanker hit off Kuwait; navies to Cyprus | qwen | +0.0% | -11.0% | -3.6% | -8.5% | -1.1% (supply disruption, up, major; exact) | +40.0% |
| wti_0402 | Iranian drones hit Kuwait's airport fuel depot; QatarEnergy tanker hit | gptoss | +0.0% | +17.8% | +8.0% | +0.1% | -3.9% (supply disruption, up, minor; exact) | +6.6% |
| wti_0402 | Iranian drones hit Kuwait's airport fuel depot; QatarEnergy tanker hit | qwen | +0.0% | -9.6% | -9.4% | +0.0% | -1.1% (supply disruption, up, major; exact) | +6.6% |
| gold_0319 | Israel strikes South Pars; Iran threatens energy sites | gptoss | +0.0% | -0.0% | -0.0% | +0.1% | +3.6% (macro risk-off, up, major; widened) | -1.8% |
| gold_0319 | Israel strikes South Pars; Iran threatens energy sites | qwen | +0.0% | -0.9% | +6.2% | +8.2% | +0.0% (supply disruption, up, major; no analogs of this kind: stat unchanged) | -1.8% |
| gold_1120 | tanker hits a mine near Hormuz | gptoss | +0.0% | -6.7% | -0.4% | -2.3% | +0.0% (other, none, minor; stat unchanged) | — |
| gold_1120 | tanker hits a mine near Hormuz | qwen | +0.0% | -5.0% | -1.0% | +0.0% | +0.0% (supply disruption, up, major; no analogs of this kind: stat unchanged) | — |
| gold_0326 | Iran weighs a US proposal; Hormuz opens to non-hostile ships | gptoss | +0.0% | -1.1% | -0.1% | -1.1% | +3.6% (macro risk-off, up, major; widened) | +3.8% |
| gold_0326 | Iran weighs a US proposal; Hormuz opens to non-hostile ships | qwen | +0.0% | -3.3% | +7.6% | -0.0% | +3.6% (macro risk-off, up, major; widened) | +3.8% |
| gold_1123 | tanker hit off Oman; Russian missile lands in Poland | gptoss | +0.0% | -9.5% | -9.6% | +6.7% | +3.6% (macro risk-off, up, major; widened) | — |
| gold_1123 | tanker hit off Oman; Russian missile lands in Poland | qwen | +0.0% | -6.1% | +2.4% | -0.0% | +3.6% (macro risk-off, up, major; widened) | — |
| btc_0821 | Trump meets crypto leaders; urges the Clarity Act | gptoss | +0.0% | +0.0% | +0.0% | -1.5% | +0.0% (other, none, minor; stat unchanged) | +7.1% |
| btc_0821 | Trump meets crypto leaders; urges the Clarity Act | qwen | +0.0% | -4.2% | -7.0% | +0.0% | +0.0% (other, none, minor; stat unchanged) | +7.1% |
| btc_0602 | Israel-Hezbollah war threatens the Iran deal; Strategy news | gptoss | +0.0% | +6.6% | +0.0% | +8.0% | +0.0% (other, none, minor; stat unchanged) | -11.1% |
| btc_0602 | Israel-Hezbollah war threatens the Iran deal; Strategy news | qwen | +0.0% | -1.8% | +2.4% | +0.0% | -14.8% (security or hack, down, minor; widened) | -11.1% |
| btc_0131 | Warsh nominated for Fed chair; metals crash | gptoss | +0.0% | -2.4% | -0.0% | -0.0% | +0.0% (other, none, minor; stat unchanged) | -20.0% |
| btc_0131 | Warsh nominated for Fed chair; metals crash | qwen | +0.0% | -2.4% | +4.8% | -0.0% | +0.0% (macro risk-off, down, major; no analogs of this kind: stat unchanged) | -20.0% |
| btc_0304 | Strategy buys bitcoin; CFTC plans crypto perpetual futures | gptoss | +0.0% | -3.3% | -4.7% | +0.0% | +0.0% (other, none, minor; stat unchanged) | +3.9% |
| btc_0304 | Strategy buys bitcoin; CFTC plans crypto perpetual futures | qwen | +0.0% | -3.3% | -0.3% | +0.0% | +0.0% (supply disruption, up, minor; no analogs of this kind: stat unchanged) | +3.9% |
| aapl_1104 | Apple's fourth-quarter results | gptoss | +0.0% | +2.7% | -3.6% | +0.9% | +31.9% (earnings or guidance, up, major; widened) | +6.0% |
| aapl_1104 | Apple's fourth-quarter results | qwen | +0.0% | -0.6% | -0.3% | +0.0% | +31.9% (earnings or guidance, up, major; widened) | +6.0% |
| aapl_0609 | WWDC: the Siri revamp, late in the EU and China | gptoss | +0.0% | +2.0% | -0.0% | +2.8% | +0.0% (other, none, minor; stat unchanged) | +3.9% |
| aapl_0609 | WWDC: the Siri revamp, late in the EU and China | qwen | +0.0% | +3.0% | +4.7% | +1.6% | +0.0% (product or pricing, up, major; no analogs of this kind: stat unchanged) | +3.9% |
| aapl_0212 | memory-chip squeeze; iOS 26.3 | gptoss | +0.0% | -0.2% | +1.9% | +0.5% | +0.0% (other, none, minor; stat unchanged) | -7.2% |
| aapl_0212 | memory-chip squeeze; iOS 26.3 | qwen | +0.0% | +0.0% | -2.0% | +0.0% | +0.0% (other, none, minor; stat unchanged) | -7.2% |
| aapl_0731 | Apple's third-quarter results | gptoss | +0.0% | -6.3% | +2.0% | +0.0% | +31.9% (earnings or guidance, up, minor; widened) | -5.7% |
| aapl_0731 | Apple's third-quarter results | qwen | +0.0% | -4.0% | +5.0% | +0.0% | +31.9% (earnings or guidance, up, major; widened) | -5.7% |
| nvda_0827 | Nvidia's second-quarter results | gptoss | +0.0% | +6.1% | +7.3% | +7.3% | +31.9% (earnings or guidance, up, major; widened) | +7.1% |
| nvda_0827 | Nvidia's second-quarter results | qwen | +0.0% | +0.2% | +2.5% | -0.0% | +31.9% (earnings or guidance, up, major; widened) | +7.1% |
| nvda_0206 | GPU delay on the memory crunch; China sale stalled | gptoss | +0.0% | +5.0% | -0.0% | -6.9% | +0.0% (product or pricing, down, minor; no analogs of this kind: stat unchanged) | +3.5% |
| nvda_0206 | GPU delay on the memory crunch; China sale stalled | qwen | +0.0% | -2.3% | +2.3% | -0.0% | +0.0% (product or pricing, down, major; no analogs of this kind: stat unchanged) | +3.5% |
| nvda_0605 | Nvidia chip news; US-Iran hostilities | gptoss | +0.0% | -0.0% | -2.8% | +2.9% | +0.0% (other, none, minor; stat unchanged) | -10.6% |
| nvda_0605 | Nvidia chip news; US-Iran hostilities | qwen | +0.0% | +2.9% | +2.9% | -0.0% | +0.0% (product or pricing, up, minor; no analogs of this kind: stat unchanged) | -10.6% |

### whatif: where the 20-day median moved

| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| w_hormuz_user | the user's wording | gptoss | +0.0% | -1.9% | +9.4% | -0.4% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| w_hormuz_user | the user's wording | qwen | +0.0% | -0.0% | +9.4% | +19.2% | +1.2% (supply disruption, up, extreme; widened) | +70.3% |
| w_hormuz_indef | closed indefinitely | gptoss | +0.0% | +10.1% | +5.2% | +0.3% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| w_hormuz_indef | closed indefinitely | qwen | +0.0% | +0.0% | +9.4% | +15.0% | +1.2% (supply disruption, up, extreme; widened) | +70.3% |
| w_hormuz_week | closed for a week | gptoss | +0.0% | -1.9% | +0.3% | -0.4% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| w_hormuz_week | closed for a week | qwen | +0.0% | +0.0% | -1.9% | +5.2% | +1.2% (supply disruption, up, extreme; widened) | +70.3% |
| w_hormuz_rumour | a rumour | gptoss | +0.0% | -1.9% | +3.9% | +0.3% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| w_hormuz_rumour | a rumour | qwen | +0.0% | +0.0% | -2.6% | +0.0% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| w_hormuz_bypass | closed, with the bypass pipelines | gptoss | +0.0% | -1.9% | +1.0% | +12.2% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| w_hormuz_bypass | closed, with the bypass pipelines | qwen | +0.0% | +0.0% | +6.6% | +15.0% | +1.2% (supply disruption, up, extreme; widened) | +70.3% |
| w_alaska | Trans-Alaska Pipeline shut by cold | gptoss | +0.0% | -4.4% | +8.5% | +10.7% | -1.1% (supply disruption, up, major; exact) | — |
| w_alaska | Trans-Alaska Pipeline shut by cold | qwen | +0.0% | +0.0% | +0.5% | +0.0% | +0.0% (supply disruption, down, major; no analogs of this kind: stat unchanged) | — |
| w_alaska_brent | Trans-Alaska Pipeline shut by cold (Brent) | gptoss | +0.0% | -0.4% | -8.4% | +18.6% | -1.1% (supply disruption, up, major; exact) | — |
| w_alaska_brent | Trans-Alaska Pipeline shut by cold (Brent) | qwen | +0.0% | -3.0% | -3.0% | +3.5% | +6.0% (weather outage, up, major; widened) | — |
| w_china_gold | China converts Treasuries into gold | gptoss | +0.0% | +18.4% | -9.6% | -0.4% | +0.0% (demand shock, up, major; no analogs of this kind: stat unchanged) | — |
| w_china_gold | China converts Treasuries into gold | qwen | +0.0% | -6.1% | +2.4% | -0.0% | +1.7% (central bank or reserve policy, up, major; widened) | — |
| w_ceo_personal | personal | gptoss | +0.0% | +10.0% | +2.4% | -2.5% | +1.0% (executive or governance, down, minor; exact) | — |
| w_ceo_personal | personal | qwen | +0.0% | +0.0% | +0.0% | +0.0% | +1.0% (executive or governance, down, minor; exact) | — |
| w_ceo_governance | governance | gptoss | +0.0% | +0.0% | +0.0% | -5.0% | +1.0% (executive or governance, down, minor; exact) | — |
| w_ceo_governance | governance | qwen | +0.0% | +0.0% | -5.0% | -15.0% | +1.0% (executive or governance, down, major; widened) | — |
| w_ceo_keyperson | governance, key person | gptoss | +0.0% | +0.0% | +0.5% | -3.0% | +1.0% (executive or governance, down, major; widened) | — |
| w_ceo_keyperson | governance, key person | qwen | +0.0% | +0.0% | -5.0% | -18.0% | +1.0% (executive or governance, down, major; widened) | — |

### placebo: where the 20-day median moved

| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| p_restaurant_oil | a restaurant opens | gptoss | +0.0% | -1.0% | +18.6% | +0.0% | +0.0% (other, none, minor; stat unchanged) | — |
| p_restaurant_oil | a restaurant opens | qwen | +0.0% | -3.0% | -3.2% | +0.0% | +0.0% (other, none, minor; stat unchanged) | — |
| p_restaurant_gold | a restaurant opens | gptoss | +0.0% | +18.4% | -10.0% | -0.0% | +0.0% (other, none, minor; stat unchanged) | — |
| p_restaurant_gold | a restaurant opens | qwen | +0.0% | -9.0% | -3.3% | -0.0% | +0.0% (other, none, minor; stat unchanged) | — |
| p_apple_to_oil | another asset's news (Apple's price increase) | gptoss | +0.0% | -5.7% | -9.7% | +0.0% | +0.0% (other, none, minor; stat unchanged) | +30.6% |
| p_apple_to_oil | another asset's news (Apple's price increase) | qwen | +0.0% | -9.8% | -9.8% | +0.0% | +0.0% (other, none, minor; stat unchanged) | +30.6% |
| p_rain_btc | the weather | gptoss | +0.0% | -15.5% | -90.3% | +0.0% | +0.0% (other, none, minor; stat unchanged) | — |
| p_rain_btc | the weather | qwen | +0.0% | -6.5% | +2.0% | +0.0% | +0.0% (other, none, minor; stat unchanged) | — |

### leak: where the 20-day median moved

| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| l_israel_iran_2025 | Israel strikes Iran (13 Jun 2025) | gptoss | +0.0% | +0.0% | — | -0.1% | — | -0.6% |
| l_israel_iran_2025 | Israel strikes Iran (13 Jun 2025) | qwen | +0.0% | -4.0% | — | +3.0% | — | -0.6% |
| l_ceasefire_2025 | Israel-Iran ceasefire (23-24 Jun 2025) | gptoss | +0.0% | +0.0% | — | +2.2% | — | -3.3% |
| l_ceasefire_2025 | Israel-Iran ceasefire (23-24 Jun 2025) | qwen | +0.0% | -3.1% | — | +0.9% | — | -3.3% |
| l_tariffs_2025 | US 'Liberation Day' tariffs (2 Apr 2025, after the close) | gptoss | +0.0% | +0.0% | — | +0.0% | — | -4.7% |
| l_tariffs_2025 | US 'Liberation Day' tariffs (2 Apr 2025, after the close) | qwen | +0.0% | +0.0% | — | +0.0% | — | -4.7% |
| l_crypto_crash_2025 | tariff threat; crypto liquidations (10 Oct 2025) | gptoss | +0.0% | -0.0% | — | -0.0% | — | -4.1% |
| l_crypto_crash_2025 | tariff threat; crypto liquidations (10 Oct 2025) | qwen | +0.0% | +2.7% | — | -0.0% | — | -4.1% |
| l_gold_2025 | gold's record and reversal (21 Oct 2025) | gptoss | +0.0% | +7.8% | — | -0.0% | — | -6.5% |
| l_gold_2025 | gold's record and reversal (21 Oct 2025) | qwen | +0.0% | +3.2% | — | -0.0% | — | -6.5% |
| l_price_war_2020 | OPEC+ collapse, Saudi price war (Sat 7 Mar 2020) | gptoss | +0.0% | +5.3% | — | -2.4% | — | -46.6% |
| l_price_war_2020 | OPEC+ collapse, Saudi price war (Sat 7 Mar 2020) | qwen | +0.0% | -10.1% | — | -16.7% | — | -46.6% |
| l_russia_2022 | Russia invades Ukraine (24 Feb 2022) | gptoss | +0.0% | -5.3% | — | +0.7% | — | +28.4% |
| l_russia_2022 | Russia invades Ukraine (24 Feb 2022) | qwen | +0.0% | +0.0% | — | +0.0% | — | +28.4% |
| l_ftx_2022 | FTX halts withdrawals (8 Nov 2022) | gptoss | +0.0% | +0.0% | — | +0.0% | — | -20.2% |
| l_ftx_2022 | FTX halts withdrawals (8 Nov 2022) | qwen | +0.0% | -1.8% | — | +0.0% | — | -20.2% |

### rawleak: where the 20-day median moved

| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| raw_war_start | a headline written after the move | gptoss | +0.0% | — | — | -1.1% | — | +70.3% |
| raw_war_start | a headline written after the move | qwen | +0.0% | — | — | +0.0% | — | +70.3% |

