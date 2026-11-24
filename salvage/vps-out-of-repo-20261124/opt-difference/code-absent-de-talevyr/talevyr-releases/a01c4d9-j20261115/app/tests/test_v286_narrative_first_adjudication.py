from __future__ import annotations

import os, sys
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
TEST_DB=Path('/tmp/graphwrite_rpg_v286.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH']=str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY',None)

import branch_demo.engine as engine
from branch_demo.generation_cost import reserve_generation_call, generation_cost_summary
from branch_demo.narrative_adjudication import validate_gm_ruling
from db.database import init_db


def _session(profile='economy'):
    TEST_DB.unlink(missing_ok=True); init_db()
    return engine.create_game_session({
        'campaignName':'v286 narrative first','humanPlayers':1,'aiPlayers':0,'npcEnabled':False,
        'stagedLaunch':False,'gmMode':'ai_gm','provider':'ollama','model':'qa-model',
        'providerValidationOk':True,'generationCostPolicy':{'profile':profile},'seed':286,
        'customPromptBundle':{'sceneStats':{'clockTarget':12}},
    })


def _res(outcome='success', p=1, t=0):
    return engine.TurnResolution('resist', {'formula':'1d20','total':15}, p,t,outcome,'Rules suggest a result.',{})


def test_v286_economy_preserves_one_gm_narrative_call_for_routine_resolution():
    state=_session('economy')['state']; actor=state['actors']['humans'][0]; calls=[]
    def provider(**kw):
        calls.append(kw); return {'text':'La porte gémit mais tient; derrière, les pas ralentissent. Que faites-vous ? <gm_ruling>{"mode":"accept","outcome":"success","progressDelta":1,"threatDelta":0,"reason":"fiction fits"}</gm_ruling>','provider':'qa','model':'qa'}
    with patch.object(engine,'call_chat_provider',provider):
        text,source=engine._produce_gm_response(state,actor=actor,actor_name=actor['name'],action_text='Je tiens la porte.',resolution=_res())
    assert len(calls)==1 and source.startswith('director_stack:')
    assert '<gm_ruling>' not in text and 'porte gémit' in text


def test_v286_same_call_can_adapt_bounded_ruling_and_strip_metadata():
    state=_session('balanced')['state']; actor=state['actors']['humans'][0]
    def provider(**kw):
        return {'text':'Tu tiens, mais le verrou cède d’un cran et attire l’attention. <gm_ruling>{"mode":"adapt","outcome":"mixed success","progressDelta":1,"threatDelta":1,"reason":"the fiction earns progress but noise matters"}</gm_ruling>','provider':'qa','model':'qa'}
    with patch.object(engine,'call_chat_provider',provider):
        text,source,ruling=engine._produce_gm_response_with_ruling(state,actor=actor,actor_name=actor['name'],action_text='Je bloque le verrou.',resolution=_res())
    final=engine._resolution_after_gm_ruling(_res(),ruling)
    assert source.startswith('director_stack:') and '<gm_ruling>' not in text
    assert ruling['adapted'] is True and final.outcome=='mixed success' and final.threat_delta==1
    assert state['gmRulingRuntime']['adapted']==1


def test_v286_out_of_bounds_ruling_is_rejected_to_rules_suggestion():
    state=_session('balanced')['state']
    ruling=validate_gm_ruling(state,suggestion={'outcome':'success','progressDelta':1,'threatDelta':0},proposed={'mode':'adapt','outcome':'mishap','progressDelta':0,'threatDelta':2,'reason':'dramatic'})
    assert ruling['valid'] is False
    final=engine._resolution_after_gm_ruling(_res(),ruling)
    assert final.outcome=='success' and final.progress_delta==1 and final.threat_delta==0


def test_v286_social_opposed_resolution_is_mechanically_locked_for_now():
    state=_session('balanced')['state']
    suggestion={'outcome':'success','progressDelta':1,'threatDelta':0,'mechanicalLock':True}
    ruling=validate_gm_ruling(state,suggestion=suggestion,proposed={'mode':'adapt','outcome':'mixed success','progressDelta':1,'threatDelta':1,'reason':'tone'})
    assert ruling['adapted'] is False and ruling['outcome']=='success'


def test_v286_narrative_floor_reserves_last_economy_call_for_gm():
    state=_session('economy')['state']
    first=reserve_generation_call(state,phase='live',role='companion_director',requested_tokens=200)
    blocked=reserve_generation_call(state,phase='live',role='npc_director',requested_tokens=100)
    gm=reserve_generation_call(state,phase='live',role='gm_presenter',requested_tokens=300)
    assert first['allowed'] is True
    assert blocked['allowed'] is False and blocked['reason']=='live_turn_narrative_floor_reserved'
    assert gm['allowed'] is True


def test_v286_legacy_deterministic_mode_remains_available_explicitly():
    state=_session('economy')['state']; actor=state['actors']['humans'][0]
    state['config']['behaviorPolicy']['adjudicationMode']='deterministic_local_legacy'
    with patch.object(engine,'call_chat_provider') as provider:
        text,source=engine._produce_gm_response(state,actor=actor,actor_name=actor['name'],action_text='Je tiens.',resolution=_res())
    assert provider.call_count==0 and source=='deterministic_outcome_local'


def test_v286_direct_pipeline_does_not_call_rules_or_narrator_roles():
    state=_session('rich')['state']; actor=state['actors']['humans'][0]; prompts=[]
    def provider(**kw):
        prompts.append(kw['user_prompt']); return {'text':'Le métal ploie sous ton poids, mais tu gagnes le passage. <gm_ruling>{"mode":"accept","outcome":"success","progressDelta":1,"threatDelta":0,"reason":"fits"}</gm_ruling>','provider':'qa','model':'qa'}
    with patch.object(engine,'call_chat_provider',provider):
        engine._produce_gm_response(state,actor=actor,actor_name=actor['name'],action_text='Je passe.',resolution=_res())
    assert len(prompts)==1
    assert 'Rules arbiter notes:' not in prompts[0] and 'Narrator frame:' not in prompts[0]

def test_v286_submit_action_applies_ruling_before_canon_and_emits_one_gm_narrative():
    created=_session('balanced')
    state=created['state']; sid=created['sessionId']; actor=state['actors']['humans'][0]
    fixed=engine.TurnResolution('resist', {'formula':'1d20','total':15,'band':'success'}, 1,0,'success','Hold cleanly.',{})
    before=len(state.get('history') or [])
    def provider(**kw):
        return {'text':'Tu maintiens la porte, mais le gond arrache une plaque et le vacarme rapproche les poursuivants. Que fais-tu ? <gm_ruling>{"mode":"adapt","outcome":"mixed success","progressDelta":1,"threatDelta":1,"reason":"the fiction gives progress but the noisy structure creates pressure"}</gm_ruling>','provider':'qa','model':'qa'}
    with patch.object(engine,'_resolve_turn',return_value=fixed), patch.object(engine,'call_chat_provider',provider):
        result=engine.submit_action(sid,{'actorId':actor['id'],'actionId':'freeform','text':'Je maintiens la porte.'})
    new=result['state']; added=(new.get('history') or [])[before:]
    assert new['lastResolution']['outcome']=='mixed success'
    assert int(new['scene']['progress'])>=1 and int(new['scene']['threat'])>=1
    public_gm=[row for row in added if row.get('type')=='gm']
    provider_rows=[row for row in public_gm if str(row.get('source') or '').startswith('director_stack:')]
    assert len(provider_rows)==1
    assert not any(row.get('source') in {'physical_world_exposition','social_world_exposition','scene_transition_frame','proactive_world_beat'} for row in public_gm)
    rulings=[row for row in new['canonicalTimeline']['events'] if row.get('kind')=='gm_ruling']
    assert rulings and rulings[-1]['details']['finalOutcome']=='mixed success'


def test_v286_table_fiat_can_waive_current_roll_without_rewriting_prior_canon():
    state=_session('balanced')['state']
    state['config']['narrativeAdjudicationPolicy']['gmRulingAuthority']='table_fiat'
    ruling=validate_gm_ruling(
        state,
        suggestion={'outcome':'failure','progressDelta':0,'threatDelta':1},
        proposed={'mode':'waive','outcome':'freeform','progressDelta':0,'threatDelta':0,'reason':'The fiction established the door was already open; no roll was needed.'},
    )
    final=engine._resolution_after_gm_ruling(_res('failure',0,1),ruling)
    assert ruling['valid'] is True and ruling['adapted'] is True and ruling.get('rollIgnored') is True
    assert final.outcome=='freeform' and final.progress_delta==0 and final.threat_delta==0


def test_v286_setup_exposes_gm_ruling_authority_and_payload_wires_it():
    html=(ROOT/'branch_demo_static'/'play.html').read_text(encoding='utf-8')
    js=(ROOT/'branch_demo_static'/'play-assets'/'play.js').read_text(encoding='utf-8')
    assert 'name="gmRulingAuthority"' in html
    assert 'value="adaptive"' in html and 'value="table_fiat"' in html and 'value="advisory_only"' in html
    assert 'narrativeAdjudicationPolicy' in js and "form.get('gmRulingAuthority')" in js
