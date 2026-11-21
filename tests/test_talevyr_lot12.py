"""Regressions reproduced in the Nov 4 playtest. No live paid model calls."""
from copy import deepcopy
import json
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace
import pytest
from test_talevyr_lot5_integration import game
from test_talevyr_character_templates import actor_for
from branch_demo import engine, character_rules as cr
from branch_demo.table_intents import intent_kind, physical_declaration
from branch_demo.state_changes import apply_changes, validate_power, xp_for_resolution
from branch_demo.memory_cluster import memory_scope, fork_project_memory, ingest_memory_text, search_memory, actor_memory_visible

@pytest.mark.parametrize('text', ['Je refuse de frapper le garde.', 'Je renonce à fouiller le tiroir.', 'Je demande à Sable de frapper le garde.', 'Je dis : « Je fouille le coffre. »', 'I refuse to attack the guard.', 'Je ne frappe pas le garde.'])
def test_refusal_quote_and_order_do_not_execute(text):
    assert intent_kind(text) == 'freeform'


def test_later_affirmative_clause_still_acts():
    assert intent_kind('Je refuse de frapper, mais je fouille le tiroir.') == 'search'

@pytest.mark.parametrize('text,kind', [('Je me repose, assis sur ce banc.','recover'),('Je quitte la place avec Sable.','move')])
def test_routine_actions_with_punctuation(text,kind):
    assert intent_kind(text) == kind and physical_declaration(text)
    actor,_,_=actor_for()
    result=engine._resolve_turn({'scene':{'flowMode':'free'}},actor=actor,text=text,requested_roll=None)
    assert result.roll is None and result.action_kind==kind and result.outcome=='automatic action'


def test_nonmagical_engineer_cannot_cast_but_can_read_magic_book():
    actor,_,ctx=actor_for(archetypes=['Ingénieur'])
    with pytest.raises(ValueError,match='pouvoir magique'):
        validate_power({'characterCatalog':ctx},actor,'Je fais venir le registre par télékinésie.')
    validate_power({'characterCatalog':ctx},actor,'Je ramasse un livre de magie.')
    mage,_,ctx=actor_for(setting='fantasy',archetypes=['Mage'])
    validate_power({'characterCatalog':ctx},mage,'Je lance un sort.')


def test_canonical_skills_independent_of_translation():
    from branch_demo.runtime_kernel import _base_action_tags
    actor,_,_=actor_for(setting='fantasy',archetypes=['Mage'])
    original=_base_action_tags({'id':'custom_heroic_d20'}, actor)
    translated=deepcopy(actor)
    for skill in translated['rulesSheet']['skills']:skill['name']='Brawl' if skill['id']=='combat' else 'Traduction différente'
    assert _base_action_tags({'id':'custom_heroic_d20'}, translated)==original
    assert 'attack' in original

@pytest.mark.parametrize('label,primary', [('Guerrier','might'),('Roublard','agility'),('Rôdeur','agility'),('Ingénieur','wits')])
def test_french_professions(label,primary):
    assert cr.profession(label,'fantasy')['primary']==primary


def small_state():
    return {'actors':{'humans':[{'id':'h','name':'Alice','type':'human','inventory':['Clef cuivre'],'equipment':{'bag':['Clef cuivre'],'equipped':[]}}],
                      'aiPlayers':[{'id':'c','name':'Sable','type':'ai','inventory':[]}],
                      'npcs':[{'id':'n','name':'Aster','type':'npc','inventory':[]}]},'scene':{'id':'s','location':'Place'},'config':{'gmMode':'ai_gm'}}


def mutation(state,rows,text,prose,**kw):
    return apply_changes(state,rows,actor_id='h',action_text=text,public_text=prose,**kw)


def test_possessions_update_bag_inventory_and_ledger_atomically():
    state=small_state(); prose='Alice remet la Clef cuivre à Sable. Sable accepte la clef et la prend.'
    row={'op':'transfer','actorId':'h','targetActorId':'c','item':'Clef cuivre','evidence':'Alice remet la Clef cuivre à Sable'}
    mutation(state,[row],'Je donne la Clef cuivre à Sable.',prose)
    human=state['actors']['humans'][0];companion=state['actors']['aiPlayers'][0]
    assert human['inventory']==[] and human['equipment']['bag']==[]
    assert companion['inventory']==['Clef cuivre'] and companion['equipment']['bag']==['Clef cuivre']
    before=deepcopy(state)
    with pytest.raises(ValueError):mutation(state,[row],'Je donne la Clef cuivre à Sable.',prose)
    assert state==before


def test_invalid_second_change_never_commits_first_change():
    state=small_state();before=deepcopy(state);prose='Alice prend le Ruban bleu sur la table.'
    with pytest.raises(ValueError):
        mutation(state,[{'op':'acquire','actorId':'h','item':'Ruban bleu','evidence':prose},{'op':'acquire','actorId':'missing','item':'Or','evidence':prose}], 'Je prends le Ruban bleu.',prose)
    assert state==before


def test_refused_possession_can_have_no_change():
    state=small_state();before=deepcopy(state)
    mutation(state,[],'Je prends le coffre fixé au sol.','Le coffre est fixé : vous ne pouvez pas le porter.')
    assert state['actors']['humans'][0]['inventory']==before['actors']['humans'][0]['inventory']
    with pytest.raises(ValueError):mutation(state,None,'Je prends le coffre.','Vous le prenez.')
    # Empty confirmation must not accompany prose that claims a successful take.
    with pytest.raises(ValueError, match='acquisition sans ligne state_changes'):
        mutation(state,[],'Je prends le Ruban bleu.','Vous prenez le Ruban bleu sur la table.')
    assert state['actors']['humans'][0]['inventory']==before['actors']['humans'][0]['inventory']


def test_failed_roll_does_not_grant_loot():
    state=small_state();prose='Alice prend le Ruban bleu sur la table.'
    with pytest.raises(ValueError):mutation(state,[{'op':'acquire','actorId':'h','item':'Ruban bleu','evidence':prose}], 'Je prends le Ruban bleu.',prose,outcome='failure')
    assert 'Ruban bleu' not in state['actors']['humans'][0]['inventory']


def test_move_leaves_npcs_behind_and_only_named_companion_can_follow():
    state=small_state();prose='Alice et Sable arrivent au Moulin.'
    mutation(state,[{'op':'move','actorId':aid,'location':'Moulin','evidence':prose} for aid in ('h','c')],'Je me rends au Moulin avec Sable.',prose)
    assert state['scene']['location']=='Moulin'
    assert state['actors']['npcs'][0]['currentLocation']=='Place'
    assert engine._conversation_candidate_responder(state,actor_id='h',player_intent={'addressedToActorId':'n'}) is None
    assert engine._conversation_candidate_responder(state,actor_id='h',player_intent={'expressionClass':'roleplay_utterance'})['id']=='c'


def test_dice_free_actions_and_repeated_check_do_not_farm_xp():
    actor={};state={'scene':{'id':'s'}}
    for _ in range(20):
        assert xp_for_resolution(state,actor,SimpleNamespace(roll=None,outcome='freeform',action_kind='freeform'),'')==0
    resolution=SimpleNamespace(roll={'total':18},outcome='success',action_kind='search')
    assert xp_for_resolution(state,actor,resolution,'chest')==1
    assert xp_for_resolution(state,actor,resolution,'chest')==0
    assert xp_for_resolution(state,actor,resolution,'desk')==1


def test_effort_receipt_matches_actual_sheet_and_prompt():
    from branch_demo.play_contracts import narrative_contract
    actor,_,_=actor_for();track=next(r for r in actor['resources'] if r['id']=='character_effort');track['current']=0
    restored=cr.recover_effort(actor,'recover','automatic action')
    resolution=SimpleNamespace(action_kind='recover',outcome='automatic action')
    prompt=narrative_contract({'actors':{'humans':[actor]},'lastResourceReceipt':{'effortRecovered':restored}},resolution)
    assert restored==1 and track['current']==1 and actor['rulesSheet']['resourceTracks']==actor['resources']
    assert 'effortRecovered' in prompt and 'never promise additional' in prompt


def test_saved_memory_forks_documents_and_biographies(game):
    _,sid=game;state=engine._load_session_state(sid);scope=memory_scope(state)
    ingest_memory_text(project_id=scope,collection_key='world_lore',title='Test',text='Quartz alpha souvenir ancien.',metadata={'visibility':'shared'})
    saved=engine.save_game_session(sid,slot_name='lot12-isolation')
    saved_scope=memory_scope(saved['state']);assert saved_scope!=scope
    ingest_memory_text(project_id=scope,collection_key='world_lore',title='Futur',text='Quartz beta événement futur.',metadata={'visibility':'shared'})
    before=search_memory(project_id=saved_scope,query='Quartz',top_k=40)
    after=search_memory(project_id=scope,query='Quartz',top_k=40)
    assert 'alpha' in json.dumps(before,ensure_ascii=False) and 'beta' not in json.dumps(before,ensure_ascii=False)
    assert 'beta' in json.dumps(after,ensure_ascii=False)
    assert memory_scope(engine.load_game_slot(sid,slot_name='lot12-isolation')['state'])==saved_scope


def test_public_lore_never_defaults_to_shared():
    assert not actor_memory_visible({'collection_key':'world_lore','metadata_json':'{}'},'h')
    assert actor_memory_visible({'collection_key':'world_lore','metadata_json':'{"visibility":"shared"}'},'h')


def test_profession_reference_does_not_mask_object_question():
    from branch_demo.knowledge_retrieval import select
    rows=[{'id':'profession','title':'Métier','text':'Ingénieur : mécanique et pilotage.'}, {'id':'observed','title':'Récit','text':'Le verrou porte un glyphe de verre.'}]
    assert select(rows,'Avec mon métier, est-ce que je reconnais ce glyphe de verre ?')[0]['id']=='observed'


def test_npc_generated_name_updates_prepared_fiction_not_id():
    from branch_demo.play_contracts import rename_prepared_npc
    state={'preparedScenario':{'summary':'Aster attend.'},'lobby':{'phase':'preparing'}};actor={'id':'n','name':'Aster','biography':'Aster est boulanger.'}
    rename_prepared_npc(state,actor,'Lise')
    assert actor['id']=='n' and actor['name']=='Lise' and actor['biography']=='Lise est boulanger.'
    assert state['preparedScenario']['summary']=='Lise attend.'


def test_launcher_returns_without_waiting_for_background_server(tmp_path):
    source=Path('qa/linux/Launch-LangSuite.sh').read_text()
    line=next(line.strip() for line in source.splitlines() if line.strip().startswith('started_pid=$('))
    script='workdir="$1"; logfile="$1/server.log"; shift; '+line+'; printf "%s" "$started_pid"'
    start=time.monotonic()
    run=subprocess.run(['bash','-c',script,'test',str(tmp_path),'sleep','2'],capture_output=True,text=True,timeout=1)
    assert run.returncode==0 and run.stdout.isdigit() and time.monotonic()-start<1
    import os,signal
    os.kill(int(run.stdout),signal.SIGTERM)


def test_gm_state_contract_retries_missing_confirmation_then_commits_once(game,monkeypatch):
    _,sid=game;state=engine._load_session_state(sid);actor=state['actors']['humans'][0]
    state['provider']={'provider':'test','model':'test'};state['config']['gmMode']='ai_gm'
    prose='Vous prenez le Ruban bleu sur la table. Il est maintenant rangé dans votre sac ; le passage reste libre pour vos compagnons.'
    rows=[{'op':'acquire','actorId':actor['id'],'item':'Ruban bleu','evidence':'Vous prenez le Ruban bleu sur la table.'}]
    outputs=iter([prose,prose+'\n<state_changes>'+json.dumps(rows)+'</state_changes>']);calls=[]
    monkeypatch.setattr(engine,'_available_role_runtime_candidates',lambda *_:[{'provider':'test','model':'test'}])
    def provider(*args,**kwargs):calls.append(kwargs);return {'text':next(outputs)}
    monkeypatch.setattr(engine,'_call_provider_with_runtime_cfg',provider)
    resolution=engine.TurnResolution('freeform',None,0,0,'freeform','')
    text,source,_=engine._produce_gm_response_with_ruling(state,actor=actor,actor_name=actor['name'],action_text='Je prends le Ruban bleu.',resolution=resolution)
    assert len(calls)==2 and '<state_changes>' not in text and source=='director_stack:test'
    assert 'Le MJ doit confirmer les changements' in calls[1]['user_prompt']
    assert actor['inventory'].count('Ruban bleu')==1 and actor['equipment']['bag'].count('Ruban bleu')==1


def test_http_rest_with_comma_changes_effort_without_autoroll(game,monkeypatch):
    from test_talevyr_lot7 import target_scene,persist,command
    c,sid,token,aid,_=target_scene(game);state=engine._load_session_state(sid);actor=engine._get_actor_by_id(state,aid)
    track=next(r for r in actor['resources'] if r['id']=='character_effort');track['current']=0
    actor['rulesSheet']['resourceTracks']=deepcopy(actor['resources']);persist(sid,state)
    seen=[]
    def gm(current,**kwargs):
        seen.append(next(r for r in kwargs['actor']['resources'] if r['id']=='character_effort')['current'])
        return 'Vous reprenez un point d’effort après ce repos.','test',{}
    monkeypatch.setattr(engine,'_produce_gm_response_with_ruling',gm)
    result=command(c,sid,token,'action',{'actorId':aid,'text':'Je me repose, assis sur ce banc.'})
    assert result.status_code==200,result.text
    final=engine._load_session_state(sid)
    assert not engine._pending_roll_requests(final) and seen==[1]
    assert next(r for r in engine._get_actor_by_id(final,aid)['resources'] if r['id']=='character_effort')['current']==1


def test_technical_specialty_consumes_preparation_without_unlocking_magic():
    actor,_,ctx=actor_for(archetypes=['Ingénieur']);power=actor['rulesSheet']['powers'][0]
    cr.activate(actor,power['id']);assert cr.modifier(actor,'use_technique')['abilityBonus']>0
    assert intent_kind('Je répare le moteur.')=='use_technique'
    validate_power({'characterCatalog':ctx},actor,'Je répare le moteur.','use_technique')
    cr.consume(actor,'use_technique');assert not actor['rulesSheet'].get('activeAbility')


def test_gm_dossier_is_not_an_actor_memory_source(game):
    from branch_demo.memory_cluster import seed_project_memory
    _,sid=game;scope='lot12-private-lore'
    seed_project_memory(project_id=scope,world={'title':'Ville','description':'Quartz public : une place ouverte.',
        'game':{'worldFoundry':{'documentBundle':{'gmDossier':'Quartz caché : SECRET_MJ_EXCLUSIF'}}}},ruleset={},cast={},scenario={},prompt_dossier={},actors={})
    actor=search_memory(project_id=scope,query='Quartz',viewer_actor_id='h',actor_context=True,collection_keys=['world_lore','gm_notes'])
    gm=search_memory(project_id=scope,query='Quartz',collection_keys=['world_lore','gm_notes'])
    assert 'SECRET_MJ_EXCLUSIF' not in json.dumps(actor) and 'SECRET_MJ_EXCLUSIF' in json.dumps(gm)


def test_pending_request_does_not_claim_dice_have_been_resolved(game):
    from test_talevyr_lot7 import target_scene,command
    c,sid,token,aid,_=target_scene(game)
    result=command(c,sid,token,'action',{'actorId':aid,'text':'Je frappe Echo Mar.'});assert result.status_code==200,result.text
    state=engine._load_session_state(sid);truth=engine._table_resolution_truth(state,actor_id=aid)
    assert truth['kind']=='awaiting_roll' and not truth['consequenceBearing'] and not truth['roll']


def test_remote_character_cannot_read_local_gm_exchange(game):
    _,sid=game;state=engine._load_session_state(sid);first,second=state['actors']['humans'];first['currentLocation']='Moulin';second['currentLocation']='Place'
    state['scene']['location']='Moulin'
    for row in state['actors']['npcs']:row['currentLocation']='Place'
    engine._append_history(state,engine._history_event('gm','MJ','CONFIDENCE_LOCALE',details={'sourceActorId':first['id']}))
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    own=engine.get_game_view(sid,actor_id=first['id']);remote=engine.get_game_view(sid,actor_id=second['id'])
    assert 'CONFIDENCE_LOCALE' in json.dumps(own['state']['history'])
    assert 'CONFIDENCE_LOCALE' not in json.dumps(remote['state']['history'])
    assert remote['state']['scene']['location']=='Place'
    assert remote['view']['tableExposition']['location']=='Place'


def test_public_stream_carries_progress_never_unvalidated_prose(game):
    _,sid=game;state=engine._load_session_state(sid)
    engine._append_turn_stream_event(state,kind='turn_token',text='SECRET_STREAM <state_changes>',detail='SECRET_DETAIL',payload={'secret':'SECRET_PAYLOAD'})
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    assert 'SECRET_' not in json.dumps(engine.get_turn_stream_bundle(sid)['events'])
    assert 'SECRET_' not in json.dumps(engine.get_game_view(sid,actor_id=state['actors']['humans'][0]['id'])['view']['turnStream'])
    assert 'SECRET_' not in json.dumps(engine.get_table_sync(sid)['turnStream'])
