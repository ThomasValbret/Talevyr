"""Extra bounded rollback audience check on a disposable switch plan only.
The current restored stage is started by switch.py; this script never targets production.
"""
import argparse,json,sqlite3,subprocess,time,urllib.request
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');a=p.parse_args();plan=json.loads(Path(a.plan).read_text());assert plan['unit'].startswith('talevyr-j-') and plan['unit']!='talevyr.service';work=Path(plan['work']);state=json.loads((work/'switch-state.json').read_text());root=Path(state['data']);url='http://127.0.0.1:'+str(plan['port'])
 def req(path,body=None,token=None):
  headers={'Content-Type':'application/json'}
  if token:headers['X-Table-Capability']=token
  with urllib.request.urlopen(urllib.request.Request(url+path,data=json.dumps(body).encode() if body is not None else None,headers=headers),timeout=20) as r:return json.load(r)
 created=req('/api/play/bootstrap',{'campaignName':'Rollback audience control','humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'language':'fr','managerCode':'rollback-test-host','joinCode':'rollback-test-join','seed':779});sid=created['sessionId'];players=[]
 for name in ('A','B'):
  j=req(f'/api/play/sessions/{sid}/lobby/join',{'seatName':name,'password':'rollback-test-join'});players.append((j['joinedActorId'],j['playerCapability']['token']))
 subprocess.run(['systemctl','stop',plan['unit']],check=True)
 with sqlite3.connect(root/'db/langgraph_builder.db') as db:
  s=json.loads(db.execute('SELECT workspace_state FROM sessions WHERE id=?',(sid,)).fetchone()[0])
  for actor,marker in zip(s['actors']['humans'],('F_PRIVATE_A','F_PRIVATE_B')):actor['currentLocation']=marker
  db.execute('UPDATE sessions SET workspace_state=? WHERE id=?',(json.dumps(s),sid));db.commit()
 subprocess.run(['systemctl','start',plan['unit']],check=True)
 for _ in range(100):
  try:req('/healthz');break
  except Exception:time.sleep(.1)
 views=[req(f'/api/play/sessions/{sid}/view?actorId={actor}',token=token) for actor,token in players]
 for i,marker in enumerate(('F_PRIVATE_A','F_PRIVATE_B')):
  assert views[i]['view']['locations']['playerLocation']==marker
  assert ('F_PRIVATE_B' if i==0 else 'F_PRIVATE_A') not in json.dumps(views[i])
 identity=json.loads((root/'identity.json').read_text());(work/'fallback-audience.json').write_text(json.dumps({'sha':identity['application_sha'],'pid':identity['pid'],'two_seat_private_positions':'passed','setup':'synthetic new campaign and legitimate capabilities; positions set only while disposable copy is stopped'},indent=2));print('Rollback private locations: passed')
if __name__=='__main__':main()
