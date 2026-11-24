"""Pure consequence/knowledge contracts. Full public-handler recipe is separate."""
import copy,json,os
from pathlib import Path
RUN=Path('/var/lib/talevyr-lot15/tests-clues')/str(os.getpid());RUN.mkdir(parents=True,exist_ok=True,mode=0o700)
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'transport'),TALEVYR_CREDENTIALS_FILE=str(RUN/'no-credentials.json'),TALEVYR_INFERENCE_PAUSED='1')
from branch_demo import canonical_consequences as cc
from branch_demo import temporal_memory as tm


def state():
    return {'scene':{'location':'Salle','round':1},'turn':0,'actors':{'humans':[{'id':'alice','name':'Alice','type':'human'},{'id':'bob','name':'Bob','type':'human'},{'id':'carol','name':'Carol','type':'human'}],'npcs':[],'aiPlayers':[]},'config':{'language':'fr'}}

def clue(s,text='V1',label='Étiquette V1',scope='shared',audience=None,kind='observation'):
    return cc.apply_canonical_consequence(s,family='clue',consequence_id='seal',data={'label':label,'text':text,'informationKind':kind},summary=text,visibility=scope,visible_actor_ids=audience or [])


def test_historical_clue_excerpt_stays_pending_without_invented_label():
    s=state();tm.seed_initial_timeline(s);cc.ensure_consequence_ledger(s)
    raw='une transmission est horodatée à 02 h 14, mais le relevé reçu ne porte aucune entrée à cette minute'+'''<canonical_consequences>[{"family":"clue","consequenceId":"missing_transmission_0214","evidence":"une transmission est horodatée à 02 h 14, mais le relevé reçu ne porte aucune entrée à cette minute","data":{"time":"02:14","finding":"la copie expurgée contient une transmission absente du relevé reçu; les entrées adjacentes sont intactes"}}]</canonical_consequences>'''
    before=copy.deepcopy({k:s.get(k) for k in ['canonicalFacts','canonicalTimeline','canonicalConsequenceLedger']})
    public,props=cc.split_gm_consequence_proposals(raw);r=cc.process_gm_consequence_proposals(s,props,public_text=public,auto_commit_grounded_shared=True)
    assert props[0]['data']=={'time':'02:14','finding':'la copie expurgée contient une transmission absente du relevé reçu; les entrées adjacentes sont intactes'}
    assert not r['committed'];assert s['canonicalConsequenceProposals']['rows'][-1]['reviewReason']=='invalid_clue_shape'
    assert before=={k:s.get(k) for k in before}


def test_maintained_prompt_example_executes_real_parser_and_validator():
    s=state();public,props=cc.split_gm_consequence_proposals(cc.consequence_proposal_instruction())
    assert len(props)==1
    r=cc.process_gm_consequence_proposals(s,props,public_text='Le document porte un sceau bleu.',auto_commit_grounded_shared=True)
    assert len(r['committed'])==1
    key='consequence.clue.observed-seal'
    assert tm.actor_known_fact(s,key,'alice')['value']['text']=='Le document porte un sceau bleu.'


def test_private_new_version_never_replaces_known_old_value_or_metadata():
    s=state();first=clue(s);old=cc.consequence_summary(s,actor_id='alice')['records'][0]
    second=clue(s,'V2-PRIVATE-CONTENT','V2-PRIVATE-LABEL','actors',['bob'])
    a=cc.consequence_summary(s,actor_id='alice');b=cc.consequence_summary(s,actor_id='bob')
    assert 'V2-PRIVATE' not in json.dumps(a)
    assert a['records'][0]==old
    assert a['records'][0]['eventId']==first['event']['id'] and a['records'][0]['eventId']!=second['event']['id']
    assert 'V2-PRIVATE' not in tm.actor_temporal_prompt_frame(s,'alice')
    scoped=tm.canonical_temporal_prompt_frame(s,actor_id='alice')
    assert 'V2-PRIVATE' not in scoped and 'V1' in scoped
    assert 'V2-PRIVATE' in json.dumps(b) and 'V2-PRIVATE' in tm.canonical_temporal_prompt_frame(s)


def test_same_value_private_audience_change_is_not_skipped():
    s=state();first=clue(s,'same','same','actors',['bob']);second=clue(s,'same','same','actors',['alice'])
    assert second['event'] is not None and second['event']['id']!=first['event']['id']
    assert tm.actor_known_fact(s,'consequence.clue.seal','alice')['value']['text']=='same'
    assert tm.actor_known_fact(s,'consequence.clue.seal','carol') is None


def test_explicit_old_answer_share_updates_beliefs_not_global_or_speaker_newer_value():
    s=state();clue(s);clue(s,'V2_PRIVATE','V2_PRIVATE','actors',['bob']);snapshot=tm.actor_known_fact(s,'consequence.clue.seal','bob')
    clue(s,'V3_PRIVATE','V3_PRIVATE','actors',['bob']);global_before=copy.deepcopy(s['canonicalFacts']);ledger_before=copy.deepcopy(s['canonicalConsequenceLedger'])
    event=tm.append_canonical_event(s,kind='knowledge_shared',summary='Bob rapporte V2_PRIVATE',actor_id='bob',visibility='actors',visible_actor_ids=['alice','bob'])
    tm.share_known_fact_snapshots(s,source_actor_id='bob',recipient_ids=['alice','bob'],snapshots=[snapshot],event=event)
    assert tm.actor_known_fact(s,'consequence.clue.seal','alice')['value']['text']=='V2_PRIVATE'
    assert tm.actor_known_fact(s,'consequence.clue.seal','bob')['value']['text']=='V3_PRIVATE'
    assert tm.actor_known_fact(s,'consequence.clue.seal','carol')['value']['text']=='V1'
    assert s['canonicalFacts']==global_before and s['canonicalConsequenceLedger']==ledger_before
    a=cc.consequence_summary(s,actor_id='alice')['records'][0]
    assert a['eventId']==event['id'] and a['value']['text']=='V2_PRIVATE' and 'V3_PRIVATE' not in json.dumps(a)


def test_false_document_can_exist_without_changing_hidden_world_fact_or_stats():
    s=state();tm.append_canonical_event(s,kind='gate_state',summary='Secret porte fermée',visibility='gm_only',facts=[{'key':'world.gate.open','value':False,'label':'Porte','visibility':'gm_only'}]);before=copy.deepcopy(s['actors'])
    clue(s,'Le document affirme que la porte est ouverte.','Lettre du gardien',kind='document')
    assert s['canonicalFacts']['facts']['world.gate.open']['value'] is False
    a=cc.consequence_summary(s,actor_id='alice');assert a['records'][0]['value']['informationKind']=='document'
    assert 'world.gate' not in json.dumps(a) and s['actors']==before


def test_invalid_explicit_scope_never_becomes_shared_and_unknown_actor_stays_pending():
    for update,reason in [({'visibility':'gm_only'},'invalid_consequence_visibility'),({'actorId':'outsider'},'invalid_clue_actor_reference')]:
        s=state();proposal={'family':'clue','consequenceId':'bad','evidence':'Une inscription est visible.','data':{'label':'Inscription','informationKind':'observation'},**update}
        public,rows=cc.split_gm_consequence_proposals('Une inscription est visible.<canonical_consequences>'+json.dumps([proposal])+'</canonical_consequences>')
        result=cc.process_gm_consequence_proposals(s,rows,public_text=public,auto_commit_grounded_shared=True)
        assert not result['committed'] and s['canonicalConsequenceProposals']['rows'][-1]['reviewReason']==reason
        assert not cc.consequence_summary(s,actor_id='alice')['records']

def test_malformed_clue_types_do_not_crash_or_get_promoted():
    for data in [{'label':{'bad':'object'}},{'label':'Label','informationKind':{}},{'label':'Label','text':[]},{'label':'Label','discoveredByActorIds':'alice'}]:
        s=state();proposal={'family':'clue','consequenceId':'bad','evidence':'Une inscription est visible.','data':data}
        result=cc.process_gm_consequence_proposals(s,[proposal],public_text='Une inscription est visible.',auto_commit_grounded_shared=True)
        assert not result['committed'] and s['canonicalConsequenceProposals']['rows'][-1]['reviewReason'].startswith('invalid_clue')


def test_shared_attribution_requires_source_disclosure_in_the_published_account():
    s=state();s['actors']['npcs']=[{'id':'hidden','name':'PRIVATE_SOURCE_NAME','type':'npc'}]
    proposal={'family':'clue','consequenceId':'testimony','evidence':'Une personne affirme que la porte est ouverte.','data':{'label':'Propos rapporté','text':'La porte serait ouverte.','informationKind':'testimony','attributedToActorId':'hidden'}}
    r=cc.process_gm_consequence_proposals(s,[proposal],public_text='Une personne affirme que la porte est ouverte.',auto_commit_grounded_shared=True)
    assert not r['committed'] and s['canonicalConsequenceProposals']['rows'][-1]['reviewReason']=='source_attribution_not_in_published_account'
    assert not cc.consequence_summary(s,actor_id='alice')['records']
    r=cc.process_gm_consequence_proposals(s,[proposal],public_text='PRIVATE_SOURCE_NAME parle. Une personne affirme que la porte est ouverte.',auto_commit_grounded_shared=True)
    assert len(r['committed'])==1


def test_share_only_teaches_actual_hearers_and_cannot_create_unowned_knowledge():
    s=state();clue(s,'BOB_ONLY','Bob observation','actors',['bob'])
    snapshot=tm.actor_known_fact(s,'consequence.clue.seal','bob')
    event=tm.append_canonical_event(s,kind='knowledge_shared',summary='Bob parle à Alice',actor_id='bob',visibility='actors',visible_actor_ids=['alice','bob'])
    tm.share_known_fact_snapshots(s,source_actor_id='bob',recipient_ids=['alice','carol'],snapshots=[snapshot],event=event)
    assert tm.actor_known_fact(s,'consequence.clue.seal','alice')['value']['text']=='BOB_ONLY'
    assert tm.actor_known_fact(s,'consequence.clue.seal','carol') is None
    absent=dict(snapshot,key='consequence.clue.unowned')
    assert tm.share_known_fact_snapshots(s,source_actor_id='bob',recipient_ids=['alice'],snapshots=[absent],event=event)==[]
    assert tm.actor_known_fact(s,'consequence.clue.unowned','alice') is None
