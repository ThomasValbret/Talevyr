import json,urllib.request,urllib.error,ssl,sqlite3,hashlib,socket
from pathlib import Path
R=Path('/var/lib/talevyr-prompt11/prompt12-review');c=json.loads((R/'context.json').read_text());base='https://talevyr-recette.intelmusic.tech';results={}
def call(path,body=None,headers=None):
 req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json','User-Agent':'Talevyr-Recipe-Verification/1.0',**(headers or {})})
 try:
  with urllib.request.urlopen(req,timeout=90) as r:return r.status,r.read(),dict(r.headers)
 except urllib.error.HTTPError as e:return e.code,e.read(),dict(e.headers)
with sqlite3.connect(str(R/'regie.sqlite')) as db:before=db.execute('select count(*) from attempts').fetchone()[0]
for who,headers in [('visitor',{}),('player',{'X-Table-Capability':c['seats'][0]['token']})]:
 results[who]={p:call(p,headers=headers)[0] for p in ['/api/play/regie','/api/play/regie/export.json','/api/play/regie/export.html']};assert set(results[who].values())=={403}
status,body,_=call('/api/play/admin/login',{'password':(R/'admin-password').read_text()});assert status==200;h={'X-Admin-Token':json.loads(body)['token']}
results['owner']={p:call(p,headers=h)[0] for p in ['/api/play/regie?run=prompt12-simulation-20261116','/api/play/regie/export.json?run=prompt12-simulation-20261116']};assert set(results['owner'].values())=={200}
status,body,headers=call('/regie');assert status==200;assert hashlib.sha256(body).hexdigest()==hashlib.sha256((Path(json.loads((R/'instance.json').read_text())['root'])/'branch_demo_static/regie.html').read_bytes()).hexdigest()
results['resource_matches_qualified_recipe']=True;results['cache_control']=headers.get('Cache-Control');results['cross_origin_write']=call('/api/play/admin/login',{'password':'invalid'},{'Origin':'https://outside.invalid'})[0];assert results['cross_origin_write']==403
results['forbidden_routes']={p:call(p)[0] for p in ['/api/sessions','/exports/regie.json','/api/play/settings/credentials']};assert results['forbidden_routes']['/exports/regie.json']==404
results['costs_after_revocation']={v:call('/api/play/sessions/'+c['sid']+'/ai-costs/'+v,headers={'X-Table-Capability':c['seats'][0]['token']})[0] for v in ['overview','roles','models','journal','export.json','page']}
assert set(results['costs_after_revocation'].values())=={403}
_,body,_=call('/api/play/sessions/'+c['sid']+'/ai-costs/overview',headers={'X-Table-Capability':c['host']})
attempt=json.loads(body)['rows'][0]['attempt_id']
results['cost_detail_after_revocation']=call('/api/play/sessions/'+c['sid']+'/ai-costs/attempts/'+attempt,headers={'X-Table-Capability':c['seats'][0]['token']})[0]
assert results['cost_detail_after_revocation']==403
results['cross_campaign_costs']=call('/api/play/sessions/'+c['saved']['sessionId']+'/ai-costs/overview',headers={'X-Table-Capability':c['seats'][0]['token']})[0]
assert results['cross_campaign_costs']==401
stream=urllib.request.Request(base+'/api/play/sessions/'+c['sid']+'/preparation/stream?limit=5',headers={'User-Agent':'Talevyr-Recipe-Verification/1.0','X-Table-Capability':c['host']})
with urllib.request.urlopen(stream,timeout=20) as response:
 first=response.readline().decode().strip();assert first.startswith('event:');results['sse']={'status':200,'content_type':response.headers.get('Content-Type'),'first_event':first,'payload_not_published':True}
with socket.create_connection(('talevyr-recette.intelmusic.tech',443),timeout=15) as sock:
 with ssl.create_default_context().wrap_socket(sock,server_hostname='talevyr-recette.intelmusic.tech') as tls:cert=tls.getpeercert();results['edge_certificate']={k:cert[k] for k in ['subject','issuer','notBefore','notAfter','subjectAltName']}
with sqlite3.connect(str(R/'regie.sqlite')) as db:after=db.execute('select count(*) from attempts').fetchone()[0]
assert before==after==15;results.update(attempts_before=before,attempts_after=after,source='VPS using public DNS name and normal CA validation; not external browser',identity=json.loads((R/'instance.json').read_text()))
(R/'prompt12-https-proof.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));print({'owner':results['owner'],'visitor':results['visitor'],'player':results['player'],'attempts':after,'resource_match':True})
