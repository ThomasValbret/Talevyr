"""Lot15 movement boundaries; only in-memory state, no supplier transport."""
import os
from pathlib import Path
ROOT=Path('/var/lib/talevyr-lot15/movement/tests')
for key,name in {'DB_PATH':'game.sqlite','TALEVYR_REGIE_DB':'diagnostics.sqlite','TALEVYR_BETA_ROOT':'control','TALEVYR_BETA_SPACES':'spaces','TALEVYR_BETA_TRANSPORT_ROOT':'transport','TALEVYR_CREDENTIALS_FILE':'credentials.json'}.items():
    value=os.environ.get(key)
    if value and any(Path(value).resolve().is_relative_to(Path(p)) for p in ['/var/lib/talevyr-beta','/var/lib/talevyr-beta-spaces','/var/lib/talevyr-prompt11','/var/lib/talevyr-lot14']):raise RuntimeError('Refusing a historical/live test path: '+key)
    os.environ.setdefault(key,str(ROOT/name))
os.environ['TALEVYR_INFERENCE_PAUSED']='1'
from copy import deepcopy
import pytest
from branch_demo.state_changes import apply_changes,requested_change,instruction
from branch_demo.table_intents import intent_kind,physical_declaration


def world():
    return {'actors':{'humans':[{'id':'alice','name':'Alice','type':'human','currentLocation':'Place','inventory':[]},{'id':'bob','name':'Bob','type':'human','currentLocation':'Tour','inventory':[]}],'aiPlayers':[],'npcs':[{'id':'guide','name':'Aster','type':'npc','currentLocation':'Place','inventory':[]}]},'scene':{'location':'Place'},'config':{'gmMode':'ai_gm'}}
def move(state,prose,*,evidence=None,actor='alice',destination='Moulin',declaration='Je me rends au Moulin.'):
    return apply_changes(state,[{'op':'move','actorId':actor,'location':destination,'evidence':evidence or prose}],actor_id='alice',action_text=declaration,public_text=prose,outcome='automatic action')

@pytest.mark.parametrize('declaration',['Est-ce que je vais au Moulin ?','Est-ce que je pars au Moulin ?','Je pars au Moulin demain.','Je me rends au Moulin plus tard.','Je dis : « Je pars au Moulin. »','Je ne pars pas au Moulin.','I go to the mill tomorrow.','Can I go to the mill?'])
def test_questions_future_and_reported_speech_are_not_travel(declaration):
    assert requested_change(declaration)!='move'
    state=world();before=deepcopy(state)
    with pytest.raises(ValueError):move(state,'Alice arrive au Moulin.',declaration=declaration)
    assert state==before

@pytest.mark.parametrize('declaration',['Je pars au Moulin. Tu viens ?','Je vais au Moulin. Tu viens ?','Je me rends au Moulin.','Je pars demain, mais je vais au Moulin maintenant.'])
def test_clear_declaration_is_retained_before_another_question(declaration):
    assert requested_change(declaration)=='move'
    state=world();move(state,'Alice arrive au Moulin.',declaration=declaration)
    assert state['actors']['humans'][0]['currentLocation']=='Moulin'
    assert state['actors']['humans'][1]['currentLocation']=='Tour'
    assert state['actors']['npcs'][0]['currentLocation']=='Place'

@pytest.mark.parametrize('prose',[
    'Vous partez de la Place vers le Moulin, mais vous n’êtes pas encore arrivée.',
    'Vous vous dirigez vers le Moulin.',
    'Vous arriverez au Moulin demain.',
    'Vous pourriez arriver au Moulin si le passage est libre.',
    'Si Alice arrive au Moulin, elle pourra chercher le registre.',
    'Alice n’arrive pas au Moulin.',
    'You will reach Moulin tomorrow.',
    'Alice regarde Bob qui arrive au Moulin.',
    'Vous regardez Bob qui arrive au Moulin.',
    'Alice observe Aster qui guide Bob jusqu’au Moulin.',
])
def test_departure_denial_hypothesis_and_another_actor_cannot_prove_arrival(prose):
    state=world();before=deepcopy(state)
    with pytest.raises(ValueError,match='Arrivée'):move(state,prose)
    assert state==before

@pytest.mark.parametrize('prose',[
    'Alice arrive au Moulin.',
    'Vous arrivez au Moulin.',
    'Vous rejoignez le Moulin.',
    'Vous atteignez le Moulin.',
    'Tu es arrivée au Moulin.',
    'Vous quittez la Place et arrivez au Moulin.',
    'Alice atteint le Moulin.',
    'Alice entre dans le Moulin.',
    'You reach Moulin.',
    'Alice suit Aster, qui la guide jusqu’au Moulin.',
    'Aster guide Alice jusqu’au Moulin.',
    'Aster vous conduit jusqu’au Moulin.',
])
def test_affirmative_arrivals_and_guided_endpoint_are_accepted(prose):
    state=world();move(state,prose)
    assert state['actors']['humans'][0]['currentLocation']=='Moulin'
    assert state['actors']['humans'][1]['currentLocation']=='Tour'


def test_another_human_cannot_be_moved_by_the_same_declaration():
    state=world();before=deepcopy(state)
    with pytest.raises(ValueError,match='autre personnage'):move(state,'Alice et Bob arrivent au Moulin.',actor='bob',declaration='Je me rends au Moulin avec Bob.')
    assert state==before


def test_settled_destination_can_be_new_without_claiming_a_catalog_gate():
    state=world();prose='Alice arrive au Pavillon oublié.'
    move(state,prose,destination='Pavillon oublié',declaration='Je me rends au Pavillon oublié.')
    assert state['actors']['humans'][0]['currentLocation']=='Pavillon oublié'
    assert any(f.get('value')=='Pavillon oublié' for f in state['canonicalFacts']['facts'].values())


def test_emission_instruction_does_not_promote_departure_to_arrival():
    prompt=instruction(world(),'alice','Je me rends au Moulin.')
    assert 'departure' in prompt and 'NOT an arrival confirmation' in prompt
    assert 'return no move row' in prompt and 'Never move another human without their own action' in prompt
