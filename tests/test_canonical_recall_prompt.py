"""Bounded canonical recall tests for final GM prompt assembly."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

_run = Path('/var/lib/talevyr-canonical-recall/tests') / str(os.getpid())
_run.mkdir(parents=True, exist_ok=True, mode=0o700)
for _name, _value in {
    'DB_PATH': str(_run / 'game.sqlite'),
    'TALEVYR_REGIE_DB': str(_run / 'diagnostics.sqlite'),
    'TALEVYR_BETA_ROOT': str(_run / 'control'),
    'TALEVYR_BETA_SPACES': str(_run / 'spaces'),
    'TALEVYR_BETA_TRANSPORT_ROOT': str(_run / 'transport'),
    'TALEVYR_CREDENTIALS_FILE': str(_run / 'no-credentials.json'),
    'TALEVYR_INFERENCE_PAUSED': '1',
}.items():
    os.environ[_name] = _value
for _name in ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'TALEVYR_PROVIDER_SOCKET'):
    os.environ.pop(_name, None)

from branch_demo import engine
from branch_demo.temporal_memory import append_canonical_event, canonical_temporal_prompt_frame


HISTORICAL_QUESTION = (
    'Avant de vous laisser, Aster, pouvez-vous me rappeler les nombres que nous avons '
    'lus sur la première ligne prise en exemple, pour les journées promises et accomplies ? '
    'Je veux garder un souvenir exact de ce que nous avons effectivement constaté, '
    'sans y ajouter d’explication.'
)


def _state() -> dict:
    state = {
        'meta': {'language': 'fr'},
        'config': {'language': 'fr', 'behaviorPolicy': {'gmTurnPipeline': 'direct'}},
        'scene': {'id': 'scene_recall', 'location': 'Salle commune', 'objective': 'Comparer les registres.', 'danger': 'Les versions divergent.', 'progress': 0, 'threat': 0, 'clockTarget': 4},
        'content': {'world': {'title': 'Témoin synthétique'}, 'scenario': {'title': 'Témoin synthétique'}},
        'actors': {'humans': [{'id': 'alice', 'name': 'Alice', 'role': 'enquêtrice', 'biography': 'Elle vérifie les sources.'}, {'id': 'bob', 'name': 'Bob', 'role': 'messager', 'biography': 'Il vérifie ses itinéraires.'}], 'aiPlayers': [], 'npcs': [{'id': 'aster', 'name': 'Aster', 'type': 'npc'}]},
        'history': [],
        'canonicalTimeline': {'events': [], 'nextSeq': 1},
        'canonicalFacts': {'facts': {}, 'versions': []},
        'actorBeliefRuntime': {'actors': {}},
        'canonicalConsequenceLedger': {'records': []},
    }
    doc = {
        'label': 'Ligne de journées du relevé de l’atelier',
        'text': 'Dans l’exemple consulté avec Aster, le relevé inscrit deux journées prévues et une seule effectuée; la ligne ne désigne aucune équipe responsable.',
        'informationKind': 'document',
        'id': 'synthetic-register-line',
        'status': 'discovered',
    }
    append_canonical_event(
        state, kind='document_read', summary='Alice lit un exemple de registre.',
        actor_id='alice', visibility='shared', source='synthetic_recipe',
        facts=[{'key': 'consequence.clue.synthetic-register-line', 'label': doc['label'], 'category': 'clue', 'value': doc, 'source': 'synthetic_recipe'}],
    )
    # Recent but unrelated facts deliberately crowd the legacy five-fact window.
    for n in range(8):
        append_canonical_event(
            state, kind='recent_state', summary=f'Un détail récent {n} est vérifié.',
            actor_id='alice', visibility='shared', source='synthetic_recipe',
            facts=[{'key': f'world.unrelated.{n}', 'label': f'Détail récent {n}', 'value': f'état sans rapport {n}', 'source': 'synthetic_recipe'}],
        )
    state['history'].append({
        'type': 'gm', 'speaker': 'Aster',
        'text': 'Aster affirme dans une réponse récente : « six journées prévues et quatre effectuées ».',
        'source': 'gm_presenter', 'details': {'messageClass': 'conversation_response'},
    })
    return state


def _prompt(state: dict, question: str = HISTORICAL_QUESTION) -> str:
    actor = state['actors']['humans'][0]
    resolution = engine.TurnResolution('freeform', None, 0, 0, 'freeform', 'Pas de jet requis.')
    return engine._llm_user_prompt(
        state, actor=actor, actor_name='Alice', action_text=question,
        resolution=resolution,
        memory_context={'summaryText': '[parole observée, non canonique] Aster a dit six/quatre.'},
    )


def test_historical_question_retrieves_old_known_document_into_final_prompt() -> None:
    state = _state()
    frame = canonical_temporal_prompt_frame(state, actor_id='alice', query=HISTORICAL_QUESTION, max_facts=5)
    prompt = _prompt(state)
    assert 'synthetic-register-line' in frame
    assert 'deux journées prévues et une seule effectuée' in frame
    assert 'synthetic-register-line' in prompt
    assert 'deux journées prévues et une seule effectuée' in prompt
    assert 'six journées prévues et quatre effectuées' in prompt  # kept as attributed recent speech
    assert 'not a replacement for the source' in prompt.lower()
    assert len(frame) < 5000
    assert len(prompt) < 18000


def test_natural_rephrase_and_distinct_non_numeric_document_use_same_selector() -> None:
    state = _state()
    rephrased = 'Que disait exactement le relevé de l’atelier sur les journées effectuées et prévues ?'
    frame = canonical_temporal_prompt_frame(state, actor_id='alice', query=rephrased, max_facts=5)
    assert 'deux journées prévues et une seule effectuée' in frame

    append_canonical_event(
        state, kind='letter_read', summary='Alice lit une lettre de remise.',
        actor_id='alice', visibility='shared', source='synthetic_recipe',
        facts=[{'key': 'consequence.clue.synthetic-letter', 'label': 'Billet de remise', 'category': 'clue',
                'value': {'label': 'Billet de remise', 'text': 'La caisse bleue reste chez Iona jusqu’au retour du messager.', 'informationKind': 'document'},
                'source': 'synthetic_recipe'}],
    )
    letter_question = 'Que disait le billet sur la caisse bleue et le messager ?'
    letter_frame = canonical_temporal_prompt_frame(state, actor_id='alice', query=letter_question, max_facts=5)
    assert 'La caisse bleue reste chez Iona' in letter_frame
    assert 'deux journées prévues et une seule effectuée' not in letter_frame


def test_actor_versions_private_updates_and_serialized_recovery_stay_scoped() -> None:
    state = _state()
    append_canonical_event(
        state, kind='private_update', summary='Bob reçoit une version privée plus récente.',
        actor_id='bob', visibility='actors', visible_actor_ids=['bob'], source='synthetic_recipe',
        facts=[{'key': 'consequence.clue.synthetic-register-line', 'label': 'Ligne de journées du relevé de l’atelier',
                'category': 'clue', 'visibility': 'actors', 'visibleActorIds': ['bob'],
                'value': {'label': 'Ligne de journées du relevé de l’atelier', 'text': 'La version privée affirme neuf journées et zéro effectuée.', 'informationKind': 'document'},
                'source': 'synthetic_recipe'}],
    )
    recovered = json.loads(json.dumps(state, ensure_ascii=False))
    alice_frame = canonical_temporal_prompt_frame(recovered, actor_id='alice', query=HISTORICAL_QUESTION)
    bob_frame = canonical_temporal_prompt_frame(recovered, actor_id='bob', query=HISTORICAL_QUESTION)
    assert 'deux journées prévues et une seule effectuée' in alice_frame
    assert 'neuf journées et zéro effectuée' not in alice_frame
    assert 'neuf journées et zéro effectuée' in bob_frame


def test_document_content_survives_serialization_and_key_order_changes() -> None:
    state = _state()
    original = canonical_temporal_prompt_frame(state, actor_id='alice', query=HISTORICAL_QUESTION)
    facts = state['actorBeliefRuntime']['actors']['alice']['facts']
    row = facts['consequence.clue.synthetic-register-line']
    value = row['value']
    row['value'] = dict(reversed(list(value.items())))
    recovered = json.loads(json.dumps(state, ensure_ascii=False))
    reordered = canonical_temporal_prompt_frame(recovered, actor_id='alice', query=HISTORICAL_QUESTION)
    assert original == reordered
    assert 'deux journées prévues et une seule effectuée' in reordered


def test_actual_conversation_prompt_uses_question_before_the_fact_cap(monkeypatch) -> None:
    state = _state()
    actor = state['actors']['humans'][0]
    captured = {}

    def fake_provider(state, *, role, system_prompt, user_prompt, retry_prompt):
        captured['role'] = role
        captured['prompt'] = user_prompt
        return {'ok': True, 'text': 'La source indique deux journées prévues et une effectuée.'}

    monkeypatch.setattr(engine, '_role_text_if_available', fake_provider)
    question = 'Que disait le relevé de l’atelier sur les journées effectuées et prévues ?'
    engine._append_conversation_reaction(
        state, actor=actor, actor_name='Alice', text=question,
        player_intent={'expressionClass': 'roleplay_utterance'},
    )
    prompt = captured['prompt']
    assert captured['role'] == 'gm_presenter'
    assert question in prompt
    assert 'synthetic-register-line' in prompt
    assert 'deux journées prévues et une seule effectuée' in prompt
    assert 'selection query' in prompt


def test_ambiguous_sources_are_both_preserved_and_absent_fact_is_not_invented() -> None:
    state = _state()
    append_canonical_event(
        state, kind='second_document', summary='Alice lit un second registre proche.',
        actor_id='alice', visibility='shared', source='synthetic_recipe',
        facts=[{'key': 'consequence.clue.second-register-line', 'label': 'Autre ligne du registre', 'category': 'clue',
                'value': {'label': 'Autre ligne du registre', 'text': 'Un autre exemple indique trois journées prévues et deux effectuées.', 'informationKind': 'document'},
                'source': 'synthetic_recipe'}],
    )
    ambiguous = 'Quels nombres figurent sur la ligne d’exemple du registre des journées ?'
    frame = canonical_temporal_prompt_frame(state, actor_id='alice', query=ambiguous, max_facts=5)
    assert 'deux journées prévues et une seule effectuée' in frame
    assert 'trois journées prévues et deux effectuées' in frame
    ambiguous_prompt = _prompt(state, ambiguous)
    assert 'deux journées prévues et une seule effectuée' in ambiguous_prompt
    assert 'trois journées prévues et deux effectuées' in ambiguous_prompt
    assert 'if several fit, ask which' in ambiguous_prompt.lower()
    prompt = _prompt(state, 'Quel était le code de la porte dans le carnet que nous avons lu ?')
    assert 'aucune connaissance autorisée sélectionnée' in prompt.lower()


def test_controlled_conversation_answer_uses_authorized_canon_without_promoting_history(monkeypatch) -> None:
    state = _state()
    append_canonical_event(
        state, kind='private_update', summary='Bob receives a private corrected estimate.',
        actor_id='bob', visibility='actors', visible_actor_ids=['bob'], source='synthetic_recipe',
        facts=[{'key':'consequence.clue.synthetic-register-line','label':'Private estimate',
                'category':'clue','visibility':'actors','visibleActorIds':['bob'],
                'value':{'label':'Private estimate','text':'Neuf jours promis et zéro accompli.','informationKind':'document'},
                'source':'synthetic_recipe'}],
    )
    question='Que dit le registre sur les journées prévues et effectuées ?'
    captured={}
    answer='Le document indique deux journées prévues et une accomplie. Il ne désigne aucune équipe responsable.'
    def fake_provider(state, *, role, system_prompt, user_prompt, retry_prompt):
        captured.update(role=role,prompt=user_prompt)
        return {'ok':True,'text':answer,'provider':'fixture','model':'controlled'}
    before_events=len(state['canonicalTimeline']['events'])
    before_facts=json.dumps(state['canonicalFacts'],ensure_ascii=False,sort_keys=True)
    monkeypatch.setattr(engine,'_role_text_if_available',fake_provider)
    beat=engine._append_conversation_reaction(
        state,actor=state['actors']['humans'][0],actor_name='Alice',text=question,
        player_intent={'expressionClass':'roleplay_utterance'},
    )
    assert captured['role']=='gm_presenter'
    assert 'deux journées prévues et une seule effectuée' in captured['prompt']
    assert 'six journées prévues et quatre effectuées' in captured['prompt']
    assert 'neuf jours promis et zéro accompli' not in captured['prompt']
    assert beat['gmText']==answer
    assert any(row.get('text')==answer and row.get('type')=='gm' for row in state['history'])
    assert len(state['canonicalTimeline']['events'])==before_events
    assert json.dumps(state['canonicalFacts'],ensure_ascii=False,sort_keys=True)==before_facts
