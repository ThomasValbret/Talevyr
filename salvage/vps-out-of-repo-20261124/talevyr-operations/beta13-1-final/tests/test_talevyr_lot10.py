"""Regression cases captured during the real November 2 playtest.
Run this suite in its own process (legacy database initialization is global).
"""
import json
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game
from test_talevyr_lot7 import target_scene, command, persist
from branch_demo import engine, table_intents as intent, table_round, character_rules
from branch_demo.knowledge_retrieval import select
from branch_demo.play_contracts import apply_character_briefs, character_brief_roster
from branch_demo.router import PlayBootstrapRequest


@pytest.mark.parametrize('text', [
    "L'atelier est-il ouvert ?", "Je regarde cette anomalie.",
    "Je demande où se trouve la sortie.", "Je lui parle sans le menacer.",
    "Je ne menace pas Echo Mar.", "I do not threaten Echo Mar.",
    "Je descends cet escalier.", "J'attends sa réponse.",
])
def test_ordinary_words_and_negated_verbs_do_not_create_rolls(text):
    assert intent.intent_kind(text) == 'freeform'
    assert not engine._freeform_intent_needs_roll(text)


@pytest.mark.parametrize('text,expected', [
    ('Je ne frappe pas, mais je fouille le tiroir.','search'),
    ('Je cherche un passage puis je frappe Echo Mar.','attack'),
    ('Je menace Echo Mar.','parley'), ('I lie to the guard.','parley'),
    ('Je négocie un passage.','parley'), ('Je me faufile discrètement.','sneak'),
])
def test_positive_attempts_still_use_rules(text,expected):
    assert intent.intent_kind(text)==expected


def test_ordinary_conversation_continues_without_roll_or_harm(game):
    client,sid,token,actor,target=target_scene(game)
    for text in ["L'atelier est-il ouvert ?",'Je demande où se trouve la sortie.', 'Je parle à Echo Mar sans le menacer.']:
        result=command(client,sid,token,'action',{'actorId':actor,'text':text,'expressionClass':'roleplay_utterance'})
        assert result.status_code==200,result.text
        state=engine._load_session_state(sid)
        assert not engine._pending_roll_requests(state)
        person=engine._get_actor_by_id(state,actor)
        assert not person.get('harm') and not person.get('wounds')


@pytest.mark.parametrize('kind',['parley','search','sneak','freeform'])
def test_nonphysical_failures_do_not_invent_wounds(game,kind):
    _,sid=game; state=engine._load_session_state(sid);actor=state['actors']['humans'][0];before=deepcopy(actor)
    resolution=engine.TurnResolution(kind,{'total':1},0,1,'failure','Une complication.')
    assert engine._apply_harm_from_resolution(state,actor_id=actor['id'],resolution=resolution) is None
    assert actor==before
    assert not engine._runtime_effects_from_resolution(action_kind=kind,resolution=resolution)


def test_physical_harm_and_healing_update_the_actual_health_bar(game):
    _,sid=game;state=engine._load_session_state(sid);actor=state['actors']['humans'][0]
    actor['resources'].append({'id':'health','max':8,'current':8});actor['harm']=0;actor['maxHarm']=4
    resolution=engine.TurnResolution('attack',{'total':1},0,1,'failure','Danger physique.')
    effect=engine._apply_harm_from_resolution(state,actor_id=actor['id'],resolution=resolution)
    assert effect.harm_delta==1 and actor['harm']==1
    assert next(r for r in actor['resources'] if r['id']=='health')['current']==6
    assert actor['rulesSheet']['resourceTracks']==actor['resources']
    actor['harm']=0;actor['wounds']=[];engine._refresh_actor_conditions(actor)
    assert next(r for r in actor['resources'] if r['id']=='health')['current']==8
    assert 'wounded' not in actor['conditions']


def test_knowledge_uses_biography_and_witnessed_clues_without_leaking_other_seats(game):
    _,sid=game;state=engine._load_session_state(sid);a,b=state['actors']['humans']
    a['biography']='Clara a travaillé trois ans aux archives municipales. Elle est venue vérifier une lettre de sa sœur.'
    state['history']=[
      engine._history_event('gm','MJ','La photographie révèle une trace humide sur le bord gauche de la mallette. Les empreintes se dirigent vers la porte du quai.',source='director_stack:openai'),
      engine._history_event('gm','MJ','La photographie privée révèle le mot de passe SECRET_AUTRE_SIEGE. Cette information reste réservée au personnage concerné.',visibility='actors',actor_ids=[b['id']],source='director_stack:openai'),
      engine._history_event('player',a['name'],'La photographie prouve que JE_DECLARE_UN_FAUX_INDICE.',source='declaration')]
    persist(sid,state)
    result=table_round.question(sid,a['id'],'Pourquoi suis-je venue ici ?')
    assert 'trois ans aux archives' in result['answer']['answer']
    assert all(r['id'] in ('mission','biography') for r in result['answer']['evidence'])
    result=table_round.question(sid,a['id'],'Que sait-on de la trace humide sur la photographie ?')
    assert 'bord gauche de la mallette' in result['answer']['answer']
    assert 'SECRET_AUTRE_SIEGE' not in json.dumps(result)
    assert 'JE_DECLARE_UN_FAUX_INDICE' not in json.dumps(result)
    original=deepcopy(state['actors'])
    again=table_round.question(sid,a['id'],'La photo montre-t-elle la trace humide ?')
    assert result['answer']['id']==again['answer']['id']
    assert engine._load_session_state(sid)['actors']==original
    assert table_round.question(sid,a['id'],'secret',topic_id='lore:not-authorized')['answer']['evidence']==[]


def test_common_french_words_do_not_retrieve_unrelated_world_blurb():
    rows=[{'id':'world','title':'Monde','text':'Par les vieux chemins, des voyageurs arrivent.','tags':[]}]
    assert not select(rows,'La photo a été prise par qui ?')


def test_degraded_technical_response_is_not_remembered_as_a_world_fact():
    from branch_demo.knowledge_retrieval import narration_entries
    for source,details in [('conversation_fallback:provider_unavailable',{}),('provider_unavailable_notice',{}),('future_notice',{'messageClass':'service_notice'})]:
        assert not narration_entries([{'type':'gm','source':source,'details':details,
            'text':'La photographie a été perdue dans les archives. Cette phrase est un secours technique, pas une révélation.'}])


def test_roll_receipt_and_reload_contain_only_own_public_numbers(game):
    from branch_demo.player_commands import public_own_roll
    c,sid,token,actor,_=target_scene(game)
    r=command(c,sid,token,'action',{'actorId':actor,'text':'Je cherche une inscription sur la mallette.'})
    assert r.status_code==200,r.text
    pending=engine._pending_roll_requests(engine._load_session_state(sid))
    assert len(pending)==1
    r=command(c,sid,token,'roll',{'actorId':actor,'requestId':pending[0]['id']})
    assert r.status_code==200,r.text
    state=engine._load_session_state(sid)
    own=r.json()['view']['lastOwnRoll']
    assert own==public_own_roll(state,actor)
    assert own['requestId']==pending[0]['id'] and own['rolls'] and isinstance(own['total'],(int,float))
    assert set(own)<=set('id requestId actorId actorName formula rolls total modifier createdAt label visibility outcome'.split())
    # A later secret roll or another seat's roll must never replace this receipt.
    state['diceTray']['history'].extend([
        {'id':'other','actorId':'someone_else','visibility':'public','total':99},
        {'id':'private','actorId':actor,'visibility':'gm','total':88}])
    assert public_own_roll(state,actor)==own


def test_generated_seed_vocabulary_translates_labels_without_changing_identifiers():
    from branch_demo.generated_vocabulary import translate_seed
    original={'id':'Royal Quarter','regionId':'Royal Quarter','name':'Royal Quarter','role':'Engineer',
        'landmarks':['Airship quay'],'tags':['steampunk'],'customText':'Le Palais de Clara reste inchangé.'}
    actual=translate_seed(original)
    assert actual['id']==actual['regionId']=='Royal Quarter'
    assert actual['name']=='Quartier royal' and actual['role']=='Ingénieur'
    assert actual['landmarks']==['Quai des dirigeables'] and actual['tags']==original['tags']
    assert actual['customText']==original['customText']


def test_explicit_generate_mode_wins_over_a_stale_scenario(game):
    catalog=engine.list_catalog();old=catalog['scenarios'][0]['id']
    result=engine.create_game_session(PlayBootstrapRequest(humanPlayers=1,aiPlayers=0,gmMode='human_gm',stagedLaunch=True,
       scenarioMode='generate',scenarioId=old,settingGenre='steampunk',language='fr',seed=702).model_dump())
    state=result['state']
    assert state['content']['scenario']['id']!=old
    assert state['characterCatalog']['setting']=='steampunk'
    assert not state['config'].get('scenarioId')


def test_preparation_enriches_only_its_own_characters_and_preserves_mechanics(game):
    _,sid=game;state=engine._load_session_state(sid);human=state['actors']['humans'][0];ai=state['actors']['aiPlayers'][0]
    before=deepcopy(ai['rulesSheet']);oldbio=human['biography']
    bio='Après une panne dans les docks, ce personnage a aidé une famille de mécaniciens. Il revient aujourd’hui pour honorer sa promesse et retrouver leur atelier.'
    rows=[{'id':a['id'],'biography':bio,'motivation':'Retrouver les outils prêtés à cette famille.'} for a in (human,ai)]
    assert apply_character_briefs(state,rows)==[ai['id']]
    assert human['biography']==oldbio and ai['rulesSheet']==before
    state['config']['imposedCharacters']=True
    assert human['id'] in apply_character_briefs(state,rows)
    assert not apply_character_briefs(state,[{'id':'invented','biography':bio}])


def test_same_gm_call_cannot_erase_a_rolled_success(game,monkeypatch):
    _,sid=game;state=engine._load_session_state(sid);actor=state['actors']['humans'][0]
    state['config']['gmMode']='ai_gm';state['provider']={'provider':'openai','model':'test-model'}
    captured=[]
    def reply(*args,**kw):
        captured.append(kw)
        return {'ok':True,'text':'Vous échouez malgré le jet.', 'auxiliaryGmRuling':{'mode':'adapt','outcome':'failure','progressDelta':0,'threatDelta':1,'reason':'garder la tension'}}
    monkeypatch.setattr(engine,'_attempt_role_text_with_fault_containment',reply)
    monkeypatch.setattr(engine,'_collect_memory_context',lambda *a,**k:{})
    res=engine.TurnResolution('search',{'formula':'1d20','rolls':[18],'total':18},1,0,'success','Un indice est obtenu.')
    text,source,ruling=engine._produce_gm_response_with_ruling(state,actor=actor,actor_name=actor['name'],action_text='Je cherche une trace.',resolution=res)
    assert ruling['outcome']=='success' and 'Vous échouez' not in text
    assert len(captured)==1
    assert 'Mechanical result is locked' in captured[0]['user_prompt']
    assert 'TABLE RESPONSE CONTRACT' in captured[0]['user_prompt']
