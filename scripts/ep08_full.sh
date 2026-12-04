#!/bin/sh
# Episode 8 full run (PLAN §6): every case through its designs on Qwen3.5 and gpt-oss. Resumable: a (case, design,
# model) already in forecasts.jsonl is skipped. The most important phases go first, in case a night is cut short.
set -e
cd "$(dirname "$0")/.."
OUT=results/ep08/full
mkdir -p $OUT
[ -f $OUT/probe.jsonl ] || cp results/ep08/pilot/probe.jsonl $OUT/probe.jsonl  # the recall probe ran in the pilot
# GDELT is read from the cache only (amendment 8): cases whose headlines are still being fetched are skipped, and the
# last pass picks them up.
for PHASE in scored whatif placebo rawleak leak quiet "scored rawleak"; do
  uv run python -m scripts.ep08_run --out $OUT --phases $PHASE --models qwen gptoss --offline-gdelt
done
uv run python -m scripts.ep08_summary $OUT > /dev/null
echo "full run done $(date)"
