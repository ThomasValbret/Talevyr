"""Bounded natural wording; arrival evidence and actor authority remain required."""
from copy import deepcopy
import pytest
from branch_demo.table_intents import intent_kind,physical_declaration
from branch_demo.state_changes import requested_change,apply_changes


def state():
    return {'actors':{'humans':[{'id':'alice','name':'Alice','type':'human','currentLocation':'Place','inventory':[]},
                              {'id':'bob','name':'Bob','type':'human','currentLocation':'Banc','inventory':[]}],
                      'aiPlayers':[],'npcs':[]},'scene':{'location':'Banc'},'config':{'gmMode':'ai_gm'}}


@pytest.mark.parametrize('text,destination,evidence',[
    ('Je me déplace jusqu’aux premières planches du jardin bas.','premières planches du jardin bas','Bob arrive aux premières planches du jardin bas.'),
    ('Je me déplace prudemment vers le belvédère du canal.','belvédère du canal','Bob atteint le belvédère du canal.'),
    ('Je me dirige directement vers la Maison des écluses.','Maison des écluses','Bob entre dans la Maison des écluses.'),
])
def test_asserted_present_route_accepts_valid_arrival_for_acting_character(text,destination,evidence):
    assert intent_kind(text)=='move'
    assert requested_change(text)=='move'
    assert physical_declaration(text)
    s=state()
    apply_changes(s,[{'op':'move','actorId':'bob','location':destination,'evidence':evidence}],actor_id='bob',action_text=text,public_text=evidence,outcome='automatic action')
    assert s['actors']['humans'][1]['currentLocation']==destination
    assert s['actors']['humans'][0]['currentLocation']=='Place'


@pytest.mark.parametrize('text',[
    'Est-ce que je me déplace jusqu’au Moulin ?',
    'Je ne me déplace pas jusqu’au Moulin.',
    'Je me déplace jusqu’au Moulin demain.',
    'Je me déplacerai jusqu’au Moulin.',
    'Je voudrais me déplacer jusqu’au Moulin.',
    'Je dis : « Je me déplace jusqu’au Moulin. »',
    'Bob se déplace jusqu’au Moulin.',
    'Déplace-toi jusqu’au Moulin.',
    'Si je me déplace jusqu’au Moulin, la porte sera-t-elle ouverte ?',
    'Je me déplace pour mieux observer les marques.',
])
def test_questions_plans_negations_quotes_and_other_actors_do_not_authorize_move(text):
    assert intent_kind(text)!='move'
    assert requested_change(text)!='move'
    s=state();before=deepcopy(s)
    with pytest.raises(ValueError):
        apply_changes(s,[{'op':'move','actorId':'bob','location':'Moulin','evidence':'Bob arrive au Moulin.'}],actor_id='bob',action_text=text,public_text='Bob arrive au Moulin.',outcome='automatic action')
    assert s==before


def test_recognized_movement_still_requires_arrival_and_does_not_move_another_human():
    text='Je me déplace jusqu’au Moulin.';s=state();before=deepcopy(s)
    for actor,evidence in [('bob','Bob se dirige vers le Moulin.'),('alice','Alice arrive au Moulin.')]:
        with pytest.raises(ValueError):
            apply_changes(s,[{'op':'move','actorId':actor,'location':'Moulin','evidence':evidence}],actor_id='bob',action_text=text,public_text=evidence,outcome='automatic action')
        assert s==before
    # No move proposal still means no arrival, even for a clear declaration.
    apply_changes(s,[],actor_id='bob',action_text=text,public_text='Le jardin comporte des zones sèches.',outcome='freeform')
    assert s['actors']['humans'][1]['currentLocation']=='Banc'


def test_original_departure_text_was_already_recognized_without_arrival():
    text='Je quitte le banc et me dirige vers les premières planches du jardin bas pour voir jusqu’où l’eau atteint les cultures et s’il reste des zones sèches.'
    assert intent_kind(text)=='move' and requested_change(text)=='move'
    s=state();apply_changes(s,[],actor_id='bob',action_text=text,public_text='Les planches du jardin présentent des zones sèches.',outcome='freeform')
    assert s['actors']['humans'][1]['currentLocation']=='Banc'
