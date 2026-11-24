from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v279_behavioral_economy.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)

import branch_demo.engine as engine
from branch_demo.clarification import local_clarity_triage


PRIVATE_OBJECTIVE = 'SECRET_RECIPIENT_OBJECTIVE_V279_DO_NOT_LEAK'


def _session(*, seed: int = 27611, behavior: dict | None = None, clarification: dict | None = None):
    payload = {
        'campaignName': f'v279 behavior {seed}',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'aiCharacterRoster': [{
            'id': 'ai_sable',
            'name': 'Sable',
            'role': 'scout',
            'biography': 'Audacieuse, attentive aux détails visibles.',
            'privateObjective': PRIVATE_OBJECTIVE,
        }],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': seed,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'clockTarget': 12},
        'clarificationPolicy': clarification or {
            'enabled': True,
            'mode': 'hybrid_single_pass',
            'maxAttempts': 3,
            'skipVoteMode': 'majority',
        },
    }
    if behavior is not None:
        payload['behaviorPolicy'] = behavior
    created = engine.create_game_session(payload)
    assert created['state']['runtimeTurnState']['activeActorId'] == created['state']['actors']['humans'][0]['id']
    return created


def _kind(prompt: str) -> str:
    if '[CLARITY_GATE_SINGLE_PASS]' in prompt:
        return 'clarity_single'
    if '[CLARITY_GATE_STAGE_1]' in prompt:
        return 'clarity_stage_1'
    if '[CLARITY_GATE_STAGE_2]' in prompt:
        return 'clarity_stage_2'
    if 'one short in-character response' in prompt:
        return 'responder'
    if 'mechanical interpretation and GM constraints' in prompt:
        return 'rules'
    if 'public scene framing' in prompt:
        return 'narrator'
    if 'Respond as the GM' in prompt or 'GM system must do' in prompt or 'Return a short public GM reaction' in prompt:
        return 'gm'
    return 'other'


def _provider(calls: list[dict], *, dialogue: str = 'Tu veux vraiment que je le fasse maintenant ?'):
    def fake(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        calls.append({
            'kind': _kind(prompt),
            'user': prompt,
            'system': str(kwargs.get('system_prompt') or ''),
        })
        if '[CLARITY_GATE_SINGLE_PASS]' in prompt:
            return {'text': '{"status":"clear","confidence":0.94,"reason":"shared context resolves referent","canonical_intent":"Je place l’objet près de l’autre repère déjà évoqué.","question":""}'}
        if '[CLARITY_GATE_STAGE_1]' in prompt:
            return {'text': 'VERDICT: CLEAR\nCONFIDENCE: 0.96\nREASON: clear\nQUESTION:'}
        if '[CLARITY_GATE_STAGE_2]' in prompt:
            return {'text': 'UNDERSTOOD: Sable, tiens le câble rouge pendant que je vérifie le signal.'}
        if 'one short in-character response' in prompt:
            return {'text': dialogue}
        return {'text': 'Le MJ cadre la conséquence sans détour. Que faites-vous ?'}
    return fake


def test_v279_clear_addressed_speech_uses_only_recipient_and_preserves_original_text() -> None:
    calls: list[dict] = []
    created = _session(seed=27611)
    state = created['state']
    human = state['actors']['humans'][0]
    ai = state['actors']['aiPlayers'][0]
    text = 'Sable, peux-tu tenir le câble rouge pendant que je vérifie le signal ?'

    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        result = engine.submit_action(created['sessionId'], {
            'actorId': human['id'],
            'text': text,
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': ai['id'],
        })

    assert [row['kind'] for row in calls] == ['responder']
    assert result['state']['clarificationRuntime']['status'] == 'accepted'
    assert result['state']['clarificationRuntime']['lastOutcome']['contextualizedInput'] == text
    beat = result['state']['lastResolution']['conversationBeat']
    assert beat['responseRoute'] == 'recipient_direct'
    assert beat['gmText'] == ''
    assert beat['responderActorId'] == ai['id']
    assert beat['responderText'].endswith('?')  # dialogue is allowed to ask a natural question
    assert result['state']['sceneSpeakerRuntime']['activeSpeaker']['actorId'] == ai['id']
    assert text in [str(row.get('text') or '') for row in result['state']['history']]


def test_v279_obvious_ambiguity_requests_repeat_without_provider_or_turn_spend() -> None:
    calls: list[dict] = []
    created = _session(seed=27611)
    state = created['state']
    human = state['actors']['humans'][0]
    ai = state['actors']['aiPlayers'][0]
    before_turn = int(state['turn'])
    before_progress = int(state['scene']['progress'])

    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        result = engine.submit_action(created['sessionId'], {
            'actorId': human['id'],
            'text': 'Ça.',
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': ai['id'],
        })

    assert calls == []
    assert result['state']['clarificationRuntime']['status'] == 'awaiting_repeat'
    assert result['state']['lastResolution']['phase'] == 'clarification'
    assert int(result['state']['turn']) == before_turn
    assert int(result['state']['scene']['progress']) == before_progress
    assert result['state']['runtimeTurnState']['activeActorId'] == human['id']


def test_v279_context_dependent_short_line_uses_one_semantic_gate_without_recipient_secret() -> None:
    calls: list[dict] = []
    created = _session(seed=27611)
    state = created['state']
    human = state['actors']['humans'][0]
    ai = state['actors']['aiPlayers'][0]

    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        result = engine.submit_action(created['sessionId'], {
            'actorId': human['id'],
            'text': 'Mets-le près de l’autre.',
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': ai['id'],
        })

    assert [row['kind'] for row in calls] == ['clarity_single', 'responder']
    clarity_prompt = calls[0]['user']
    assert 'Recent speaker-visible context' in clarity_prompt
    assert PRIVATE_OBJECTIVE not in clarity_prompt
    assert 'Recipient character context' not in clarity_prompt
    assert result['state']['clarificationRuntime']['lastOutcome']['contextualizedInput'].startswith('Je place l’objet')


def test_v279_local_triage_does_not_mistake_short_non_deictic_words_for_pronouns() -> None:
    assert local_clarity_triage('Vite !', recipient_name='Sable', french=True)['triage'] == 'obvious_clear'
    assert local_clarity_triage('Ouvre la porte.', recipient_name='Sable', french=True)['triage'] == 'obvious_clear'
    assert local_clarity_triage('Mets-le près de l’autre.', recipient_name='Sable', french=True)['triage'] == 'semantic_check'


def test_v279_ambient_roleplay_uses_gm_only_instead_of_arbitrary_character_fanout() -> None:
    calls: list[dict] = []
    created = _session(seed=27611)
    state = created['state']
    human = state['actors']['humans'][0]

    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        result = engine.submit_action(created['sessionId'], {
            'actorId': human['id'],
            'text': 'Je marque une pause et regarde autour de moi.',
            'expressionClass': 'roleplay_utterance',
        })

    assert [row['kind'] for row in calls] == ['gm']
    beat = result['state']['lastResolution']['conversationBeat']
    assert beat['responseRoute'] == 'gm_scene_reaction'
    assert beat['gmText']
    assert beat['responderActorId'] == ''
    assert beat['responderText'] == ''


def test_v279_direct_gm_pipeline_is_one_call_and_prompt_omits_stale_full_opening_frame() -> None:
    calls: list[dict] = []
    created = _session(seed=27611)
    state = created['state']
    actor = state['actors']['humans'][0]
    resolution = engine.TurnResolution(
        action_kind='search',
        roll={'formula': '1d20', 'total': 15, 'band': 'success'},
        progress_delta=1,
        threat_delta=0,
        outcome='success',
        guidance='Reveal a useful clue.',
        details={},
    )

    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        text, _ = engine._produce_gm_response(
            state,
            actor=actor,
            actor_name=str(actor.get('name') or 'Player'),
            action_text='J’examine la serrure et les traces autour.',
            resolution=resolution,
        )

    assert text
    assert [row['kind'] for row in calls] == ['gm']
    prompt = calls[0]['user']
    assert 'Hidden prep (compact):' in prompt
    assert 'Campaign frame: Campaign:' not in prompt
    assert 'pauseBookmarkValidity=' not in prompt
    assert 'resumeHandleDecay=' not in prompt
    assert len(prompt) < 6700


def test_v279_legacy_behavior_remains_explicitly_available() -> None:
    calls: list[dict] = []
    created = _session(
        seed=27611,
        behavior={
            'gmTurnPipeline': 'layered_legacy',
            'conversationResponseMode': 'gm_then_responder_legacy',
            'gmOverlayOnManualContinue': True,
        },
        clarification={'enabled': True, 'mode': 'legacy_two_stage', 'maxAttempts': 3},
    )
    state = created['state']
    human = state['actors']['humans'][0]
    ai = state['actors']['aiPlayers'][0]

    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        result = engine.submit_action(created['sessionId'], {
            'actorId': human['id'],
            'text': 'Sable, peux-tu tenir le câble rouge pendant que je vérifie le signal ?',
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': ai['id'],
        })

    kinds = [row['kind'] for row in calls]
    assert kinds[:2] == ['clarity_stage_1', 'clarity_stage_2']
    assert kinds[-2:] == ['gm', 'responder']
    assert result['state']['lastResolution']['conversationBeat']['responseRoute'] == 'gm_then_responder'

    calls.clear()
    resolution = engine.TurnResolution('search', {'formula': '1d20', 'total': 15, 'band': 'success'}, 1, 0, 'success', 'Reveal a useful clue.', {})
    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        engine._produce_gm_response(state, actor=human, actor_name=human['name'], action_text='J’examine la serrure.', resolution=resolution)
    assert [row['kind'] for row in calls] == ['rules', 'narrator', 'gm']
