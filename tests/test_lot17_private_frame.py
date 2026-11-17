"""Native preparation replay: new plan does not inherit provisional private fiction."""
import copy,json,os,tempfile
from pathlib import Path
import pytest
RUN=Path(tempfile.mkdtemp(prefix='talevyr-lot17-private-frame-tests-'))
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from branch_demo import characters,narrative_focus,engine
from test_prompt12_campaign_frame import game as native_game
PROOF=Path(__file__).resolve().parents[1]/'qa/artifacts/vps/lot17/private-frame-before.json'


def test_captured_real_plan_replayed_through_native_preparation_preserves_bio_and_known_fact(native_game,monkeypatch):
    c,e,create,state,tick,calls,_=native_game
    from branch_demo import providers
    captured=json.loads(PROOF.read_text())
    old_supplier=e.call_chat_provider
    def supplier(**kw):
        try:request=json.loads(kw['user_prompt'])
        except ValueError:request={}
        if 'enrich_or_replace' in request.get('task',''):
            return {'text':captured['rawPlanResponse'],'provider':kw['provider'],'model':kw['model']}
        return old_supplier(**kw)
    monkeypatch.setattr(e,'call_chat_provider',supplier);monkeypatch.setattr(providers,'call_chat_provider',supplier)
    ctx=create(scenarioMode='generate',gmMode='ai_gm',openingStyle='social');before=state(ctx);actor=before['actors']['humans'][0]
    assert actor['bootstrapPrivateFrame']['source']=='bootstrap_player_frame_v1'
    old_handout=actor['privateHandout'];assert old_handout
    bio='Mon histoire confirmée : j’ai aidé des voisins à réparer leur passage et je choisis librement mes engagements.'
    r=c.post('/api/play/sessions/'+ctx['sid']+'/lobby/bio',json={'seatId':ctx['seat'],'bio':bio},headers={'X-Table-Capability':ctx['player']});assert r.status_code==200
    r=c.post('/api/play/sessions/'+ctx['sid']+'/canonical-consequences',json={'family':'clue','consequenceId':'memory17','summary':'Le personnage connaît une observation antérieure.','visibility':'actors','visibleActorIds':[ctx['actor']],'actorId':ctx['actor'],'data':{'label':'Observation personnelle17','text':'CONNAISSANCE_CONSERVEE17','informationKind':'observation'}},headers={'X-Table-Capability':ctx['host'],'X-Command-Id':'known-before17','X-Expected-Revision':str(c.get('/api/play/sessions/'+ctx['sid']+'/view',params={'actorId':ctx['actor'],'seatId':ctx['seat']},headers={'X-Table-Capability':ctx['player']}).json()['authority']['revision'])})
    assert r.status_code==200,r.text
    before=state(ctx);known=copy.deepcopy(before['actorBeliefRuntime']);sheet=copy.deepcopy(before['actors']['humans'][0]['characterBuild'])
    after=tick(ctx);a=after['actors']['humans'][0]
    assert a['biography']==bio
    assert {k:v for k,v in a['characterBuild'].items() if k!='slot'}=={k:v for k,v in sheet.items() if k!='slot'}
    assert {k:v for k,v in a['characterBuild'].get('slot',{}).items() if k!='publicBrief'}=={k:v for k,v in sheet.get('slot',{}).items() if k!='publicBrief'}
    assert a['privateBriefing']['status']=='not_prepared'
    assert a['privateHandout']=='Aucun élément privé validé pour ce scénario.'
    assert a['privateObjective']=='' and a['biographyPayload']=={}
    assert old_handout not in json.dumps(a,ensure_ascii=False)
    assert 'CONNAISSANCE_CONSERVEE17' in json.dumps(after['actorBeliefRuntime'],ensure_ascii=False)
    archived=[r for r in after['preparationArtifacts']['events'] if r.get('kind')=='bootstrap_private_frame_invalidated']
    assert archived and archived[0]['archived']['privateHandout']==old_handout
    projection=c.get('/api/play/sessions/'+ctx['sid']+'/view',params={'actorId':ctx['actor'],'seatId':ctx['seat']},headers={'X-Table-Capability':ctx['player']});assert projection.status_code==200
    assert old_handout not in projection.text and 'bootstrapPrivateFrame' not in projection.text and 'bootstrap_private_frame_invalidated' not in projection.text
    # Archives are diagnostic evidence, not a source for a later provider.
    # Exercise the actual builders rather than a separately reconstructed prompt.
    opening_prompts=e._opening_frame_provider_prompt_bundle(after)
    gm_prompt=e._llm_user_prompt(after,actor=a,actor_name=a['name'],action_text='Je demande ce que nous pouvons examiner ici.',resolution=e.TurnResolution('freeform',None,0,0,'freeform','No resolved roll.'))
    for prompt in [*opening_prompts,gm_prompt]:
        assert old_handout not in prompt
        assert 'bootstrap_private_frame_invalidated' not in prompt
    assert bio in gm_prompt
    # Rebuilding after a normal biography edit cannot resurrect the old cache.
    assert c.post('/api/play/sessions/'+ctx['sid']+'/lobby/bio',json={'seatId':ctx['seat'],'bio':bio},headers={'X-Table-Capability':ctx['player']}).status_code==200
    assert state(ctx)['actors']['humans'][0]['privateHandout']==a['privateHandout']


def marked_actor():
    values={'privateBriefing':{'summaryText':'PROVISIONAL_PRIVATE17'},'privateHandout':'PROVISIONAL_PRIVATE17','privateObjective':'PROVISIONAL_GOAL17','biographyPayload':{'secret':'PROVISIONAL_SECRET17'}}
    return {'id':'actor17','biography':'AUTHORED_BIO17','characterBuild':{'roleId':'chosen17'},**values,'bootstrapPrivateFrame':{'source':'bootstrap_player_frame_v1','status':'provisional','scenarioId':'draft17','fields':{k:characters.private_frame_hash(v) for k,v in values.items()}}}


@pytest.mark.parametrize('condition',['changed','missing','confirmed','private_hook','played','legacy'])
def test_unattested_authored_confirmed_or_played_fields_are_not_cleared(condition):
    actor=marked_actor();state={'config':{'scenarioMode':'generate','language':'fr'},'actors':{'humans':[actor]},'lobby':{'phase':'character_build'},'turn':0}
    if condition=='changed':actor['privateHandout']='AUTHORED_PRIVATE17'
    if condition=='missing':actor.pop('bootstrapPrivateFrame')
    if condition=='confirmed':actor['bootstrapPrivateFrame']['confirmed']=True
    if condition=='private_hook':actor['characterBuild']['slot']={'privateHook':'AUTHORED_GOAL17'}
    if condition=='played':state['lobby']['phase']='in_play'
    if condition=='legacy':state['config']['scenarioMode']='library'
    before=copy.deepcopy(state);characters.invalidate_bootstrap_private_frames(state)
    if condition=='changed':
        assert actor['privateHandout']=='AUTHORED_PRIVATE17' and actor['biography']==before['actors']['humans'][0]['biography']
    else:assert state==before


def test_different_generated_case_invalidates_only_fingerprinted_derivatives():
    actor=marked_actor();actor['privateHandout']='Une histoire libre confirmée par son auteur.'
    state={'config':{'scenarioMode':'generate','language':'en'},'actors':{'humans':[actor]},'lobby':{'phase':'ready_check'},'turn':0,'actorBeliefRuntime':{'actors':{'actor17':{'facts':{'k':{'value':'KNOWN17'}}}}}}
    before=copy.deepcopy(state)
    assert characters.invalidate_bootstrap_private_frames(state)==['actor17']
    assert actor['privateBriefing']['summaryText']=='No private material has been validated for this scenario.'
    assert actor['privateHandout']==before['actors']['humans'][0]['privateHandout']
    assert state['actorBeliefRuntime']==before['actorBeliefRuntime'] and actor['characterBuild']==before['actors']['humans'][0]['characterBuild']
    events=copy.deepcopy(state['preparationArtifacts']['events']);assert characters.invalidate_bootstrap_private_frames(state)==[];assert state['preparationArtifacts']['events']==events


def test_explicit_private_character_fields_survive_native_generated_preparation(native_game):
    c,e,create,state,tick,calls,_=native_game
    authored={'id':'player_human_1','name':'Personnage libre17','archetype':'Guerrier','biography':'Une biographie choisie et cohérente avec un personnage volontairement atypique.','privateHandout':'HANDOUT_AUTEUR17 : mon engagement personnel reste le mien.','privateObjective':'OBJECTIF_AUTEUR17 : vérifier ma propre promesse.','privateBriefing':{'summaryText':'BRIEF_AUTEUR17 : un souvenir rédigé par son auteur.'}}
    # Even a supplied fake internal provenance must not let creation reclassify
    # authored fields as an automatic unconfirmed cache.
    authored['bootstrapPrivateFrame']={'source':'bootstrap_player_frame_v1','status':'provisional','fields':{k:characters.private_frame_hash(authored[k]) for k in ('privateHandout','privateObjective','privateBriefing')}}
    ctx=create(scenarioMode='generate',gmMode='ai_gm',playerCharacters=[authored]);after=tick(ctx);a=after['actors']['humans'][0]
    for key in ('privateHandout','privateObjective','privateBriefing'):assert a[key]==authored[key]
    archived=[r for r in after['preparationArtifacts']['events'] if r.get('kind')=='bootstrap_private_frame_invalidated']
    assert all(not set(r['archived'])&{'privateHandout','privateObjective','privateBriefing'} for r in archived)
