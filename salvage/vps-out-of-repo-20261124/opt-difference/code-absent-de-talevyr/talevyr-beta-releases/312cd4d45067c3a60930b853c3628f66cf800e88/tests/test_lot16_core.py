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
