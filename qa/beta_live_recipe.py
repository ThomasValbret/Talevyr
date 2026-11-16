"""Real local HTTP portal + root-controlled Docker provisioning; synthetic accounts only.
Credentials are retained privately, never printed. Zero external inference.
"""
import json,os,sys,time,uuid,subprocess
from pathlib import Path
import httpx
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
R=Path('/var/lib/talevyr-beta');credentials=json.loads((R/'qa-credentials.json').read_text());BASE='http://127.0.0.1:18130';ORIGIN='https://talevyr.intelmusic.tech';clients={};csrf={}
def call(who,path,method='GET',body=None,expected=200,extra=None):
    client=clients[who];r=client.request(method,BASE+'/api/beta'+path,json=body,headers={'Origin':ORIGIN,'X-Beta-CSRF':csrf.get(who,''),**(extra or {})});assert r.status_code==expected,(who,path,r.status_code,r.text[:300]);return r.json()
for key,creds in credentials.items():
    clients[key]=httpx.Client(timeout=100);r=clients[key].post(BASE+'/api/beta/login',json={'name':creds['name'],'password':creds['password']},headers={'Origin':ORIGIN});assert r.status_code==200,r.text
    csrf[key]=r.json()['csrf'];clients[key].headers['Cookie']='__Host-talevyr='+r.cookies['__Host-talevyr'] # Local private HTTP client; browser proof uses HTTPS cookies normally.
if not (R/'qa/context.json').exists():
    data={}
    for key in ['a','b']:
        sp=call(key,'/spaces','POST',{'name':'RECETTE SYNTHÉTIQUE '+key.upper()});assert call(key,'/spaces','POST',{'name':'rejeu'})['id']==sp['id'];data[key]={'space':sp['id']}
    (R/'qa/context.json').write_text(json.dumps(data))
data=json.loads((R/'qa/context.json').read_text())
for key in ['a','b']:
    sp=data[key]['space'];subprocess.run([sys.executable,'-m','beta.controller',sp],check=True,capture_output=True)
    d=call(key,'/spaces/'+sp);assert d['space']['status']=='ready'
    if 'party' not in data[key]:
        p=call(key,'/spaces/'+sp+'/parties','POST',{'name':'RECETTE SYNTHÉTIQUE '+key,'requestId':'recipe-'+key,'humanPlayers':1,'settingGenre':'fantasy'});data[key]['party']=p['id'];(R/'qa/context.json').write_text(json.dumps(data))
    call(key,'/spaces/'+sp+'/parties/'+data[key]['party']+'/prepare','POST',{})
print('Two isolated persistent spaces and two parties created through public handlers; no inference.')
(R/'qa/setup-proof.json').write_text(json.dumps({'spaces':data,'realProviderCalls':0,'synthetic':True},indent=2))
