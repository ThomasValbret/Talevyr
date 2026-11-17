"""Controlled waiting-context test, texts chosen by limited-view pilots.
Only OWN consumer paused. Movement uses normal Bob native handler with his
current authority; no canonical fixture/override and no automatic human roll.
"""
import importlib.util,sys,uuid,time,subprocess,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('r',Path(__file__).with_name('lot17_recipe.py'));r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
action=sys.argv[1]
if action=='park':
 assert not r.cfg.get('stale17'),'Existing receipt retained, no duplicate'
 subprocess.run(['systemctl','stop','talevyr-lot17-contributions-test.service'],check=True)
 v=r.view('alice');ctx=r.cfg['alice'];ident='lot17-stale-'+uuid.uuid4().hex;text=sys.argv[2];before=r.ledger();start=time.monotonic()
 body={'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':'scene','text':text,'revision':v['authority']['revision'],'payload':{'addressedToActorId':r.cfg['bob']['actor']},'audience':'table'}
 row=r.call('alice',r.pb()+'/contributions','POST',body,201);after=r.ledger();assert before==after
 r.cfg['stale17']={'id':ident,'text':text,'receipt':row,'request':body,'ackSeconds':time.monotonic()-start,'beforeLedger':before,'consumerStopped':True}
 r.cfg['contributions'].append({'id':ident,'who':'alice','text':text,'episode':'B','kind':'guided wait-context recipe; original limited-view pilot text','native':ctx['native'],'receipt':row});r.persist();print(json.dumps({'id':ident,'status':row['status'],'noReservationAtReception':True}))
elif action=='move':
 text=sys.argv[2];v=r.view('bob');ctx=r.cfg['bob'];key=sys.argv[3] if len(sys.argv)>3 else 'move-for-stale17';assert key not in r.cfg['commands'],'Reconcile stored command, never fabricate a new one'
 body={'actorId':ctx['actor'],'text':text,'expressionClass':'declared_intent','actionId':'move'};cmd={'id':'lot17-move-'+uuid.uuid4().hex,'revision':v['authority']['revision'],'native':ctx['native'],'text':text};r.cfg['commands'][key]=cmd;r.persist()
 result=r.call('bob',r.ep('bob')+'/action','POST',body,headers={'X-Command-Id':cmd['id'],'X-Expected-Revision':str(cmd['revision'])});cmd['receipt']=result;r.persist();r.snapshot('movement-during-wait');out=r.view('bob');print(json.dumps({'command':cmd['id'],'locations':out['view']['locations'],'lastResolution':result.get('lastResolution') or result.get('state',{}).get('lastResolution')},ensure_ascii=False))
elif action=='release':
 subprocess.run(['systemctl','start','talevyr-lot17-contributions-test.service'],check=True);ident=r.cfg['stale17']['id'];end=time.monotonic()+25
 while time.monotonic()<end:
  row=r.call('alice',r.pb()+'/contributions/'+ident)
  if row['status']=='needs_confirmation':break
  time.sleep(.2)
 r.cfg['stale17']['afterContextChange']=row;r.persist();print(json.dumps({k:row[k]for k in ['id','status','reason','canReformulate','nativeCommandId']},ensure_ascii=False))
else:raise ValueError('Unknown step')
