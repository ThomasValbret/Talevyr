"""Small core safety checks supplementing the shared authenticated acceptance."""
import json
from test_lot16_acceptance import inbox,world,env,process,receipt


def test_maintenance_marker_before_dispatch_does_not_claim_a_result(inbox,monkeypatch):
 q=inbox;q['view']();r=q['submit']('maint-contribution16');assert r.status_code==201
 rpc=q['api'].backend
 def marker(space,path,*a,**kw):
  value=rpc(space,path,*a,**kw)
  if path=='/__beta/contribution-context':(q['s'].ROOT/'maintenance').write_text('isolated fixture')
  return value
 monkeypatch.setattr(q['api'],'backend',marker);process(q)
 with q['s'].db() as c:assert c.execute('SELECT status FROM contributions').fetchone()[0]=='received'
 assert q['actions']==[]
 (q['s'].ROOT/'maintenance').unlink();monkeypatch.setattr(q['api'],'backend',rpc);process(q)
 assert receipt(q,'maint-contribution16').json()['status']=='done' and len(q['actions'])==1


def test_posted_access_secret_is_scrubbed_before_storage_and_native_send(inbox):
 q=inbox;q['view']();text='Je consulte le registre. Authorization: Bearer SYNTHETIC_RAW_ACCESS_SECRET16'
 r=q['submit']('scrub-contribution16',text=text);assert r.status_code==201,r.text
 value=r.json();assert value['contentRedacted'] and 'SYNTHETIC_RAW_ACCESS_SECRET16' not in r.text
 assert q['submit']('scrub-contribution16',text=text).json()['nativeCommandId']==value['nativeCommandId']
 with q['s'].db() as c:row=dict(c.execute('SELECT * FROM contributions').fetchone())
 assert 'SYNTHETIC_RAW_ACCESS_SECRET16' not in json.dumps(row)
 process(q);assert 'SYNTHETIC_RAW_ACCESS_SECRET16' not in json.dumps(q['actions'])


def test_crashed_dispatch_without_native_receipt_becomes_explicitly_uncertain(inbox):
 q=inbox;q['view']();r=q['submit']('dispatch-crash-no-receipt16');assert r.status_code==201
 with q['s'].db() as c:
  row=dict(c.execute('SELECT * FROM contributions').fetchone());cap=c.execute('SELECT cap FROM participants WHERE party=? AND user=?',(q['party'],row['user'])).fetchone()[0]
  c.execute("UPDATE contributions SET status='dispatching',envelope=? WHERE seq=?",(json.dumps({'capability':cap,'body':{'actorId':row['actor'],'text':row['text']},'headers':{'X-Command-Id':row['native_command'],'X-Expected-Revision':'1'}}),row['seq']))
  c.execute("INSERT INTO party_operations(party,command,kind,native,user,payload,status) VALUES (?,?,?,?,?,?,'running')",(row['party'],row['native_command'],'contribution:scene',row['native'],row['user'],'{}'))
 process(q)
 assert receipt(q,'dispatch-crash-no-receipt16').json()['status']=='uncertain'
 assert q['actions']==[]
 process(q);assert q['actions']==[]
 with q['s'].db() as c:assert c.execute('SELECT status FROM party_operations WHERE command=?',(row['native_command'],)).fetchone()[0]=='uncertain'


def test_actual_web_speech_classes_are_received_without_reclassification(inbox):
 q=inbox;q['view']()
 for kind,text in [('roleplay_utterance','Je dis bonjour au groupe.'),('table_talk','/table Je demande une courte pause.')]:
  r=q['submit']('native-speech16-'+kind,text=text,payload={'expressionClass':kind})
  assert r.status_code==201,(kind,r.status_code,r.text)
 with q['s'].db() as c:
  rows=c.execute('SELECT type,payload,decided_audience FROM contributions ORDER BY seq').fetchall()
  assert [(r['type'],json.loads(r['payload'])['expressionClass'],r['decided_audience']) for r in rows]==[('scene','roleplay_utterance','table'),('scene','table_talk','table')]
 process(q)
 assert [x['body']['expressionClass'] for x in q['actions']]==['roleplay_utterance','table_talk']
 assert q['submit']('knowledge-wrong-mode16',text='Que sais-je ?',payload={'expressionClass':'knowledge_question'}).status_code==422
 assert q['submit']('arbitrary-class16',text='Bonjour.',payload={'expressionClass':'operator_override'}).status_code==422


def test_old_open_receipt_remains_listed_after_more_than_100_closed_entries(inbox):
 q=inbox;q['view']();r=q['submit']('old-open-receipt16',text='Mon intention attend encore.');assert r.status_code==201
 with q['s'].db() as c:
  source=dict(c.execute('SELECT * FROM contributions').fetchone());source.pop('seq')
  # Explicit lifecycle metadata fixtures only: no native command, game effect,
  # provider attempt or fictional event is fabricated by these closed rows.
  for index in range(101):
   row={**source,'id':'closed-metadata16-'+str(index),'type':'private_question','text':'Question synthétique déjà close.','status':'done','reason':'FIXTURE CLOSED METADATA ONLY','native_command':'closed-fixture-native16-'+str(index),'request':'closed-fixture-request16-'+str(index),'requested_audience':'private_self','decided_audience':'private_self'}
   columns=list(row);c.execute('INSERT INTO contributions('+','.join(columns)+') VALUES ('+','.join('?' for _ in columns)+')',[row[k] for k in columns])
 first=q['c'].get(q['pb']+'/contributions');assert first.status_code==200
 rows=first.json()['contributions'];assert any(x['id']=='old-open-receipt16' and x['status']=='received' and x['text']=='Mon intention attend encore.' for x in rows)
 assert len(rows)<=120 and len(rows)==101
 assert rows==sorted(rows,key=lambda x:x['seq'],reverse=True)
 assert q['actions']==[]
