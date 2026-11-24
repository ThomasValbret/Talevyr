from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/graphwrite_rpg_v297_readiness.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from db.database import init_db
import branch_demo.engine as engine
from core.provider_contracts import provider_default_api_base_url, provider_default_api_key_env


@pytest.fixture(autouse=True)
def _clean_db() -> None:
    TEST_DB.unlink(missing_ok=True)
    init_db()
    yield
    TEST_DB.unlink(missing_ok=True)


def _generated_session(**overrides):
    payload = {
        'campaignName': 'v297 QA table',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'npcEnabled': True,
        'gmMode': 'ai_gm',
        'stagedLaunch': False,
        'provider': 'ollama_cloud',
        'model': 'qa-cloud-model',
        'baseUrl': 'https://ollama.com/api',
        'apiKeyEnv': 'OLLAMA_API_KEY',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'balanced'},
        'scenarioMode': 'generate',
        'gameTypes': ['investigation', 'horror'],
        'settingGenre': 'realistic',
        'era': 'industrial',
        'language': 'fr',
        'seed': 29701,
    }
    payload.update(overrides)
    return engine.create_game_session(payload)


def test_player_projection_is_allowlisted_and_contains_no_gm_backstage() -> None:
    created = _generated_session()
    state = created['state']
    actor_id = state['actors']['humans'][0]['id']
    hidden_truth = state['preparedScenario']['hiddenTruth']
    view = engine.get_game_view(created['sessionId'], actor_id=actor_id)
    player_state = view['state']
    assert set(player_state) <= {
        'version', 'projectId', 'sessionId', 'meta', 'config', 'ruleSystem',
        'actors', 'scene', 'history', 'diceTray', 'lobby',
    }
    blob = json.dumps(view, ensure_ascii=False)
    assert hidden_truth not in blob
    for forbidden in (
        'preparedScenario', 'promptDossier', 'campaignFoundry', 'hiddenArchitecture',
        'gmPrepRuntime', 'gmRegieMemory', 'providerScenarioPlan', 'providerOverlay',
        'preparedSummary',
    ):
        assert forbidden not in blob
    assert 'front' not in player_state['scene']
    assert 'preparedSummary' not in player_state['scene']


def test_host_game_provider_and_party_choices_survive_generation() -> None:
    created = _generated_session(
        humanPlayers=2,
        aiPlayers=3,
        provider='openai_compat',
        model='compat-model',
        baseUrl='http://127.0.0.1:9999/v1',
        apiKeyEnv='COMPAT_KEY',
        gameTypes=['adventure'],
        settingGenre='steampunk',
        era='industrial',
        generationCostPolicy={'profile': 'rich'},
        seed=29702,
    )
    state = created['state']
    launch = state['meta']['launchIntent']
    assert launch['gameTypes'] == ['adventure']
    assert launch['settingGenre'] == 'steampunk'
    assert launch['era'] == 'industrial'
    assert state['config']['humanPlayers'] == 2
    assert state['config']['aiPlayers'] == 3
    assert state['provider']['provider'] == 'openai_compat'
    assert state['provider']['model'] == 'compat-model'
    assert state['provider']['baseUrl'] == 'http://127.0.0.1:9999/v1'
    assert state['provider']['apiKeyEnv'] == 'COMPAT_KEY'
    assert state['config']['generationCostPolicy']['profile'] == 'rich'
    assert state['preparedScenario']['partyIntegration']['partySize'] == 5


def test_all_supported_provider_defaults_are_explicit() -> None:
    expected = {
        'ollama': ('http://127.0.0.1:11434', ''),
        'ollama_cloud': ('https://ollama.com/api', 'OLLAMA_API_KEY'),
        'lm_studio': ('http://127.0.0.1:1234/v1', 'OPENAI_API_KEY'),
        'llama_cpp': ('http://127.0.0.1:8080/v1', 'OPENAI_API_KEY'),
        'openai': ('https://api.openai.com/v1', 'OPENAI_API_KEY'),
    }
    for provider, (url, env_name) in expected.items():
        assert provider_default_api_base_url(provider) == url
        assert provider_default_api_key_env(provider) == env_name


def test_scenario_pipeline_doctor_passes_without_network() -> None:
    proc = subprocess.run(
        [sys.executable, 'qa/jdr_scenario_pipeline_doctor.py'],
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=45,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload['status'] == 'ok'
    assert payload['providerNetworkCalls'] == 0
    assert len(payload['cases']) == 5


def test_setup_visually_separates_game_choices_from_provider_configuration() -> None:
    html = (ROOT / 'branch_demo_static/play.html').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static/play-assets/play.css').read_text(encoding='utf-8')
    assert 'class="prep-section game-intent-card"' in html
    assert 'class="prep-section provider-domain-card"' in html
    assert "content: 'Ce que vous allez jouer'" in css
    assert 'L’IA du maître du jeu' in html
    assert html.index('game-intent-card') < html.index('provider-domain-card')
    assert '#setup-panel.simple-mode' in css
    assert 'grid-template-columns: minmax(0, 1.35fr) minmax(250px, .65fr)' in css
    assert '.provider-streaming-mode-card' in css


def test_waiting_room_copy_is_human_readable_and_technical_details_are_collapsed() -> None:
    js = (ROOT / 'branch_demo_static/play-assets/play.js').read_text(encoding='utf-8')
    campaign = (ROOT / 'branch_demo_static/play-assets/campaign-ui.js').read_text(encoding='utf-8')
    assert 'Les tâches terminées sont enregistrées côté serveur' in campaign
    assert 'Le serveur doit rester disponible' in campaign
    assert 'De l’idée à la première scène' in campaign
    assert 'Les joueurs finalisent leurs fiches' in campaign
    assert '<details class="launch-technical-details">' in js
    assert 'Gestion manuelle des phases' in campaign
    assert 'data-launch-progress-phase' not in js
    assert 'Les résultats déjà obtenus sont conservés' in js


def test_player_table_is_player_first_themed_and_recovery_is_collapsed() -> None:
    html = (ROOT / 'branch_demo_static/table.html').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static/play-assets/play.css').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static/play-assets/table.js').read_text(encoding='utf-8')
    for element_id in (
        'table-narrative-feed', 'table-declaration-input', 'table-character-sheet',
        'table-player-inventory', 'table-player-notes', 'table-last-roll',
        'table-journal-details', 'table-recovery-tools',
    ):
        assert f'id="{element_id}"' in html
    assert '<details id="table-journal-details"' in html
    assert '<details id="table-recovery-tools"' in html
    assert 'technical-hidden' in html
    assert '@keyframes tableDieTumble' in css
    assert '[data-table-theme="parchment"]' in css
    assert '[data-table-theme="orbital"]' in css
    assert 'suggestedTableTheme' in js
    assert 'graphwrite_rpg_player_notes' in js
    assert 'providerOverlay' not in html
    assert 'hiddenTruth' not in html


def test_declaration_failures_preserve_text_and_explain_recovery() -> None:
    js = (ROOT / 'branch_demo_static/play-assets/table.js').read_text(encoding='utf-8')
    assert 'Votre déclaration est conservée' in js
    assert 'La table a avancé pendant votre envoi' in js
    assert 'Le provider ou le serveur n’a pas répondu correctement' in js
    assert 'actualiser, changer de provider côté hôte ou utiliser les outils de reprise' in js


def test_simple_mode_hides_technical_provider_and_governance_surfaces() -> None:
    css = (ROOT / 'branch_demo_static/play-assets/play.css').read_text(encoding='utf-8')
    required = (
        '#setup-panel.simple-mode .provider-streaming-mode-card',
        '#setup-panel.simple-mode .clarification-policy-card',
        '#setup-panel.simple-mode .ai-launch-section',
    )
    for selector in required:
        assert selector in css


def test_v297_version_is_exposed_consistently() -> None:
    pyproject = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'version = "0.2.97"' in pyproject
    assert 'version="0.2.97"' in main


def test_public_lobby_sync_and_secret_roll_do_not_expose_backstage() -> None:
    created = _generated_session()
    sid = created['sessionId']
    hidden_truth = created['state']['preparedScenario']['hiddenTruth']

    lobby = engine.get_lobby_state(sid, public=True)
    lobby_blob = json.dumps(lobby, ensure_ascii=False)
    assert hidden_truth not in lobby_blob
    for forbidden in ('campaignFoundry', 'worldFoundry', 'promptDossier', 'preparedScenario'):
        assert forbidden not in lobby_blob

    requested = engine.request_table_roll(
        sid,
        actor_id='',
        formula='1d100',
        label='secret QA',
        visibility='secret_gm',
        requested_by='gm',
        reason='v297 secret check',
    )
    engine.roll_dice_on_table(sid, request_id=requested['request']['id'])
    sync_blob = json.dumps(engine.get_table_sync(sid), ensure_ascii=False)
    assert 'secret_gm_roll' not in sync_blob
    assert 'Résolution secrète MJ' not in sync_blob
    assert requested['request']['id'] not in sync_blob


def test_live_player_table_keeps_access_and_lobby_in_collapsed_menu() -> None:
    table = (ROOT / 'branch_demo_static/table.html').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static/play-assets/play.css').read_text(encoding='utf-8')
    html = (ROOT / 'branch_demo_static/play.html').read_text(encoding='utf-8')
    menu = table.split('<details class="table-settings" id="table-settings">', 1)[1].split('</details>', 1)[0]
    assert 'id="toggle-table-join-details"' in menu
    assert 'id="toggle-table-details"' in menu
    assert '#setup-panel.simple-mode .legacy-launch-options' in css
    assert 'Activer les PNJ' in html
    assert 'Recharger les parties récentes' in html


def test_unknown_play_session_does_not_redirect_to_an_empty_table() -> None:
    from fastapi.testclient import TestClient
    from main import app

    response = TestClient(app).get('/play?session=v297-session-does-not-exist', follow_redirects=False)
    assert response.status_code == 200
    assert '/table?session=' not in str(response.headers.get('location') or '')
    assert 'Choix de jeu' in response.text


def test_launch_room_has_a_real_visibility_helper_and_no_reference_error() -> None:
    js = (ROOT / 'branch_demo_static/play-assets/play.js').read_text(encoding='utf-8')
    assert 'function setHidden(element, hidden)' in js
    assert "element.classList.toggle('hidden', shouldHide)" in js
    assert 'function renderLaunchRoom(session)' in js


def test_waiting_room_hides_the_legacy_play_surface_and_collapses_vote_details() -> None:
    js = (ROOT / 'branch_demo_static/play-assets/play.js').read_text(encoding='utf-8')
    html = (ROOT / 'branch_demo_static/play.html').read_text(encoding='utf-8')
    assert "setHidden(els.playPanel, lobbyPhase !== 'in_play')" in js
    assert 'launch-room-votes-details' in js
    assert 'Les choix de l’hôte restent appliqués' in js
    assert 'Le salon des joueurs' in html
