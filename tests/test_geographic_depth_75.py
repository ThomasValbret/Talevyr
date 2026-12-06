"""Lot 75: geographic depth from the actual world attachment and prompt builders."""
from copy import deepcopy
import json
from branch_demo.geographic_depth import attach_geographic_depth, context_for_depth, validate_depth, target_for
from branch_demo.world_hierarchy import validate_hierarchy
from branch_demo.world_prep_contract import (
    build_world_document_from_frame, attach_playable_region_to_world,
    place_routes_with_effective_access, world_readiness, materialize_world_artifacts_for_session,
)
from branch_demo.world_studio import generate_world_frame
from branch_demo.world_campaign_layers import world_content_fingerprint

def prepared(extent='medium', physical='terrestrial'):
    generated = generate_world_frame({'seed':75,'genre':'realistic','era':'contemporary',
                                      'complexityLevel':extent,'language':'fr'})
    doc = build_world_document_from_frame(generated, extent=extent, seed=75)
    doc['milieuFacts'] = {'physicalEnvironment':physical,'source':'author','authorProvided':True}
    return attach_playable_region_to_world(doc, seed=75)

def test_depth_is_nested_deterministic_and_does_not_duplicate_population():
    world = prepared()
    depth = world['geographicDepth']
    assert len(depth['sites']) >= 6
    assert len(world['places']) > 8
    assert depth['sitesPerAnchorTarget'] == 5
    assert validate_depth(world) == []
    assert validate_hierarchy(world)['ok']
    assert world_readiness(world)['ready']
    assert world_content_fingerprint(prepared()) == world_content_fingerprint(world)
    assert attach_geographic_depth(world, seed=999) == world
    assert world_content_fingerprint(json.loads(json.dumps(world))) == world_content_fingerprint(world)
    site_ids = {r['placeId'] for r in depth['sites']}
    assert not site_ids.intersection(p['id'] for p in world['inhabitedRegion']['places'])
    assert not site_ids.intersection(p.get('placeId') for p in world.get('economicModel',{}).get('accounts',[]))
    for r in depth['sites']:
        routes = place_routes_with_effective_access(world, place_id=r['placeId'])
        if r['access']=='ordinary':
            assert any(x['toPlaceId']==r['parentPlaceId'] and x['effectiveAccessible'] for x in routes)
        else:
            assert not routes
    mutated=deepcopy(world)
    mutated['geographicDepth']['sites'][0]['parentPlaceId']='invalid'
    assert validate_depth(mutated) and world_content_fingerprint(mutated)!=world_content_fingerprint(world)

def test_explicit_depth_targets_and_context_focus():
    assert target_for('minimal') < target_for('medium') < target_for('extended')
    world=prepared()
    before=deepcopy(world)
    site=world['geographicDepth']['sites'][-1]
    ctx=context_for_depth(world,focus_ids=[site['placeId']],limit=3)
    assert ctx['locations'][0]['id']==site['placeId']
    assert len(ctx['locations'])==3 and ctx['storedSiteCount']>3
    assert world==before

def test_no_automatic_depth_for_documented_or_library_world():
    world=prepared()
    world.pop('geographicDepth')
    world['sourcePackId']='curated_library'
    assert attach_geographic_depth(world)==world

def test_materialization_and_real_generation_requests(tmp_path, monkeypatch):
    from branch_demo import engine
    from branch_demo.causal_narrative import gm_thread_frame
    generated=generate_world_frame({'seed':75,'genre':'realistic','era':'contemporary',
                                    'complexityLevel':'medium','language':'fr'})
    from branch_demo import content
    from branch_demo.world_library import generate_preview, publish_preview
    monkeypatch.setattr(content, 'USER_LIBRARY_ROOT', tmp_path)
    content.load_content_bank.cache_clear()
    preview = generate_preview({'seed':75,'genre':'realistic','era':'contemporary',
                                'complexityLevel':'medium','language':'fr'}, owner='lot75')
    published = publish_preview(preview['previewId'], owner='lot75')
    pack = deepcopy(generated['record'])
    pack['id'] = published['saved']['record']['id']
    assert pack['id'].startswith('user_worlddraft_')
    game = deepcopy(content.get_pack('worlds', pack['id']).game)
    content.load_content_bank.cache_clear()
    game['milieuFacts']={'physicalEnvironment':'terrestrial','source':'author','authorProvided':True}
    state={'seed':75,'config':{'language':'fr','scenarioMode':'generate',
          'launchIntent':{'gameTypes':['exploration'],'worldComplexity':'medium'}},
          'content':{'world':{'id':pack['id'],'title':pack['title'],'gameSnapshot':game}},
          'scene':{'location':game['startingLocations'][0]},
          'actors':{'humans':[],'aiPlayers':[],'npcs':[]},'preparedScenario':{}}
    result=materialize_world_artifacts_for_session(state,seed=75)
    assert result['worldReady'],result.get('readiness')
    world=result['world']
    assert world.get('geographicDepth')
    expected={r['placeId'] for r in world['geographicDepth']['sites']}
    for builder in (engine._scenario_provider_prompt_bundle,engine._npc_cast_provider_prompt_bundle):
        _,raw=builder(state)
        ctx=json.loads(raw)['generationContext']['geographicDepth']
        assert ctx['storedSiteCount']==len(expected)
        assert {p['id'] for p in ctx['locations']} <= expected
    assert 'Local geographic depth' in gm_thread_frame(state, 'exploration')
    # Initial materialization returns the seal receipt; resume returns the
    # actual baseline. Verify the persisted document, receipt and version,
    # rather than hashing two objects with different contracts.
    from branch_demo.world_campaign_layers import reusable_world_document
    baseline = reusable_world_document(state)
    fingerprint = world_content_fingerprint(baseline)
    assert result['reusableWorld']['fingerprint'] == fingerprint
    assert state['worldPrep']['worldContentFingerprint'] == fingerprint
    assert result['reusableWorld']['worldVersionId'] == state['worldPrep']['worldVersionId']
    assert baseline['geographicDepth'] == world['geographicDepth']
    restored = json.loads(json.dumps(state))
    resumed = materialize_world_artifacts_for_session(restored, seed=999)
    assert resumed['resumed'] and resumed['worldReady']
    assert resumed['reusableWorld'] == baseline
    assert reusable_world_document(restored) == baseline
    assert world_content_fingerprint(resumed['reusableWorld']) == fingerprint
    assert restored['worldPrep']['worldContentFingerprint'] == fingerprint
    assert restored['worldPrep']['worldVersionId'] == result['reusableWorld']['worldVersionId']
    assert validate_depth(resumed['world']) == []
