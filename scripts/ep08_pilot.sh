#!/bin/sh
# Episode 8 pilot (PLAN §6): the recall probe for three models, then a few cases of each kind through every design.
set -e
cd "$(dirname "$0")/.."
OUT=results/ep08/pilot
uv run python -m scripts.ep08_run --out $OUT --phases probe --models qwen gptoss gemma
uv run python -m scripts.ep08_run --out $OUT --phases scored quiet whatif placebo --models qwen gptoss --quiet-per-series 1 \
  --only war_start fern reopening w_hormuz_user w_ceo_governance p_restaurant_oil \
         $(uv run python -c "from ts import cases; print(' '.join(c.id for c in cases.quiet_cases(cases.SCORED, 1)))")
uv run python -m scripts.ep08_summary $OUT > /dev/null
echo "pilot done $(date)"
