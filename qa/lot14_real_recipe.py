"""Bounded, REAL OpenAI lot14 recipe through normal portal handlers.

Prepared without running. Root must explicitly set TALEVYR_LOT14_REAL_GO after
the atomic guard qualification. Never reads Quentin's activation or another key.
Examples (isolated environment configured first): init; prepare; status;
suggest; text 'contribution chosen from the actual situation'; roll; save;
restart; resume; revoke; report. Six text contributions are the recipe target;
roll triggering is a separate deliberate CLI operation, never an automatic die.
"""
import argparse, hashlib, json, os, re, sqlite3, subprocess, sys, time, uuid
from datetime import datetime, timezone
from pathlib import Path

EXPECTED=Path('/var/lib/talevyr-lot14/real/control')
URL='http://127.0.0.1:18135'
CODE_ROOT=Path(__file__).resolve().parents[1]
REF=Path('/var/lib/talevyr-prompt11/recipe-key-reference')
KEY_STORE=Path('/var/lib/talevyr-prompt11/host-config/credentials.json')
BIO='Je suis une voyageuse attentive aux lieux et aux engagements. Je demande avant de décider pour autrui et je garde la trace de mes découvertes.'

def utc():return datetime.now(timezone.utc).isoformat()
def write_private(path,value):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    temp=path.with_name('.'+path.name+'.'+uuid.uuid4().hex)
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
    os.replace(temp,path)

class Recipe:
    def __init__(self):
        assert os.environ.get('TALEVYR_LOT14_REAL_GO')=='qualified-guard-20261117','No execution: root GO required after guard qualification.'
        assert Path(os.environ['TALEVYR_BETA_ROOT']).resolve()==EXPECTED
        assert Path(os.environ['TALEVYR_BETA_SPACES']).resolve()==EXPECTED.parent/'spaces'
        assert os.environ.get('TALEVYR_APP_SHA') and len(os.environ['TALEVYR_APP_SHA'])==40
        assert os.geteuid()==0,'Protected source may only be read by root, within this isolated recipe.'
        sys.path.insert(0,str(CODE_ROOT))
        from beta import store,finance
        from branch_demo.regie import clean,clean_technical_error
        import httpx
        assert store.ROOT.resolve()==EXPECTED and store.SPACES_ROOT.resolve()==EXPECTED.parent/'spaces'
        self.store,self.finance,self.clean,self.error,self.httpx=store,finance,clean,clean_technical_error,httpx
        self.origin=os.environ.get('TALEVYR_BETA_URL',URL)
        assert self.origin in [URL,'https://localhost:18435'],'Exact isolated loopback origin required'
        self.file=EXPECTED/'real-recipe-context.json'
        self.ctx=json.loads(self.file.read_text()) if self.file.exists() else {'kind':'REAL OpenAI recipe; synthetic seat piloted by Codex','startedUtc':utc(),'commands':{},'contributions':[],'checks':[],'budgetUsd':'1','source':str(CODE_ROOT),'sha':os.environ['TALEVYR_APP_SHA']}
        assert self.ctx['budgetUsd']=='1','Never reset/raise an existing budget.'
        self.accounts=json.loads((EXPECTED/'qa-accounts.json').read_text())
        self.account=self.accounts['a'];assert self.account.get('id')
        self.client=httpx.Client(timeout=360,trust_env=False)
        health=self.client.get(URL+'/healthz');assert health.status_code==200 and health.json()['sha']==os.environ['TALEVYR_APP_SHA'],'Wrong serving candidate'
        auth=self.ctx.get('_private_session') or {}
        if auth.get('cookie'):
            self.client.headers['Cookie']='__Host-talevyr='+auth['cookie']
            check=self.client.get(URL+'/api/beta/me')
            if check.status_code==200 and check.json().get('user',{}).get('id')==self.account['id']:
                self.csrf=check.json()['csrf'];return
        r=self.client.post(URL+'/api/beta/login',headers={'Origin':self.origin},json={k:self.account[k] for k in ['name','password']})
        assert r.status_code==200,('Isolated recipe login refused',r.status_code)
        self.csrf=r.json()['csrf'];self.client.headers['Cookie']='__Host-talevyr='+r.cookies['__Host-talevyr']
        self.ctx['_private_session']={'cookie':r.cookies['__Host-talevyr'],'csrf':self.csrf};self.persist()
    def persist(self):write_private(self.file,self.ctx)
    def call(self,path,method='GET',body=None,headers=None,expected=200):
        r=self.client.request(method,URL+'/api/beta'+path,json=body,headers={'Origin':self.origin,'X-Beta-CSRF':self.csrf,**(headers or {})})
        if r.status_code!=expected:
            try:detail=r.json().get('detail','Requête refusée')
            except ValueError:detail='Réponse non JSON'
            raise RuntimeError(str(r.status_code)+' '+self.error(str(detail))[:1200])
        return r.json()
    @property
    def base(self):return '/spaces/'+self.ctx['space']+'/parties/'+self.ctx['party']
    def ledger(self):
        return self.call('/finance')['spend']
    def context(self):
        r=self.client.get(URL+'/play',params={'space':self.ctx['space'],'party':self.ctx['party']})
        if r.status_code!=200:raise RuntimeError('Page de jeu indisponible '+str(r.status_code))
        m=re.search(r'const ctx=(\{.*?\});',r.text);assert m,'No current game context'
        c=json.loads(m.group(1));assert c['space']==self.ctx['space'] and c['party']==self.ctx['party']
        self.ctx['game']=c;self.persist();return c
    def engine(self):return self.base+'/engine/api/play/sessions/'+self.context()['native']
    def view(self):return self.call(self.engine()+'/view')
    def snapshot(self,label,view=None):
        value=view if view is not None else self.view();safe=self.clean(value)
        write_private(EXPECTED/'real-snapshots'/(label+'.json'),safe)
        return safe
    def command(self,key,path,body):
        # Lost responses retain original id/revision/body. No new implicit retry.
        old=self.ctx['commands'].get(key)
        if old:
            assert old['path']==path and old['body']==body,'Command context changed; do not redirect an old operation.'
            if old.get('receipt') is not None:return old['receipt']
        else:
            v=self.view();old={'id':'lot14-real-'+uuid.uuid4().hex,'path':path,'body':body,'revision':v['authority']['revision'],'native':self.ctx['game']['native'],'startedUtc':utc(),'state':'not_confirmed'}
            self.ctx['commands'][key]=old;self.persist()
        before=time.monotonic()
        try:
            result=self.call(path,'POST',body,headers={'X-Command-Id':old['id'],'X-Expected-Revision':str(old['revision'])})
        except Exception as exc:
            old.update(state='issue_uncertain',error=self.error(str(exc)),durationSeconds=time.monotonic()-before);self.persist();raise
        old.update(state='received',receipt=self.clean(result),endedUtc=utc(),durationSeconds=time.monotonic()-before);self.persist();return result
    def init(self):
        if 'space' not in self.ctx:
            self.ctx['space']=self.call('/spaces','POST',{'name':'RECETTE RÉELLE LOT14 — financeur synthétique'})['id'];self.persist()
        sp=self.ctx['space']
        result=subprocess.run([sys.executable,'-m','beta.controller',sp],cwd=CODE_ROOT,capture_output=True)
        assert result.returncode==0,'Only the isolated recipe instance may be provisioned.'
        if 'party' not in self.ctx:
            request=self.ctx.setdefault('partyRequest','lot14-real-'+uuid.uuid4().hex);self.persist()
            self.ctx['party']=self.call('/spaces/'+sp+'/parties','POST',{'name':'Recette OpenAI réelle lot14 — décisions et passages','requestId':request,'humanPlayers':1,'aiPlayers':0,'settingGenre':'fantasy','gmMode':'ai_gm'})['id'];self.persist()
        party=self.ctx['party'];game=self.context()
        if not self.ctx.get('biographyConfirmed'):
            ep=self.engine();self.call(ep+'/lobby/bio','POST',{'seatId':game['seat'],'bio':BIO});self.call(ep+'/lobby/ready','POST',{'seatId':game['seat'],'ready':True})
            self.ctx.update(bio=BIO,biographyConfirmed=True);self.persist()
        if 'connection' not in self.ctx:
            # Exact authorized source only. No values reach stdout; no fallback.
            reference=REF.read_text().strip();records=json.loads(KEY_STORE.read_text());record=records.get(reference)
            assert isinstance(record,dict) and record.get('provider')=='openai' and record.get('secret'),'Authorized development source unavailable; no substitution'
            connection=self.call('/finance/connections','POST',{'space':sp,'provider':'openai','alias':'Clé de développement autorisée — recette14','secret':record['secret'],'ceilingUsd':'1'})
            del records,record,reference
            self.ctx['connection']=connection['id'];self.ctx['keyProvenance']='Exact protected prompt11 recipe reference, explicitly authorized development source; synthetic funder consent executed by root recipe, not by Quentin in browser';self.persist()
        funding=self.call(self.base+'/financing')
        if 'grant' not in self.ctx:
            grant=self.call(self.base+'/financing','POST',{'credentialId':self.ctx['connection'],'requestId':'lot14-real-consent-'+party,'roles':funding['catalog']['roles'],'models':['gpt-6-luna'],'modes':['flex','default'],'ceilingUsd':'1'})
            self.ctx['grant']=grant['id'];self.persist()
        else:grant=next(g for g in funding['grants'] if g['id']==self.ctx['grant'])
        if self.ctx.get('revokedUtc'):return {'status':'existing revoked financing retained; no reactivation','party':party}
        if not self.ctx.get('selected'):
            for role in grant['roles']:self.call(self.base+'/financing','PATCH',{'role':role,'grantId':grant['id'],'model':'gpt-6-luna','mode':'flex'})
            self.ctx['selected']=True;self.persist()
        self.snapshot('created-before-paid-preparation');return {'party':party,'stableBeforePaidPreparation':True,'biographyConfirmedBeforePreparation':True,'financingConsent':'Synthetic root recipe, explicitly scoped 1 USD'}
    def prepare(self):
        if self.call(self.base)['status']=='playable':return {'status':'already playable; checkpoints retained'}
        progress=None
        for n in range(3):
            key='prepare-'+str(n)
            try:progress=self.command(key,self.base+'/prepare',{})
            except Exception as e:return {'status':'stopped','step':key,'cause':self.error(str(e)),'policy':'No automatic new attempt after uncertainty; inspect original command/ledger'}
            self.snapshot('prepare-'+str(n))
            if progress.get('status')=='done':break
            if progress.get('status') in ('failed','error','recoverable_error'):break
        if progress and progress.get('status')=='done':
            self.command('launch',self.base+'/launch',{});self.snapshot('opening');return {'status':'playable','preparation':progress}
        return {'status':'stopped at bounded preparation limit','progress':progress,'policy':'At most three preparation commands; review captures before any further decision'}
    def text(self,text,expression_class=""):
        completed=len(self.ctx['contributions']);assert completed<6,'Six contributions reached; no extra campaign'
        game=self.context();v=self.snapshot('contribution-'+str(completed+1)+'-before')
        key='contribution-'+str(completed+1);body={'actorId':game['actor'],'text':text}
        if expression_class:body['expressionClass']=expression_class
        started=utc();ledger_before=self.ledger()
        try:receipt=self.command(key,self.engine()+'/action',body);error=None
        except Exception as exc:receipt=None;error=self.error(str(exc))
        after=self.snapshot(key+'-after');ledger_after=self.ledger();before_state=v.get('state') or {};after_state=after.get('state') or {}
        row={'index':completed+1,'source':'Synthetic human-configured seat driven by Codex, not independent human play','actor':game['actor'],'native':game['native'],'text':text,'startedUtc':started,'commandId':self.ctx['commands'][key]['id'],'receipt':receipt,'error':error,'revisions':{'before':v.get('authority',{}).get('revision'),'after':after.get('authority',{}).get('revision')},'canonicalChanged':before_state.get('canonicalState')!=after_state.get('canonicalState'),'newAttemptIds':sorted({r['attempt_id'] for r in ledger_after['rows']}-{r['attempt_id'] for r in ledger_before['rows']}),'critique':{'verdict':'blocking' if error else 'requires_review','observation':'Inspect recorded projection, response and canonical effects; HTTP success alone is insufficient','expected':'Legitimate contribution interpreted without automatic success or silent audience expansion','cause':'unclassified until evidence review'}}
        self.ctx['contributions'].append(row);self.persist();return row
    def roll(self):
        game=self.context();v=self.view();requests=(v.get('state',{}).get('rollArbitration') or {}).get('pendingRequests',[])
        own=next((r for r in reversed(requests) if r.get('actorId')==game['actor'] and r.get('status')=='pending'),None)
        assert own,'No pending human roll; do not invent one'
        body={'actorId':game['actor'],'requestId':own['id']}
        if own.get('formula'):body['formula']=own['formula']
        result=self.command('roll-'+own['id'],self.engine()+'/roll',body);self.snapshot('after-roll-'+own['id']);return self.clean(result)
    def save(self):
        count=len(self.ctx['contributions'])
        if self.ctx.get('saved') and self.ctx.get('saveContributionCount')==count:return {'saved':self.ctx['saved'],'status':'original receipt retained'}
        before=self.snapshot('before-save-'+str(count))
        result=self.command('save-after-'+str(count),self.base+'/save',{'commandId':'lot14-real-save-'+self.ctx['party']+'-'+str(count)})
        if self.ctx.get('saved'):self.ctx.setdefault('previousSaves',[]).append(self.ctx['saved'])
        self.ctx['saved']=result;self.ctx['saveContributionCount']=count;self.ctx['historyAtSave']=hashlib.sha256(json.dumps(before.get('state',{}).get('history'),sort_keys=True,ensure_ascii=False).encode()).hexdigest();self.ctx['ledgerAtSave']=self.ledger();self.persist();return result
    def restart(self):
        assert self.ctx.get('saved'),'Save before an actual isolated engine restart'
        sp=self.ctx['space'];assert re.fullmatch('[a-f0-9-]{36}',sp)
        container='talevyr-beta-'+sp;inspection=json.loads(subprocess.run(['docker','inspect',container],capture_output=True,check=True).stdout)[0]
        assert inspection['HostConfig']['NetworkMode']=='none' and not any('API_KEY=' in e for e in inspection['Config'].get('Env',[]))
        old=inspection['State']['StartedAt'];subprocess.run(['docker','restart',container],capture_output=True,check=True)
        for _ in range(80):
            try:self.view();break
            except Exception:time.sleep(.25)
        else:raise RuntimeError('Isolated engine did not return')
        new=json.loads(subprocess.run(['docker','inspect',container],capture_output=True,check=True).stdout)[0]['State']['StartedAt'];assert old!=new
        self.ctx['restart']={'container':container,'before':old,'after':new,'realRestart':True};self.persist();return self.ctx['restart']
    def resume(self):
        assert self.ctx.get('restart') and self.ctx.get('saved'),'Requires real isolated restart and stable checkpoint'
        result=self.command('restore',self.base+'/restore',{'saveId':self.ctx['saved']['id'],'commandId':'lot14-real-restore-'+self.ctx['party']})
        v=self.snapshot('after-real-restart-and-restore');history=hashlib.sha256(json.dumps(v.get('state',{}).get('history'),sort_keys=True,ensure_ascii=False).encode()).hexdigest();assert history==self.ctx['historyAtSave'],'Restored history differs'
        ledger=self.ledger();assert {r['attempt_id'] for r in ledger['rows']}=={r['attempt_id'] for r in self.ctx['ledgerAtSave']['rows']},'Restart/restore created an inference'
        self.ctx['resume']={'native':self.ctx['game']['native'],'historyMatchesSave':True,'costAttemptIdsUnchanged':True};self.persist();return result
    def revoke(self):
        result=self.call('/finance/grants/'+self.ctx['grant'],'DELETE',{});before=self.ledger();self.ctx['revokedUtc']=utc();self.persist()
        # Public funded configuration must refuse before any transport. No action
        # is invented in the historical campaign or silently replayed here.
        command=self.ctx.setdefault('revocationCheckCommand','revocation-check-'+uuid.uuid4().hex);self.persist()
        response=self.client.post(URL+'/api/beta'+self.base+'/prepare',json={},headers={'Origin':self.origin,'X-Beta-CSRF':self.csrf,'X-Command-Id':command})
        after=self.ledger();assert {r['attempt_id'] for r in before['rows']}=={r['attempt_id'] for r in after['rows']},'Revocation check admitted an attempt'
        self.ctx['revocation']={'status':result,'publicPrepareStatus':response.status_code,'newAttemptIds':[],'limitation':'A completed checkpoint may be returned without transport; private admission refusal is qualified separately'};self.persist();return self.ctx['revocation']
    def status(self):
        view=self.snapshot('latest');game=self.ctx['game'];s=view.get('state') or {}
        return {'party':self.ctx['party'],'native':game['native'],'actor':game['actor'],'revision':view.get('authority',{}).get('revision'),'scene':s.get('scene'),'locations':view.get('locations') or (view.get('view') or {}).get('locations'),'actors':s.get('actors'),'objectives':s.get('objectives'),'history':(s.get('history') or [])[-4:],'pendingRoll':(s.get('rollArbitration') or {}).get('pendingRequests',[]),'finance':{k:v for k,v in self.ledger().items() if k!='rows'},'contributions':len(self.ctx['contributions'])}
    def suggest(self):return gameplan(self.view(),self.ctx['game']['actor'],len(self.ctx['contributions']))
    def report(self):
        spend=self.ledger();rows=spend['rows'];report={k:v for k,v in self.ctx.items() if k in ('kind','startedUtc','budgetUsd','source','sha','space','party','keyProvenance','contributions','restart','resume','revocation')}
        report.update(endedUtc=utc(),contributionCount=len(self.ctx['contributions']),finance={k:v for k,v in spend.items() if k!='rows'},attempts=rows,recordedAttempts=len(rows),engagedOrPossiblySentAttempts=sum(r['status'] not in ('reserved','not_sent') for r in rows),notSentAttempts=sum(r['status']=='not_sent' for r in rows),limits=['Synthetic seat driven by Codex; not independent human players','Not a general narrative quality qualification','All unknown usages retain their authoritative reservations','Narrative judgments must refer to captured before/after snapshots and regie steps'])
        write_private(EXPECTED/'real-result.json',self.clean(report));return report

def gameplan(view,actor_id,index):
    """Suggestions only; no scripted fixture plot or forced success/teleportation."""
    state=view.get('state') or {};actors=state.get('actors') or {};pcs=actors.get('pcs') or actors.get('players') or [];npcs=actors.get('npcs') or []
    me=next((a for a in pcs if a.get('id')==actor_id),{})
    visible_npcs=[{'id':a.get('id'),'name':a.get('name'),'location':a.get('currentLocation')} for a in npcs]
    locations=view.get('locations') or (view.get('view') or {}).get('locations') or {}
    objectives=state.get('objectives') or []
    suggestions=['Observer le lieu réellement projeté et examiner un objet effectivement présent.','Questionner un PNJ effectivement présent sur son objectif, sans prétendre connaître son secret.','Employer une compétence ou un équipement de sa fiche sur une difficulté rencontrée.','Proposer une aide ou un engagement lié à un objectif établi, en acceptant la possibilité d’un refus.','Demander un déplacement vers un lieu connu et accessible; attendre son effet canonique.','Réutiliser une information ou conséquence effectivement enregistrée, puis observer la progression.']
    return {'contributionIndex':index+1,'suggestion':suggestions[min(index,5)],'actor':me,'presentProjectedNpcs':visible_npcs,'locations':locations,'objectives':objectives,'lastHistory':(state.get('history') or [])[-4:],'instruction':'Choose actual free text from this captured situation. Never count this suggestion or a die trigger as another human contribution.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('mode',choices=['init','prepare','status','suggest','text','roll','save','restart','resume','revoke','report']);parser.add_argument('text',nargs='?');parser.add_argument('--expression-class',choices=['declared_intent','roleplay_utterance'],default='');args=parser.parse_args()
    recipe=Recipe()
    try:
        if args.mode=='text':assert args.text,'Supply the contribution chosen after inspecting actual state';result=recipe.text(args.text,args.expression_class)
        else:result=getattr(recipe,args.mode)()
        print(json.dumps(recipe.clean(result),ensure_ascii=False))
    finally:recipe.client.close()

if __name__=='__main__':main()
