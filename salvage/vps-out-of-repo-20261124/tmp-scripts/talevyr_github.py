import json,subprocess,urllib.request,urllib.error,sys
r=subprocess.run(['git','credential','fill'],input='protocol=https\nhost=github.com\n\n',capture_output=True,text=True,check=True)
a=dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)
def api(path,method='GET',data=None):
 req=urllib.request.Request('https://api.github.com/repos/ThomasValbret/Talevyr/'+path,method=method,data=json.dumps(data).encode() if data is not None else None,headers={'Authorization':'Bearer '+a['password'],'Accept':'application/vnd.github+json','Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=30) as response:return json.load(response)
 except urllib.error.HTTPError as e:return {'error':e.code,'message':json.loads(e.read()).get('message')}
if __name__=='__main__':
 for path in sys.argv[1:]:
  v=api(path)
  if path.startswith('pulls/') and path.count('/')==1:v={k:v.get(k) for k in ('number','state','draft','merged','mergeable','mergeable_state','head','base')};v['head']={k:v['head'].get(k) for k in ('ref','sha')} if v.get('head') else None;v['base']={k:v['base'].get(k) for k in ('ref','sha')} if v.get('base') else None
  print(path,json.dumps(v))
