#!/usr/bin/env bash
# Usage: scripts/benchmark.sh data/ad_data.csv [workers...]
# Runs the CLI once per worker count and prints wall time and peak memory.
set -euo pipefail

input="${1:?usage: benchmark.sh <csv> [workers...]}"
shift
if [[ $# -gt 0 ]]; then
  worker_counts=("$@")
else
  worker_counts=(1 4 8)
fi

if [[ "$(uname)" == "Darwin" ]]; then
  time_cmd=(/usr/bin/time -l)
else
  time_cmd=(/usr/bin/time -v)
fi

echo "# $(date -u +%FT%TZ) | $(uname -sm) | input: $input ($(du -h "$input" | cut -f1))"
for workers in "${worker_counts[@]}"; do
  out="$(mktemp -d)"
  echo "## workers=$workers"
  "${time_cmd[@]}" python aggregator.py --input "$input" --output "$out" --workers "$workers" 2>&1 \
    | grep -Ei "rows aggregated|real|elapsed|maximum resident"
  rm -rf "$out"
done
