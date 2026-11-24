"""Real native command boundary, authority and persistence; supplier-only doubles."""
import os,tempfile,json
from pathlib import Path
R=Path(tempfile.mkdtemp(prefix='talevyr-faithful-native-'))
os.environ.update(DB_PATH=str(R/'game.sqlite'),TALEVYR_BETA_ROOT=str(R/'control'),TALEVYR_BETA_SPACES=str(R/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(R/'transport'),TALEVYR_REGIE_DB=str(R/'regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(R/'none.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game
from test_world_engine_continuity import setup,material_response
from test_talevyr_lot7 import persist,command
from branch_demo import engine,providers,table_intents as ti

@pytest.mark.parametrize('text,mode,wanted',[
 ('Avec les précautions expliquées sur place, je reprends le joint de la vanne.','auto','declared_intent'),
 ('Je dis à Aster que j’ai réparé la vanne.','auto','roleplay_utterance'),
 ('Je réparerai la vanne demain si tu apportes les pièces.','auto','roleplay_utterance'),
 ('« Je répare la vanne », dit Aster.','auto','roleplay_utterance'),
 ('Je reprends le joint.','roleplay_utterance','roleplay_utterance'),
 ('Je pose ma tasse sur le rebord.','declared_intent','declared_intent'),
])
def test_native_classifier_is_the_admission_contract_not_another_heuristic(game,monkeypatch,text,mode,wanted):
 c,sid,cap,aid,state=setup(game,monkeypatch,'Le veilleur écoute, sans nouvel effet sur le mécanisme.')
 decision=ti.interpret_contribution(text,mode)
 pi,ar=engine._arbitrate_player_intent(state,actor_id=aid,text=text,explicit_expression_class=decision['retainedClass'],interpretation=decision)
 assert pi['expressionClass']==wanted and pi['interpretation']==decision
 assert ar['expressionClass']==wanted
 if wanted=='roleplay_utterance' or 'tasse' in text:
  assert not ar['rollRequired']

def test_native_ambiguous_input_does_not_mutate_or_call_supplier(game,monkeypatch):
 c,sid,cap,aid,state=setup(game,monkeypatch,'No call allowed')
 persist(sid,state);before=deepcopy(engine._load_session_state(sid));calls=[]
 monkeypatch.setattr(providers,'call_chat_provider',lambda **kw:calls.append(kw))
 r=command(c,sid,cap,'action',{'actorId':aid,'text':'Je pourrais réparer le joint.','expressionMode':'auto','expressionClass':'auto'})
 assert r.status_code in (400,409,422),r.text
 assert not calls
 after=engine._load_session_state(sid)
 for field in ('canonicalFacts','canonicalTimeline','scene','history','actors'):assert after.get(field)==before.get(field)

def test_social_parole_retains_opposition_and_no_free_success(game,monkeypatch):
 _,_,_,aid,state=setup(game,monkeypatch,'No supplier before explicit dice')
 target=state['actors']['npcs'][0]['id'];text='Je dis à la gardienne : « Laissez-nous examiner le mécanisme », pour la convaincre.'
 decision=ti.interpret_contribution(text,'roleplay_utterance')
 pi,ar=engine._arbitrate_player_intent(state,actor_id=aid,text=text,addressed_to_actor_id=target,interpretation=decision)
 assert pi['socialAttemptCandidate'] and ar['rollRequired'], json.dumps(ar,ensure_ascii=False)
 assert ar['status']=='requires_resolution'
 assert 'socialResolutionFrame' in ar or 'socialResolutionFrame' in pi

@pytest.mark.parametrize('position',['elsewhere',None])
def test_public_local_material_effect_requires_presence_without_scene_teleport(game,monkeypatch,position):
 c,sid,cap,aid,state=setup(game,monkeypatch,'placeholder')
 actor=engine._get_actor_by_id(state,aid)
 if position:actor['currentLocation']='Un autre lieu établi'
 else:actor.pop('currentLocation',None)
 location=state['scene']['location'];response=material_response(location)
 monkeypatch.setattr(providers,'call_chat_provider',lambda **kw:{'text':response,'provider':kw['provider'],'model':kw['model']})
 persist(sid,state);before=deepcopy(state)
 r=command(c,sid,cap,'action',{'actorId':aid,'text':'Avec précaution, je reprends le joint sans déplacer les repères.','expressionMode':'auto','expressionClass':'auto'})
 assert r.status_code==200,r.text
 after=engine._load_session_state(sid)
 assert after['scene']['location']==location
 assert engine._get_actor_by_id(after,aid).get('currentLocation')==actor.get('currentLocation')
 assert after.get('canonicalFacts')==before.get('canonicalFacts')
 assert after['lastResolution']['status']=='unconfirmed_response'
 visible=json.dumps(after['history'][len(before['history']):],ensure_ascii=False)
 assert ('n’est pas présent'if position else'n’est pas établie') in visible
 assert 'écoulement fonctionne de nouveau' not in visible
