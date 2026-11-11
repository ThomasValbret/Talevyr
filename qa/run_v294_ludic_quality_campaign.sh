#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ART="$ROOT/qa/artifacts/v294"
mkdir -p "$ART"
GRAPHWRITE_ROOT="$ROOT" python "$ROOT/qa/jdr_one_hour_multi_mode_playtest.py" --turns 20 --case investigation_horror_realistic --label v294-investigation --output "$ART/investigation_horror_one_hour.json"
GRAPHWRITE_ROOT="$ROOT" python "$ROOT/qa/jdr_one_hour_multi_mode_playtest.py" --turns 18 --case fantasy_adventure --label v294-fantasy --output "$ART/fantasy_adventure_one_hour.json"
GRAPHWRITE_ROOT="$ROOT" python "$ROOT/qa/jdr_one_hour_multi_mode_playtest.py" --turns 20 --case cyberpunk --label v294-cyberpunk --output "$ART/cyberpunk_one_hour.json"
python "$ROOT/qa/jdr_ludic_quality_analyzer.py"
python "$ROOT/qa/render_v294_playtest_transcripts.py"
