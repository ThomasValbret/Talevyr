"""Bounded prepared-material contract; all paths set before app imports."""
import os,tempfile,json
from pathlib import Path
R=Path(tempfile.mkdtemp(prefix='talevyr-ordinary-contract-'))
os.environ.update(DB_PATH=str(R/'game.sqlite'),TALEVYR_BETA_ROOT=str(R/'control'),TALEVYR_BETA_SPACES=str(R/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(R/'transport'),TALEVYR_REGIE_DB=str(R/'regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(R/'none.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from copy import deepcopy
from branch_demo import engine,narrative_focus

def state():
 return {'config':{'scenarioMode':'generate'},'turn':0,'lobby':{'phase':'preparation'},'preparedScenario':{},'actors':{'humans':[{'id':'alice','name':'Alice'}],'npcs':[]},'campaignFrame':{'sceneLocationId':'canal','locations':[{'id':'canal','name':'Canal','aliases':[]}]},'scene':{'location':'Canal','objective':'Ancien objectif'},'content':{}}
def proposal():
 return {'title':'La vanne','summary':'Le passage du canal est interrompu, une vanne peut être remise en service.','objective':'Rétablir la vanne pour vérifier le passage.','hiddenTruth':'Une pièce est usée, aucune personne ne l’a sabotée.','leadWeb':[{'playerView':'Examiner la vanne'},{'playerView':'Demander conseil au veilleur'}],'fronts':[{'name':'Canal','pressure':'interruption'}],'completionRequirements':[{'family':'location_state','consequenceId':'sluice-latch','field':'condition','equals':'repaired'}],'consequenceReferences':[{'family':'location_state','consequenceId':'sluice-latch','locationId':'canal','label':'Vanne de répartition'}]}
def test_normal_generated_plan_installs_conditions_before_play():
 s=state();p=engine._normalize_provider_scenario_plan(proposal());narrative_focus.replace_generated_plan(s,p)
 assert s['scene'].get('completionRequirements')==proposal()['completionRequirements']
 assert s['scene']['objective']==proposal()['objective']
 assert not ((s.get('canonicalConsequenceLedger')or{}).get('records')),'A future reference must not create a material fact'

import pytest
@pytest.mark.parametrize('mutation',[
 lambda p:p['consequenceReferences'][0].update(locationId='secret-other-place'),
 lambda p:p['completionRequirements'][0].update(consequenceId='undefined'),
 lambda p:p['completionRequirements'][0].update(family='possession'),
 lambda p:p['completionRequirements'][0].update(knownByActorId='outsider'),
 lambda p:p['consequenceReferences'][0].update(command='execute'),
 lambda p:p.update(completionRequirements=p['completionRequirements']*2),
 lambda p:p['consequenceReferences'][0].update(consequenceId='Silent Renaming'),
 lambda p:p.update(consequenceReferences=None),
])
def test_invalid_reference_rejected_before_any_scenario_mutation(mutation):
 s=state();before=deepcopy(s);p=proposal();mutation(p)
 with pytest.raises(ValueError):narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 assert s==before


def test_open_goals_stay_open_and_future_references_reach_real_gm_context():
 from branch_demo import prepared_objectives as po
 s=state();p=proposal();narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 assert 'sluice-latch'in po.gm_context(s) and 'NOT acquired facts'in po.gm_context(s)
 assert 'preparedObjective'not in engine._player_state_projection(s)['scene']
 assert 'completionRequirements'not in engine._player_state_projection(s)['scene']
 p.pop('completionRequirements');p.pop('consequenceReferences');p['objective']='Parler librement aux habitants.'
 narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 assert 'completionRequirements'not in s['scene'] and po.gm_context(s)==''


def test_invalidation_preserves_unrelated_checkpoints_and_manual_conditions():
 from branch_demo import prepared_objectives as po,campaign_frame as cf
 s=state();narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(proposal()))
 s['asyncPreparation']={'tasks':{'scenario_plan':{'dependsOn':[]},'opening_frame':{'dependsOn':['scenario_plan']},'rules_context':{'dependsOn':[]}}}
 s['preparationArtifacts']={'tasks':{'scenario_plan':{'inputFingerprint':'old'},'rules_context':{'marker':'independent'}}}
 assert 'scenario_plan'in cf.invalidate_changed(s)
 assert 'completionRequirements'not in s['scene']
 assert s['preparationArtifacts']['tasks']['rules_context']=={'marker':'independent'}
 s['scene']['completionRequirements']=proposal()['completionRequirements'];po.invalidate(s)
 assert s['scene']['completionRequirements']==proposal()['completionRequirements']


def test_distinct_mechanism_and_proposal_wrong_established_place_are_bounded():
 from branch_demo import canonical_consequences as cc
 s=state();s['campaignFrame']['locations'].append({'id':'quay','name':'Quai'})
 p=proposal();p['objective']='Rétablir le frein pour vérifier le treuil.'
 p['completionRequirements'][0]['consequenceId']='hoist-brake';p['consequenceReferences'][0].update(consequenceId='hoist-brake',label='Frein de treuil')
 narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 public='Le frein est remis en état et le treuil fonctionne.'
 raw=public+'<canonical_consequences>'+json.dumps([{'family':'location_state','consequenceId':'hoist-brake','actorId':'alice','evidence':public,'data':{'locationId':'quay','label':'Frein de treuil','condition':'repaired'}}])+'</canonical_consequences>'
 text,rows=cc.split_gm_consequence_proposals(raw)
 r=cc.process_gm_consequence_proposals(s,rows,public_text=text,auto_commit_grounded_shared=True,acting_actor_id='alice',resolved_outcome='accepted')
 assert not r['committed']
 assert s['canonicalConsequenceProposals']['rows'][-1]['reviewReason']=='prepared_material_reference_mismatch'
