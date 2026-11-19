"""Continue lot20 OpenAI party after false budget stop. Same party, more human turns."""
from __future__ import annotations
import json,os,re,sys,time,uuid
from datetime import datetime,timezone
from pathlib import Path
import httpx

BASE=Path('/var/lib/talevyr-lot20/stage');CONTROL=BASE/'control'
ART=BASE/'artifacts'/'openai-continue';ART.mkdir(parents=True,exist_ok=True)
setup=json.loads((CONTROL/'setup-proof.json').read_text())
SHA=setup['sha'];SOURCE=Path(setup['source']);URL='https://localhost:18445'
accounts=json.loads((CONTROL/'qa-accounts.json').read_text())
CEILING=3.00
SPACE='ab838054-02e9-4de6-8eae-2ad387d7c7fc'
PARTY='9a9d5501-3d54-4dec-bc05-a699ddd75f9b'
os.environ.update(TALEVYR_BETA_ROOT=str(CONTROL),TALEVYR_BETA_SPACES=str(BASE/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(CONTROL/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(BASE/'approved-image.json'),TALEVYR_APP_SHA=SHA,TALEVYR_BETA_URL=URL,DB_PATH=str(CONTROL/'unused.sqlite'),TALEVYR_REGIE_DB=str(CONTROL/'unused-regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(CONTROL/'no-real-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True

client=httpx.Client(base_url=URL,verify=False,trust_env=False,timeout=httpx.Timeout(900.0,connect=30.0))
sessions={};journal=[];anomalies=[];metrics={'humanTurns':0}

def utc():return datetime.now(timezone.utc).isoformat()
def note(k,d):journal.append({'utc':utc(),'kind':k,'detail':d});print(k,json.dumps(d,ensure_ascii=False)[:450],flush=True)
def dump(n,o):
 p=ART/(n+'.json');p.write_text(json.dumps(o,ensure_ascii=False,indent=2,default=str));p.chmod(0o600)
def spend():
 p=CONTROL/'openai-ephemeral'/'spend.json'
 return json.loads(p.read_text()) if p.exists() else {'estimatedUsd':0.0,'calls':0}
def budget_left():return CEILING-float(spend().get('estimatedUsd') or 0)
def sync_spend_from_finance():
 import sqlite3
 with sqlite3.connect(CONTROL/'finance.sqlite') as c:
  tot=sum(r[0] or 0 for r in c.execute("SELECT cost FROM attempts WHERE cost IS NOT NULL AND started>='2026-11-19T04:26'"))
  n=c.execute("SELECT count(*) FROM attempts WHERE cost IS NOT NULL AND started>='2026-11-19T04:26'").fetchone()[0]
 cur=spend();cur.update({'estimatedUsd':round(float(tot),9),'calls':int(n),'ceilingUsd':CEILING,'syncedFromFinanceAt':utc()});(CONTROL/'openai-ephemeral'/'spend.json').write_text(json.dumps(cur,indent=2))

def login(key):
 r=client.post('/api/beta/login',json={'name':accounts[key]['name'],'password':accounts[key]['password']},headers={'Origin':URL})
 assert r.status_code==200,r.text[:200]
 sessions[key]={'csrf':r.json()['csrf'],'cookies':dict(r.cookies)}

def api(key,path,method='GET',payload=None,status=200):
 r=client.request(method,'/api/beta'+path,json=payload,headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions[key]['csrf']},cookies=sessions[key]['cookies'])
 if r.status_code!=status:raise RuntimeError(f'{path}->{r.status_code}:{r.text[:400]}')
 return r.json() if r.content else {}

def context(who):
 r=client.get('/play',params={'space':SPACE,'party':PARTY},cookies=sessions[who]['cookies'],headers={'Origin':URL})
 assert r.status_code==200,r.text[:200]
 return json.loads(re.search(r'const ctx=(\{.*?\});',r.text).group(1))

def pb(ctx):return f"/spaces/{ctx['space']}/parties/{ctx['party']}"
def ep(ctx):return pb(ctx)+'/engine/api/play/sessions/'+ctx['native']
def view(who,ctx):return api(who,ep(ctx)+'/view')
def history(v):return ((v.get('state') or {}).get('history') or [])

def wait_contrib(who,ctx,ident,seconds=600):
 deadline=time.monotonic()+seconds;last=None
 while time.monotonic()<deadline:
  last=api(who,pb(ctx)+'/contributions/'+ident)
  if last.get('status') in ('done','needs_confirmation','failed','rejected'):return last
  time.sleep(1.2)
 raise RuntimeError('timeout '+ident)

def admit(who,ctx,text,expression='roleplay_utterance'):
 rev=view(who,ctx)['authority']['revision']
 ident='lot20c-'+uuid.uuid4().hex[:14]
 return api(who,pb(ctx)+'/contributions','POST',{'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':'scene','text':text,'revision':rev,'payload':{'expressionClass':expression},'audience':'table'},status=201)

sync_spend_from_finance()
login('admin')
assert client.get('/healthz').json().get('sha')==SHA
ctx=context('admin')
v0=view('admin',ctx);h0=history(v0)
actors=(v0.get('state') or {}).get('actors') or {}
comps=actors.get('aiPlayers') or [];npcs=actors.get('npcs') or []
c1=comps[0]['name'] if comps else 'Lyra';c2=comps[1]['name'] if len(comps)>1 else 'Tor'
n1=npcs[0]['name'] if npcs else 'Aster';n2=npcs[1]['name'] if len(npcs)>1 else 'Marshal'
note('resume',{'native':ctx['native'],'historyLen':len(h0),'spend':spend(),'companions':[c1,c2],'npcs':[n1,n2]})

turns=[
 ('B','declared_intent',"J’observe la salle commune en détail : accès, registres visibles, objets à portée, signes de passage récent."),
 ('B','declared_intent',"J’examine la quittance sans la forcer : encres, empreinte de cire, verso, annotations."),
 ('B','roleplay_utterance',f"À {n1} : « Puis-je voir vos notes d’achat du lot de papier ? »"),
 ('B','conversation',f"Au groupe, à voix basse : {c1} garde l’œil sur les allées ; {c2} écoute les marchands. Désaccord bienvenu."),
 ('B','declared_intent',"Je me renseigne sur le Marais du miroir : où se trouve la parcelle mentionnée, qui y a des usages."),
 ('C','roleplay_utterance',f"Je laisse {c1} et {c2} proposer chacun une démarche différente avant de choisir."),
 ('C','roleplay_utterance',f"À {n2} : « Cette quittance vous intéresse-t-elle officiellement, ou seulement les permissions de passage ? »"),
 ('C','roleplay_utterance',f"Je confronte poliment {n1} et {n2} sur ce que chacun voudrait que nous fassions de ce papier."),
 ('D','roleplay_utterance',f"Je promets à {n1} de ne pas vendre ni diffuser la quittance avant de lui rendre compte ce soir."),
 ('D','declared_intent',"Si un registre du bureau des passages est accessible, je demande à le consulter pour croiser l’empreinte de cire."),
 ('D','roleplay_utterance',"Je résume à haute voix : faits établis versus rumeurs, sans inventer."),
 ('D','roleplay_utterance',f"« {c2}, qu’est-ce que tu crois vrai, de ton côté ? »"),
 ('E','declared_intent',"Nous changeons de scène : je propose d’aller vers le bureau des passages ou un accès au marais, selon ce qui est ouvert."),
 ('E','roleplay_utterance',"J’observe si le Val a bougé sans nous : rumeurs, absences, réactions."),
 ('E','roleplay_utterance',f"Je reviens sur ma promesse à {n1} : voici où nous en sommes."),
 ('E','declared_intent',"J’utilise une compétence d’archiviste pour croiser un détail de la quittance avec ce que nous avons appris."),
 ('E','declared_intent',"Action risquée si pertinent : j’ouvre ou force un accès fermé lié à l’enquête, en acceptant un jet."),
 ('F','roleplay_utterance',f"« {c1}, rappelle l’engagement qu’on a pris, avec tes mots. »"),
 ('F','declared_intent',"Je poursuis d’un cran : confrontation douce ou inspection d’un nouvel objet découvert."),
 ('F','roleplay_utterance',"Je demande ce que Mira perçoit concrètement maintenant — sons, tensions, sans monologue."),
]

human=0;save_done=False
for phase,expr,text in turns:
 sync_spend_from_finance()
 if budget_left()<0.15:
  note('budget_stop_real',{'left':budget_left(),'spend':spend(),'turns':human});break
 if phase=='F' and not save_done:
  try:
   # save via portal
   body={'commandId':'lot20c-save-'+uuid.uuid4().hex[:12]}
   for _ in range(40):
    r=client.post('/api/beta'+pb(ctx)+'/save',json=body,headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions['admin']['csrf']},cookies=sessions['admin']['cookies'])
    if r.status_code==200:break
    if r.status_code!=409:raise RuntimeError('save '+r.text[:200])
    time.sleep(0.4)
   dump('save',r.json());note('save_ok',{'id':r.json().get('id')});save_done=True
   import subprocess
   subprocess.run(['systemctl','restart','talevyr-lot20-provider-test.service','talevyr-lot20-portal-test.service','talevyr-lot20-contributions-test.service','talevyr-lot20-caddy-test.service'],check=True)
   deadline=time.monotonic()+60
   while time.monotonic()<deadline:
    try:
     if client.get('/healthz',timeout=2).json().get('sha')==SHA:break
    except Exception:pass
    time.sleep(0.4)
   login('admin')
   rest=client.post('/api/beta'+pb(ctx)+'/restore',json={'saveId':r.json()['id'],'commandId':'lot20c-restore-'+uuid.uuid4().hex[:12]},headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions['admin']['csrf']},cookies=sessions['admin']['cookies'])
   # 409 retry
   for _ in range(40):
    if rest.status_code==200:break
    if rest.status_code!=409:raise RuntimeError('restore '+rest.text[:200])
    time.sleep(0.4)
    rest=client.post('/api/beta'+pb(ctx)+'/restore',json={'saveId':r.json()['id'],'commandId':'lot20c-restore-'+uuid.uuid4().hex[:12]},headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions['admin']['csrf']},cookies=sessions['admin']['cookies'])
   ctx=context('admin');note('restore_ok',{'native':ctx.get('native')})
  except Exception as exc:
   anomalies.append({'code':'save_restore','error':str(exc)});note('save_restore_fail',{'error':str(exc)});save_done=True

 human+=1;metrics['humanTurns']=human
 before=spend();before_h=len(history(view('admin',ctx)))
 note('turn_begin',{'n':human,'phase':phase,'text':text,'spend':before})
 try:
  row=admit('admin',ctx,text,expression=expr)
  done=wait_contrib('admin',ctx,row['id'])
  sync_spend_from_finance();v=view('admin',ctx);h=history(v)
  delta=h[before_h:]
  entry={'n':human,'phase':phase,'expression':expr,'playerText':text,'status':done.get('status'),'historyDelta':[{'type':x.get('type'),'speaker':x.get('speaker'),'text':(x.get('text') or '')[:500]} for x in delta],'spend':spend()}
  dump(f'turn_{human:02d}',entry)
  note('turn_end',{'n':human,'status':done.get('status'),'delta':len(delta),'speakers':[x.get('speaker') for x in delta],'spend':spend()})
  if done.get('status') not in ('done','needs_confirmation'):
   anomalies.append({'n':human,'status':done.get('status'),'reason':done.get('reason')})
 except Exception as exc:
  anomalies.append({'n':human,'error':str(exc)});note('turn_fail',{'n':human,'error':str(exc)})
  if '429' in str(exc):break
  try:ctx=context('admin')
  except Exception:break

sync_spend_from_finance()
final_h=history(view('admin',ctx))
proof={'sha':SHA,'continuedParty':PARTY,'humanTurnsThisPass':metrics['humanTurns'],'historyLen':len(final_h),'spend':spend(),'anomalies':anomalies,'journalTail':journal[-40:]}
dump('proof',proof);dump('journal',journal);dump('history_final',final_h)
print('CONTINUE_DONE',json.dumps({'turns':metrics['humanTurns'],'spend':spend(),'anomalies':len(anomalies),'historyLen':len(final_h)},ensure_ascii=False))
