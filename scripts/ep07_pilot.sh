#!/bin/sh
# Episode 7 pilot: every design for the 2 pilot people, one design at a time; then the replies and the tables.
#   sh scripts/ep07_pilot.sh > results/ep07/pilot.log 2>&1
set -e
cd "$(dirname "$0")/.."
date
uv run python -m scripts.ep07_run --run pilot ${DESIGNS:+--designs $DESIGNS}
uv run python -m scripts.ep07_run --run pilot --answers
uv run python -m scripts.ep07_summary --run pilot
echo "pilot done $(date)"
