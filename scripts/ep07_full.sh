#!/bin/sh
# Episode 7 full run: every design, one design at a time, each design's people side by side; then the replies and
# the tables (PLAN §6 sets the people).
#   sh scripts/ep07_full.sh > results/ep07/full.log 2>&1
#   PEOPLE="p0 p1 p2 p3" DESIGNS="graphiti letta" sh scripts/ep07_full.sh >> results/ep07/full.log 2>&1
set -e
cd "$(dirname "$0")/.."
date
uv run python -m scripts.ep07_run --run full ${DESIGNS:+--designs $DESIGNS} ${PEOPLE:+--people $PEOPLE}
uv run python -m scripts.ep07_run --run full --answers
uv run python -m scripts.ep07_summary --run full
echo "full done $(date)"
