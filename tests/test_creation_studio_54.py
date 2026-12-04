"""PR54 authoring, library and portal contract regressions (no inference)."""
from copy import deepcopy
import pytest
from test_beta_accounts import env
from branch_demo import content
from branch_demo.world_library import generate_preview,publish_preview,publish_session_world,published_world_from_state
from branch_demo.world_campaign_layers import seal_reusable_world,reusable_world_document,world_version_id
from branch_demo.world_prep_contract import REQUIRED_WORLD_CATEGORIES

@pytest.fixture
def library(tmp_path,monkeypatch):
    monkeypatch.setattr(content,'USER_LIBRARY_ROOT',tmp_path)
    content.load_content_bank.cache_clear()
    yield tmp_path
    content.load_content_bank.cache_clear()

def test_preview_is_saved_exactly_and_owner_bound(library):
    result=generate_preview({'title':'Rives 54','genre':'realistic','seed':54},owner='alice')
    with pytest.raises(PermissionError):
        publish_preview(result['previewId'],owner='bob')
    saved=publish_preview(result['previewId'],owner='alice')
    assert saved['generated']==result['generated']
    ident=saved['saved']['record']['id']
    assert content.get_pack('worlds',ident).game==result['generated']['record']['game']
    assert publish_preview(result['previewId'],owner='alice')['saved']['record']['id']==ident
    with pytest.raises(ValueError):
        content.save_user_pack('worlds',{'id':ident,'title':'Tampered'})

def test_sealed_world_publication_reuses_canon_not_campaign(library):
    doc={'worldId':'world54','title':'Canon','extent':'minimal','genre':'realistic',
         'categories':{k:{'summary':'A sufficiently detailed category'} for k in REQUIRED_WORLD_CATEGORIES},
         'places':[{'id':f'p{i}','name':f'Place {i}'} for i in range(20)],
         'characters':[{'id':f'c{i}','name':f'Person {i}','placeId':'p0'} for i in range(20)],
         'institutions':[{'id':'institution','placeId':'p0'}]}
    state={'content':{'world':{'title':'Canon','gameSnapshot':{'startingLocations':['Place 0']}}},
           'campaignContinuity':{'private':'not in world'},
           'asyncPreparation':{'tasks':{'world_context':{'status':'done'}}},
           'preparationArtifacts':{'tasks':{'world_context':{'effectApplied':True}}}}
    seal_reusable_world(state,doc)
    with pytest.raises(ValueError):
        publish_session_world(state,expected_version='stale')
    result=publish_session_world(state,expected_version=world_version_id(doc))
    game=content.get_pack('worlds',result['record']['id']).game
    assert 'campaignContinuity' not in game
    next_state={'content':{'world':{'gameSnapshot':game}}}
    assert published_world_from_state(next_state)==reusable_world_document(state)
    broken=deepcopy(next_state)
    broken['content']['world']['gameSnapshot']['publishedWorld']['document']['title']='Altered'
    with pytest.raises(ValueError):
        published_world_from_state(broken)

def test_portal_choice_contract_and_workshop(env):
    from beta.app import PartyCreate,_bootstrap_from_setup
    from pydantic import ValidationError
    req=PartyCreate(name='Party',requestId='54',worldId='world-pack',rulesetId='rules-pack',
        selectionModes={'world':'manager_choice','ruleset':'manager_choice','cast':'random'},
        campaignMode='campaign',gameTypes=['investigation','romance'],seed=54,sessionDurationMinutes=90)
    cfg=_bootstrap_from_setup(req.model_dump(),'join')
    assert cfg['worldId']=='world-pack' and cfg['rulesetId']=='rules-pack'
    assert cfg['settingGenre']=='' and cfg['seed']==54 and cfg['campaignMode']=='campaign'
    assert cfg['gameTypes']==['investigation','romance'] and cfg['sessionDurationMinutes']==90
    with pytest.raises(ValidationError):
        PartyCreate(name='Bad',requestId='bad',worldId='world-pack',selectionModes={'world':'player_vote'})
    cfg=_bootstrap_from_setup(PartyCreate(name='Studio',requestId='54s',worldWorkshop=True,
        worldAssistance='ai',worldId='draft').model_dump(),'join')
    assert cfg['worldWorkshop'] and cfg['gmMode']=='ai_gm' and cfg['aiPlayers']==0
    assert cfg['generationCostPolicy']['preGame']['providerTasks']==['world_foundry','creative_critique']
