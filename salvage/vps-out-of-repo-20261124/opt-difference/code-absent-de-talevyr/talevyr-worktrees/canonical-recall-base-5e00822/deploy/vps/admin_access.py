"""Normal local admin bootstrap/login, never a password reset. No secret output."""
import argparse,json,os,secrets,urllib.request
from pathlib import Path

def call(url,path,body=None):
 req=urllib.request.Request(url+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=15) as r:return json.load(r)

def access(url,password_file,initialize=False):
 path=Path(password_file);status=call(url,'/api/play/admin/status')
 if not status['configured']:
  assert initialize,'Admin uninitialized: explicit bootstrap is required'
  if not path.exists():
   path.parent.mkdir(parents=True,exist_ok=True)
   fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
   with os.fdopen(fd,'w') as f:f.write(secrets.token_urlsafe(32))
  call(url,'/api/play/admin/configure',{'password':path.read_text().strip()})
 assert path.exists(),'Existing administration: supply the existing password via protected file; never reset'
 assert path.stat().st_mode&0o077==0,'Password file must be private'
 login=call(url,'/api/play/admin/login',{'password':path.read_text().strip()})
 assert login['token'] and login['kind']=='owner'
 return login
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('url');p.add_argument('password_file');p.add_argument('--initialize-if-needed',action='store_true');a=p.parse_args();access(a.url,a.password_file,a.initialize_if_needed);print(json.dumps({'admin_login_verified':True}))
