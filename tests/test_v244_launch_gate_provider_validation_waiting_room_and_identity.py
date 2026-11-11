from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branch_demo import providers
from branch_demo.providers import provider_validation_token_matches, validate_provider_for_ai_mj

PLAY_HTML = ROOT / 'branch_demo_static' / 'play.html'
TABLE_HTML = ROOT / 'branch_demo_static' / 'table.html'
PLAY_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.js'
TABLE_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'table.js'
ROUTER = ROOT / 'branch_demo' / 'router.py'
ENGINE = ROOT / 'branch_demo' / 'engine.py'


def test_table_vivante_identity_replaces_demo_facing_labels():
    play_html = PLAY_HTML.read_text(encoding='utf-8')
    table_html = TABLE_HTML.read_text(encoding='utf-8')
    assert 'Table Vivante — JDR IA' in play_html
    assert 'Table Vivante — joueur' in table_html
    assert 'LangSuite JDR Demo Branch' not in play_html
    assert 'Tabletop / JDR demo branch' not in play_html
    assert 'Open editor' not in play_html


def test_provider_validation_gate_is_non_openai_specific_and_blocks_launch_until_ok():
    play_html = PLAY_HTML.read_text(encoding='utf-8')
    play_js = PLAY_JS.read_text(encoding='utf-8')
    router = ROUTER.read_text(encoding='utf-8')
    assert 'validate-provider-button' in play_html
    assert 'Valider le provider MJ IA' in play_html
    assert 'OpenAI n’est pas obligatoire' in play_js or 'OpenAI n’est pas obligatoire' in play_html
    assert "'/provider/validate'" in router
    assert 'provider_validation_token_matches' in router
    assert 'AI MJ launch requires a successful validation' in router
    assert 'providerValidationToken' in play_js
    assert 'Créer la partie · verrouillé' in play_js


def test_provider_validation_token_matches_selected_provider(monkeypatch):
    def fake_call_chat_provider(**kwargs):
        return {'text': 'Une brume froide révèle une porte et un choix immédiat.'}

    monkeypatch.setattr(providers, 'call_chat_provider', fake_call_chat_provider)
    result = validate_provider_for_ai_mj(provider='ollama', model='qwen-local', base_url='http://127.0.0.1:11434')
    assert result['ok'] is True
    assert result['provider'] == 'ollama'
    assert provider_validation_token_matches(result['token'], provider='ollama', model='qwen-local', base_url='http://127.0.0.1:11434')
    assert not provider_validation_token_matches(result['token'], provider='openai', model='qwen-local', base_url='http://127.0.0.1:11434')


def test_launch_flow_waiting_room_and_setup_lock_exist():
    play_html = PLAY_HTML.read_text(encoding='utf-8')
    play_js = PLAY_JS.read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert 'launch-room-panel' in play_html
    assert 'Génération' in play_html and 'Salle d’attente' in play_html and 'Table' in play_html
    assert 'function renderLaunchRoom' in play_js
    assert 'lockedAfterLaunch' in ENGINE.read_text(encoding='utf-8')
    assert 'body.launch-committed #setup-panel' in css
    assert 'state.launchCommitted = true' in play_js


def test_player_vote_categories_and_lobby_chat_are_exposed_to_table():
    play_html = PLAY_HTML.read_text(encoding='utf-8')
    table_html = TABLE_HTML.read_text(encoding='utf-8')
    table_js = TABLE_JS.read_text(encoding='utf-8')
    router = ROUTER.read_text(encoding='utf-8')
    engine = ENGINE.read_text(encoding='utf-8')
    assert 'voteWorld' in play_html and 'voteRuleset' in play_html
    assert 'voteTableStyleMode' in play_html and 'voteSimpleCharacterProfile' in play_html
    assert 'table-parameter-votes' in table_html
    assert 'table-lobby-chat' in table_html
    assert 'function renderParameterVotes' in table_js
    assert 'function sendLobbyChat' in table_js
    assert "'/sessions/{session_id}/lobby/chat'" in router
    assert 'append_lobby_chat_message' in engine
