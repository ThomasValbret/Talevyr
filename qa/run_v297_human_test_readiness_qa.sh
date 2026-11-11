#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PYTHON_BIN="${PYTHON_BIN:-python}"
PORT="${GRAPHWRITE_V297_QA_PORT:-8899}"
BASE_URL="http://127.0.0.1:${PORT}"
ARTIFACT_DIR="${GRAPHWRITE_V297_ARTIFACT_DIR:-$ROOT/qa/artifacts/v297}"
DB_PATH_QA="${GRAPHWRITE_V297_DB:-/tmp/graphwrite-rpg-v297-browser-qa.db}"
FIXTURE_JSON="${GRAPHWRITE_V297_FIXTURE:-/tmp/graphwrite-rpg-v297-browser-fixture.json}"
SERVER_LOG="${GRAPHWRITE_V297_SERVER_LOG:-/tmp/graphwrite-rpg-v297-browser-server.log}"
mkdir -p "$ARTIFACT_DIR"
rm -f "$DB_PATH_QA" "$DB_PATH_QA-shm" "$DB_PATH_QA-wal" "$FIXTURE_JSON"

"$PYTHON_BIN" qa/create_v297_browser_fixture.py --db "$DB_PATH_QA" --output "$FIXTURE_JSON" >"$ARTIFACT_DIR/browser_fixture.json"

DB_PATH="$DB_PATH_QA" GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 \
  "$PYTHON_BIN" -m uvicorn main:app --host 127.0.0.1 --port "$PORT" >"$SERVER_LOG" 2>&1 &
SERVER_PID=$!
cleanup() {
  kill "$SERVER_PID" 2>/dev/null || true
  wait "$SERVER_PID" 2>/dev/null || true
  rm -f "$DB_PATH_QA" "$DB_PATH_QA-shm" "$DB_PATH_QA-wal" "$FIXTURE_JSON"
}
trap cleanup EXIT

for _ in $(seq 1 120); do
  if curl -fsS "$BASE_URL/api/play/catalog" >/dev/null 2>&1; then
    break
  fi
  sleep 0.2
done
curl -fsS "$BASE_URL/api/play/catalog" >/dev/null

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v297_human_test_readiness_qa.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_scenario_pipeline_doctor.py \
  >"$ARTIFACT_DIR/scenario_pipeline_doctor.json"
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_human_test_readiness_probe.py \
  >"$ARTIFACT_DIR/readiness_probe.json"
PYTHONPATH=. "$PYTHON_BIN" qa/provider_doctor.py --no-network --json \
  --provider ollama --provider ollama_cloud --provider lm_studio \
  --provider llama_cpp --provider openai_compat --provider openai \
  >"$ARTIFACT_DIR/provider_doctor.json"

"$PYTHON_BIN" qa/jdr_human_test_ui_browser_qa.py \
  --base-url "$BASE_URL" \
  --session-file "$FIXTURE_JSON" \
  --output-dir "$ARTIFACT_DIR" \
  --output-json "$ARTIFACT_DIR/browser_qa.json"

node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
"$PYTHON_BIN" -m compileall -q branch_demo main.py qa/create_v297_browser_fixture.py \
  qa/jdr_human_test_ui_browser_qa.py qa/jdr_scenario_pipeline_doctor.py \
  qa/jdr_human_test_readiness_probe.py

# Explicitly keep an invalid resume URL on the setup shell. A redirect to an
# empty player table is a human-test blocker even when the API itself is healthy.
STATUS="$(curl -sS -o "$ARTIFACT_DIR/unknown_session_play.html" -w '%{http_code}' \
  "$BASE_URL/play?session=v297-session-does-not-exist")"
test "$STATUS" = "200"
grep -q 'Choix de jeu' "$ARTIFACT_DIR/unknown_session_play.html"
rm -f "$ARTIFACT_DIR/unknown_session_play.html"

"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
root = Path('qa/artifacts/v297')
checks = {
    'scenario': json.loads((root / 'scenario_pipeline_doctor.json').read_text()),
    'readiness': json.loads((root / 'readiness_probe.json').read_text()),
    'browser': json.loads((root / 'browser_qa.json').read_text()),
    'providers': json.loads((root / 'provider_doctor.json').read_text()),
}
assert checks['scenario']['status'] == 'ok', checks['scenario']
assert checks['readiness']['status'] == 'ok', checks['readiness']
assert checks['browser']['status'] == 'ok', checks['browser']
assert all(row['status'] != 'unknown_provider' for row in checks['providers']['providers']), checks['providers']
summary = {
    'version': 'v297_human_test_readiness_qa_summary_v1',
    'status': 'ok',
    'scenarioCases': len(checks['scenario']['cases']),
    'scriptedTurns': checks['readiness']['turnCount'],
    'injectedProviderFailures': checks['readiness']['providerCalls']['injectedFailures'],
    'browserChecks': len(checks['browser']['checks']),
    'browserScreenshots': len(checks['browser']['screenshots']),
    'providerContracts': len(checks['providers']['providers']),
    'truth': 'Scripted/no-network QA plus Chromium UI verification; this is not a human usability study or a real-provider quality claim.',
}
(root / 'final_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2))
PY
