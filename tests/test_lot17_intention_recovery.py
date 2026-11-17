"""Authenticated CP contracts; the engine RPC is an explicit lifecycle fixture.

These tests do not qualify provider generation or the canonical game engine.
"""
import concurrent.futures
import hashlib
import json

from test_lot16_acceptance import inbox,world,env,process,receipt


def replacement(q,ident='adapted-intention17',source='original-intention17',**changes):
    body={'id':ident,'native':'native-a','actorId':'actor-a','type':'scene',
          'text':'Je parle au groupe présent, sans poursuivre le gardien.',
          'revision':q['revision']['native-a'],'payload':{},'audience':'table',
          'supersedes':source,**changes}
    return q['c'].post(q['pb']+'/contributions',json=body,headers=q['h'])


def stale(q,ident='original-intention17'):
    assert q['submit'](ident,text='Je parle au gardien.',payload={'targetActorId':'guard'}).status_code==201
    q['locations']['guard']='Autre lieu privé';process(q)
    old=receipt(q,ident).json()
    assert old['status']=='needs_confirmation' and not q['actions']
    return old


def test_adapted_intention_preserves_original_and_links_fresh_native_command(inbox):
    q=inbox;old=stale(q)
    assert old['canReformulate'] and old['canCancel']
    assert 'Autre lieu privé' not in json.dumps(old,ensure_ascii=False)
    q['view']()  # The author explicitly rereads a fresh authorized projection.
    result=replacement(q)
    assert result.status_code==201,result.text
    new=result.json();assert new['supersedes']==old['id'] and new['nativeCommandId']!=old['nativeCommandId']
    assert receipt(q,old['id']).json()['supersededBy']==new['id']
    assert receipt(q,old['id']).json()['text']==old['text']
    assert not receipt(q,old['id']).json()['canReformulate']
    assert replacement(q).json()['nativeCommandId']==new['nativeCommandId']
    assert replacement(q,text='Autre formulation sous le même identifiant.').status_code==409
    assert replacement(q,ident='second-adaptation17').status_code==409
    process(q);assert len(q['actions'])==1 and q['actions'][0]['key']==new['nativeCommandId']
    assert receipt(q,new['id']).json()['status']=='done'
    assert receipt(q,old['id']).json()['status']=='needs_confirmation'


def test_reformulation_never_resends_an_engaged_or_uncertain_command(inbox):
    q=inbox;stale(q);q['view']()
    with q['s'].db() as c:
        c.execute("UPDATE contributions SET dispatch_started=1,envelope='{}' WHERE id='original-intention17'")
    assert replacement(q).status_code==409
    assert not receipt(q,'original-intention17').json()['canReformulate']
    assert q['c'].post(q['pb']+'/contributions/original-intention17/cancel',json={},headers=q['h']).status_code==409
    with q['s'].db() as c:c.execute("UPDATE contributions SET status='uncertain' WHERE id='original-intention17'")
    assert replacement(q).status_code==409 and not q['actions']


def test_reformulation_has_current_authority_and_cannot_widen_private_audience(inbox):
    q=inbox;stale(q);q['view']()
    assert replacement(q,actorId='actor-bob').status_code==403
    assert replacement(q,type='private_question',text='Que sais-je ?',audience='private_self').status_code==409
    assert replacement(q,supersedes='missing-source17').status_code==404
    assert q['bob'].get(q['pb']+'/contributions/original-intention17').status_code==404
    with q['s'].db() as c:
        c.execute("UPDATE memberships SET active=0 WHERE space=? AND user=(SELECT user FROM contributions WHERE id='original-intention17')",(q['sp'],))
    assert replacement(q).status_code==403 and not q['actions']


def test_stale_intention_can_be_cancelled_without_dispatch(inbox):
    q=inbox;old=stale(q)
    result=q['c'].post(q['pb']+'/contributions/'+old['id']+'/cancel',json={},headers=q['h'])
    assert result.status_code==200 and result.json()['status']=='cancelled'
    assert replacement(q).status_code==409 and not q['actions']


def test_two_explicit_reformulations_race_for_one_successor(inbox):
    q=inbox;stale(q);q['view']()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results=list(pool.map(lambda n:replacement(q,ident='racing-adaptation17-'+str(n)),range(2)))
    assert sorted(r.status_code for r in results)==[201,409]
    process(q);assert len(q['actions'])==1


def test_reformulation_after_branch_change_requires_current_projection(inbox):
    q=inbox;old=stale(q)
    with q['s'].db() as c:c.execute('UPDATE parties SET native=? WHERE id=?',('resumed-native17',q['party']))
    assert replacement(q).status_code==409
    # Native resume kept this author's actor, but the caller must read that
    # branch's real projection before a new, explicitly linked contribution.
    q['view'](native='resumed-native17')
    result=replacement(q,native='resumed-native17',revision=1)
    assert result.status_code==201,result.text
    assert result.json()['native']=='resumed-native17'
    assert receipt(q,old['id']).json()['historicalBranch']
    assert receipt(q,old['id']).json()['native']=='native-a'
    process(q);assert q['actions'][0]['native']=='resumed-native17'


def test_legacy_request_hash_replay_is_preserved_when_link_is_omitted(inbox):
    q=inbox;original=q['submit']('legacy-request17').json()
    body={'id':'legacy-request17','native':'native-a','actorId':'actor-a','type':'scene',
          'text':'Je parle au groupe.','revision':1,'payload':{},'audience':'table'}
    encoded=json.dumps(body,sort_keys=True,ensure_ascii=False,separators=(',',':'))
    with q['s'].db() as c:
        assert c.execute('SELECT request FROM contributions WHERE id=?',(body['id'],)).fetchone()[0]==hashlib.sha256(encoded.encode()).hexdigest()
    again=q['c'].post(q['pb']+'/contributions',json={**body,'supersedes':''},headers=q['h'])
    assert again.status_code==201 and again.json()['nativeCommandId']==original['nativeCommandId']
    process(q);assert len(q['actions'])==1


def test_private_reformulation_keeps_author_only_receipts_after_resume(inbox):
    q=inbox;ident='private-original17'
    assert q['submit'](ident,kind='private_question',text='Que sais-je de mon engagement privé ?').status_code==201
    with q['s'].db() as c:c.execute('UPDATE parties SET native=? WHERE id=?',('resumed-private17',q['party']))
    process(q);assert receipt(q,ident).json()['status']=='needs_confirmation'
    q['view'](native='resumed-private17')
    result=replacement(q,source=ident,native='resumed-private17',type='private_question',text='Que sais-je de cet engagement après reprise ?',audience='private_self',revision=1)
    assert result.status_code==201 and result.json()['audience']['decided']=='private_self'
    process(q);assert receipt(q,result.json()['id']).json()['status']=='done'
    assert receipt(q,result.json()['id'],q['bob']).status_code==404
    assert 'engagement' not in q['bob'].get(q['pb']+'/contributions').text


def test_cancel_and_reformulate_have_one_atomic_winner(inbox):
    q=inbox;stale(q);q['view']()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        edit=pool.submit(replacement,q)
        cancel=pool.submit(q['c'].post,q['pb']+'/contributions/original-intention17/cancel',json={},headers=q['h'])
        a,b=edit.result(),cancel.result()
    assert (a.status_code,b.status_code) in ((201,409),(409,200))
    process(q);assert len(q['actions'])==(1 if a.status_code==201 else 0)


def test_existing_receipts_survive_concurrent_portal_consumer_schema_upgrade(inbox):
    q=inbox;original=q['submit']('legacy-schema17').json()
    with q['s'].db() as c:
        for column in ('supersedes','superseded_by'):c.execute('ALTER TABLE contributions DROP COLUMN '+column)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda _:q['s'].init(),range(2)))
    restored=receipt(q,'legacy-schema17')
    assert restored.status_code==200
    assert restored.json()['nativeCommandId']==original['nativeCommandId']
    assert restored.json()['text']==original['text']
    assert restored.json()['supersedes']==restored.json()['supersededBy']==''
    process(q);assert len(q['actions'])==1
