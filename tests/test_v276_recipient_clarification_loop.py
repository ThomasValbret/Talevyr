from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v276_recipient_clarification.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)

import branch_demo.engine as engine


def _session(*, humans: int = 1, ai: int = 1, max_attempts: int = 3, vote_mode: str = 'majority', seed: int = 27601):
    return engine.create_game_session({
        'campaignName': f'v276 clarification {seed}',
        'humanPlayers': humans,
        'aiPlayers': ai,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': seed,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'clockTarget': 12},
        'clarificationPolicy': {
            'enabled': True,
            'mode': 'legacy_two_stage',
            'maxAttempts': max_attempts,
            'skipVoteMode': vote_mode,
        },
    })


def _input_from_stage_one(prompt: str) -> str:
    return prompt.rsplit('Input:\n', 1)[-1].split('\nReturn exactly', 1)[0].strip()


def _original_from_stage_two(prompt: str) -> str:
    return prompt.rsplit('Original input:\n', 1)[-1].split('\nReturn one concise', 1)[0].strip()


def test_v276_unclear_human_line_waits_then_reformulates_for_ai_player() -> None:
    prompts: list[str] = []

    def fake_provider(**kwargs):
        prompt_text = str(kwargs.get('user_prompt') or '')
        prompts.append(prompt_text)
        if '[CLARITY_GATE_STAGE_1]' in prompt_text:
            source = _input_from_stage_one(prompt_text).lower()
            if source in {'ça.', 'ça', 'comme ça'}:
                return {'text': 'VERDICT: UNCLEAR\nCONFIDENCE: 0.98\nREASON: référent absent\nQUESTION: Peux-tu préciser ce que « ça » désigne ?'}
            return {'text': 'VERDICT: CLEAR\nCONFIDENCE: 0.96\nREASON: demande et objet identifiables\nQUESTION:'}
        if '[CLARITY_GATE_STAGE_2]' in prompt_text:
            original = _original_from_stage_two(prompt_text)
            return {'text': f'UNDERSTOOD: Pour Sable, en tenant compte de son rôle de soutien : {original}'}
        if 'one short in-character response' in prompt_text:
            return {'text': 'Je comprends : je maintiens le câble pendant que tu vérifies le signal.'}
        return {'text': 'Le MJ laisse la demande atteindre Sable et garde la scène ouverte.'}

    with patch.object(engine, 'call_chat_provider', fake_provider):
        created = _session(seed=27611)
        sid = created['sessionId']
        human_id = created['state']['actors']['humans'][0]['id']
        ai_actor = created['state']['actors']['aiPlayers'][0]
        before_turn = int(created['state']['turn'])
        before_progress = int(created['state']['scene']['progress'])

        first = engine.submit_action(sid, {
            'actorId': human_id,
            'text': 'Ça.',
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': ai_actor['id'],
        })
        pending = first['state']['clarificationRuntime']['pending']
        assert first['state']['clarificationRuntime']['status'] == 'awaiting_repeat'
        assert pending['recipientKind'] == 'ai_player'
        assert pending['recipientActorId'] == ai_actor['id']
        assert pending['attemptCount'] == 1
        assert int(first['state']['turn']) == before_turn
        assert int(first['state']['scene']['progress']) == before_progress
        assert first['state']['runtimeTurnState']['activeActorId'] == human_id
        assert first['state']['history'][-1]['details']['messageClass'] == 'clarification_request'
        assert first['state']['history'][-1]['speaker'] == ai_actor['name']
        try:
            engine.continue_table_conversation(sid, actor_id=human_id, reason='Réponds quand même.')
        except ValueError as exc:
            assert 'clarification' in str(exc)
        else:
            raise AssertionError('conversation continuation must not bypass a pending clarification')
        try:
            engine.skip_current_turn(sid, actor_id=human_id, reason='bypass')
        except ValueError as exc:
            assert 'clarification' in str(exc)
        else:
            raise AssertionError('manual skip must not bypass the configured human vote')

        player_view = engine.get_game_view(sid, actor_id=human_id)
        assert 'clarificationRuntime' not in player_view['state']
        assert player_view['view']['clarification']['pending']['viewerCanRepeat'] is True
        assert player_view['view']['clarification']['pending']['attemptsRemaining'] == 2

        clear_text = 'Sable, peux-tu tenir le câble rouge pendant que je vérifie si le signal revient ?'
        second = engine.submit_action(sid, {
            'actorId': human_id,
            'text': clear_text,
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': ai_actor['id'],
        })
        runtime = second['state']['clarificationRuntime']
        assert runtime['status'] == 'accepted'
        assert runtime['pending'] is None
        assert runtime['lastOutcome']['attemptCount'] == 2
        assert runtime['lastOutcome']['contextualizedInput'].startswith('Pour Sable')
        assert clear_text in [row.get('text') for row in second['state']['history']]
        assert not any('tenant compte de son rôle' in str(row.get('text') or '') for row in second['state']['history'])
        assert any(row.get('type') == 'ai' and row.get('speaker') == ai_actor['name'] for row in second['state']['history'])

    judge_prompts = [row for row in prompts if '[CLARITY_GATE_STAGE_1]' in row]
    rephrase_prompts = [row for row in prompts if '[CLARITY_GATE_STAGE_2]' in row]
    assert len(judge_prompts) == 2
    assert len(rephrase_prompts) == 1
    assert ai_actor['name'] in rephrase_prompts[0]
    assert 'Recipient character context' in rephrase_prompts[0]


def test_v276_human_majority_vote_skips_the_blocked_turn() -> None:
    def always_unclear(**kwargs):
        prompt_text = str(kwargs.get('user_prompt') or '')
        if '[CLARITY_GATE_STAGE_1]' in prompt_text:
            return {'text': 'VERDICT: UNCLEAR\nCONFIDENCE: 0.99\nREASON: cible absente\nQUESTION: Répète en nommant la cible.'}
        return {'text': 'Le MJ attend une formulation plus précise.'}

    with patch.object(engine, 'call_chat_provider', always_unclear):
        created = _session(humans=2, ai=0, max_attempts=5, vote_mode='majority', seed=27612)
        sid = created['sessionId']
        humans = [row['id'] for row in created['state']['actors']['humans']]
        source_id = str(created['state']['runtimeTurnState']['activeActorId'])
        assert source_id in humans
        other_id = next(actor_id for actor_id in humans if actor_id != source_id)
        turn_order = list(created['state']['runtimeTurnState']['turnOrder'])
        expected_next = turn_order[(turn_order.index(source_id) + 1) % len(turn_order)]
        engine.submit_action(sid, {'actorId': source_id, 'text': 'Là.', 'expressionClass': 'declared_intent'})
        pending = engine.get_game_session(sid)['state']['clarificationRuntime']['pending']
        assert pending['skipVotesRequired'] == 2

        first_vote = engine.cast_clarification_skip_vote(sid, voter_actor_id=source_id)
        assert first_vote['votePassed'] is False
        assert first_vote['clarification']['pending']['skipVotesCast'] == 1
        second_vote = engine.cast_clarification_skip_vote(sid, voter_actor_id=other_id)
        assert second_vote['votePassed'] is True
        assert second_vote['state']['clarificationRuntime']['lastOutcome']['status'] == 'skipped_by_human_vote'
        assert second_vote['state']['runtimeTurnState']['activeActorId'] == expected_next
        assert second_vote['state']['lastResolution']['skipSource'] == 'clarification_vote'


def test_v276_max_attempts_skips_automatically_without_applying_action() -> None:
    def always_unclear(**kwargs):
        prompt_text = str(kwargs.get('user_prompt') or '')
        if '[CLARITY_GATE_STAGE_1]' in prompt_text:
            return {'text': 'VERDICT: UNCLEAR\nCONFIDENCE: 0.99\nREASON: référent indéterminé\nQUESTION: Peux-tu reformuler avec un objet précis ?'}
        return {'text': 'Le MJ demande une répétition.'}

    with patch.object(engine, 'call_chat_provider', always_unclear):
        created = _session(max_attempts=2, seed=27613)
        sid = created['sessionId']
        human_id = created['state']['actors']['humans'][0]['id']
        ai_id = created['state']['actors']['aiPlayers'][0]['id']
        before_progress = int(created['state']['scene']['progress'])
        engine.submit_action(sid, {'actorId': human_id, 'text': 'Ça.', 'expressionClass': 'declared_intent'})
        final = engine.submit_action(sid, {'actorId': human_id, 'text': 'Toujours ça.', 'expressionClass': 'declared_intent'})
        state = final['state']
        assert state['clarificationRuntime']['pending'] is None
        assert state['clarificationRuntime']['lastOutcome']['status'] == 'skipped_max_attempts'
        assert state['runtimeTurnState']['activeActorId'] == ai_id
        assert int(state['scene']['progress']) == before_progress
        assert not any(row.get('type') == 'player' and (row.get('details') or {}).get('actionId') for row in state['history'])


def test_v276_ai_player_retries_after_ai_gm_clarification() -> None:
    ai_generation_count = 0
    prompts: list[str] = []

    def provider(**kwargs):
        nonlocal ai_generation_count
        prompt_text = str(kwargs.get('user_prompt') or '')
        prompts.append(prompt_text)
        if '[CLARITY_GATE_STAGE_1]' in prompt_text:
            source = _input_from_stage_one(prompt_text).lower()
            if 'cette chose-là' in source:
                return {'text': 'VERDICT: UNCLEAR\nCONFIDENCE: 0.97\nREASON: geste sans objet\nQUESTION: Que fais-tu exactement, et sur quoi ?'}
            return {'text': 'VERDICT: CLEAR\nCONFIDENCE: 0.95\nREASON: action et objet explicites\nQUESTION:'}
        if '[CLARITY_GATE_STAGE_2]' in prompt_text:
            return {'text': f'UNDERSTOOD: {_original_from_stage_two(prompt_text)}'}
        if 'Return one short third-person action line' in prompt_text:
            ai_generation_count += 1
            if ai_generation_count == 1:
                return {'text': 'Sable fait cette chose-là près du seuil sombre.'}
            return {'text': 'Sable inspecte le verrou du seuil sombre et cherche le mécanisme qui retient la porte.'}
        return {'text': 'Le MJ décrit une conséquence concrète et rend la main.'}

    with patch.object(engine, 'call_chat_provider', provider):
        created = _session(seed=27614)
        sid = created['sessionId']
        human_id = created['state']['actors']['humans'][0]['id']
        ai_id = created['state']['actors']['aiPlayers'][0]['id']
        if created['state']['runtimeTurnState']['activeActorId'] == human_id:
            engine.skip_current_turn(sid, actor_id=human_id, reason='laisse Sable prendre la main.')
        assert engine.get_game_session(sid)['state']['runtimeTurnState']['activeActorId'] == ai_id

        first = engine.advance_ai_table(sid, steps=1)
        assert first['state']['runtimeTurnState']['activeActorId'] == ai_id
        assert first['state']['clarificationRuntime']['status'] == 'awaiting_repeat'
        assert not any((row.get('details') or {}).get('messageClass') == 'ai_turn_action' for row in first['state']['history'])

        second = engine.advance_ai_table(sid, steps=1)
        assert second['state']['clarificationRuntime']['status'] == 'accepted'
        assert any((row.get('details') or {}).get('messageClass') == 'ai_turn_action' for row in second['state']['history'])
        assert any('Clarification requested by MJ IA' in prompt for prompt in prompts if 'Return one short third-person action line' in prompt)
        assert ai_generation_count == 2


def test_v276_api_ui_and_setup_contract_are_exposed() -> None:
    router = (ROOT / 'branch_demo' / 'router.py').read_text(encoding='utf-8')
    table_html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    play_html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert '/clarification/vote-skip' in router
    assert 'table-clarification-loop' in table_html
    assert 'table-vote-skip-clarification' in table_html
    assert 'repeat_or_vote_clarification' in (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    assert 'Répéter au destinataire IA' in table_js
    assert 'clarificationMaxAttempts' in play_html
    assert 'clarificationPolicy' in play_js


if __name__ == '__main__':
    tests = [
        test_v276_unclear_human_line_waits_then_reformulates_for_ai_player,
        test_v276_human_majority_vote_skips_the_blocked_turn,
        test_v276_max_attempts_skips_automatically_without_applying_action,
        test_v276_ai_player_retries_after_ai_gm_clarification,
        test_v276_api_ui_and_setup_contract_are_exposed,
    ]
    for test in tests:
        test()
        print(f'PASS {test.__name__}')
