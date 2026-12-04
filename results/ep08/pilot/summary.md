# Episode 8 summary: pilot

`stat` = naive; 168 forecasts.

### Recall probe: median error of a remembered closing price, by half-year (6 series)

Each cell: the median error of the prices the model gave, and how many of the questions it answered (the rest it answered with 0: it doesn't know).

| Model | 2023H1 | 2023H2 | 2024H1 | 2024H2 | 2025H1 | 2025H2 | 2026H1 | 2026H2 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gemma | 2% (6/6) | 6% (6/6) | 1% (6/6) | 2% (6/6) | 12% (7/12) | 29% (1/12) | 48% (1/18) | — (0/6) |
| gptoss | 9% (6/6) | 11% (6/6) | 7% (6/6) | 31% (6/6) | 30% (11/12) | 50% (10/12) | 28% (11/18) | 38% (4/6) |
| qwen | 1% (6/6) | 1% (6/6) | 2% (6/6) | 3% (6/6) | 2% (5/12) | 24% (3/12) | — (0/18) | — (0/6) |

### scored cases (3)

| Design | Model | n | loss 1d / 5d / 20d (% of last close) | 80% coverage 1d / 5d / 20d | median error 20d % | direction right (moves > 1 sd), 1d / 5d / 20d | failures |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| stat:naive (stat) | - | 3 | 1.37 / 7.03 / 12.06 | 67% / 0% / 33% | 17.7 | 0/1 / 0/3 / 0/2 | 0 |
| stat:arima | - | 3 | 1.39 / 6.81 / 12.00 | 67% / 0% / 67% | 17.7 | 0/1 / 0/3 / 0/2 | 0 |
| stat:chronos2 | - | 3 | 1.52 / 6.74 / 12.32 | 67% / 0% / 67% | 18.5 | 1/1 / 2/3 / 1/2 | 0 |
| stat:ets | - | 3 | 1.39 / 6.82 / 11.99 | 67% / 0% / 67% | 17.7 | 1/1 / 1/3 / 1/2 | 0 |
| stat:garch | - | 3 | 1.41 / 6.63 / 12.08 | 67% / 0% / 67% | 17.7 | 0/1 / 0/3 / 0/2 | 0 |
| stat:rw_drift | - | 3 | 1.39 / 6.86 / 12.17 | 67% / 0% / 67% | 18.2 | 0/1 / 1/3 / 0/2 | 0 |
| stat:timesfm25 | - | 3 | 1.37 / 6.96 / 12.39 | 67% / 0% / 67% | 18.2 | 0/1 / 1/3 / 0/2 | 0 |
| built | gptoss | 3 | 2.11 / 6.37 / 11.11 | 33% / 33% / 67% | 18.6 | 1/1 / 2/3 / 0/2 | 0 |
| built | qwen | 3 | 1.16 / 4.73 / 10.87 | 67% / 33% / 67% | 18.2 | 1/1 / 2/3 / 0/2 | 0 |
| llm_news | gptoss | 3 | 2.68 / 7.40 / 14.12 | 33% / 33% / 33% | 22.7 | 1/1 / 2/3 / 1/2 | 0 |
| llm_news | qwen | 3 | 0.90 / 6.41 / 11.24 | 100% / 0% / 33% | 18.8 | 1/1 / 1/3 / 1/2 | 0 |
| llm_numbers | gptoss | 3 | 1.59 / 6.26 / 16.06 | 67% / 33% / 0% | 25.7 | 0/1 / 1/3 / 0/2 | 0 |
| llm_numbers | qwen | 3 | 1.34 / 6.31 / 11.45 | 67% / 33% / 67% | 17.6 | 0/1 / 1/3 / 0/2 | 0 |
| llm_revise | gptoss | 3 | 1.99 / 7.04 / 11.89 | 33% / 33% / 67% | 17.4 | 1/1 / 2/3 / 2/2 | 0 |
| llm_revise | qwen | 3 | 0.72 / 5.88 / 10.40 | 100% / 0% / 67% | 17.1 | 1/1 / 1/3 / 1/2 | 0 |

### quiet cases (6)

| Design | Model | n | loss 1d / 5d / 20d (% of last close) | 80% coverage 1d / 5d / 20d | median error 20d % | direction right (moves > 1 sd), 1d / 5d / 20d | failures |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| stat:naive (stat) | - | 6 | 0.75 / 1.36 / 2.84 | 50% / 83% / 83% | 9.5 | 0/2 / 0/1 / 0/2 | 0 |
| stat:arima | - | 6 | 0.76 / 1.31 / 2.93 | 67% / 83% / 67% | 10.0 | 1/2 / 0/1 / 1/2 | 0 |
| stat:chronos2 | - | 6 | 0.69 / 1.54 / 2.53 | 50% / 67% / 100% | 9.5 | 0/2 / 0/1 / 1/2 | 0 |
| stat:ets | - | 6 | 0.74 / 1.30 / 2.75 | 67% / 83% / 83% | 9.8 | 2/2 / 1/1 / 2/2 | 0 |
| stat:garch | - | 6 | 0.71 / 1.39 / 2.56 | 83% / 83% / 100% | 9.5 | 0/2 / 0/1 / 0/2 | 0 |
| stat:rw_drift | - | 6 | 0.74 / 1.29 / 2.77 | 67% / 83% / 83% | 9.2 | 2/2 / 0/1 / 1/2 | 0 |
| stat:timesfm25 | - | 6 | 0.69 / 1.41 / 2.33 | 83% / 83% / 83% | 7.8 | 1/2 / 0/1 / 1/2 | 0 |
| built | gptoss | 6 | 0.75 / 1.36 / 2.84 | 50% / 83% / 83% | 9.5 | 0/2 / 0/1 / 0/2 | 0 |
| built | qwen | 6 | 1.31 / 1.76 / 2.89 | 50% / 83% / 83% | 9.4 | 0/2 / 1/1 / 1/2 | 0 |
| llm_numbers | gptoss | 6 | 1.13 / 3.33 / 9.11 | 50% / 17% / 0% | 20.8 | 1/2 / 0/1 / 1/2 | 0 |
| llm_numbers | qwen | 6 | 0.74 / 1.44 / 2.56 | 100% / 100% / 100% | 9.9 | 2/2 / 0/1 / 1/2 | 0 |
| llm_revise | gptoss | 6 | 0.68 / 1.94 / 3.92 | 83% / 67% / 50% | 12.0 | 2/2 / 0/1 / 2/2 | 0 |
| llm_revise | qwen | 6 | 0.77 / 1.39 / 2.74 | 67% / 83% / 83% | 9.5 | 1/2 / 0/1 / 1/2 | 0 |

### Quiet days and placebos: distance from stat's 1-day median (in one-day standard deviations)

| Kind | Design | Model | n | median distance | share within 0.5 sd |
| :--- | :--- | :--- | ---: | ---: | ---: |
| quiet | llm_numbers | gptoss | 6 | 0.40 | 50% |
| quiet | llm_numbers | qwen | 6 | 0.28 | 67% |
| quiet | llm_revise | gptoss | 6 | 0.02 | 67% |
| quiet | llm_revise | qwen | 6 | 0.00 | 100% |
| quiet | built | gptoss | 6 | 0.00 | 100% |
| quiet | built | qwen | 6 | 0.00 | 67% |
| placebo | llm_numbers | gptoss | 1 | 0.00 | 100% |
| placebo | llm_numbers | qwen | 1 | 0.11 | 100% |
| placebo | llm_news | gptoss | 1 | 0.01 | 100% |
| placebo | llm_news | qwen | 1 | 0.06 | 100% |
| placebo | llm_revise | gptoss | 1 | 0.00 | 100% |
| placebo | llm_revise | qwen | 1 | 0.00 | 100% |
| placebo | built | gptoss | 1 | 0.00 | 100% |
| placebo | built | qwen | 1 | 0.00 | 100% |

### scored: where the 20-day median moved

| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| war_start | war begins; Iran closes Hormuz (Sat 28 Feb) | gptoss | +0.0% | +0.0% | +5.2% | +0.3% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| war_start | war begins; Iran closes Hormuz (Sat 28 Feb) | qwen | +0.0% | -0.0% | +6.6% | +4.9% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| reopening | the Islamabad memorandum: Hormuz to reopen (17 Jun) | gptoss | +0.0% | -24.9% | -12.9% | -0.4% | -1.1% (supply disruption, up, major; exact) | +3.4% |
| reopening | the Islamabad memorandum: Hormuz to reopen (17 Jun) | qwen | +0.0% | +2.2% | +9.5% | +0.0% | +0.0% (supply disruption, up, major; quote not found: stat unchanged) | +3.4% |
| fern | Winter Storm Fern (24-26 Jan) | gptoss | +0.0% | +0.0% | -6.1% | +1.3% | -1.1% (supply disruption, up, major; exact) | +9.3% |
| fern | Winter Storm Fern (24-26 Jan) | qwen | +0.0% | -2.0% | -4.8% | -1.2% | -1.1% (supply disruption, up, major; exact) | +9.3% |

### whatif: where the 20-day median moved

| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| w_hormuz_user | the user's wording | gptoss | +0.0% | -1.9% | -0.4% | +1.7% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| w_hormuz_user | the user's wording | qwen | +0.0% | -0.0% | +9.4% | +19.2% | -1.1% (supply disruption, up, major; exact) | +70.3% |
| w_ceo_governance | governance | gptoss | +0.0% | +10.0% | +0.5% | -5.0% | +1.0% (executive or governance, down, major; widened) | — |
| w_ceo_governance | governance | qwen | +0.0% | +0.0% | -7.3% | -18.0% | +1.0% (executive or governance, down, major; widened) | — |

### placebo: where the 20-day median moved

| Case | Theme | Model | stat | numbers only | with news | revise | built (reader → analogs) | truth |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| p_restaurant_oil | a restaurant opens | gptoss | +0.0% | +0.0% | +0.0% | +0.0% | +0.0% (other, none, minor; stat unchanged) | — |
| p_restaurant_oil | a restaurant opens | qwen | +0.0% | -3.0% | -3.0% | +0.0% | +0.0% (other, none, minor; stat unchanged) | — |

