#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN=${PYTHON_BIN:-python3}
ART="$ROOT/qa/artifacts/v295"
mkdir -p "$ART"
GRAPHWRITE_ROOT="$ROOT" "$PYTHON_BIN" "$ROOT/qa/jdr_open_scene_affordance_playtest.py" \
  --turns 12 --case investigation_open_scene --label v295-investigation \
  --output "$ART/investigation_open_scene.json"
GRAPHWRITE_ROOT="$ROOT" "$PYTHON_BIN" "$ROOT/qa/jdr_open_scene_affordance_playtest.py" \
  --turns 12 --case fantasy_open_scene --label v295-fantasy \
  --output "$ART/fantasy_open_scene.json"
GRAPHWRITE_ROOT="$ROOT" "$PYTHON_BIN" "$ROOT/qa/jdr_open_scene_affordance_playtest.py" \
  --turns 12 --case cyberpunk_open_scene --label v295-cyberpunk \
  --output "$ART/cyberpunk_open_scene.json"
"$PYTHON_BIN" "$ROOT/qa/jdr_open_scene_affordance_analyzer.py"
"$PYTHON_BIN" "$ROOT/qa/render_v295_open_scene_transcripts.py"
