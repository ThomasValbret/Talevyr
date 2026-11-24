from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v264_momentum.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_v264_root_shell_wrappers_launch_jdr_without_tkinter_dependency():
    launch_wrapper = (ROOT / 'LangSuiteLauncher.sh').read_text(encoding='utf-8')
    root_launch = (ROOT / 'Launch-LangSuite.sh').read_text(encoding='utf-8')
    root_install = (ROOT / 'Install-LangSuite.sh').read_text(encoding='utf-8')
    root_stop = (ROOT / 'Stop-LangSuite.sh').read_text(encoding='utf-8')

    # v265 restores the graphical manager as the default LangSuiteLauncher.sh behavior.
    # The direct JDR terminal launch remains available through explicit --jdr / --terminal / --launch flags.
    assert 'exec python3 "$ROOT_DIR/LangSuiteLauncher.py" "$@"' in launch_wrapper
    assert '"${1:-}" == "--jdr"' in launch_wrapper
    assert 'exec bash "$ROOT_DIR/qa/linux/Launch-LangSuite.sh" --surface-mode jdr "$@"' in launch_wrapper
    assert 'exec bash "$ROOT_DIR/qa/linux/Launch-LangSuite.sh" --surface-mode jdr "$@"' in root_launch
    assert 'exec bash "$ROOT_DIR/qa/linux/Install-LangSuite.sh" --surface-mode jdr "$@"' in root_install
    assert 'exec bash "$ROOT_DIR/qa/linux/Stop-LangSuite.sh" "$@"' in root_stop


def test_v264_dry_run_root_launcher_keeps_project_root_import_path():
    text = (ROOT / 'qa' / 'linux' / 'Launch-LangSuite.sh').read_text(encoding='utf-8')
    assert 'PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)' in text
    assert '(cd "$PROJECT_ROOT" && "$PYTHON_EXE" -c "import main; print(\'backend import ok\')")' in text


def test_v264_conversation_reply_exposes_ambient_next_step_not_runtime_label():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v264 conversation momentum',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': False,
        'joinCode': 'conv264',
        'managerCode': 'host264',
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 264,
    }))
    sid = created['sessionId']
    actor_id = created['state']['actors']['humans'][0]['id']
    npc_id = created['state']['actors']['npcs'][0]['id']

    spoken = _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': actor_id,
        'text': 'Je dis au témoin : « Bonsoir, je viens en paix. »',
        'expressionClass': 'roleplay_utterance',
        'addressedToActorId': npc_id,
    }))
    loop = spoken['state']['conversationLoop']
    momentum = loop['conversationMomentum']
    assert momentum['version'] == 'conversation_momentum_v1'
    assert momentum['ambientOnly'] is True
    assert momentum['status'] == 'awaiting_table_reply'
    assert momentum['prompt']
    assert 'responseRoute' not in momentum
    assert momentum['suggestedMoves']
    assert loop['lastBeat']['conversationMomentum']['recommendedNext'] == momentum['recommendedNext']

    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    assert sync['turnLoop']['conversationMomentum']['prompt'] == momentum['prompt']


def test_v264_table_surface_renders_momentum_prompt_and_keeps_regie_collapsed():
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert 'tabletop-momentum-prompt' in table_js
    assert 'Suite naturelle' in table_js
    assert 'momentum.suggestedMoves' in table_js
    assert 'Afficher la régie technique' in table_js
    assert 'v264 — player-facing conversation momentum' in css
