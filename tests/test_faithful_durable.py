"""Public authenticated admission; RPC lifecycle fixture stays explicit."""
from test_lot16_acceptance import inbox,world,env,process,receipt

TEXT='Avec les précautions expliquées sur place, je reprends le joint de la vanne sans déplacer les repères, en conservant la cale pendant le travail.'

def test_auto_durable_decision_survives_replay_and_reaches_native_envelope(inbox):
 q=inbox;r=q['submit']('faithful-auto',text=TEXT,payload={'expressionMode':'auto','expressionClass':'auto'})
 assert r.status_code==201,r.text
 row=r.json();assert row['text']==TEXT and row['interpretation']['origin']=='automatic'
 assert row['interpretation']['retainedClass']=='declared_intent' and row['status']=='received'
 duplicate=q['submit']('faithful-auto',text=TEXT,payload={'expressionMode':'auto','expressionClass':'auto'})
 assert duplicate.json()['nativeCommandId']==row['nativeCommandId']
 assert q['submit']('faithful-auto',text='Un autre texte.',payload={'expressionMode':'auto'}).status_code==409
 process(q);assert len(q['actions'])==1
 assert q['actions'][0]['body']['expressionMode']=='auto'
 assert q['actions'][0]['body']['expressionClass']=='declared_intent'
 assert q['actions'][0]['body']['text']==TEXT
 process(q);assert len(q['actions'])==1 and receipt(q,'faithful-auto').json()['status']=='done'

def test_clarification_is_durable_without_dispatch_then_explicit_successor(inbox):
 q=inbox;text='Je pourrais reprendre le joint.'
 r=q['submit']('faithful-ambiguous',text=text,payload={'expressionMode':'auto'});assert r.status_code==201,r.text
 row=r.json();assert row['status']=='needs_confirmation' and row['canReformulate'] and row['interpretation']['question']
 process(q);assert not q['actions']
 assert receipt(q,row['id']).json()['text']==text
 q['view']()
 b={'id':'faithful-confirmed','native':'native-a','actorId':'actor-a','type':'scene','text':'Je reprends le joint maintenant.','revision':q['revision']['native-a'],'payload':{'expressionMode':'declared_intent'},'audience':'table','supersedes':row['id']}
 r=q['c'].post(q['pb']+'/contributions',json=b,headers=q['h']);assert r.status_code==201,r.text
 assert r.json()['interpretation']['origin']=='explicit'
 assert receipt(q,row['id']).json()['supersededBy']=='faithful-confirmed'
 process(q);assert len(q['actions'])==1
 assert q['bob'].get(q['pb']+'/contributions/'+row['id']).status_code==404

def test_speech_and_legacy_origin_are_distinct_from_auto(inbox):
 q=inbox;r=q['submit']('faithful-speech',text=TEXT,payload={'expressionMode':'roleplay_utterance','expressionClass':'auto'})
 assert r.status_code==201 and r.json()['interpretation']['retainedClass']=='roleplay_utterance'
 assert r.json()['interpretation']['origin']=='explicit'
 r=q['submit']('faithful-legacy',text=TEXT,payload={'expressionClass':'roleplay_utterance'})
 assert r.status_code==201 and r.json()['interpretation']['origin']=='legacy_non_attested'
 assert q['submit']('faithful-bad-mode',text=TEXT,payload={'expressionMode':'success'}).status_code==422

def test_capacity_counts_clarifications_but_replacement_does_not_leak_old_slots(inbox,monkeypatch):
 from beta import contributions
 q=inbox;monkeypatch.setattr(contributions,'LIMIT_AUTHOR',2)
 assert q['submit']('ambiguous-one',text='Je pourrais réparer le joint.',payload={'expressionMode':'auto'}).status_code==201
 assert q['submit']('ambiguous-two',text='Je pourrais régler la vanne.',payload={'expressionMode':'auto'}).status_code==201
 assert q['submit']('ambiguous-three',text='Je pourrais examiner le joint.',payload={'expressionMode':'auto'}).status_code==429
 q['view']()
 body={'id':'replacement-at-capacity','native':'native-a','actorId':'actor-a','type':'scene','text':'Je reprends le joint maintenant.','revision':q['revision']['native-a'],'payload':{'expressionMode':'declared_intent'},'audience':'table','supersedes':'ambiguous-one'}
 r=q['c'].post(q['pb']+'/contributions',json=body,headers=q['h'])
 assert r.status_code==201,r.text
 assert receipt(q,'ambiguous-one').json()['supersededBy']=='replacement-at-capacity'
 assert q['submit']('ambiguous-four',text='Je pourrais examiner le joint.',payload={'expressionMode':'auto'}).status_code==429


def test_authorized_regie_links_recorded_mode_without_dispatch_envelope(inbox):
 from beta.regie_portal import contribution_captures
 q=inbox;r=q['submit']('regie-mode-proof',text=TEXT,payload={'expressionMode':'auto'})
 assert r.status_code==201
 rows=contribution_captures(q['sp'],q['party'],'native-a')
 found=next(row for row in rows if row['id']=='regie-mode-proof')
 assert found['interpretation']==r.json()['interpretation']
 assert not ({'capability','envelope','payload','request'} & found.keys())
