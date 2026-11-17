"""Pure projections, synthetic financial rows. No transport or real ledger."""
import copy,json
from decimal import Decimal
import pytest

@pytest.fixture
def merge(tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'unused-game.sqlite'))
    monkeypatch.setenv('TALEVYR_REGIE_DB',str(tmp_path/'unused-diagnostics.sqlite'))
    from branch_demo.ai_costs import merge_projection
    return merge_projection

def row(ident,cost,**extra):
    return {'attempt_id':ident,'run_id':'run','step_id':'step','started_utc':'2026-11-17T08:00:00+00:00','role_id':'scenario_plan','role':'DO NOT USE PRIVATE ROLE LABEL','phase':'préparation','provider':'openai','connection_alias':'Alias non secret','model':'fixture','served_mode':'flex','status':'completed' if cost is not None else 'uncertain','costUsd':cost,'reservationUsd':'0.01' if cost is None else None,'currency':'USD','simulation':True,**extra}

def base(rows):
    return {'campaign_id':'native','revision':3,'sharingEnabled':False,'canManage':True,'currency':'USD','rows':rows,'coverage':{'complete_for_this_run':False,'provenance':{'source':'archive'}},'truth':'Estimations'}

def test_federation_decimal_settlement_dedup_and_archive_remain_unchanged(merge):
    archive=base([row('archived','0.1'),row('same',None)]);before=copy.deepcopy(archive)
    central=[row('same','0.2',status='completed'),row('unknown',None),row('third','0.3')]
    result=merge(archive,central)
    assert archive==before
    assert result['summary']['attempts']==4
    assert result['summary']['estimated_subtotal_usd']=='0.6'
    assert result['summary']['reservations_usd']=='0.01'
    assert result['summary']['unknown_attempts']==1
    assert result['cumulative'][-1]['estimated_subtotal_usd']=='0.6'
    assert len([x for x in result['rows'] if x['attempt_id']=='same'])==1
    assert result['coverage']['provenance']=={'source':'archive'}
    assert 'non attestée' in result['coverage']['label']
    assert result['canManage'] is True and result['revision']==3
    assert all(r['role']=='Conception' for r in result['rows'])

@pytest.mark.parametrize('filters,ids',[({'phase':'jeu'},['central']),({'role_id':'gm_presenter'},['central']),({'model':'other'},['central']),({'status':'uncertain'},['central']),({'provider':'openai'},['archive','central']),({'connection_alias':'B'},['central']),({'served_mode':'default'},['central']),({'attempt_id':'central'},['central']),({'start':'2026-11-17T09:00:00Z','end':'2026-11-17T10:00:00Z'},['central']),({'end':'2026-11-17T09:00:00Z'},['archive']),({'simulation':'false'},[])])
def test_every_view_aggregate_table_cumulative_same_final_filters(merge,filters,ids):
    data=merge(base([row('archive','0.000001')]),[row('central',None,phase='jeu',role_id='gm_presenter',model='other',connection_alias='B',served_mode='default',started_utc='2026-11-17T09:00:00+00:00')],filters)
    assert [r['attempt_id'] for r in data['rows']]==ids
    assert data['summary']['attempts']==len(ids)
    assert sum(g['attempts'] for g in data['groups']['role'])==len(ids)
    assert sum(g['attempts'] for g in data['groups']['model'])==len(ids)
    assert sum(g['unknown_attempts'] for g in data['groups']['phase'])==data['summary']['unknown_attempts']
    assert sum(Decimal(g['estimated_subtotal_usd']) for g in data['groups']['provider'])==Decimal(data['summary']['estimated_subtotal_usd'])
    assert len(data['cumulative'])==len(ids)
    assert len(data['options']['attempt_id'])==2

def test_cost_only_whitelist_rejects_narrative_and_private_usage_data(merge):
    secret='OPAQUE-SYNTHETIC-NOT-A-REAL-TOKEN'
    data=merge(base([]),[row('central','0.001',request={'prompt':secret},response={'content':secret},secret=secret,authorization=secret,regie_href='/private?token='+secret,usage_raw={'prompt_tokens':12,'secret':secret,'prompt_tokens_details':{'cached_tokens':4,'private':secret}},rates={'input':'0.25','output':'0.5','private':secret})])
    serialized=json.dumps(data)
    assert secret not in serialized and 'regie_href' not in serialized
    assert data['rows'][0]['usage_raw']=={'prompt_tokens':12,'prompt_tokens_details':{'cached_tokens':4}}
    assert data['rows'][0]['rates']=={'input':'0.25','output':'0.5'}

def test_no_implicit_currency_conversion_or_negative_costs(merge):
    with pytest.raises(ValueError,match='Devise'):merge(base([]),[row('eu','1',currency='EUR')])
    with pytest.raises(ValueError,match='invalide'):merge(base([]),[row('bad','-1')])
    with pytest.raises(ValueError,match='invalide'):merge(base([]),[row('bad','NaN')])

def test_related_attempts_require_same_run_and_step(merge):
    data=merge(base([]),[row('a','0.1'),row('b','0.2'),row('c','0.3',run_id='another-run')])
    assert data['rows'][0]['related_attempt_ids']==['b']
    assert data['rows'][2]['related_attempt_ids']==[]

def test_empty_history_honest_and_no_writes(merge,tmp_path):
    before=list(tmp_path.iterdir());data=merge(base([]),[])
    assert data['summary']['attempts']==0 and data['summary']['unknown_attempts']==0
    assert data['coverage']['first_captured_utc'] is None
    assert list(tmp_path.iterdir())==before
