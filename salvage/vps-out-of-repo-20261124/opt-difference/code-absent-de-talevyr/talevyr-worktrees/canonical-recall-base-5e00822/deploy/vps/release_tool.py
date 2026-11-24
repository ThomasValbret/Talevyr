"""Explicit VPS release/backup tools. Does not stop, switch or restart services."""
import argparse,datetime,hashlib,json,os,shutil,sqlite3,subprocess,tarfile,time
from pathlib import Path
os.umask(0o077)
ROOT=Path(os.environ.get('TALEVYR_SOURCE_REPO',Path(__file__).resolve().parents[2]))

def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def files(root):return {str(p.relative_to(root)):{'size':p.stat().st_size,'sha256':digest(p)} for p in sorted(root.rglob('*')) if p.is_file() and p!=root/'manifest.json'}

def backup(config,target,quiescent=False):
 cfg=json.loads(Path(config).read_text())
 if quiescent:
  assert cfg.get('unit'), 'A stopped source unit is required for quiescent backup'
  assert subprocess.run(['systemctl','is-active','--quiet',cfg['unit']]).returncode!=0, 'Source unit still active'
 target=Path(target);target.mkdir(parents=True,exist_ok=False);t=time.monotonic()
 dbtarget=target/'db';dbtarget.mkdir();source=sqlite3.connect('file:'+str(Path(cfg['database']).resolve())+'?mode=ro',uri=True)
 dst=sqlite3.connect(str(dbtarget/'langgraph_builder.db'));source.backup(dst);dst.close();source.close()
 for p in Path(cfg['database']).parent.glob('_play_*.json'):
  before=digest(p);shutil.copy2(p,dbtarget/p.name);assert digest(p)==before==digest(dbtarget/p.name), 'Configuration changed during backup'
 sources={}
 for name,key in (('host-config','host_config'),('user-library','user_library'),('registry','registry')):
  source=Path(cfg[key]);out=target/name;out.mkdir()
  if source.exists():
   assert not source.is_symlink() and not any(p.is_symlink() for p in source.rglob('*')), 'Symlink in persistent source'
   before=files(source);shutil.copytree(source,out,dirs_exist_ok=True,symlinks=False);assert before==files(source), 'Source files changed during backup: '+name
  sources[name]=str(source)
 manifest={'format':'talevyr-vps-backup-v1','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sources':{'database':cfg['database'],**sources},'global_quiescent':quiescent,'consistency':'SQLite backup API; ancillary files stable while copied; globally coherent only with writes suspended','seconds':time.monotonic()-t,'files':files(target)}
 (target/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({'backup':str(target),'files':len(manifest['files']),'seconds':manifest['seconds']}))

def restore(backup,target):
 backup=Path(backup);target=Path(target);m=json.loads((backup/'manifest.json').read_text());assert m['files']==files(backup),'Backup hash mismatch'
 target.mkdir(parents=True,exist_ok=False);shutil.copytree(backup,target,dirs_exist_ok=True)
 assert files(target)==m['files']
 with sqlite3.connect('file:'+str(target/'db/langgraph_builder.db')+'?mode=ro&immutable=1',uri=True) as db:assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 print(json.dumps({'restored':str(target),'integrity':'ok','files':len(m['files'])}))

def build(sha,target,lock,wheels):
 target=Path(target);target.mkdir(parents=True,exist_ok=False)
 archive=target/'source.tar';subprocess.run(['git','-C',str(ROOT),'archive','--format=tar','-o',str(archive),sha],check=True)
 app=target/'app';app.mkdir()
 with tarfile.open(archive) as tar:tar.extractall(app,filter='data')
 shutil.copy2(Path(__file__).with_name('release_runtime.py'),target/'release_runtime.py')
 shutil.copy2(lock,target/'requirements.lock')
 subprocess.run(['/usr/bin/python3','-m','venv',str(target/'venv')],check=True)
 subprocess.run([str(target/'venv/bin/python'),'-m','pip','install','--no-index','--find-links',str(Path(wheels).resolve()),'-r',str(target/'requirements.lock')],check=True,stdout=subprocess.DEVNULL)
 resolved=subprocess.check_output([str(target/'venv/bin/python'),'-m','pip','freeze'],text=True);(target/'resolved.lock').write_text(resolved)
 manifest={'application_sha':sha,'tree':subprocess.check_output(['git','-C',str(ROOT),'rev-parse',sha+'^{tree}'],text=True).strip(),'artifact_sha256':digest(archive),'files':{n:r['sha256'] for n,r in files(app).items()},'launcher_sha256':digest(target/'release_runtime.py'),'requirements_sha256':digest(target/'requirements.lock'),'python':subprocess.check_output([str(target/'venv/bin/python'),'--version'],text=True).strip()}
 (target/'manifest.json').write_text(json.dumps(manifest,indent=2))
 for p in app.rglob('*'):
  if p.is_file():p.chmod(0o444)
 print(json.dumps({k:v for k,v in manifest.items() if k!='files'}))

def main():
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='op',required=True)
 b=sub.add_parser('backup');b.add_argument('config');b.add_argument('target');b.add_argument('--quiescent',action='store_true')
 r=sub.add_parser('restore');r.add_argument('backup');r.add_argument('target')
 b=sub.add_parser('build');b.add_argument('sha');b.add_argument('target');b.add_argument('lock');b.add_argument('wheels')
 a=p.parse_args()
 if a.op=='backup':backup(a.config,a.target,a.quiescent)
 elif a.op=='restore':restore(a.backup,a.target)
 else:build(a.sha,a.target,a.lock,a.wheels)
if __name__=='__main__':main()
