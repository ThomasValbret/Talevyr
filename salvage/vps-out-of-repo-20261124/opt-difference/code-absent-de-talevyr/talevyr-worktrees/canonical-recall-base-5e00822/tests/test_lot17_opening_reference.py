"""Captured real failure, strict reference validation and bounded pre-play repair."""
import copy,json,os,tempfile
from pathlib import Path
import pytest
RUN=Path(tempfile.mkdtemp(prefix='talevyr-lot17-opening-tests-'))
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from branch_demo import engine,campaign_frame,narrative_focus
from test_prompt12_campaign_frame import game as native_game
FIXTURE=Path(__file__).resolve().parents[1]/'qa/artifacts/vps/lot17/opening-reference-before.json'


def test_exact_captured_opening_remains_rejected_without_mutation_and_prompt_uses_accepted_anchor():
    recorded=json.loads(FIXTURE.read_text());state=recorded['reproductionState'];before=copy.deepcopy(state)
    proposal=engine._normalize_provider_opening_frame(recorded['rawResponse'])
    with pytest.raises(ValueError,match='Libellé de lieu non reconnu'):
        campaign_frame.validate_opening(state,proposal)
    assert state==before
    _,raw=engine._opening_frame_provider_prompt_bundle(state);request=json.loads(raw)
    expected={'id':recorded['acceptedPlace']['id'],'label':recorded['acceptedPlace']['name']}
    assert request['requiredJsonShape']['locationRef']==request['locationContract']['locationRef']==expected
    assert request['locationContract']['allowedLabels']==[recorded['acceptedPlace']['name']]
    assert 'Copy locationRef.label exactly' in request['locationContract']['rule']
    assert 'Put descriptive details in text' in request['locationContract']['rule']
    assert state==before


def test_different_place_and_accepted_alias_use_same_strict_contract():
    state={'campaignFrame':{'sceneLocationId':'workshop-id','locations':[{'id':'workshop-id','name':'Atelier du levant','aliases':['Le Levant']}]},'scene':{'location':'Une table sous la fenêtre de l’atelier'},'config':{'language':'fr'}}
    _,raw=engine._opening_frame_provider_prompt_bundle(state);request=json.loads(raw)
    assert request['requiredJsonShape']['locationRef']=={'id':'workshop-id','label':'Atelier du levant'}
    assert request['locationContract']['allowedLabels']==['Atelier du levant','Le Levant']
    campaign_frame.validate_opening(state,{'raw':{'locationRef':{'id':'workshop-id','label':'Le Levant'}}})
    with pytest.raises(ValueError):campaign_frame.validate_opening(state,{'raw':{'locationRef':{'id':'other-id','label':'Atelier du levant'}}})


def test_provenance_limited_draft_repair_preserves_checkpoint_and_unrelated_positions():
    recorded=json.loads(FIXTURE.read_text());state=recorded['reproductionState'];old=state['scene']['location'];state['actors']['humans'].append({'id':'separate-person17','currentLocation':'Ailleurs'})
    state['preparationArtifacts']={'tasks':{'scenario_plan':{'effectApplied':True,'result':'captured-real-plan'},'npc_and_cast':{'effectApplied':True,'result':'captured-real-cast'}}}
    before=copy.deepcopy(state)
    assert narrative_focus.reconcile_preplay_opening_location(state)
    assert state['scene']['location']==recorded['acceptedPlace']['name']
    assert state['preparedScenario']['providerScenarioPlan']==before['preparedScenario']['providerScenarioPlan']
    assert state['preparationArtifacts']==before['preparationArtifacts']
    assert state['actors']['humans'][-1]['currentLocation']=='Ailleurs'
    for original,current in zip(before['actors']['humans'],state['actors']['humans']):
        assert current.get('biography')==original.get('biography')
        if original.get('currentLocation')==old:assert current['currentLocation']==recorded['acceptedPlace']['name']
    assert state['canonicalTimeline']['events'][-1]['kind']=='preparation_location_reconciled'
    second=copy.deepcopy(state);assert not narrative_focus.reconcile_preplay_opening_location(state);assert state==second
    for patch in [{'lobby':{'phase':'in_play'}},{'turn':1},{'scene':{'location':'A different legitimate place'}}]:
        untouched=copy.deepcopy(before);untouched.update(patch);check=copy.deepcopy(untouched)
        assert not narrative_focus.reconcile_preplay_opening_location(untouched)
        assert untouched==check


def test_normal_preparation_does_not_promote_unvalidated_plan_location(native_game,monkeypatch):
    c,e,create,state,tick,calls,_=native_game
    from branch_demo import providers
    def supplier(**kw):
        try:request=json.loads(kw['user_prompt'])
        except ValueError:request={}
        task=request.get('task','')
        if 'enrich_or_replace' in task:
            response={'title':'Une halte paisible','summary':'Une communauté négocie un entretien commun.','openingPressure':'Les habitants invitent les visiteurs à discuter.','hiddenTruth':'Les besoins de chacun sont sincères.','objective':'Choisir si et comment participer.','openingLocation':'Un banc ombragé dans un lieu non validé','leadWeb':[{'id':'a','playerView':'Des outils sont disponibles.'},{'id':'b','playerView':'Les habitants souhaitent discuter.'}],'fronts':[{'name':'Entretien','pressure':'La réparation reste à décider.'}],'beats':[{'label':'Écouter','purpose':'Comprendre les besoins.'}]}
        elif 'refine_npc_and_cast' in task:response={'npcUpdates':[],'castNotes':['Les habitants ont des intérêts distincts.']}
        elif 'write_opening_frame' in task:
            ref=request['locationContract']['locationRef']
            response={'title':'Une discussion','locationRef':ref,'text':'Les habitants vous accueillent au lieu convenu. Chacun expose ses besoins sans vous imposer une décision. Vous pouvez poser des questions, examiner les outils ou refuser de vous engager.','firstChoices':['Poser une question','Observer les outils']}
        else:return {'text':'OK','provider':kw['provider'],'model':kw['model']}
        return {'text':json.dumps(response,ensure_ascii=False),'provider':kw['provider'],'model':kw['model']}
    monkeypatch.setattr(e,'call_chat_provider',supplier);monkeypatch.setattr(providers,'call_chat_provider',supplier)
    ctx=create(scenarioMode='generate',gmMode='ai_gm',openingStyle='social');before=state(ctx);after=tick(ctx)
    assert after['asyncPreparation']['tasks']['opening_frame']['status']=='done'
    assert after['scene']['location']==before['scene']['location']
    assert after['preparedScenario']['providerScenarioPlan']['raw']['openingLocation']=='Un banc ombragé dans un lieu non validé'
    assert after['preparedScenario']['openingLocationProposal']['status']=='not_applied'
    assert [p.get('currentLocation') for p in after['actors']['humans']]==[p.get('currentLocation') for p in before['actors']['humans']]
