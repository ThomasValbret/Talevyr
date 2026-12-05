from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v132.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_runtime_kernel_exposes_canonical_effect_schema_and_optional_modules(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    from branch_demo.content import get_pack
    from branch_demo.runtime_kernel import canonical_runtime_kernel

    d20_kernel = canonical_runtime_kernel(get_pack('rulesets', 'd20_light'))
    d100_kernel = canonical_runtime_kernel(get_pack('rulesets', 'investigator_d100'))
    gothic_kernel = canonical_runtime_kernel(get_pack('rulesets', 'gothic_hunger_d10'))

    effect_kinds = {row['kind'] for row in d20_kernel['effectSchema']}
    assert {'modify_budget', 'modify_track', 'apply_status', 'grant_action', 'modify_roll'} <= effect_kinds
    assert d20_kernel['family'] == 'd20'
    assert d100_kernel['family'] == 'd100'
    assert gothic_kernel['family'] == 'd10_pool'
    assert 'mental_stability_module' in d100_kernel['optionalRulesModules']
    assert 'hunger_module' in gothic_kernel['optionalRulesModules']


def test_actor_runtime_projection_compiles_budgets_tracks_and_declared_effects(tmp_path: Path) -> None:
    _fresh_client(tmp_path)
    from branch_demo.content import get_pack
    from branch_demo.runtime_kernel import compile_actor_runtime_state

    ruleset = get_pack('rulesets', 'gothic_hunger_d10')
    actor = {
        'id': 'pc_ai_1',
        'name': 'Rook Vale',
        'type': 'ai',
        'actorCategory': 'player_ai',
        'initiativeBonus': 2,
        'conditions': ['ready'],
        'resources': [
            {'id': 'health', 'label': 'Health', 'current': 6, 'max': 7},
            {'id': 'willpower', 'label': 'Willpower', 'current': 4, 'max': 5},
            {'id': 'hunger', 'label': 'Hunger', 'current': 2, 'max': 5},
        ],
        'rulesProfile': {'id': 'gothic_hunger_pool', 'label': 'Gothic Hunger D10 Pool', 'family': 'd10_pool', 'resolutionModel': 'dice_pool_successes', 'initiativeFormula': '1d10+0', 'primaryDie': 'd10', 'supportDice': ['d10'], 'resourceTracks': [{'id': 'health'}, {'id': 'willpower'}, {'id': 'hunger'}]},
        'rulesSheet': {
            'attributes': [{'name': 'Dexterity', 'value': 4}, {'name': 'Wits', 'value': 3}],
            'skills': [{'name': 'Brawl', 'value': 2}, {'name': 'Subterfuge', 'value': 2}],
            'powers': [{'name': 'Blood Surge', 'runtimeEffects': [{'kind': 'modify_budget', 'budget': 'movement', 'delta': 2}, {'kind': 'grant_action', 'actionId': 'blood_surge'}]}],
            'perks': [],
        },
    }
    runtime = compile_actor_runtime_state(actor=actor, ruleset_pack=ruleset, scene={'round': 2, 'turnCursor': 1, 'objective': 'Escape the court'})
    assert runtime['budgets']['actions'] == 1
    assert runtime['budgets']['reactions'] == 1
    assert runtime['budgets']['movement'] >= 7
    assert runtime['tracks']['health']['current'] == 6
    assert runtime['tracks']['hunger']['current'] == 2
    assert 'ready' in runtime['statuses']
    assert 'blood_surge' in runtime['availableActions']
    assert any(row['kind'] == 'modify_budget' for row in runtime['declaredEffects'])


def test_bootstrap_and_regie_expose_runtime_kernel_and_projection(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Runtime kernel proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'velvet_nocturne_court',
        'rulesetId': 'gothic_hunger_d10',
        'castId': 'velvet_coterie',
        'scenarioId': 'the_blood_ledger',
        'provider': 'ollama',
        'model': '',
        'seed': 132,
    })
    assert response.status_code == 200, response.text
    payload = response.json()
    state = payload['state']
    assert state['runtimeRulesKernel']['version'] == 'runtime_kernel_v1'
    assert state['runtimeRulesKernel']['family'] == 'd10_pool'
    actor_projection = state['actorRuntimeState']
    assert actor_projection['version'] == 'actor_runtime_projection_v1'
    human_id = state['actors']['humans'][0]['id']
    assert human_id in actor_projection['actors']
    assert 'budgets' in actor_projection['actors'][human_id]
    assert 'tracks' in actor_projection['actors'][human_id]

    route = f"/api/play/sessions/{payload['sessionId']}/gm-regie"
    assert client.get(route).status_code == 401
    regie = client.get(route, headers={'X-Table-Capability':payload['operatorCapability']['token']})
    assert regie.status_code == 200, regie.text
    regie_payload = regie.json()['regie']
    assert regie_payload['runtimeRulesKernel']['family'] == 'd10_pool'
    assert regie_payload['actorRuntimeSummary']['actorCount'] >= 2


def test_private_view_includes_actor_runtime_projection(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bootstrap = client.post('/api/play/bootstrap', json={
        'campaignName': 'Private runtime view',
        'joinCode': 'kernel-132-test-join',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'provider': 'ollama',
        'model': '',
        'seed': 144,
    })
    assert bootstrap.status_code == 200, bootstrap.text
    bundle = bootstrap.json()
    actor_id = bundle['state']['actors']['humans'][0]['id']
    route = f"/api/play/sessions/{bundle['sessionId']}/view"
    assert client.get(route, params={'actorId':actor_id}).status_code == 401
    join = client.post(f"/api/play/sessions/{bundle['sessionId']}/lobby/join",
                       json={'seatName':'kernel-seat','password':'kernel-132-test-join','actorId':actor_id})
    assert join.status_code == 200, join.text
    seat=join.json()
    assert seat['joinedActorId']==actor_id
    view = client.get(route, params={'actorId':actor_id,'seatId':seat['joinedSeatId']},
                      headers={'X-Table-Capability':seat['playerCapability']['token']})
    assert view.status_code == 200, view.text
    payload = view.json()
    assert payload['view']['actorRuntime']['actorId'] == actor_id
    assert 'budgets' in payload['view']['actorRuntime']
    assert 'tracks' in payload['view']['actorRuntime']


def test_generation_manifest_and_docs_expose_runtime_kernel_guide(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['documents']['runtimeRulesKernelGuide'] == 'docs/jdr_runtime_rules_kernel_guide.md'
    runtime_keys = {row['key'] for row in data['mechanisms']['runtime']}
    assert 'runtime_rules_kernel' in runtime_keys
    guide = (ROOT / 'docs' / 'jdr_runtime_rules_kernel_guide.md').read_text(encoding='utf-8').lower()
    assert 'canonical runtime state' in guide
    assert 'modify_budget' in guide


def test_custom_rules_pack_reaches_public_bootstrap_and_saved_native_resolution(tmp_path: Path) -> None:
    from copy import deepcopy
    client = _fresh_client(tmp_path)
    from branch_demo.content import get_pack
    from branch_demo import engine
    game=deepcopy(get_pack('rulesets','edge_2d6').game)
    game['ruleContract']={'family':'2d6'}
    game['modularResolution']={'strong':11,'mixed':8}
    game['characterOptions']={
        'classless':True,
        'skills':[{'id':'records','name':'Records','stat':'wits'}],
        'actionSkills':{'search':'records'},
    }
    res=client.post('/api/play/bootstrap',json={
        'campaignName':'Modular rules 71','humanPlayers':1,'aiPlayers':0,
        'npcEnabled':False,'worldId':'black_lodge_mythos',
        'castId':'noir_crew','scenarioId':'debt_ledger',
        'customRuleset':{'id':'custom_rules_71','title':'Custom 71','game':game},
        'provider':'ollama','model':'','seed':71,
    })
    assert res.status_code==200,res.text
    bundle=res.json()
    state=engine._load_session_state(bundle['sessionId'])
    actor=state['actors']['humans'][0]
    assert actor['rulesSheet']['actionSkills']['search']=='records'
    assert actor['rulesSheet']['ruleGame']['modularResolution']=={'strong':11,'mixed':8}
    from branch_demo.rule_systems import actor_action_modifier
    assert actor_action_modifier(actor,'custom_rules_71','search')['skill']=='records'
    result=engine._resolve_turn(state,actor=actor,text='search',requested_roll=None,
                                resolved_roll={'total':7,'rolls':[3,4],'label':'search'})
    assert result.outcome=='failure'
