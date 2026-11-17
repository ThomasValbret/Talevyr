"""Isolated local tests of the existing canonical ledger, never a provider."""
import os,json,copy
from pathlib import Path
RUN=Path('/var/lib/talevyr-world-consequences/tests-contract')/str(os.getpid());RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'transport'),TALEVYR_CREDENTIALS_FILE=str(RUN/'no-credentials.json'),TALEVYR_INFERENCE_PAUSED='1')
from branch_demo import canonical_consequences as cc
from branch_demo import temporal_memory as tm


def state():
 s={'scene':{'location':'Cour','locationId':'cour'},'turn':0,'actors':{'humans':[{'id':'alice','name':'Alice','type':'human','currentLocation':'Cour'},{'id':'bob','name':'Bob','type':'human'}],'npcs':[{'id':'warden','name':'Intendante','type':'npc'}],'aiPlayers':[]},'config':{'language':'fr'}}
 tm.seed_initial_timeline(s);cc.ensure_consequence_ledger(s);return s


def material(s,*,condition='repaired',outcome='success',accessible=None,actor='alice',location='cour',cid='sluice'):
 data={'locationId':location,'label':'Dispositif de partage','condition':condition,'transformations':['appui stabilisé']}
 if accessible is not None:data['accessible']=accessible
 p={'family':'location_state','consequenceId':cid,'evidence':'Le dispositif est remis en état.','data':data}
 return cc.process_gm_consequence_proposals(s,[p],public_text='Le dispositif est remis en état.',acting_actor_id=actor,resolved_outcome=outcome,auto_commit_grounded_shared=True)


def terms():
 return {'promisorActorId':'alice','beneficiaryActorIds':['warden'],'text':'Dégager les dépôts aujourd’hui sans changer le tracé.','limits':['aujourd’hui','sans entretien régulier'],'conditions':['sans changer le tracé'],'fulfillmentCondition':{'family':'location_state','consequenceId':'sluice','field':'condition','equals':'repaired'},'breachCondition':{'family':'location_state','consequenceId':'sluice','field':'condition','equals':'deliberately_damaged'}}


def proposal(status='active',**changes):
 data=terms();data.update(status=status,acceptedByActorIds=['alice','warden'],acceptanceEvidenceByActorId={'alice':'Je peux aider aujourd’hui','warden':'Intendante accepte cette aide limitée.'});data.update(changes)
 return {'family':'commitment','consequenceId':'limited-repair','evidence':'Intendante accepte cette aide limitée.','actorId':'alice','data':data}


def process(s,p,**kw):
 return cc.process_gm_consequence_proposals(s,[p],public_text='Intendante accepte cette aide limitée.',action_text='Je peux aider aujourd’hui ; je ne promets pas un entretien régulier.',acting_actor_id='alice',resolved_outcome='accepted',auto_commit_grounded_shared=True,**kw)


def last_reason(s):return s['canonicalConsequenceProposals']['rows'][-1]['reviewReason']


def test_repair_requires_server_resolution_not_narrative_success_alone():
 for outcome in ['', 'failure','freeform']:
  s=state();before=copy.deepcopy(s['canonicalFacts']);assert not material(s,outcome=outcome)['committed'];assert last_reason(s)=='material_change_without_resolved_authority';assert s['canonicalFacts']==before
 s=state();assert material(s,outcome='accepted')['committed'];assert cc.canonical_requirement_met(s,{'family':'location_state','consequenceId':'sluice','field':'condition','equals':'repaired'})


def test_partial_repair_stays_partial_and_does_not_open_access():
 for data in [{'condition':'repaired'},{'condition':'partially_repaired','accessible':True}]:
  s=state();assert not material(s,outcome='partial',**data)['committed'];assert last_reason(s)=='partial_resolution_cannot_restore_full_function'
 s=state();assert material(s,outcome='partial',condition='partially_repaired',accessible=False)['committed'];assert not cc.canonical_requirement_met(s,{'family':'location_state','consequenceId':'sluice','field':'condition','equals':'repaired'})


def test_material_reference_and_actor_must_be_established():
 for args,reason in [({'location':'invented'},'material_location_not_established'),({'actor':'outsider'},'missing_execution_actor')]:
  s=state();assert not material(s,**args)['committed'];assert last_reason(s)==reason


def test_requirement_known_version_is_distinct_from_private_objective_update():
 s=state();cc.apply_canonical_consequence(s,family='location_state',consequence_id='sluice',data={'locationId':'cour','condition':'damaged'})
 cc.apply_canonical_consequence(s,family='location_state',consequence_id='sluice',data={'condition':'repaired'},visibility='actors',visible_actor_ids=['bob'])
 req={'family':'location_state','consequenceId':'sluice','field':'condition','equals':'repaired'}
 assert cc.canonical_requirement_met(s,req)
 assert not cc.canonical_requirement_met(s,dict(req,knownByActorId='alice'))
 assert cc.canonical_requirement_met(s,dict(req,knownByActorId='$actor'),actor_id='bob')
 assert not cc.canonical_requirement_met(s,dict(req,knownByActorId='outsider'))


def test_requirement_is_typed_bounded_and_read_only():
 s=state();before=copy.deepcopy(s)
 for bad in [None,{},dict(family=[],field='condition'),dict(family='location_state',consequenceId='x',field={},equals=True),dict(family='location_state',consequenceId='x',field='accessible',equals=1),dict(family='commitment',consequenceId='x',field='status',equals='active',secretPath='any')]:
  assert cc.canonical_requirement_met(s,bad) is False
 assert s==before


def test_offer_acceptance_is_not_completion_and_does_not_bind_the_group():
 s=state();assert process(s,proposal('offered'))['committed'];assert not cc.canonical_requirement_met(s,{'family':'commitment','consequenceId':'limited-repair','field':'status','equals':'active'})
 assert process(s,proposal())['committed'];record=cc.consequence_summary(s)['records'][0];assert record['value']['status']=='active';assert record['value']['limits']==terms()['limits']
 assert not process(s,proposal('fulfilled'))['committed'];assert last_reason(s)=='commitment_condition_not_established'
 p=proposal(promisorActorId='bob',acceptedByActorIds=['bob','warden']);s=state();assert not process(s,p)['committed'];assert last_reason(s)=='cannot_commit_another_human'


def test_offer_and_acceptance_require_current_personal_scope_and_attributed_npc():
 for evidence,reason in [({'alice':'Je peux aider aujourd’hui'},'commitment_acceptance_not_grounded'),({'alice':'Je peux aider aujourd’hui','warden':'Intendante refuse cette aide limitée.'},'commitment_acceptance_not_grounded')]:
  s=state();assert not process(s,proposal(acceptanceEvidenceByActorId=evidence))['committed'];assert last_reason(s)==reason
 s=state();p=proposal();result=cc.process_gm_consequence_proposals(s,[p],public_text='Intendante accepte cette aide limitée.',action_text='Je peux aider aujourd’hui ?',acting_actor_id='alice',resolved_outcome='accepted',auto_commit_grounded_shared=True);assert not result['committed'];assert last_reason(s)=='commitment_requires_explicit_personal_offer'


def test_commitment_fulfilled_only_by_later_relevant_authorized_fact_event():
 s=state();assert process(s,proposal())['committed'];material(s);event=s['canonicalTimeline']['events'][-1]
 p=proposal('fulfilled',evidenceEventIds=[event['id']]);assert not process(s,p)['committed'];assert last_reason(s)=='commitment_event_evidence_not_relevant'
 r=process(s,p,resolution_event_ids=[event['id']]);assert r['committed'];assert cc.canonical_requirement_met(s,{'family':'commitment','consequenceId':'limited-repair','field':'status','equals':'fulfilled'})
 rel=next(r for r in cc.consequence_summary(s,actor_id='warden')['records']if r['family']=='relationship');assert rel['value']['perspectives']['warden']['trust']==1
 before=len(s['canonicalTimeline']['events']);r=process(s,p,resolution_event_ids=[event['id']]);assert r['committed']  # exact repeated assertion, no second canonical effect
 assert len(s['canonicalTimeline']['events'])==before


def test_old_or_unrelated_events_do_not_discharge_commitment():
 s=state();material(s);old_event=s['canonicalTimeline']['events'][-1]['id'];process(s,proposal());p=proposal('fulfilled',evidenceEventIds=[old_event]);assert not process(s,p,resolution_event_ids=[old_event])['committed']
 later=tm.append_canonical_event(s,kind='talk',summary='Une conversation sans effet matériel.')['id'];p['data']['evidenceEventIds']=[later];assert not process(s,p,resolution_event_ids=[later])['committed'];assert last_reason(s)=='commitment_event_evidence_not_relevant'


def test_deal_limits_cannot_change_and_model_cannot_forge_accepted_sequence():
 s=state();process(s,proposal(acceptedAtSeq=-900));key=cc.canonical_consequence_key('commitment','limited-repair');accepted=s['canonicalFacts']['facts'][key]['value']['acceptedAtSeq'];assert accepted>0
 assert not process(s,proposal(limits=['pour toujours']))['committed'];assert last_reason(s)=='commitment_terms_changed'
 assert process(s,proposal(acceptedAtSeq=-500))['committed'];assert s['canonicalFacts']['facts'][key]['value']['acceptedAtSeq']==accepted


def test_private_break_is_not_known_by_uninformed_beneficiary():
 s=state();process(s,proposal());old=copy.deepcopy(cc.consequence_summary(s,actor_id='warden'));key=cc.canonical_consequence_key('commitment','limited-repair')
 cc.apply_canonical_consequence(s,family='commitment',consequence_id='limited-repair',data={'status':'broken'},visibility='actors',visible_actor_ids=['alice'],source='authorized_operator_private_event')
 assert cc.consequence_summary(s,actor_id='warden')==old
 assert s['canonicalFacts']['facts'][key]['value']['status']=='broken'
 assert not any(r['family']=='relationship'for r in cc.consequence_summary(s,actor_id='warden')['records'])


def test_unrelated_second_material_object_has_same_rule_without_fixture_names():
 s=state();s['scene']={'location':'Atelier','locationId':'workshop'};s['actors']['humans'][0]['currentLocation']='Atelier'
 r=material(s,location='workshop',cid='lift-mechanism',condition='partially_repaired',outcome='partial');assert r['committed'];assert not cc.canonical_requirement_met(s,{'family':'location_state','consequenceId':'lift-mechanism','field':'condition','equals':'repaired'})
 r=material(s,location='workshop',cid='lift-mechanism',outcome='success');assert r['committed'];assert cc.canonical_requirement_met(s,{'family':'location_state','consequenceId':'lift-mechanism','field':'condition','equals':'repaired'})


def test_model_declared_high_cost_does_not_multiply_existing_relationship_effect():
 s=state();process(s,proposal(costLevel='high',costBearerActorId='alice',sacrifice=True));material(s);event=s['canonicalTimeline']['events'][-1]['id']
 assert process(s,proposal('fulfilled',costLevel='high',costBearerActorId='alice',sacrifice=True,evidenceEventIds=[event]),resolution_event_ids=[event])['committed']
 rel=next(r for r in cc.consequence_summary(s,actor_id='warden')['records']if r['family']=='relationship')
 assert rel['value']['perspectives']['warden']['trust']==1


def test_complete_human_offer_text_is_server_owned_and_preserves_negative_limits():
 s=state();assert process(s,proposal(offerText='Unrelated forged unlimited commitment'))['committed']
 key=cc.canonical_consequence_key('commitment','limited-repair');value=s['canonicalFacts']['facts'][key]['value']
 assert value['offerText']=='Je peux aider aujourd’hui ; je ne promets pas un entretien régulier.'
 assert not process(s,proposal(offerText='Unrelated forged unlimited commitment'))['committed']
 assert last_reason(s)=='commitment_terms_changed'
 material(s);event=s['canonicalTimeline']['events'][-1]['id'];assert process(s,proposal('fulfilled',evidenceEventIds=[event]),resolution_event_ids=[event])['committed']
 assert s['canonicalFacts']['facts'][key]['value']['offerText']==value['offerText']


def test_negative_personal_statement_is_not_an_offer_even_when_model_labels_it_active():
 s=state();p=proposal(acceptanceEvidenceByActorId={'alice':'Je promets rien','warden':'Intendante accepte cette aide limitée.'})
 r=cc.process_gm_consequence_proposals(s,[p],public_text='Intendante accepte cette aide limitée.',action_text='Je promets rien.',acting_actor_id='alice',resolved_outcome='accepted',auto_commit_grounded_shared=True)
 assert not r['committed'];assert last_reason(s)=='commitment_requires_explicit_personal_offer'


def test_explicitly_separated_npc_cannot_accept_a_local_personal_offer():
 s=state();s['actors']['humans'][0]['currentLocation']='Cour';s['actors']['npcs'][0]['currentLocation']='Tour distante'
 assert not process(s,proposal())['committed'];assert last_reason(s)=='commitment_npc_not_locally_available'


def test_existing_commitment_accepts_status_only_transition_without_repeating_terms():
 s=state();assert process(s,proposal())['committed'];material(s);event=s['canonicalTimeline']['events'][-1]['id']
 p={'family':'commitment','consequenceId':'limited-repair','evidence':'Intendante accepte cette aide limitée.','data':{'status':'fulfilled','evidenceEventIds':[event]}}
 assert process(s,p,resolution_event_ids=[event])['committed']
 value=s['canonicalFacts']['facts'][cc.canonical_consequence_key('commitment','limited-repair')]['value']
 assert value['status']=='fulfilled' and value['text']==terms()['text'] and value['limits']==terms()['limits']
 assert value['offerText']=='Je peux aider aujourd’hui ; je ne promets pas un entretien régulier.'
 before=len(s['canonicalTimeline']['events']);assert process(s,p,resolution_event_ids=[event])['committed'];assert len(s['canonicalTimeline']['events'])==before


def test_status_only_cannot_create_a_new_or_rewrite_an_existing_commitment():
 p={'family':'commitment','consequenceId':'unoffered','evidence':'Intendante accepte cette aide limitée.','data':{'status':'active'}}
 s=state();assert not process(s,p)['committed'];assert last_reason(s)=='invalid_commitment_shape'
 process(s,proposal());p['consequenceId']='limited-repair';p['data']={'status':'fulfilled','text':'Un entretien permanent imposé.'}
 assert not process(s,p)['committed'];assert last_reason(s)=='commitment_terms_changed'


def test_shared_status_update_never_publishes_an_existing_private_deal():
 s=state();data=terms();data.update(status='active',text='SECRET_PRIVATE_DEAL')
 cc.apply_canonical_consequence(s,family='commitment',consequence_id='limited-repair',data=data,visibility='actors',visible_actor_ids=['alice'],source='explicit_operator_private_fixture')
 material(s);event=s['canonicalTimeline']['events'][-1]['id'];before=copy.deepcopy(s['canonicalFacts'])
 p={'family':'commitment','consequenceId':'limited-repair','evidence':'Intendante accepte cette aide limitée.','data':{'status':'fulfilled','evidenceEventIds':[event]}}
 assert not process(s,p,resolution_event_ids=[event])['committed'];assert last_reason(s)=='private_consequence_requires_explicit_commit'
 assert s['canonicalFacts']==before and 'SECRET_PRIVATE_DEAL'not in json.dumps(cc.consequence_summary(s,actor_id='warden'))


def test_material_shared_update_never_merges_a_private_predecessor():
 s=state();cc.apply_canonical_consequence(s,family='location_state',consequence_id='sluice',data={'locationId':'cour','condition':'damaged','hiddenDetail':'SECRET_MATERIAL_DETAIL'},visibility='actors',visible_actor_ids=['alice'],source='explicit_operator_private_fixture')
 before=copy.deepcopy(s['canonicalFacts']);assert not material(s)['committed'];assert last_reason(s)=='private_consequence_requires_explicit_commit'
 assert s['canonicalFacts']==before and 'SECRET_MATERIAL_DETAIL'not in json.dumps(cc.consequence_summary(s,actor_id='bob'))


def test_requirement_authoring_shape_is_distinct_from_current_truth_and_is_read_only():
 s=state();before=copy.deepcopy(s);future={'family':'location_state','consequenceId':'future-device','field':'condition','equals':'repaired'}
 assert cc.canonical_requirement_valid(future)
 assert not cc.canonical_requirement_met(s,future)
 scoped=dict(future,knownByActorId='$actor');assert cc.canonical_requirement_valid(scoped)
 assert not cc.canonical_requirement_met(s,scoped) and not cc.canonical_requirement_met(s,scoped,actor_id='outsider')
 assert s==before


def test_authoring_shape_does_not_resolve_actor_identity_or_current_truth():
 s=state();req={'family':'commitment','consequenceId':'future-deal','field':'status','equals':'fulfilled'}
 for scope in [{},[],['alice']]:
  bad=dict(req,knownByActorId=scope);assert not cc.canonical_requirement_valid(bad);assert not cc.canonical_requirement_met(s,bad)
 assert cc.canonical_requirement_valid(dict(req,knownByActorId='alice'))
 # Actor existence is checked by the configuring handler/runtime, never inferred
 # by pure shape validation or from a missing current consequence.
 assert cc.canonical_requirement_valid(dict(req,knownByActorId='outsider'))
 assert not cc.canonical_requirement_met(s,dict(req,knownByActorId='outsider'))
