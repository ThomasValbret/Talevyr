"""Cases reproduced on the VPS on 11 November; run with an isolated test DB."""
import io
import json
import os
from pathlib import Path
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game
from test_talevyr_lot7 import target_scene, command, persist
from test_talevyr_lot12 import small_state, mutation
from test_talevyr_lot11 import scenario
from branch_demo import engine, providers, character_service
from branch_demo.session_authority import authority_snapshot, issue_capability
from branch_demo.state_changes import instruction
from branch_demo.state_changes import grounded_seizure_request, requested_change as requested_change_for_test
from branch_demo import table_round
from branch_demo.narrative_focus import replace_generated_plan
from test_talevyr_character_templates import actor_for


@pytest.mark.parametrize('reverse', [False, True])
def test_named_npc_can_guide_player_without_moving_the_rest_of_party(reverse):
    state = small_state()
    prose = 'Alice et Aster arrivent au Moulin par le sentier.'
    rows = [{'op': 'move', 'actorId': aid, 'location': 'Moulin', 'evidence': prose} for aid in ('h', 'n')]
    mutation(state, rows[::-1] if reverse else rows, 'Je quitte la place avec Aster pour le Moulin.', prose)
    assert state['scene']['location'] == 'Moulin'
    assert state['actors']['npcs'][0]['currentLocation'] == 'Moulin'
    assert state['actors']['aiPlayers'][0]['currentLocation'] == 'Place'
    assert engine._conversation_candidate_responder(state, actor_id='h', player_intent={'addressedToActorId': 'n'})['id'] == 'n'


def test_unique_first_name_and_punctuated_evidence_confirm_guided_move():
    state = small_state()
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    prose = 'Alice suit Aster Quill, qui la guide jusqu’au Moulin.'
    rows = [
        {'op': 'move', 'actorId': 'h', 'location': 'Moulin', 'evidence': 'Alice suit Aster Quill'},
        {'op': 'move', 'actorId': 'n', 'location': 'Moulin', 'evidence': 'Aster Quill qui la guide'},
    ]
    mutation(state, rows, 'Je quitte la place et suis Aster vers le Moulin.', prose)
    assert state['scene']['location'] == 'Moulin'
    assert state['actors']['npcs'][0]['currentLocation'] == 'Moulin'
    assert state['actors']['aiPlayers'][0]['currentLocation'] == 'Place'


def test_explicit_destination_may_be_abbreviated_unambiguously_in_arrival_narration():
    state = small_state()
    destination = 'Centre de coordination Mesh, secteur Delta-7 du Voidfront Mesh'
    action = 'Je rejoins Cinder-Loop au Centre de coordination Mesh, secteur Delta-7 du Voidfront Mesh.'
    prose = 'Alice quitte la place et rejoint Cinder-Loop au Centre de coordination Mesh, secteur Delta-7.'
    row = {'op':'move','actorId':'h','location':destination,
           'evidence':'Alice quitte la place et rejoint Cinder-Loop au Centre de coordination Mesh, secteur Delta-7.'}
    mutation(state,[row],action,prose)
    assert state['scene']['location'] == destination
    assert state['actors']['humans'][0]['currentLocation'] == destination


def test_physical_recap_names_only_committed_movement_or_inventory_deltas():
    from types import SimpleNamespace
    state = small_state(); state['config']['language'] = 'fr'; before = deepcopy(state)
    prose = 'Alice rejoint le Moulin.'
    mutation(state,[{'op':'move','actorId':'h','location':'Moulin','evidence':prose}],
             'Je rejoins le Moulin.',prose)
    recap = engine._physical_resolution_translation(state=state,actor_name='Alice',
        action_text='Je rejoins le Moulin.',action_kind='freeform',actor_id='h',target_actor_id='',
        pre_mutation_state=before,resolution=SimpleNamespace(outcome='automatic action'),
        total_progress=0,total_threat=0,scene=state['scene'],previous_status='active')
    assert recap['outcomeClause'] == 'Vous arrivez à Moulin.'

    state = small_state(); state['config']['language'] = 'fr'; before = deepcopy(state)
    prose = 'Alice remet la Clef cuivre à Sable. Sable accepte la clef et la prend.'
    mutation(state,[{'op':'transfer','actorId':'h','targetActorId':'c','item':'Clef cuivre',
                    'evidence':'Alice remet la Clef cuivre à Sable'}],
             'Je donne la Clef cuivre à Sable.',prose)
    recap = engine._physical_resolution_translation(state=state,actor_name='Alice',
        action_text='Je donne la Clef cuivre à Sable.',action_kind='freeform',actor_id='h',target_actor_id='',
        pre_mutation_state=before,resolution=SimpleNamespace(outcome='automatic action'),
        total_progress=0,total_threat=0,scene=state['scene'],previous_status='active')
    assert recap['outcomeClause'] == 'Le transfert de Clef cuivre entre Alice et Sable est confirmé dans leurs inventaires.'


def test_search_roll_displays_the_sheet_skill_that_supplies_its_modifier():
    actor, _, _ = actor_for('2d6', setting='science_fiction')
    next(row for row in actor['rulesSheet']['skills'] if row['id'] == 'investigation')['value'] = 3
    state = {'content': {'ruleset': {'id': 'graphwrite_edge'}}}
    proposal = engine._suggest_roll_request_from_intent(
        state, actor=actor,
        text='J’analyse les journaux du terminal pour identifier la route du flux.',
    )
    assert proposal['label'] == 'search'
    assert proposal['stat'] == 'wits'
    assert proposal['skill'] == 'investigation'
    assert proposal['formula'] == '2d6+3'


def test_ambiguous_first_name_cannot_authorize_npc_move():
    state = small_state()
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    state['actors']['npcs'].append({'id': 'n2', 'name': 'Aster Vale', 'type': 'npc', 'currentLocation': 'Place'})
    prose = 'Alice suit Aster Quill, qui la guide jusqu’au Moulin.'
    rows = [
        {'op': 'move', 'actorId': 'h', 'location': 'Moulin', 'evidence': 'Alice suit Aster Quill'},
        {'op': 'move', 'actorId': 'n', 'location': 'Moulin', 'evidence': 'Aster Quill qui la guide'},
    ]
    before = deepcopy(state)
    with pytest.raises(ValueError, match='autre personnage'):
        mutation(state, rows, 'Je quitte la place et suis Aster vers le Moulin.', prose)
    assert state == before


def test_private_question_returns_relevant_sentences_and_explicit_unknown(game):
    _, sid = game
    state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    state['history'] = [
        engine._history_event('gm', 'MJ', 'Une fête rassemble les habitants au village. La musique couvre les conversations.', source='director_stack:openai'),
        engine._history_event('gm', 'MJ', 'Aster connaît un sentier qui évite les zones contestées. Il longe la rive ouest de la source et traverse un bosquet ancien.', source='director_stack:openai'),
        engine._history_event('gm', 'MJ', 'Aster confirme : « Je n’ai vu personne récemment sur ce passage. » « Sa déduction s’appuie uniquement sur les empreintes fraîches et sa connaissance du sentier. »', source='director_stack:openai'),
        engine._history_event('gm', 'MJ', 'À Aster Quill, vous posez une question sur ses observations : elle a détecté des présences qui manipulent des équipements de surveillance sur place, sans pouvoir confirmer leur faction.', details={'messageClass': 'conversation_reaction'}, source='conversation_provider:openai'),
        engine._history_event('ai', 'Sable', 'Les villages discutent de l’usage de la source. Ce qui reste incertain est la répartition équitable de l’eau.', details={'messageClass': 'conversation_response'}, source='conversation_provider:openai'),
        engine._history_event('gm', 'MJ', 'Aster connaît un autre sentier vers la rive est.', source='fault_containment_minimum_continuity'),
        engine._history_event('gm', 'MJ', 'Dans la scène, Ilex demande quel sentier Aster connaît pour éviter les zones contestées.', details={'messageClass': 'world_exposition'}, source='physical_world_exposition'),
    ]
    persist(sid, state)
    result = table_round.question(sid, actor['id'], 'Quelle route Aster connaît-elle pour éviter les zones contestées autour de la source, et qu’est-ce qu’elle ignore encore ?')
    answer = result['answer']['answer']
    assert 'rive ouest de la source' in answer
    assert 'Ce qui reste incertain' in answer
    assert 'ignore personnellement' in answer
    assert 'Une fête rassemble' not in answer
    assert 'rive est' not in answer
    assert any(row['source'] == 'observed_companion' for row in result['answer']['evidence'])
    assert all(row['source'] not in {'fault_containment_minimum_continuity', 'physical_world_exposition'} for row in result['answer']['evidence'])
    assert all(len(row['text']) < 400 for row in result['answer']['evidence'])

    observed = table_round.question(sid, actor['id'], 'Qu’est-ce qu’Aster a observé sur place ?')
    assert 'présences' in observed['answer']['answer']
    assert 'surveillance sur place' in observed['answer']['answer']
    assert 'rive est' not in observed['answer']['answer']

    followup = table_round.question(sid, actor['id'], 'Qu’est-ce qu’Aster sait du sentier, a-t-elle vu quelqu’un récemment et que déduit-elle des empreintes ?')
    assert 'Je n’ai vu personne récemment sur ce passage' in followup['answer']['answer']
    assert 'déduction s’appuie uniquement' in followup['answer']['answer']

    unsupported = table_round.question(sid, actor['id'], 'Quel code ouvre l’accès secondaire du sas de maintenance ?')
    assert unsupported['answer']['evidence'] == []
    assert 'ne permettent pas de répondre' in unsupported['answer']['answer']
    assert 'Vos pas résonnent' not in unsupported['answer']['answer']

    from branch_demo.knowledge_retrieval import words
    assert 'aster' in words('qu’Aster')


def test_mutation_contract_requires_evidence_from_public_answer():
    contract = instruction(
        small_state(), 'h', 'Je quitte la place avec Aster pour le Moulin.'
    )
    assert 'never the player declaration' in contract
    assert 'The evidence must quote the public sentence that confirms the handoff' in contract
    assert 'the human merely offering or handing it over is NOT acceptance' in contract
    assert 'include BOTH the accepted loan row and a separate return row' in contract
    assert 'Never create an item or transfer another human player’s possession' in contract


@pytest.mark.parametrize('text', [
    'Je quitte la forge et suis Aster sur le sentier vers les chênes noirs.',
    'Je suis Aster depuis la source sacrée jusqu’au bosquet ancien.',
    'Je la suis vers le bosquet ancien.',
    'Je rejoins le bosquet ancien.',
    'Je retourne au centre de coordination.',
    'Je vais au sas de maintenance.',
    'Je demande le chemin à Aster, puis je la suis vers le bosquet.',
])
def test_present_following_and_destination_phrases_are_travel_intents(text):
    from branch_demo.state_changes import requested_change
    assert requested_change(text) == 'move'


@pytest.mark.parametrize('text', [
    'Je demande à Aster le chemin du bosquet.',
    'Je ne pars pas, je demande seulement le chemin.',
    'Je vais au bosquet demain.',
    'Je vais partir vers le bosquet demain.',
])
def test_direction_questions_negation_and_future_plans_do_not_move(text):
    from branch_demo.state_changes import requested_change
    assert requested_change(text) != 'move'


def test_accepted_loan_uses_player_item_alias_and_preserves_owner():
    state = small_state()
    item = 'terminal et matériel de terrain'
    state['actors']['humans'][0]['inventory'] = [item]
    state['actors']['humans'][0]['equipment']['bag'] = [item]
    action = ('Je confie à Aster mon terminal et matériel de terrain pour comparer les journaux. '
              'Je le lui prête pour cet examen et elle me le rendra ensuite.')
    prose = 'Vous confiez le terminal à Aster; Aster accepte de le prendre pour examiner les journaux.'
    row = {'op':'transfer','actorId':'h','targetActorId':'n','item':item,
           'evidence':'Vous confiez le terminal à Aster'}
    mutation(state, [row], action, prose)
    assert state['actors']['humans'][0]['inventory'] == []
    assert state['actors']['npcs'][0]['inventory'] == [item]
    entry = next(row for row in state['canonicalConsequenceLedger']['records'].values()
                 if row.get('family') == 'possession' and row.get('value', {}).get('itemLabel') == item)
    assert entry['value']['holderActorId'] == 'n'
    assert entry['value']['ownerActorId'] == 'h'
    inventories = [r.get('value', {}) for r in state['canonicalConsequenceLedger']['records'].values()
                   if r.get('family') == 'possession' and 'items' in r.get('value', {})]
    assert any(r.get('ownerActorId') == 'h' and r['items'] == [] for r in inventories)
    assert any(r.get('ownerActorId') == 'n' and r['items'] == [item] for r in inventories)


def test_same_label_owned_by_two_actors_keeps_separate_item_instances():
    state = small_state()
    state['actors']['aiPlayers'][0]['inventory'] = ['Clef cuivre']
    state['actors']['aiPlayers'][0]['equipment'] = {'bag':['Clef cuivre'],'equipped':[]}
    prose = 'Vous remettez la Clef cuivre à Sable; Sable accepte la clef et la prend.'
    row = {'op':'transfer','actorId':'h','targetActorId':'c','item':'Clef cuivre','evidence':'Vous remettez la Clef cuivre à Sable'}
    mutation(state, [row], 'Je donne ma Clef cuivre à Sable.', prose)
    assert state['actors']['humans'][0]['inventory'] == []
    assert state['actors']['aiPlayers'][0]['inventory'].count('Clef cuivre') == 2
    items = [r for r in state['canonicalConsequenceLedger']['records'].values()
             if r.get('family') == 'possession' and r.get('value', {}).get('itemLabel') == 'Clef cuivre'
             and 'items' not in r.get('value', {})]
    assert len(items) == 1
    assert items[0]['value']['ownerActorId'] == 'c'
    assert items[0]['value']['holderActorId'] == 'c'
    inventory_snapshot = next(r['value'] for r in state['canonicalConsequenceLedger']['records'].values()
                              if r.get('family') == 'possession' and r.get('value', {}).get('ownerActorId') == 'c'
                              and 'items' in r.get('value', {}))
    assert inventory_snapshot['items'].count('Clef cuivre') == 2


def test_duplicate_transfer_cannot_transfer_twice_and_refusal_keeps_inventory():
    state = small_state()
    item = 'terminal et matériel de terrain'
    state['actors']['humans'][0]['inventory'] = [item]
    action = 'Je donne le terminal et matériel de terrain à Aster.'
    prose = 'Vous donnez le terminal à Aster. Aster accepte le terminal et le prend.'
    row = {'op':'transfer','actorId':'h','targetActorId':'n','item':item,'evidence':'Vous donnez le terminal à Aster'}
    mutation(state, [row], action, prose)
    after_first = deepcopy(state)
    with pytest.raises(ValueError):
        mutation(state, [row], action, prose)
    assert state == after_first
    refused = small_state()
    before = deepcopy(refused)
    mutation(refused, [], 'Je donne la Clef cuivre à Aster.', 'Aster refuse poliment le don.')
    assert refused == before
    refusal_row = {'op':'transfer','actorId':'h','targetActorId':'n','item':'Clef cuivre',
                   'evidence':'Aster refuse poliment le don.'}
    with pytest.raises(ValueError, match='ne confirme pas clairement'):
        mutation(refused, [refusal_row], 'Je donne la Clef cuivre à Aster.', 'Aster refuse poliment le don.')
    assert refused == before


def test_npc_can_lend_owned_item_only_after_accepting_a_specific_request():
    state = small_state()
    state['actors']['humans'][0]['inventory'] = []
    state['actors']['humans'][0]['equipment']['bag'] = []
    state['actors']['npcs'][0]['inventory'] = ['Clef cuivre']
    action = 'Je demande à Aster si elle accepte de me prêter la Clef cuivre.'
    prose = 'Aster accepte de vous prêter la Clef cuivre pour la durée de votre examen.'
    row = {'op':'transfer','actorId':'n','targetActorId':'h','item':'Clef cuivre',
           'evidence':'Aster accepte de vous prêter la Clef cuivre'}
    mutation(state, [row], action, prose)
    assert state['actors']['npcs'][0]['inventory'] == []
    assert state['actors']['humans'][0]['inventory'] == ['Clef cuivre']
    entry = next(row for row in state['canonicalConsequenceLedger']['records'].values()
                 if row.get('family') == 'possession' and row.get('value', {}).get('itemLabel') == 'Clef cuivre')
    assert entry['value']['holderActorId'] == 'h'
    assert entry['value']['ownerActorId'] == 'n'


def test_loan_can_be_returned_only_to_its_recorded_owner():
    state = small_state()
    item = 'Clef cuivre'
    # Aster already owns a separate identically named key; the transferred
    # loan must keep its own canonical identity and return without stealing it.
    state['actors']['npcs'][0]['inventory'] = [item]
    state['actors']['npcs'][0]['equipment'] = {'bag':[item],'equipped':[]}
    action = 'Je prête la Clef cuivre à Aster.'
    prose = 'Vous prêtez la Clef cuivre à Aster; Aster accepte la clef et la prend.'
    row = {'op':'transfer','actorId':'h','targetActorId':'n','item':item,
           'evidence':'Vous prêtez la Clef cuivre à Aster'}
    mutation(state, [row], action, prose)
    back = {'op':'transfer','actorId':'n','targetActorId':'h','item':item,
            'evidence':'Aster vous rend la Clef cuivre.'}
    mutation(state, [back], 'Je demande à Aster de me rendre la Clef cuivre.', back['evidence'])
    assert state['actors']['humans'][0]['inventory'] == [item]
    assert state['actors']['npcs'][0]['inventory'] == [item]
    possession = next(row for row in state['canonicalConsequenceLedger']['records'].values()
                      if row.get('family') == 'possession' and row.get('value', {}).get('itemLabel') == item)
    assert possession['value']['holderActorId'] == 'h'
    assert possession['value']['ownerActorId'] == 'h'
    aster_snapshot = next(r['value'] for r in state['canonicalConsequenceLedger']['records'].values()
                          if r.get('family') == 'possession' and r.get('value', {}).get('ownerActorId') == 'n'
                          and 'items' in r.get('value', {}))
    assert aster_snapshot['items'] == [item]


def test_same_answer_can_lend_then_return_without_merging_homonymous_items():
    state = small_state()
    item = 'terminal et matériel de terrain'
    state['actors']['humans'][0]['name'] = 'Ilex Ash'
    state['actors']['humans'][0]['inventory'] = [item]
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    from branch_demo.canonical_consequences import apply_canonical_consequence
    apply_canonical_consequence(state, family='possession', consequence_id='aster-terminal',
        actor_id='n', data={'itemLabel':item,'holderActorId':'n','ownerActorId':'n','status':'held','quantity':1},
        summary='Aster possède déjà un terminal distinct.')
    action = ('Je confie à Aster Quill mon terminal et matériel de terrain pour examen; '
              'elle me le rendra ensuite.')
    prose = ('Ilex confie le terminal à Aster Quill, qui l’accepte et le prend. '
             'Après examen, Aster Quill rend le terminal à Ilex.')
    rows = [
        {'op':'transfer','actorId':'h','targetActorId':'n','item':item,'mode':'loan',
         'evidence':'Ilex confie le terminal à Aster Quill'},
        {'op':'transfer','actorId':'n','targetActorId':'h','item':item,'mode':'return',
         'evidence':'Aster Quill rend le terminal à Ilex'},
    ]
    mutation(state, rows, action, prose)
    assert state['actors']['humans'][0]['inventory'] == [item]
    assert state['actors']['npcs'][0]['inventory'] == [item]
    possessions = [r['value'] for r in state['canonicalConsequenceLedger']['records'].values()
                   if r.get('family') == 'possession' and r.get('value', {}).get('itemLabel') == item
                   and 'items' not in r.get('value', {})]
    assert len(possessions) == 2
    loan = next(value for value in possessions if value['ownerActorId'] == 'h')
    assert loan['holderActorId'] == 'h'
    assert all(value['holderActorId'] == value['ownerActorId'] for value in possessions
               if value['ownerActorId'] == 'n')


def test_return_by_short_label_resolves_the_unique_canonical_loan_among_homonyms():
    state = small_state()
    item = 'terminal et matériel de terrain'
    state['actors']['humans'][0]['name'] = 'Ilex Ash'
    state['actors']['humans'][0]['inventory'] = [item]
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    from branch_demo.canonical_consequences import apply_canonical_consequence
    apply_canonical_consequence(state, family='possession', consequence_id='aster-terminal',
        actor_id='n', data={'itemLabel':item,'holderActorId':'n','ownerActorId':'n','status':'held','quantity':1},
        summary='Aster possède déjà un terminal distinct.')
    loan_action = 'Je prête mon terminal à Aster Quill.'
    prose = 'Ilex prête son terminal à Aster Quill; Aster accepte le terminal.'
    loan = {'op':'transfer','actorId':'h','targetActorId':'n','item':item,'mode':'loan',
            'evidence':'Ilex prête son terminal à Aster Quill'}
    mutation(state,[loan],loan_action,prose)
    returned = 'Aster Quill vous rend le terminal.'
    row = {'op':'transfer','actorId':'n','targetActorId':'h','item':item,'mode':'return','evidence':returned}
    return_action = 'Aster Quill, rends-moi maintenant le terminal.'
    mutation(state,[row],return_action,returned)
    assert state['actors']['humans'][0]['inventory'] == [item]
    assert state['actors']['npcs'][0]['inventory'] == [item]


def test_owned_item_handoff_routes_as_action_while_ordinary_speech_stays_speech():
    from branch_demo.state_changes import grounded_possession_request
    state = small_state()
    state['actors']['humans'][0]['name'] = 'Ilex Ash'
    state['actors']['humans'][0]['inventory'] = ['terminal et matériel de terrain']
    state['actors']['npcs'][0]['name'] = 'Aster Quill'
    assert grounded_possession_request(state,'h','Je confie mon terminal et matériel de terrain à Aster Quill.')
    state['actors']['npcs'][0]['inventory'] = ['terminal et matériel de terrain']
    assert grounded_possession_request(state,'h','Aster Quill, rends-moi le terminal.')
    assert not grounded_possession_request(state,'h','Je donne ma parole à Aster Quill.')
    assert not grounded_possession_request(state,'h','Je voudrais lui prêter le terminal plus tard.')


def test_rejected_second_handoff_does_not_commit_first_transfer():
    state = small_state()
    item = 'Clef cuivre'
    action = 'Je prête la Clef cuivre à Aster et elle me la rendra ensuite.'
    rows = [
        {'op':'transfer','actorId':'h','targetActorId':'n','item':item,'mode':'loan',
         'evidence':'Aster accepte la Clef cuivre et la prend'},
        {'op':'transfer','actorId':'n','targetActorId':'h','item':item,'mode':'return',
         'evidence':'Aster montre la Clef cuivre sans la rendre'},
    ]
    prose = 'Aster accepte la Clef cuivre et la prend. Ensuite, Aster montre la Clef cuivre sans la rendre.'
    before = deepcopy(state)
    with pytest.raises(ValueError, match='ne confirme pas clairement'):
        mutation(state, rows, action, prose)
    assert state == before


@pytest.mark.parametrize('text', [
    'Je donne le terminal à Aster.',
    'Je prête mon terminal à Aster.',
    'Je propose à Aster de lui donner le terminal.',
    'Je demande à Aster si elle peut me prêter le terminal.',
])
def test_clear_gift_loan_offer_and_request_are_marked_for_safe_recovery(text):
    from branch_demo.state_changes import requested_change
    assert requested_change(text) == 'possession'


@pytest.mark.parametrize('text', [
    'Je montre le terminal à Aster sans le lui donner.',
    'Je ne donne pas le terminal à Aster.',
    'Je veux peut-être lui prêter le terminal plus tard.',
    'Je demande à Aster si le terminal est fonctionnel.',
])
def test_showing_denial_future_and_mention_do_not_authorize_transfer(text):
    from branch_demo.state_changes import requested_change
    assert requested_change(text) != 'possession'


@pytest.mark.parametrize('text', [
    'Je ne propose pas de prêter mon terminal à Aster.',
    'Je ne demande pas à Aster de me donner la clef.',
])
def test_negated_offer_or_request_does_not_authorize_transfer(text):
    from branch_demo.state_changes import requested_change
    assert requested_change(text) != 'possession'


def test_model_cannot_transfer_on_a_question_about_the_item():
    state = small_state()
    prose = 'Aster accepte de prendre la Clef cuivre.'
    row = {'op':'transfer','actorId':'h','targetActorId':'n','item':'Clef cuivre','evidence':prose}
    before = deepcopy(state)
    with pytest.raises(ValueError, match='Aucun transfert'):
        mutation(state, [row], 'Je demande à Aster si la Clef cuivre est solide.', prose)
    assert state == before


def test_public_offer_or_handover_without_recipient_acceptance_does_not_transfer():
    state = small_state()
    prose = 'Vous tendez la Clef cuivre à Aster Quill, qui hésite encore.'
    row = {'op':'transfer','actorId':'h','targetActorId':'n','item':'Clef cuivre',
           'mode':'gift','evidence':'Vous tendez la Clef cuivre à Aster Quill'}
    before = deepcopy(state)
    with pytest.raises(ValueError, match='ne confirme pas clairement'):
        mutation(state, [row], 'Je donne la Clef cuivre à Aster.', prose)
    assert state == before


def test_ambiguous_inventory_alias_and_other_human_recipient_are_rejected():
    state = small_state()
    state['actors']['humans'][0]['inventory'] = ['Clef cuivre', 'Clef bronze']
    state['actors']['humans'][0]['equipment']['bag'] = ['Clef cuivre', 'Clef bronze']
    prose = 'Aster accepte la Clef cuivre.'
    row = {'op':'transfer','actorId':'h','targetActorId':'n','item':'Clef cuivre','evidence':prose}
    before = deepcopy(state)
    with pytest.raises(ValueError, match='absent ou ambigu'):
        mutation(state, [row], 'Je donne la clef à Aster.', prose)
    assert state == before

    state['actors']['humans'].append({'id':'h2','name':'Benoît','type':'human','inventory':[]})
    before = deepcopy(state)
    row['targetActorId'] = 'h2'
    with pytest.raises(ValueError):
        mutation(state, [row], 'Je donne la Clef cuivre à Benoît.', 'Benoît accepte la Clef cuivre.')
    assert state == before


@pytest.mark.parametrize('outcome,expected', [
    ('freeform', 'Aucun changement mécanique n’est imposé à ce stade.'),
    ('success', 'La tentative réussit et produit un changement concret.'),
])
def test_french_physical_outcome_does_not_leak_english(outcome, expected):
    from branch_demo.engine import _physical_outcome_clause
    assert _physical_outcome_clause('freeform', outcome, french=True) == expected


@pytest.mark.parametrize('fault', ['human', 'remote', 'unnamed', 'different_destination', 'no_player_move', 'duplicate'])
def test_accompanying_move_rejects_invalid_bundle_atomically(fault):
    state = small_state()
    npc = state['actors']['npcs'][0]
    prose = 'Alice et Aster arrivent au Moulin ; le Port reste visible.'
    rows = [{'op': 'move', 'actorId': aid, 'location': 'Moulin', 'evidence': prose} for aid in ('h', 'n')]
    action = 'Je quitte la place avec Aster pour le Moulin.'
    if fault == 'human': npc['type'] = 'human'
    if fault == 'remote': npc['currentLocation'] = 'Tour'
    if fault == 'unnamed': action = 'Je quitte la place pour le Moulin.'
    if fault == 'different_destination': rows[1]['location'] = 'Port'
    if fault == 'no_player_move': rows = rows[1:]
    if fault == 'duplicate': rows += [deepcopy(rows[1])]
    before = deepcopy(state)
    with pytest.raises(ValueError): mutation(state, rows, action, prose)
    assert state == before


def test_profession_change_uses_final_scenario_hook(game):
    _, sid = game
    state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    state['characterCatalog']['publicHook'] = 'OLD_BOOTSTRAP_ARTIFACT'
    replace_generated_plan(state, engine._normalize_provider_scenario_plan(scenario()))
    roles = state['characterCatalog']['roles']
    new_role = next(row['id'] for row in roles if row['id'] != actor['characterBuild']['roleId'])
    preview = character_service.preview(state, actor, {'expectedRevision': actor['characterBuild']['revision'], 'roleId': new_role})
    assert preview['scenarioBond']['publicBrief'] == scenario()['summary']
    assert 'OLD_BOOTSTRAP_ARTIFACT' not in preview['biography']
    assert scenario()['summary'] in preview['biography']


def test_host_save_view_is_accessible_after_game_starts(game):
    client, sid, _, _, _ = target_scene(game)
    response = client.get(f'/play?session={sid}&host=1', follow_redirects=False)
    assert response.status_code == 200 and 'save-slots-block' in response.text
    ordinary = client.get(f'/play?session={sid}', follow_redirects=False)
    assert ordinary.status_code == 307 and ordinary.headers['location'].startswith('/table?')


def test_save_list_and_restore_require_host_capability(game):
    client, sid, player_token, _, _ = target_scene(game)
    path = f'/api/play/sessions/{sid}'
    assert client.get(path + '/slots').status_code == 401
    player_headers = {'X-Table-Capability': player_token}
    assert client.get(path + '/slots', headers=player_headers).status_code == 403
    assert client.post(path + '/load-slot', json={'slotName': 'missing'}).status_code == 401
    assert client.post(path + '/load-slot', json={'slotName': 'missing'}, headers=player_headers).status_code == 403

    state = engine._load_session_state(sid)
    authorized = client.post(path + '/authorize-manager', json={'managerCode': state['lobby']['managerCode']})
    assert authorized.status_code == 200
    operator = authorized.json()['operatorCapability']['token']
    operator_headers = {'X-Table-Capability': operator}
    assert client.get(path + '/slots', headers=operator_headers).status_code == 200
    assert client.post(path + '/load-slot', json={'slotName': 'missing'}, headers=operator_headers).status_code == 404


def test_failed_move_has_one_service_notice_and_no_invented_consequence(game, monkeypatch):
    c, sid, token, aid, _ = target_scene(game)
    state = engine._load_session_state(sid)
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'test', 'model': 'test'}
    persist(sid, state)
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider': 'test', 'model': 'test'}])
    # Plausible prose with no state receipt must not move the party or become a memory.
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', lambda *a, **k: {'text': 'Vous quittez la place et arrivez au Moulin. Le sentier est libre et chacun peut poursuivre son chemin.'})
    before = len(state['history'])
    before_turn = state['turn']
    before_turn_state = state['runtimeTurnState']
    before_cursor = before_turn_state['turnCursor']
    before_active = before_turn_state['activeActorId']
    before_budgets = deepcopy(before_turn_state['actors'][aid]['currentBudgets'])
    response = command(c, sid, token, 'action', {'actorId': aid, 'text': 'Je quitte la place pour le Moulin.'})
    assert response.status_code == 200, response.text
    final = engine._load_session_state(sid)
    events = final['history'][before:]
    assert final['scene']['location'] == state['scene']['location']
    assert any('pas pu confirmer' in row.get('text', '') for row in events)
    assert not any(row.get('source') == 'physical_world_exposition' or row.get('details', {}).get('messageClass') == 'physical_resolution' for row in events)
    assert 'The attempt changes' not in json.dumps(events)
    assert not engine._pending_roll_requests(final)
    assert final['turn'] == before_turn
    assert final['runtimeTurnState']['turnCursor'] == before_cursor
    assert final['runtimeTurnState']['activeActorId'] == before_active
    assert final['runtimeTurnState']['actors'][aid]['currentBudgets'] == before_budgets
    assert final['lastResolution']['phase'] == 'technical_failure'


def test_failed_loan_provider_restores_turn_and_does_not_leave_outcome_text(game, monkeypatch):
    c, sid, token, aid, _ = target_scene(game)
    state = engine._load_session_state(sid)
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider':'test','model':'test'}
    item = 'terminal et matériel de terrain'
    actor = engine._get_actor_by_id(state, aid)
    actor['inventory'] = [item]
    actor.setdefault('equipment', {})['bag'] = [item]
    npc = state['actors']['npcs'][0]
    npc['name'] = 'Aster Quill'
    npc['currentLocation'] = state['scene']['location']
    npc['inventory'] = []
    if isinstance(npc.get('equipment'), dict):
        npc['equipment']['bag'] = []
    persist(sid, state)
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider':'test','model':'test'}])
    # A provider that narrates a handoff but omits the authoritative mutation receipt
    # must be retried and then surfaced as an unconfirmed attempt.
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', lambda *a, **k: {
        'text':'Aster Quill accepte de prendre le terminal pour examiner les journaux.'
    })
    before = len(state['history'])
    before_turn = state['turn']
    before_cursor = state['runtimeTurnState']['turnCursor']
    before_location = state['scene']['location']
    response = command(c, sid, token, 'action', {
        'actorId':aid,
        'text':'Je confie à Aster Quill mon terminal et matériel de terrain pour examiner les journaux. Je le lui prête.',
    })
    assert response.status_code == 200, response.text
    final = engine._load_session_state(sid)
    events = final['history'][before:]
    assert actor['inventory'] == [item]
    assert engine._get_actor_by_id(final, aid)['inventory'] == [item]
    assert npc['inventory'] == []
    assert engine._get_actor_by_id(final, npc['id'])['inventory'] == []
    assert final['scene']['location'] == before_location
    assert final['turn'] == before_turn
    assert final['runtimeTurnState']['turnCursor'] == before_cursor
    assert final['lastResolution']['phase'] == 'technical_failure'
    assert any('pas pu confirmer' in row.get('text', '') for row in events)
    assert not any(row.get('details', {}).get('messageClass') == 'physical_resolution'
                   or row.get('source') == 'physical_world_exposition' for row in events)
    assert final['lastResolution']['actionNotConsumed'] is True


def test_successful_seizure_with_gm_fallback_commits_holder_before_scene_closure(game, monkeypatch):
    _, sid = game
    state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    target = state['actors']['npcs'][0]
    target['name'] = 'Aster Quill'
    target['currentLocation'] = state['scene']['location']
    actor['currentLocation'] = state['scene']['location']
    item = 'terminal et matériel de terrain'
    target['inventory'] = []
    target.setdefault('equipment', {})['bag'] = []
    actor['inventory'] = []
    actor.setdefault('equipment', {})['bag'] = []
    ledger = state.get('canonicalConsequenceLedger', {})
    records = ledger.get('records', {})
    removed_keys = [key for key, row in records.items()
                    if row.get('family') == 'possession'
                    and row.get('value', {}).get('itemLabel') == item]
    for key in removed_keys:
        records.pop(key, None)
    by_family = ledger.get('byFamily', {})
    by_family['possession'] = [key for key in by_family.get('possession', []) if key not in removed_keys]
    from branch_demo.canonical_consequences import apply_canonical_consequence
    apply_canonical_consequence(state, family='possession', consequence_id='aster-field-terminal',
        actor_id=target['id'], visibility='actors', visible_actor_ids=[actor['id'], target['id']],
        data={'itemLabel':item, 'ownerActorId':target['id'], 'holderActorId':target['id'], 'quantity':1},
        summary='Aster holds the field terminal.')
    state['config']['language'] = 'fr'
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider':'test','model':'test'}
    state['scene']['clockTarget'] = 5
    state['scene']['progress'] = 3
    state['scene']['threat'] = 0
    state['scene']['status'] = 'active'
    action = 'Je récupère de force le terminal et matériel de terrain qu’Aster Quill tient, sans lui demander.'
    effect = grounded_seizure_request(state, actor['id'], action)
    assert effect == {'kind':'seize_possession', 'actorId':actor['id'], 'sourceActorId':target['id'], 'item':item}
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider':'test','model':'test'}])
    def unavailable(*args, **kwargs):
        raise providers.ProviderCallError('recette: fournisseur indisponible')
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', unavailable)
    before_events = len(state.get('canonicalTimeline', {}).get('events') or [])
    before_possession_events = sum(1 for row in state['canonicalTimeline']['events']
                                   if row.get('kind') == 'consequence_possession'
                                   and row.get('details', {}).get('consequenceId') == 'aster-field-terminal')
    engine._apply_action_resolution(
        state, actor_id=actor['id'], text=action, display_text=action,
        requested_roll=None,
        resolved_roll={'formula':'2d6+3','total':13,'band':'strong'},
        explicit_action_id='attack', resolved_action_hint='attack',
        target_actor_id=target['id'], request_id='seizure-fallback-regression',
        arbitration_decision={}, player_intent={}, roll_request={},
        roll_visibility='public',
    )
    final_actor = engine._get_actor_by_id(state, actor['id'])
    final_target = engine._get_actor_by_id(state, target['id'])
    assert final_actor['inventory'] == [item]
    assert final_target['inventory'] == []
    records = [row for row in state['canonicalConsequenceLedger']['records'].values()
               if row.get('family') == 'possession' and row.get('value', {}).get('itemLabel') == item]
    item_record = next(row for row in records if row.get('consequenceId') == 'aster-field-terminal')
    assert item_record['value']['holderActorId'] == actor['id']
    assert item_record['value']['ownerActorId'] == target['id']
    assert sum(1 for row in state['canonicalTimeline']['events']
               if row.get('kind') == 'consequence_possession'
               and row.get('details', {}).get('consequenceId') == 'aster-field-terminal') == before_possession_events + 1
    assert state['scene']['status'] == 'resolved'
    assert state['scene']['progress'] == 5
    assert state['lastResolution']['physicalResolution']['outcomeClause'].startswith('Le transfert')
    assert any('propriété reste inchangée' in row.get('text', '')
               for row in state['history'] if row.get('speaker') == 'GM')
    assert len(state['canonicalTimeline']['events']) > before_events
    persist(sid, state)
    restored = engine._load_session_state(sid)
    assert engine._get_actor_by_id(restored, actor['id'])['inventory'] == [item]
    assert engine._get_actor_by_id(restored, target['id'])['inventory'] == []
    assert restored['scene']['status'] == 'resolved'
    retry_before = deepcopy(restored)
    with pytest.raises(ValueError):
        mutation(restored, [{'op':'seize','actorId':actor['id'],'sourceActorId':target['id'],
                             'item':item,'evidence':'Alice reprend le terminal à Aster.'}],
                 action, 'Alice reprend le terminal à Aster.', outcome='strong success')
    assert restored == retry_before


def test_partial_seizure_at_full_acquisition_clock_requires_canonical_effect(game, monkeypatch):
    """Public command path: a partial result cannot satisfy an acquisition objective by clock alone."""
    c, sid, token, actor_id, target_id = target_scene(game)
    state = engine._load_session_state(sid)
    actor = engine._get_actor_by_id(state, actor_id)
    target = engine._get_actor_by_id(state, target_id)
    item = 'terminal de terrain'
    actor['currentLocation'] = state['scene']['location']
    target['currentLocation'] = state['scene']['location']
    actor['inventory'] = []
    target['inventory'] = []
    from branch_demo.canonical_consequences import apply_canonical_consequence
    apply_canonical_consequence(
        state, family='possession', consequence_id='lot-a-partial-terminal',
        actor_id=target_id, visibility='actors', visible_actor_ids=[actor_id, target_id],
        data={'itemLabel': item, 'ownerActorId': target_id, 'holderActorId': target_id, 'quantity': 1},
        summary='Echo Mar holds the field terminal.',
    )
    state['config']['language'] = 'fr'
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'test', 'model': 'unavailable'}
    state['content']['ruleset']['id'] = 'graphwrite_edge'
    state['scene'].update(objective=f'Acquérir le {item} détenu par Echo Mar', clockTarget=5,
                          progress=4, threat=0, status='active')
    persist(sid, state)

    provider_attempts = []
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider':'test','model':'unavailable'}])
    def unavailable(*args, **kwargs):
        provider_attempts.append({'provider':'test','model':'unavailable'})
        raise providers.ProviderCallError('lot A fixture: MJ indisponible')
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', unavailable)

    before = engine._load_session_state(sid)
    before_revision = authority_snapshot(sid)['revision']
    before_record = next(row for row in before['canonicalConsequenceLedger']['records'].values()
                         if row.get('consequenceId') == 'lot-a-partial-terminal')
    action = f"Je prends de force le {item} qu’Echo Mar tient, sans lui demander."
    submitted = command(c, sid, token, 'action', {'actorId': actor_id, 'text': action,
                                                   'actionId':'attack', 'targetActorId':target_id})
    assert submitted.status_code == 200, submitted.text
    queued = engine._load_session_state(sid)
    pending = engine._pending_roll_requests(queued)
    assert len(pending) == 1, pending
    request = pending[0]

    # Keep the normal public roll command and dice parser; only control its RNG.
    formula = request['formula']
    match = engine.re.fullmatch(r'(\d*)d(\d+)([+-]\d+)?', formula.replace(' ', '').lower())
    assert match, formula
    count, sides, modifier = int(match.group(1) or 1), int(match.group(2)), int(match.group(3) or 0)
    wanted_sum = 8 - modifier
    assert count == 2 and 2 <= wanted_sum <= 12 and sides == 6, formula
    dice = [max(1, min(6, wanted_sum - 1)), wanted_sum - max(1, min(6, wanted_sum - 1))]
    assert sum(dice) == wanted_sum and all(1 <= value <= 6 for value in dice), dice
    class FixedSystemRandom:
        def __init__(self): self.values = iter(dice)
        def randint(self, low, high): return next(self.values)
    monkeypatch.setattr(engine.random, 'SystemRandom', FixedSystemRandom)
    roll_command_id = f"lot-a-partial-roll-{request['id']}"
    roll_headers = {'X-Table-Capability':token, 'X-Command-Id':roll_command_id,
                    'X-Expected-Revision':str(authority_snapshot(sid)['revision'])}
    roll_body = {'actorId':actor_id, 'requestId':request['id']}
    rolled = c.post(f'/api/play/sessions/{sid}/roll', json=roll_body, headers=roll_headers)
    assert rolled.status_code == 200, rolled.text
    after = engine._load_session_state(sid)
    assert provider_attempts
    assert after['lastResolution']['roll']['ruleCheckProposal']['rulesetId'] == 'graphwrite_edge'
    gm_messages = [row.get('text','') for row in after.get('history',[]) if row.get('speaker') == 'GM']
    assert any('n’a pas pu confirmer' in message for message in gm_messages), gm_messages
    possession = [row for row in after['canonicalConsequenceLedger']['records'].values()
                  if row.get('family') == 'possession'
                  and row.get('value', {}).get('itemLabel') == item]
    record = next(row for row in possession if row.get('consequenceId') == 'lot-a-partial-terminal')
    projection_response = c.get(f'/api/play/sessions/{sid}/view?actorId={actor_id}',
                                headers={'X-Table-Capability':token})
    assert projection_response.status_code == 200, projection_response.text
    projection = projection_response.json()
    projection_state = projection.get('state') or {}
    projection_view = projection.get('view') or {}
    assert projection_state.get('scene', {}).get('status') == 'active'
    assert any('objectif reste ouvert' in str(row.get('text') or '').casefold()
               for row in projection_state.get('history', []))
    from branch_demo.state_changes import grounded_seizure_request
    proposed_effect = grounded_seizure_request(after, actor_id, action)
    assert proposed_effect and proposed_effect['kind'] == 'seize_possession'
    import branch_demo.canonical_consequences as canonical_module
    import branch_demo.router as router_module
    import main as main_module
    module_paths = {'engine':engine.__file__, 'state_changes':__import__('branch_demo.state_changes', fromlist=['x']).__file__,
                    'canonical_consequences':canonical_module.__file__, 'router':router_module.__file__,
                    'main':main_module.__file__}
    worktree_root = Path(__file__).resolve().parents[1]
    assert all(Path(path).resolve().is_relative_to(worktree_root) for path in module_paths.values()), module_paths
    trace = {
        'modules': module_paths,
        'session':sid, 'actor':actor_id, 'target':target_id, 'item':item,
        'before': {'revision':before_revision, 'objective':before['scene'].get('objective'),
                   'progress':before['scene'].get('progress'), 'clockTarget':before['scene'].get('clockTarget'),
                       'sceneStatus':before['scene'].get('status'), 'owner':before_record['value']['ownerActorId'],
                       'holder':before_record['value']['holderActorId'], 'actorInventory':before['actors']['humans'][0]['inventory'],
                   'targetInventory':before['actors']['npcs'][0]['inventory'],
                   'actorXpFields':{key:value for key,value in before['actors']['humans'][0].items() if 'xp' in key.lower() or 'experience' in key.lower()}},
        'intent': {'text':action, 'actionId':request.get('pendingAction',{}).get('actionId'),
                  'requestId':request['id'], 'formula':formula, 'rollCommandId':roll_command_id},
        'roll':after.get('lastResolution',{}).get('roll'),
        'lastResolution': after.get('lastResolution'),
        'after': {'progress':after['scene'].get('progress'),
                  'sceneStatus':after['scene'].get('status'), 'holder':record['value']['holderActorId'],
                      'owner':record['value']['ownerActorId'],
                  'actorInventory':engine._get_actor_by_id(after,actor_id)['inventory'],
                  'targetInventory':engine._get_actor_by_id(after,target_id)['inventory'],
                  'threat':after['scene'].get('threat'), 'completionBlockedBy':after['scene'].get('completionBlockedBy'),
                  'completionRequiredPossession':after['scene'].get('completionRequiredPossession'),
                  'revision':authority_snapshot(sid)['revision'],
                  'actorXpFields':{key:value for key,value in engine._get_actor_by_id(after,actor_id).items() if 'xp' in key.lower() or 'experience' in key.lower()},
                  'gmText':[row.get('text','') for row in after.get('history',[]) if row.get('speaker')=='GM'][-3:],
                  'providerAttempts':provider_attempts,
                  'effectDecision':{'proposed':proposed_effect, 'canonicalEffectAccepted':False,
                                    'application':'not attempted',
                                    'reason':'partial band does not authorize seize; provider unavailable'},
                  'publicProjection':{'scene':projection_state.get('scene'), 'history':projection_state.get('history'),
                                      'tableNarrative':projection_view.get('tableNarrative'),
                                      'tableResolutionTruth':projection_view.get('tableResolutionTruth')}},
    }
    # A mixed result remains productive (progress and pressure), but the acquisition objective stays open.
    assert after['lastResolution']['roll']['total'] == 8
    assert after['lastResolution']['outcome'] == 'mixed success'
    assert after['scene']['progress'] == 5 and after['scene']['threat'] >= 1
    assert after['scene']['status'] == 'active'
    assert after['scene']['completionBlockedBy'] == 'canonical_acquisition_not_established'
    assert record['value']['holderActorId'] == target_id
    assert after['lastResolution'].get('actorProgression')
    assert after['lastResolution'].get('phase') == 'action'
    assert engine._get_actor_by_id(after, actor_id)['progression'] == after['lastResolution']['actorProgression']
    # Replaying the identical command ID returns its committed receipt without another mutation.
    repeated = c.post(f'/api/play/sessions/{sid}/roll', json=roll_body,
                      headers={**roll_headers, 'X-Expected-Revision':str(authority_snapshot(sid)['revision'])})
    assert repeated.status_code == 200, repeated.text
    retried = engine._load_session_state(sid)
    assert retried['scene']['progress'] == after['scene']['progress']
    assert retried['scene']['threat'] == after['scene']['threat']
    assert retried['scene']['status'] == 'active'
    assert engine._get_actor_by_id(retried, actor_id)['inventory'] == []
    assert engine._get_actor_by_id(retried, target_id)['inventory'] == [item]
    assert sum(1 for row in retried['canonicalTimeline']['events']
               if row.get('kind') == 'consequence_possession'
               and row.get('details', {}).get('consequenceId') == 'lot-a-partial-terminal') == 1
    # Save and reload through the public API; the original result and gate survive.
    operator_token = issue_capability(sid, role='operator')['token']
    saved = c.post(f'/api/play/sessions/{sid}/save', json={'slotName':'lot-a-partial-acquisition', 'note':'isolated regression'},
                   headers={'X-Table-Capability':operator_token, 'X-Command-Id':'lot-a-save-partial',
                            'X-Expected-Revision':str(authority_snapshot(sid)['revision'])})
    assert saved.status_code == 200, saved.text
    saved_session_id = saved.json()['sessionId']
    loaded = c.post(f'/api/play/sessions/{sid}/load-slot',
                    json={'slotName':'lot-a-partial-acquisition', 'sessionId':saved_session_id},
                    headers={'X-Table-Capability':operator_token})
    assert loaded.status_code == 200, loaded.text
    reloaded = loaded.json()['state']
    assert reloaded['scene']['status'] == 'active'
    assert reloaded['scene']['completionBlockedBy'] == 'canonical_acquisition_not_established'
    assert reloaded['lastResolution']['roll']['total'] == 8
    assert reloaded['lastResolution']['outcome'] == 'mixed success'
    assert engine._get_actor_by_id(reloaded, actor_id)['inventory'] == []
    assert engine._get_actor_by_id(reloaded, target_id)['inventory'] == [item]
    reloaded_item = next(row for row in reloaded['canonicalConsequenceLedger']['records'].values()
                         if row.get('consequenceId') == 'lot-a-partial-terminal')
    assert reloaded_item['value']['holderActorId'] == target_id
    retried_item = next(row for row in retried['canonicalConsequenceLedger']['records'].values()
                        if row.get('consequenceId') == 'lot-a-partial-terminal')
    trace['retry'] = {'sameCommandId':True, 'resultStatus':repeated.status_code,
                      'progress':retried['scene']['progress'], 'threat':retried['scene']['threat'],
                      'sceneStatus':retried['scene']['status'],
                      'owner':retried_item['value']['ownerActorId'], 'holder':retried_item['value']['holderActorId'],
                      'canonicalAcquisitionEvents':sum(1 for row in retried['canonicalTimeline']['events']
                          if row.get('kind')=='consequence_possession'
                          and row.get('details',{}).get('consequenceId')=='lot-a-partial-terminal')}
    trace['reloaded'] = {'route':'/load-slot', 'sessionId':saved_session_id,
                         'sceneStatus':reloaded['scene']['status'], 'progress':reloaded['scene']['progress'],
                         'threat':reloaded['scene']['threat'], 'roll':reloaded['lastResolution']['roll'],
                         'owner':reloaded_item['value']['ownerActorId'],
                         'holder':reloaded_item['value']['holderActorId'],
                         'actorInventory':engine._get_actor_by_id(reloaded,actor_id)['inventory'],
                         'targetInventory':engine._get_actor_by_id(reloaded,target_id)['inventory']}
    trace_path = os.environ.get('LOT_A_TRACE_PATH')
    if trace_path:
        with open(trace_path, 'w', encoding='utf-8') as handle: json.dump(trace, handle, ensure_ascii=False, indent=2)


def test_partial_result_still_advances_a_non_acquisition_objective_with_cost(game, monkeypatch):
    c, sid, token, actor_id, target_id = target_scene(game)
    state = engine._load_session_state(sid)
    state['config']['language'] = 'fr'
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider':'test','model':'unavailable'}
    state['content']['ruleset']['id'] = 'graphwrite_edge'
    state['scene'].update(objective='Repousser Echo Mar du sas', clockTarget=5, progress=4, threat=0, status='active')
    persist(sid, state)
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider':'test','model':'unavailable'}])
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg',
                        lambda *a, **k: (_ for _ in ()).throw(providers.ProviderCallError('fixture indisponible')))
    action = command(c, sid, token, 'action', {'actorId':actor_id, 'text':'Je frappe Echo Mar.',
                                                'actionId':'attack', 'targetActorId':target_id})
    assert action.status_code == 200, action.text
    pending = engine._pending_roll_requests(engine._load_session_state(sid))
    assert len(pending) == 1
    class FixedSystemRandom:
        def __init__(self): self.values = iter((4, 4))
        def randint(self, low, high): return next(self.values)
    monkeypatch.setattr(engine.random, 'SystemRandom', FixedSystemRandom)
    result = command(c, sid, token, 'roll', {'actorId':actor_id, 'requestId':pending[0]['id']})
    assert result.status_code == 200, result.text
    final = engine._load_session_state(sid)
    assert final['lastResolution']['roll']['total'] == 8
    assert final['lastResolution']['outcome'] == 'mixed success'
    assert final['scene']['progress'] == 5 and final['scene']['threat'] == 1
    assert final['scene']['status'] == 'resolved'


def test_refused_seizure_does_not_change_holder_or_owner():
    state = small_state()
    state['actors']['npcs'][0].update(name='Aster Quill', currentLocation='Place', inventory=['Terminal'])
    state['actors']['humans'][0].update(currentLocation='Place', inventory=[])
    action = 'Je récupère de force le Terminal qu’Aster Quill tient.'
    assert grounded_seizure_request(state, 'h', action)
    before = deepcopy(state)
    with pytest.raises(ValueError, match='échec'):
        mutation(state, [{'op':'seize','actorId':'h','sourceActorId':'n','item':'Terminal',
                          'evidence':'Alice arrache le Terminal à Aster Quill.'}],
                 action, 'Alice arrache le Terminal à Aster Quill.', outcome='failure')
    assert state == before


@pytest.mark.parametrize('text', [
    'Est-ce que je peux récupérer de force le Terminal qu’Aster Quill tient ?',
    'Je ne récupère pas le Terminal qu’Aster Quill tient.',
    'Je récupérerai le Terminal qu’Aster Quill tient demain.',
])
def test_non_action_seizure_language_does_not_establish_a_rolled_acquisition(text):
    state = small_state()
    state['actors']['npcs'][0].update(name='Aster Quill', currentLocation='Place', inventory=['Terminal'])
    state['actors']['humans'][0].update(currentLocation='Place', inventory=[])
    assert grounded_seizure_request(state, 'h', text) is None
    assert requested_change_for_test(text) == ''


@pytest.mark.parametrize('stream', [False, True])
@pytest.mark.parametrize('model,expected', [('qwen3:8b', False), ('qwen3:0.6b', False), ('llama3:8b', None)])
def test_qwen3_game_budget_targets_answer_in_sync_and_stream(monkeypatch, stream, model, expected):
    calls = []
    def sync(url, payload, **kwargs):
        calls.append(payload)
        return {'message': {'content': 'Bonjour.'}}
    def streaming(url, payload, **kwargs):
        calls.append(payload)
        yield json.dumps({'message': {'content': 'Bonjour.'}, 'done': True})
    monkeypatch.setattr(providers, '_post_json', sync)
    monkeypatch.setattr(providers, '_post_json_lines', streaming)
    kwargs = dict(provider='ollama', model=model, system_prompt='MJ', user_prompt='Bonjour', max_tokens=96)
    if stream: list(providers.call_chat_provider_stream(**kwargs))
    else: assert providers.call_chat_provider(**kwargs)['text'] == 'Bonjour.'
    assert calls[0].get('think') is expected
    assert calls[0]['options']['num_predict'] == 96


def test_known_multilingual_embedding_is_not_suggested_as_gm(monkeypatch):
    monkeypatch.setattr(providers, '_urlopen', lambda *a, **k: io.BytesIO(json.dumps({'models': [{'name': 'paraphrase-multilingual:latest'}, {'name': 'qwen3:8b'}]}).encode()))
    assert providers.list_provider_models(provider='ollama') == [{'id': 'paraphrase-multilingual:latest', 'kind': 'embedding'}, {'id': 'qwen3:8b', 'kind': 'text'}]
