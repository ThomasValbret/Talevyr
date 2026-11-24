from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v275_round_three_ai_narrative_response.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

import branch_demo.engine as engine


def _active_actor(state: dict[str, Any]) -> dict[str, Any]:
    actor_id = str((state.get('runtimeTurnState') or {}).get('activeActorId') or '')
    return engine._get_actor_by_id(state, actor_id) or {}


def test_v275_two_ai_players_answer_human_narrative_then_reach_round_three(monkeypatch) -> None:
    provider_prompts: list[str] = []

    def fake_provider(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        provider_prompts.append(prompt)
        if 'Return one short third-person action line' in prompt:
            actor_name = prompt.split('Actor:', 1)[1].splitlines()[0].strip()
            if actor_name == 'Bram':
                text = f'{actor_name} inspecte le panneau marqué par la table et compare le détail au récit humain.'
            else:
                text = f'{actor_name} se place près du panneau, désigne le détail au groupe et prépare une réponse commune.'
            return {'text': text, 'provider': 'qa', 'model': 'qa'}
        return {
            'text': 'Le MJ décrit une conséquence narrative précise, maintient la tension et rend la main à la table.',
            'provider': 'qa',
            'model': 'qa',
        }

    monkeypatch.setattr(engine, 'call_chat_provider', fake_provider)

    created = engine.create_game_session({
        'campaignName': 'v275 round three narrative response',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {
                'id': 'ai_bram',
                'name': 'Bram',
                'role': 'investigator',
                'biography': 'Il relie les indices matériels avant de conclure.',
                'rulesSheet': {'skills': [{'name': 'search', 'value': 3}], 'resources': []},
            },
            {
                'id': 'ai_sable',
                'name': 'Sable',
                'role': 'support',
                'biography': 'Elle maintient une réponse commune et lisible.',
                'rulesSheet': {'skills': [], 'resources': []},
            },
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 27501,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'clockTarget': 12},
    })
    session_id = created['sessionId']
    initial = created['state']
    human_id = initial['actors']['humans'][0]['id']
    ai_ids = [row['id'] for row in initial['actors']['aiPlayers']]
    turn_order = list(initial['runtimeTurnState']['turnOrder'])

    assert turn_order == [human_id, *ai_ids]
    assert len(ai_ids) == 2

    human_actions = {
        1: 'Je montre le panneau brûlant et raconte que le double signal s’est interrompu devant nous.',
        2: 'Je noue un ruban rouge sur le câble intact afin que les compagnons coordonnent la prochaine vérification.',
    }
    human_reactions_skipped = 0

    for round_no in (1, 2):
        before_human = engine.get_game_session(session_id)['state']
        assert before_human['runtimeTurnState']['round'] == round_no
        assert before_human['runtimeTurnState']['activeActorId'] == human_id
        assert _active_actor(before_human)['type'] == 'human'

        engine.submit_action(session_id, {
            'actorId': human_id,
            'actionId': 'freeform',
            'expressionClass': 'declared_intent',
            'text': human_actions[round_no],
        })

        for ai_id in ai_ids:
            before_ai = engine.get_game_session(session_id)['state']
            assert before_ai['runtimeTurnState']['round'] == round_no
            assert before_ai['runtimeTurnState']['activeActorId'] == ai_id
            assert _active_actor(before_ai)['type'] == 'ai'
            engine.advance_ai_table(session_id, steps=1)
            after_ai = engine.get_game_session(session_id)['state']
            if bool(((after_ai.get('runtimeTurnState') or {}).get('reactionWindow') or {}).get('open')):
                # The human explicitly declines an offered reaction.  v275 keeps
                # this choice human instead of silently accelerating past it.
                engine.submit_reaction(session_id, {'skip': True})
                human_reactions_skipped += 1

    final = engine.get_game_session(session_id)['state']
    turn_state = final['runtimeTurnState']
    assert final['scene']['status'] == 'active'
    assert turn_state['round'] == 3
    assert turn_state['turnCursor'] == 0
    assert turn_state['activeActorId'] == human_id
    assert _active_actor(final)['type'] == 'human'

    ai_actions = [
        row for row in final['history']
        if row.get('type') == 'ai'
        and (row.get('details') or {}).get('messageClass') == 'ai_turn_action'
    ]
    assert len(ai_actions) == 4
    assert {row.get('speaker') for row in ai_actions} == {'Bram', 'Sable'}
    assert [row['details']['aiResponseContext']['sourceRound'] for row in ai_actions] == [1, 1, 2, 2]
    for row in ai_actions:
        context = row['details']['aiResponseContext']
        assert context['version'] == 'ai_player_narrative_response_v1'
        assert context['contextBound'] is True
        assert context['humanInput']['text'] in human_actions.values()
        assert context['narrativeStimulus']['text']

    ai_prompts = [
        prompt for prompt in provider_prompts
        if 'Return one short third-person action line' in prompt
    ]
    assert len(ai_prompts) == 4
    assert all('Human narrative/action to answer:' in prompt for prompt in ai_prompts)
    assert all('Latest public narrative/world response:' in prompt for prompt in ai_prompts)
    assert sum(human_actions[1] in prompt for prompt in ai_prompts) == 2
    assert sum(human_actions[2] in prompt for prompt in ai_prompts) == 2

    # Bram chooses an uncertain inspection in both rounds.  It is resolved as
    # an AI search action; any resulting human reaction remains explicit.
    assert [row['details']['actionId'] for row in ai_actions] == ['search', 'freeform', 'search', 'freeform']
    assert human_reactions_skipped == 1
    assert not (final.get('rollArbitration') or {}).get('pendingRequests')

    feed = engine._build_table_narrative_feed(final, limit=50)['feed']
    visible_ai_actions = [
        row for row in feed
        if row.get('kind') == 'ai_player' and row.get('source') == 'ai_turn_action'
    ]
    assert len(visible_ai_actions) == 4
    assert [row.get('speaker') for row in visible_ai_actions] == ['Bram', 'Sable', 'Bram', 'Sable']


def test_v275_docs_record_round_three_ai_response_contract() -> None:
    report = (ROOT / 'v275_round_three_ai_narrative_response_pass_report.md').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_round_three_ai_narrative_response_guide.md').read_text(encoding='utf-8')
    notebook = (ROOT / 'docs' / 'jdr_lab_notebook.md').read_text(encoding='utf-8')
    assert 'humain → PJ IA 1 → PJ IA 2' in report
    assert 'ai_player_narrative_response_v1' in guide
    assert 'v275' in notebook
