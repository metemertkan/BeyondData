# Episode 8, exploratory: built, widened but not shifted

Not a pre-registered design: added after reading the full run. Same reader answers, same analogs, the median left on stat's.

| Design | Model | scored: loss 1d / 5d / 20d | scored: 80% coverage 1d / 5d / 20d | scored: beats stat 5d / 20d | quiet: loss vs stat 1d / 5d / 20d | quiet: 80% coverage 1d / 5d / 20d |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| stat:naive | - | 3.29 / 4.12 / 5.90 | 7% / 30% / 52% | — | +0% / +0% / +0% | 62% / 88% / 63% |
| built | qwen | 2.51 / 3.35 / 6.25 | 30% / 44% / 44% | 11/27 / 8/25 | +68% / +56% / -4% | 63% / 70% / 68% |
| built | gptoss | 2.97 / 3.88 / 7.00 | 26% / 33% / 40% | 10/27 / 6/25 | +29% / +23% / +6% | 68% / 83% / 67% |
| built_widen | qwen | 2.93 / 3.69 / 4.83 | 19% / 44% / 60% | 14/27 / 6/25 | -3% / +1% / -3% | 78% / 90% / 68% |
| built_widen | gptoss | 2.98 / 3.99 / 5.22 | 11% / 41% / 60% | 14/27 / 6/25 | -1% / -3% / -1% | 73% / 88% / 70% |
