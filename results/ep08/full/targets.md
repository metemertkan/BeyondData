# Episode 8 targets: full

`stat` = naive; 1523 forecasts.

### 1. Point-in-time

- Wikipedia revisions read: 232, all saved before their cutoff: **yes**.
- GDELT headlines returned: 379; first seen outside their window: 5 (GDELT answers up to its next 15-minute slot; dropped in code since amendment 11).
- GDELT headlines in the prompts: 93, all first seen inside their window: **yes**.
- Forecasts whose last close is the origin's close in the database: 1507 of 1507.
- Stored news texts the leak filter would cut further: 0.
- The hand check of every scored text: results/ep08/review.md.
- **Target 1: met.**

### 2–4. Per design

| Design | Model | 2. quiet: within 0.5 sd (≥95%) | 2. quiet: loss vs stat 1d / 5d / 20d (≤ +2%) | 3. scored: beats stat 5d / 20d (≥ 2/3) | 3. scored: 20d coverage (≥ 70%) | 4. placebos within 0.5 sd (all) | met |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| built | gptoss | 82% (60) | +29% / +23% / +6% | 10/27 / 6/25 | 10/25 (40%) | 4/4 | 1 of 3 |
| built | qwen | 60% (60) | +68% / +56% / -4% | 11/27 / 8/25 | 11/25 (44%) | 4/4 | 1 of 3 |
| llm_news | gptoss | — | — | 10/27 / 11/25 | 12/25 (48%) | 3/4 | 0 of 2 |
| llm_news | qwen | — | — | 13/27 / 13/25 | 19/25 (76%) | 3/4 | 0 of 2 |
| llm_numbers | gptoss | 82% (60) | +36% / +16% / +26% | 12/27 / 12/25 | 9/25 (36%) | 3/4 | 0 of 3 |
| llm_numbers | qwen | 83% (60) | +12% / +19% / +11% | 15/27 / 12/25 | 20/25 (80%) | 3/4 | 0 of 3 |
| llm_numbers_masked | gptoss | — | — | — | — | — | — |
| llm_numbers_masked | qwen | — | — | — | — | — | — |
| llm_revise | gptoss | 70% (60) | +10% / -1% / +4% | 10/27 / 11/25 | 13/25 (52%) | 4/4 | 1 of 3 |
| llm_revise | qwen | 95% (60) | -1% / +1% / -0% | 9/27 / 13/25 | 14/25 (56%) | 4/4 | 2 of 3 |
| stat:arima | - | 98% (60) | -0% / -3% / -3% | 17/27 / 13/25 | 15/25 (60%) | 4/4 | 2 of 3 |
| stat:chronos2 | - | 97% (60) | +1% / -4% / +3% | 14/27 / 13/25 | 17/25 (68%) | 3/4 | 0 of 3 |
| stat:ets | - | 100% (60) | -3% / -2% / -2% | 17/27 / 14/25 | 18/25 (72%) | 4/4 | 2 of 3 |
| stat:garch | - | 100% (60) | -5% / +0% / +0% | 18/27 / 11/25 | 19/25 (76%) | 4/4 | 2 of 3 |
| stat:rw_drift | - | 100% (60) | -3% / -0% / -1% | 18/27 / 14/25 | 18/25 (72%) | 4/4 | 2 of 3 |
| stat:timesfm25 | - | 100% (60) | -2% / -3% / -0% | 15/27 / 13/25 | 19/25 (76%) | 4/4 | 2 of 3 |

Targets 2–4 count only the parts a design ran (the quiet days ran llm_numbers, llm_revise and built; the scored events and placebos ran all of them).
