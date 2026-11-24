#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
PYTHON_BIN=${PYTHON_BIN:-python}
OUT="$ROOT/qa/artifacts/v296"
mkdir -p "$OUT"

for case_name in investigation_horror fantasy_adventure cyberpunk; do
  GRAPHWRITE_ROOT="$ROOT" "$PYTHON_BIN" "$ROOT/qa/jdr_inter_scene_persistence_playtest.py" \
    --case "$case_name" \
    --output "$OUT/${case_name}.json"
done

GRAPHWRITE_ROOT="$ROOT" "$PYTHON_BIN" "$ROOT/qa/jdr_inter_scene_persistence_analyzer.py" \
  --input "$OUT/investigation_horror.json" \
  --input "$OUT/fantasy_adventure.json" \
  --input "$OUT/cyberpunk.json" \
  --output "$OUT/final_analysis.json"

GRAPHWRITE_ROOT="$ROOT" "$PYTHON_BIN" "$ROOT/qa/render_v296_inter_scene_transcripts.py" \
  --input "$OUT/investigation_horror.json" \
  --input "$OUT/fantasy_adventure.json" \
  --input "$OUT/cyberpunk.json" \
  --output-dir "$OUT"
