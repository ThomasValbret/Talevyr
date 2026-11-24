"""Deterministic provider doubles; real RPG authority, assembly, validation and persistence."""
import json
import os
from pathlib import Path
import pytest

@pytest.fixture
def game(tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'game.sqlite'))
    monkeypatch.setenv('TALEVYR_CREDENTIALS_FILE',str(tmp_path/'credentials.json'))
    monkeypatch.setenv('TALEVYR_SERVER_PROFILE','rpg')
    monkeypatch.delenv('TALEVYR_REGIE_DB',raising=False)
    from fastapi.testclient import TestClient
    from main import app
    from branch_demo import engine,providers
    calls=[];fault={'location':None}
    def provider(**kw):
        try:p=json.loads(kw['user_prompt'])
        except ValueError:p={}
        task=p.get('task','probe');calls.append(p)
        if 'enrich_or_replace' in task:
            result={'title':'La transmission perdue','summary':'Le signal du village est interrompu; découvrir la cause sans accuser les habitants.','fronts':[{'name':'Veilleurs','pressure':'nuit'}],'beats':[{'label':'Observer','purpose':'chercher'}],'memorySeeds':['Le signal est silencieux.']}
        elif 'refine_npc_and_cast' in task:result={'npcUpdates':[],'castNotes':['Les personnages acceptés conservent leurs identités.'],'memorySeeds':[]}
        elif 'write_opening_frame' in task:
            ref=p['locationContract']['locationRef']
            if fault['location'] is not None:ref=fault['location']
            result={'title':'Un signal à retrouver','locationRef':ref,'text':'Au lieu de rendez-vous convenu, les veilleurs attendent votre groupe. Le signal est interrompu et la nuit approche. Vous pouvez examiner le relais ou interroger le veilleur présent, sans emporter les documents.','openingPressure':'La nuit approche.','firstChoices':['Observer le relais','Interroger le veilleur'],'memorySeeds':[]}
        else:return {'text':'OK','provider':kw['provider'],'model':kw['model']}
        return {'text':json.dumps(result,ensure_ascii=False),'provider':kw['provider'],'model':kw['model']}
    monkeypatch.setattr(engine,'call_chat_provider',provider);monkeypatch.setattr(providers,'call_chat_provider',provider)
    c=TestClient(app)
    def create(**patch):
        body={'campaignName':'SIMULATION P12','humanPlayers':1,'aiPlayers':0,'language':'fr','settingGenre':'fantasy','seed':11611,'gmMode':'human_gm','stagedLaunch':True,'asyncPreparationSpeed':'slow','generationCostPolicy':{'preGame':{'maxCalls':8,'maxRequestedTokens':60000}},'managerCode':'p12-fixture-manager','joinCode':'p12-fixture-join','setupVoteCategories':[],'embeddingPlan':{'enabled':False},**patch}
        if body['gmMode']=='ai_gm':
            v=c.post('/api/play/provider/validate',json={'provider':'ollama','model':'p12-simulated','baseUrl':'http://127.0.0.1:11434'});assert v.status_code==200,v.text
            body.update(provider='ollama',model='p12-simulated',baseUrl='http://127.0.0.1:11434',providerValidationToken=v.json()['token'],providerStreamingMode='disabled')
        r=c.post('/api/play/bootstrap',json=body);assert r.status_code==200,r.text
        b=r.json();sid=b['sessionId'];host=b['operatorCapability']['token'];j=c.post(f'/api/play/sessions/{sid}/lobby/join',json={'seatName':'Recette','password':body['joinCode']});assert j.status_code==200,j.text
        return {'sid':sid,'host':host,'seat':j.json()['joinedSeatId'],'player':j.json()['playerCapability']['token'],'actor':j.json()['joinedActorId']}
    def state(ctx):
        r=c.get('/api/play/sessions/'+ctx['sid'],headers={'X-Table-Capability':ctx['host']});assert r.status_code==200,r.text;return r.json()['state']
    def tick(ctx):
        r=c.post(f'/api/play/sessions/{ctx["sid"]}/preparation/tick',json={'forceComplete':True},headers={'X-Table-Capability':ctx['host']});assert r.status_code==200,r.text;return state(ctx)
    return c,engine,create,state,tick,calls,fault

def test_reference_default_uses_declared_genre_not_first_pack(game):
    c,e,create,state,tick,calls,fault=game;x=create();s=tick(x)
    from branch_demo.compatibility import _pack_theme
    from branch_demo.content import get_pack
    assert _pack_theme(get_pack('worlds',s['content']['world']['id']))=='fantasy'
    assert s['content']['cast']['id']=='frontier_company'
    assert s['content']['scenario']['id']=='vault_under_sapphire_way'
    assert s['actors']['humans'][0]['archetype']=='Éclaireur'
    assert s['campaignFrame']['modeSource']=='default_library'
    assert s['scene']['location'] in [p['name'] for p in s['campaignFrame']['locations']]
    assert s['config']['launchIntent']['settingGenre']=='fantasy'

def test_explicit_compatible_library_and_atypical_template_are_preserved(game):
    c,e,create,state,tick,calls,fault=game
    x=create(worldId='emberfall_low_fantasy',rulesetId='d20_light',castId='frontier_company',scenarioId='watchtower_relic',scenarioMode='library')
    s=tick(x);assert {k:v['id'] for k,v in s['campaignFrame']['components'].items()}=={'world':'emberfall_low_fantasy','ruleset':'d20_light','cast':'frontier_company','scenario':'watchtower_relic'}
    assert s['campaignFrame']['modeSource']=='explicit'
    hybrid=create(worldId='black_lodge_mythos',rulesetId='d20_light',castId='void_ops_cell',scenarioId='breach_at_burn_scar',scenarioMode='library',allowedCharacterRoles=['Professor','Cartographe atypique'],playerCharacters=[{'name':'Personnage atypique','archetype':'Cartographe atypique','biography':'Une personne atypique, sans classe inférée de ce texte.'}])
    h=state(hybrid);assert h['content']['cast']['id']=='void_ops_cell' and h['content']['world']['id']=='black_lodge_mythos'
    assert h['actors']['humans'][0]['archetype']=='Cartographe atypique'
    assert h['actors']['humans'][0]['biography']=='Une personne atypique, sans classe inférée de ce texte.'
    assert h['campaignFrame']['choices']['settingGenre']=='fantasy' # Explicit hybrid is not normalized away.
    assert h.get('compatibility',{}).get('warnings')

def test_opening_rejects_unaccepted_identity_and_unapproved_alias_without_mutation(game):
    c,e,create,state,tick,calls,fault=game;x=create(gmMode='ai_gm');before=state(x)
    fault['location']={'id':'unaccepted-place','label':'Lieu inventé'}
    s=tick(x);assert s['asyncPreparation']['tasks']['opening_frame']['status']=='failed'
    assert s['scene']['location']==before['scene']['location']
    assert 'Lieu d’ouverture non validé' in s['asyncPreparation']['tasks']['opening_frame']['failureReason']
    assert s['openingSceneFrame']['text']==before['openingSceneFrame']['text']
    assert 'providerOpeningFrame' not in s['preparedScenario']
    last=next(p for p in reversed(calls) if 'write_opening_frame' in p.get('task',''))
    assert last['campaignFrame']['accepted']['components']==s['campaignFrame']['components']
    from branch_demo.campaign_frame import validate_opening
    ref={'id':s['campaignFrame']['sceneLocationId'],'label':'Autre lieu sans autorisation'}
    with pytest.raises(ValueError,match='alias'):validate_opening(s,{'raw':{'locationRef':ref}})
    # Only an explicitly accepted alias denotes the same place; no fuzzy label matching.
    record=next(p for p in s['campaignFrame']['locations'] if p['id']==ref['id']);record['aliases'].append('Nom autorisé')
    ref['label']='Nom autorisé';validate_opening(s,{'raw':{'locationRef':ref}})

def test_character_edit_preserves_confirmed_bio_and_invalidates_only_dependents(game):
    c,e,create,state,tick,calls,fault=game;x=create(gmMode='ai_gm');bio='Je suis une artisane attentive. Cette biographie confirmée doit rester exactement identique.'
    r=c.post(f'/api/play/sessions/{x["sid"]}/lobby/bio',json={'seatId':x['seat'],'bio':bio},headers={'X-Table-Capability':x['player']});assert r.status_code==200,r.text
    s=tick(x);assert s['asyncPreparation']['tasks']['opening_frame']['status']=='done'
    before=json.loads(json.dumps(s['preparationArtifacts']['tasks']));a=s['actors']['humans'][0];roles=s['characterCatalog']['roles'];new=next(p for p in roles if p['id']!=a['characterBuild']['roleId'])
    r=c.post(f'/api/play/sessions/{x["sid"]}/lobby/character/save',json={'seatId':x['seat'],'expectedRevision':a['characterBuild']['revision'],'roleId':new['id']},headers={'X-Table-Capability':x['player']});assert r.status_code==200,r.text
    s=state(x)
    assert s['actors']['humans'][0]['biography']==bio
    for k in ['world_context','rules_context','scenario_plan']:assert s['preparationArtifacts']['tasks'][k]==before[k]
    assert 'opening_frame' not in s['preparationArtifacts']['tasks']
    assert 'providerOpeningFrame' not in s['preparedScenario']
    s=tick(x);assert s['actors']['humans'][0]['characterBuild']['roleId']==new['id']
    assert s['actors']['humans'][0]['biography']==bio
    assert s['preparationArtifacts']['tasks']['scenario_plan']==before['scenario_plan']
    assert s['preparationArtifacts']['tasks']['opening_frame']!=before['opening_frame']
    assert sum('enrich_or_replace' in p.get('task','') for p in calls)==1
    assert sum('refine_npc_and_cast' in p.get('task','') for p in calls)==2
    assert sum('write_opening_frame' in p.get('task','') for p in calls)==2
    count=len(calls);tick(x);assert len(calls)==count
    old=e._load_session_state(x['sid']);r=c.post(f'/api/play/sessions/{x["sid"]}/preparation/tick',json={'forceComplete':True},headers={'X-Table-Capability':'outside'});assert r.status_code in (401,403);assert e._load_session_state(x['sid'])==old

def test_approved_alias_uses_same_id_through_public_preparation(game):
    c,e,create,state,tick,calls,fault=game
    world={'id':'test-custom-frame','title':'Un cadre accepté','module':{'themeHints':['fantasy']},'game':{'summary':'Un lieu de rencontre accepté.','startingLocations':['Atelier du pont'],'locationAliases':{'Atelier du pont':['Le Pont']}}}
    x=create(gmMode='ai_gm',customWorld=world,scenarioMode='library');s=state(x)
    fault['location']={'id':s['campaignFrame']['sceneLocationId'],'label':'Le Pont'}
    s=tick(x);assert s['asyncPreparation']['tasks']['opening_frame']['status']=='done'
    assert s['scene']['location']=='Atelier du pont'
    assert s['preparedScenario']['providerOpeningFrame']['locationRef']['id']==s['campaignFrame']['sceneLocationId']
    assert len({a['id'] for bucket in s['actors'].values() for a in bucket})==sum(len(bucket) for bucket in s['actors'].values())

def test_world_vote_rebinds_accepted_components_and_preserves_explicit_scenario(game):
    c,e,create,state,tick,calls,fault=game
    x=create(setupVoteCategories=['world'],scenarioMode='library',scenarioId='watchtower_relic')
    r=c.post(f'/api/play/sessions/{x["sid"]}/lobby/vote',json={'seatId':x['seat'],'category':'world','optionId':'sunfall_realms_high_fantasy'},headers={'X-Table-Capability':x['player']});assert r.status_code==200,r.text
    s=tick(x)
    assert s['campaignFrame']['components']['world']['id']=='sunfall_realms_high_fantasy'
    assert s['campaignFrame']['components']['world']['source']=='player_vote'
    assert s['campaignFrame']['components']['scenario']['id']=='watchtower_relic'
    assert s['campaignFrame']['components']['scenario']['source']=='explicit'
    assert s['campaignFrame']['sceneLocationId'] in {p['id'] for p in s['campaignFrame']['locations']}

def test_imported_sheet_keeps_stable_mechanical_choice_and_confirmed_bio(game):
    c,e,create,state,tick,calls,fault=game
    first=create(worldId='emberfall_low_fantasy',rulesetId='d20_light')
    actor=json.loads(json.dumps(state(first)['actors']['humans'][0]))
    actor['biography']='Une biographie libre confirmée, sans correspondance automatique avec un métier.'
    actor['archetype']='Ancien libellé du même modèle' # Stable build id is authoritative on an imported sheet.
    second=create(worldId='emberfall_low_fantasy',rulesetId='d20_light',playerCharacters=[actor])
    actual=state(second)['actors']['humans'][0]
    assert actual['characterBuild']['roleId']==actor['characterBuild']['roleId']
    assert actual['characterBuild']['allocation']==actor['characterBuild']['allocation']
    assert actual['biography']==actor['biography']

def test_legacy_draft_without_frame_or_fingerprints_reuses_committed_results(game):
    c,e,create,state,tick,calls,fault=game;x=create(gmMode='ai_gm');s=tick(x)
    s.pop('campaignFrame')
    for artifact in s['preparationArtifacts']['tasks'].values():artifact.pop('inputFingerprint',None)
    # Representative prior JSON format in an isolated fixture, with legitimate capabilities intact.
    from db.database import get_db
    db=get_db();db.execute('UPDATE sessions SET workspace_state=? WHERE id=?',(json.dumps(s),x['sid']));db.commit();db.close()
    checkpoints=json.loads(json.dumps(s['preparationArtifacts']['tasks']));n=len(calls)
    resumed=tick(x)
    assert 'campaignFrame' not in resumed and resumed['preparationArtifacts']['tasks']==checkpoints
    assert len(calls)==n and resumed['actors']==s['actors']
