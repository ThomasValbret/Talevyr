from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_setup_exposes_single_human_with_ai_party_and_ai_gm_as_default_contract() -> None:
    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    assert 'name="humanPlayers" min="0" max="6" value="1"' in html
    assert 'name="aiPlayers" min="0" max="6" value="1"' in html
    assert '<option value="ai_gm" selected>AI GM</option>' in html
    assert 'un seul humain peut jouer avec plusieurs PJ IA et un MJ IA' in html


def test_provider_backed_corridor_uses_one_human_and_multiple_ai_player_characters() -> None:
    corridor = (ROOT / 'tests' / 'test_v271_full_launch_corridor_turn2_qa.py').read_text(encoding='utf-8')
    assert "'humanPlayers': 1" in corridor
    assert "'aiPlayers': 2" in corridor
    assert "assert len(state['actors']['humans']) == 1" in corridor
    assert "assert len(state['actors']['aiPlayers']) == 2" in corridor
    assert "assert final['turnLoop']['round'] >= 2" in corridor
