"""Read-only Talevyr filesystem/dependency inventory. No application imports.
Writes only an expurgated manifest to this checkout and root-only detailed metadata
under /var/lib/talevyr-inventory-20261117; never copies database or secret contents.
GIT_OPTIONAL_LOCKS=0; no fetch, filters, external diff, fsmonitor, cleanup or daemon actions.
"""
from __future__ import annotations
import ast,collections,datetime,hashlib,json,os,re,stat,subprocess,sys,time
from pathlib import Path
BASE=Path(__file__).resolve().parents[1];PRIV=Path('/var/lib/talevyr-inventory-20261117');PRIV.mkdir(mode=0o700,exist_ok=True)
OUT=BASE/'qa/artifacts/vps/inventory-20261117';OUT.mkdir(parents=True,exist_ok=True)
REF='89c63f59542c683461f067384df73d70c097bcbd';REPO=Path('/opt/Talevyr');START=datetime.datetime.now(datetime.timezone.utc).isoformat()
ENV={**os.environ,'GIT_OPTIONAL_LOCKS':'0','LC_ALL':'C'}
def cmd(args,cwd=None,timeout=120):
 return subprocess.run(args,cwd=cwd,env=ENV,capture_output=True,timeout=timeout)
def git(*args,cwd=REPO):
 return cmd(['git','-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c','diff.external=','--no-pager',*args],cwd=cwd)
def text(r):return r.stdout.decode(errors='replace').strip()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def category(rel):
 x=str(rel).lower();parts=set(Path(rel).parts);suffix=Path(rel).suffix.lower()
 if '.git' in parts:return 'git commun/administration'
 if any(q in parts for q in ['.venv','venv','site-packages','node_modules']):return 'environnement/dependances'
 if any(q in x for q in ['__pycache__','.pytest_cache','.ruff_cache','.mypy_cache','.cache']):return 'caches'
 if suffix in ['.sqlite','.sqlite3','.db']or x.endswith(('-wal','-shm','-journal')):return 'donnees SQLite/journaux'
 if any(q in x for q in ['credential','secret','activation','cookies','storage-state','accounts.json','instance.env','production-plan','_play_admin_auth.json']):return 'configuration privee (contenu non lu)'
 if suffix in ['.tar','.tgz','.gz','.zip','.bundle','.patch','.whl']:return 'archives/patches/dependances'
 if any(q in x for q in ['artifacts','captures','exports','screenshots','proof','result.json','report','qa/runtime']):return 'preuves/traces/exports'
 if suffix in ['.md','.rst','.txt']or'docs' in parts:return 'documentation'
 if suffix in ['.py','.js','.cjs','.mjs','.html','.css','.tsx','.ts','.vue','.json','.yaml','.yml','.svg']or any(q in parts for q in ['branch_demo','beta','api','core','client','scripts','templates','deploy','tests']):return 'code/ressources/configuration'
 return 'autres'
def sensitive(rel):
 x=str(rel).lower();return category(rel)in ['donnees SQLite/journaux','configuration privee (contenu non lu)']or x.endswith(('.pem','.key','.p12','.pfx'))or Path(rel).name=='.env'
def safe_names(names):
 # Operational identifiers only. Never export upload filenames or private files.
 return [n for n in names if not sensitive(n)and (category(n)in ['code/ressources/configuration','documentation']or n.startswith('qa/'))][:50]
errors=[];all_inodes={};metadata_by_root={};full_private={}
def sizes(root):
 totals=collections.Counter();cats=collections.defaultdict(lambda:collections.Counter());inodes=set();localfiles={};symlinks=[];exceptions=[]
 try:rs=root.lstat()
 except OSError as e:return {'error':type(e).__name__}
 todo=[root]
 while todo:
  p=todo.pop()
  try:s=p.lstat()
  except OSError as e:exceptions.append({'path':str(p),'error':type(e).__name__});continue
  inode=(s.st_dev,s.st_ino);rel=str(p.relative_to(root))
  if inode not in inodes:
   totals['logicalBytes']+=s.st_size;totals['allocatedBytes']+=s.st_blocks*512;inodes.add(inode)
   cats[category(rel)]['logicalBytes']+=s.st_size;cats[category(rel)]['allocatedBytes']+=s.st_blocks*512;cats[category(rel)]['entries']+=1
  all_inodes.setdefault(inode,{'logical':s.st_size,'allocated':s.st_blocks*512,'paths':set()})['paths'].add(str(p))
  totals['entries']+=1
  if stat.S_ISDIR(s.st_mode):
   try:todo.extend(p.iterdir())
   except OSError as e:exceptions.append({'path':str(p),'error':type(e).__name__})
  else:
   localfiles[rel]=(s.st_size,s.st_mtime_ns,s.st_ino,s.st_dev,s.st_blocks*512,s.st_mode)
   if stat.S_ISREG(s.st_mode):totals['files']+=1
   elif stat.S_ISLNK(s.st_mode):
    totals['symlinks']+=1
    try:target=os.readlink(p);resolved=str(p.resolve(strict=False));symlinks.append({'path':str(p),'target':target,'resolved':resolved,'targetExists':p.exists()})
    except OSError as e:exceptions.append({'path':str(p),'error':type(e).__name__})
  if s.st_nlink>1 and stat.S_ISREG(s.st_mode):totals['hardlinkPaths']+=1
 metadata_by_root[str(root)]=localfiles
 return {**totals,'categories':dict(cats),'symlinks':symlinks,'inaccessible':exceptions,'rootMtimeNs':rs.st_mtime_ns,'method':'lstat recursively, no symlink follow; directory bytes included; per-root (device,inode) deduplicated; allocated=st_blocks*512'}
TREECACHE={}
def tree(ref):
 if ref in TREECACHE:return TREECACHE[ref]
 r=git('ls-tree','-rz','--full-tree',ref)
 if r.returncode:return None
 rows={}
 for item in r.stdout.split(b'\0'):
  if not item:continue
  meta,name=item.split(b'\t',1);mode,typ,oid=meta.decode().split();rows[name.decode(errors='replace')]=(mode,typ,oid)
 TREECACHE[ref]=rows;return rows
HASHCACHE={}
def blob_hash(p,mode):
 s=p.lstat();key=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,mode)
 if key in HASHCACHE:return HASHCACHE[key]
 if mode=='120000':b=os.readlink(p).encode();h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 elif stat.S_ISREG(s.st_mode):
  hsh=hashlib.sha1(b'blob '+str(s.st_size).encode()+b'\0')
  with p.open('rb')as f:
   for b in iter(lambda:f.read(1024*1024),b''):hsh.update(b)
  h=hsh.hexdigest()
 else:return 'wrong_type'
 HASHCACHE[key]=h;return h
APP_PREFIXES=('branch_demo/','branch_demo_static/','branch_demo_content/','beta/','api/','core/','client/','templates/','scripts/','deploy/')
def is_app(name):
 return name.startswith(APP_PREFIXES) or ('/' not in name and Path(name).suffix.lower() in ['.py','.pyw','.sh','.ps1','.bat','.cmd']) or(name.startswith('db/')and Path(name).suffix=='.py')
def compare(root,ref):
 files=tree(ref)
 if files is None:return {'reference':ref,'objectAvailable':False,'status':'comparaison incomplete : objet absent'}
 changed=[];missing=[];same=0;excluded=[];unstable=[];modechanges=[]
 for name,(mode,typ,oid)in files.items():
  if typ!='blob' or sensitive(name):excluded.append(name);continue
  p=root/name
  try:
   pre=p.lstat();actual=blob_hash(p,mode);post=p.lstat()
   if (pre.st_mtime_ns,pre.st_size,pre.st_ino)!=(post.st_mtime_ns,post.st_size,post.st_ino):unstable.append(name)
   if mode!='120000' and bool(pre.st_mode&0o111)!=(mode=='100755'):modechanges.append(name)
   if actual!=oid:changed.append(name)
   else:same+=1
  except FileNotFoundError:missing.append(name)
  except OSError as e:errors.append({'path':str(p),'error':type(e).__name__})
 actualnames=set(metadata_by_root.get(str(root),{}))
 # nested code roots may be measured as a parent; enumerate names without contents
 if not actualnames:
  actualnames={str(p.relative_to(root))for p in root.rglob('*')if p.is_file()or p.is_symlink()}
 additions=actualnames-set(files)-{'.git','.release-sha'}
 appchanged=[n for n in changed if is_app(n)];appmissing=[n for n in missing if is_app(n)]
 appadd=[n for n in additions if is_app(n)and category(n)=='code/ressources/configuration']
 return {'reference':ref,'objectAvailable':True,'referenceTree':text(git('rev-parse',ref+'^{tree}')),'equalTrackedNonSensitive':same,'differentTrackedNonSensitive':len(changed),'missingTrackedNonSensitive':len(missing),'sensitiveNotHashed':len(excluded),'executableModeDifferenceCount':len(modechanges),'executableModeDifferencePaths':safe_names(modechanges),'applicationChanges':safe_names(appchanged),'applicationChangeCount':len(appchanged),'applicationMissing':safe_names(appmissing),'applicationMissingCount':len(appmissing),'applicationAdded':safe_names(sorted(appadd)),'applicationAddedCount':len(appadd),'otherDifferences':safe_names([n for n in changed if n not in appchanged]),'newUntrackedCount':len(additions),'newUntrackedCategories':dict(collections.Counter(category(n)for n in additions)),'changedDuringCompare':unstable,'status':'correspondance physique demontree hors fichiers sensibles'if not(changed or missing or unstable)else'differences physiques observees'}
def git_info(root):
 if not(root/'.git').exists():return None
 r=git('rev-parse','--show-toplevel',cwd=root)
 if r.returncode:return {'error':'metadata Git non exploitable'}
 head=text(git('rev-parse','HEAD',cwd=root));common=text(git('rev-parse','--path-format=absolute','--git-common-dir',cwd=root));gitdir=text(git('rev-parse','--absolute-git-dir',cwd=root));branch=text(git('symbolic-ref','--short','-q','HEAD',cwd=root))or'HEAD detache'
 filter_names=text(git('config','--name-only','--get-regexp','^filter[.]',cwd=root))
 if filter_names:raise RuntimeError('Configured filters require separate non-executing inspection')
 status=git('status','--porcelain=v1','-z','--untracked-files=all','--ignored=matching',cwd=root)
 staged=[];modified=[];untracked=[];ignored=[];items=status.stdout.split(b'\0');i=0
 while i<len(items):
  raw=items[i];i+=1
  if not raw:continue
  code=raw[:2].decode();name=raw[3:].decode(errors='replace')
  if code=='??':untracked.append(name)
  elif code=='!!':ignored.append(name)
  else:
   if code[0]!=' ':staged.append(name)
   if code[1]!=' ':modified.append(name)
   if 'R'in code or'C'in code:i+=1
 indexdiff=git('diff','--cached','--raw','--no-abbrev','--no-ext-diff','--no-textconv','-z',cwd=root).stdout.split(b'\0');modeonly=0;indexother=0;j=0
 while j<len(indexdiff):
  if not indexdiff[j]:j+=1;continue
  bits=indexdiff[j].decode(errors='replace').split();j+=2
  if len(bits)>=5:
   if bits[2]==bits[3] and bits[0]!=bits[1]:modeonly+=1
   else:indexother+=1
   if bits[-1].startswith(('R','C')):j+=1
 ancestors=git('merge-base','--is-ancestor',head,REF,cwd=REPO).returncode==0
 cherry=git('rev-list','--left-right','--cherry-mark',REF+'...'+head)
 marks=collections.Counter(line[0]for line in text(cherry).splitlines()if line)
 full_private[str(root)]={'staged':staged,'modified':modified,'untracked':untracked,'ignored':ignored}
 return {'root':text(r),'commonDir':common,'gitDir':gitdir,'type':'worktree lie au depot commun'if common!=gitdir else'clone/depot autonome (principal)' ,'branch':branch,'head':head,'mainReference':REF,'headIsAncestorOfMain':ancestors,'cherryMarkHeuristicCounts':dict(marks),'equivalenceNotice':'ascendance prouve integration historique; marques = sont seulement indices patch, jamais equivalence fonctionnelle','configuredFilterNames':filter_names.splitlines(),'statusReturncode':status.returncode,'stagedCount':len(staged),'stagedModeOnlyCount':modeonly,'stagedOtherCount':indexother,'trackedUncommittedCount':len(modified),'untrackedCount':len(untracked),'ignoredEntriesCount':len(ignored),'stagedCategories':dict(collections.Counter(category(n)for n in staged)),'trackedUncommittedCategories':dict(collections.Counter(category(n)for n in modified)),'untrackedCategories':dict(collections.Counter(category(n)for n in untracked)),'ignoredCategories':dict(collections.Counter(category(n)for n in ignored)),'applicationLocalPaths':safe_names([n for n in staged+modified+untracked if is_app(n)]),'applicationLocalCount':sum(is_app(n)for n in set(staged+modified+untracked)),'comparisonToHead':compare(root,head),'comparisonToMain':compare(root,REF)}
# First physical scope: entries really present at /opt, not git metadata.
TOP=[Path(e.path)for e in os.scandir('/opt')if'talevyr'in e.name.casefold()]
units=[];processes=[];discovered=set();identities=[];identity_sources=[]
unit_names=[line.split()[0]for line in text(cmd(['systemctl','list-unit-files','--no-legend','--no-pager'])).splitlines()if'talevyr'in line.casefold()]
PATHVARS={'DB_PATH','CONTENT_DB_PATH','MEMORY_DB_PATH','REGISTRY_DB_PATH','TALEVYR_BETA_ROOT','TALEVYR_BETA_SPACES','TALEVYR_BETA_TRANSPORT_ROOT','TALEVYR_BETA_IMAGE_POLICY','TALEVYR_REGIE_DB','TALEVYR_CREDENTIALS_FILE','TALEVYR_DATA_DIR','TALEVYR_BACKUP_DIR','TALEVYR_SAVE_DIR','TALEVYR_AUTH_FILE','TALEVYR_ADMIN_CONFIG_FILE','TALEVYR_RELEASE_IDENTITY_FILE','TALEVYR_PROVIDER_SOCKET','PYTHONPATH','VIRTUAL_ENV'}
PUBLICVARS={'TALEVYR_APP_SHA','TALEVYR_SERVER_PROFILE','TALEVYR_INFERENCE_PAUSED','TALEVYR_DISABLE_PROVIDERS'}
for u in unit_names:
 props=['MainPID','WorkingDirectory','FragmentPath','DropInPaths','User','ActiveState','SubState','EnvironmentFiles','ExecMainStartTimestamp','ExecStart']
 raw=dict(line.split('=',1)for line in text(cmd(['systemctl','show',u,'--property='+','.join(props)])).splitlines()if'='in line)
 launch=raw.pop('ExecStart','');execpath=re.search(r'path=([^ ;]+)',launch);launchpaths=re.findall(r'(?<!\w)(/(?:opt|var/lib|var/backups|etc)/[A-Za-z0-9_./-]+)',launch)
 raw['Launch']={'executable':execpath.group(1)if execpath else None,'knownPaths':sorted(set(launchpaths)),'pythonModule':next(iter(re.findall(r'-m (uvicorn|beta\.[A-Za-z0-9_.]+|talevyr_release_runtime)',launch)),None)}
 raw['unit']=u;units.append(raw)
 for value in [raw.get('WorkingDirectory',''),*launchpaths]:
  if value.startswith(('/opt/','/var/lib/','/var/backups/')):discovered.add(value)
 envfiles=re.findall(r'/(?:etc|var/lib)/[^ ;()]+',raw.get('EnvironmentFiles',''));raw['EnvironmentFilePaths']=envfiles
 for value in envfiles:discovered.add(str(Path(value).parent))
 pid=int(raw.get('MainPID')or 0)
 if pid:
  proc={'unit':u,'pid':pid,'started':raw.get('ExecMainStartTimestamp'),'user':raw.get('User')}
  for k in ['cwd','exe']:
   try:proc[k]=os.readlink('/proc/'+str(pid)+'/'+k)
   except OSError:proc[k]='non accessible'
  try:
   argv=Path('/proc',str(pid),'cmdline').read_bytes().split(b'\0');proc['interpreterOrExecutable']=argv[0].decode(errors='replace');proc['module']=argv[2].decode(errors='replace')if len(argv)>2 and argv[1]==b'-m'and re.fullmatch(rb'[A-Za-z0-9_.]+',argv[2])else None
   env=dict(x.split(b'=',1)for x in Path('/proc',str(pid),'environ').read_bytes().split(b'\0')if b'='in x)
   selected={k:env[k.encode()].decode(errors='replace')for k in PATHVARS if k.encode()in env and env[k.encode()].startswith(b'/')}
   proc['pathsFromLivingProcess']=selected;proc['publicProfileValues']={k:env[k.encode()].decode(errors='replace')for k in PUBLICVARS if k.encode()in env};proc['environmentValuesNotExported']=True
   for v in selected.values():
    if ':'not in v:discovered.add(v if Path(v).is_dir()else str(Path(v).parent))
   for rootkey in ['TALEVYR_BETA_ROOT','TALEVYR_DATA_DIR']:
    if rootkey in selected:
     d=Path(selected[rootkey]);identity_sources.extend([d/'identity.json',d/'contribution-worker-identity.json',d/'transport/identity.json'])
   if 'DB_PATH'in selected:identity_sources.extend([Path(selected['DB_PATH']).parent/'identity.json',Path(selected['DB_PATH']).parent.parent/'identity.json'])
  except OSError as e:proc['readLimit']=type(e).__name__
  processes.append(proc)
# Relevant non-systemd processes: CWD or executable/argv path refers to scope.
knownpids={p['pid']for p in processes}
for entry in Path('/proc').iterdir():
 if not entry.name.isdigit()or int(entry.name)in knownpids:continue
 try:
  cwd=os.readlink(entry/'cwd');args=(entry/'cmdline').read_bytes().split(b'\0');exe=os.readlink(entry/'exe')
  paths=[a.decode(errors='replace')for a in args if a.startswith(b'/')and b'talevyr'in a.lower()and re.fullmatch(rb'/[A-Za-z0-9_./-]+',a)]
  if 'talevyr'in cwd.lower()or paths:
   processes.append({'pid':int(entry.name),'cwd':cwd,'exe':exe,'interpreterOrExecutable':args[0].decode(errors='replace')if args else None,'knownPaths':paths,'unit':'processus hors MainPID a verifier','moduleOrigin':'non attestee sauf attestation explicite','commandArgumentsNotExported':True})
 except (OSError,PermissionError):pass
listen=text(cmd(['ss','-ltnpH']))
for proc in processes:
 proc['listeningTcp']=[]
 for line in listen.splitlines():
  if 'pid='+str(proc['pid'])+','in line:proc['listeningTcp'].append(line.split()[3])
 try:proc['startedObserved']=text(cmd(['ps','-p',str(proc['pid']),'-o','lstart=']))
 except Exception:pass
 try:
  a=Path('/proc',str(proc['pid']),'cmdline').read_bytes().split(b'\0');proc['applicationTarget']=next((v.decode()for v in a if re.fullmatch(rb'[A-Za-z_][A-Za-z0-9_.]*:[A-Za-z_][A-Za-z0-9_]*',v)),None)
  if 'pathsFromLivingProcess' not in proc:
   env=dict(v.split(b'=',1)for v in Path('/proc',str(proc['pid']),'environ').read_bytes().split(b'\0')if b'='in v)
   proc['pathsFromLivingProcess']={k:env[k.encode()].decode(errors='replace')for k in PATHVARS if k.encode()in env and env[k.encode()].startswith(b'/')}
  proc['openPersistentFiles']=[]
  for fd in Path('/proc',str(proc['pid']),'fd').iterdir():
   try:value=os.readlink(fd)
   except OSError:continue
   if value.startswith(('/opt/','/var/lib/','/tmp/'))and any(value.endswith(t)for t in ['.db','.sqlite','.sqlite3','-wal','-shm']):proc['openPersistentFiles'].append(value)
 except OSError:pass
# Docker: only explicit Talevyr labels/names; never dump environment/commands.
containers=[];ids=text(cmd(['docker','ps','-aq'])).splitlines()
if ids:
 result=cmd(['docker','inspect',*ids]);allcontainers=json.loads(result.stdout or b'[]')
 for x in allcontainers:
  name=x.get('Name','').lstrip('/');labels=x.get('Config',{}).get('Labels')or{}
  if'talevyr'not in name.casefold()and not any('talevyr'in k.lower()for k in labels):continue
  mounts=[{k:m.get(k)for k in ['Type','Source','Destination','RW','Name']}for m in x.get('Mounts',[])]
  env=dict(v.split('=',1)for v in x['Config'].get('Env',[])if'='in v)
  rec={'name':name,'id':x['Id'],'image':x['Image'],'configuredImage':x['Config']['Image'],'running':x['State']['Running'],'pid':x['State']['Pid'],'startedAt':x['State']['StartedAt'],'restartCount':x['RestartCount'],'oomKilled':x['State'].get('OOMKilled'),'mounts':mounts,'networkMode':x['HostConfig']['NetworkMode'],'readOnlyRootfs':x['HostConfig']['ReadonlyRootfs'],'memoryBytes':x['HostConfig'].get('Memory'),'workdir':x['Config'].get('WorkingDir'),'portBindings':x['HostConfig'].get('PortBindings'),'profile':env.get('TALEVYR_SERVER_PROFILE'),'declaredSha':env.get('TALEVYR_APP_SHA'),'providerSocketConfigured':bool(env.get('TALEVYR_PROVIDER_SOCKET'))}
  containers.append(rec)
  for m in mounts:
   src=m.get('Source')
   if src and src.startswith(('/opt/','/var/lib/','/var/backups/')):
    discovered.add(src)
    if m.get('Destination')=='/data':identity_sources.append(Path(src)/'identity.json')
# Only identity attestations: allowlist fields, no business state.
for p in sorted(set(identity_sources)):
 if not p.is_file():continue
 try:x=json.loads(p.read_text())
 except (OSError,ValueError):continue
 safe={k:x[k]for k in ['sha','application_sha','tree','pid','space','profile','engine','engineSha256','module','moduleSha256','modules','controlledTransport','syntheticSpace','simulation','release_path','python','module_origins','data_paths']if k in x};safe['path']=str(p)
 # Hash ONLY attested application modules, never arbitrary files from data.
 checked={}
 for module,digest in (x.get('modules')or{}).items():
  q=Path(module)
  if q.suffix in ['.py','.js']and str(q).startswith('/opt/')and q.exists():checked[module]=sha(q)==digest
 if x.get('engine') and Path(x['engine']).is_file()and str(x['engine']).startswith('/opt/'):
  checked[x['engine']]=sha(Path(x['engine']))==x.get('engineSha256')
 for item in (x.get('module_origins')or{}).values():
  q=Path(item.get('path',''))
  if str(q).startswith('/opt/')and q.suffix=='.py'and q.exists():checked[str(q)]=sha(q)==item.get('sha256')
 safe['observedModuleHashesMatch']=checked
 associated=[c for c in containers if any(m.get('Destination')=='/data' and str(p.parent)==m.get('Source')for m in c['mounts'])]
 if associated:
  c=associated[0];safe['container']=c['name'];safe['hostPid']=c['pid'];safe['pidExists']=bool(c['running']and x.get('pid')==1);safe['pidScope']='container namespace; hostPID comes from Docker state'
  enginePath=str(x.get('engine',''))
  if c['running']and enginePath.startswith('/app/')and enginePath.endswith('.py'):
   q=Path('/proc',str(c['pid']),'root',enginePath.lstrip('/'))
   safe['processRootEngineHashMatches']=q.is_file()and sha(q)==x.get('engineSha256')
 else:
  safe['pidExists']=Path('/proc',str(x.get('pid',-1))).exists();safe['pidScope']='host'
 safe['livePidMatched']=(any(proc['pid']==x.get('pid')for proc in processes)if not associated else bool(associated[0]['running']and x.get('pid')==1))
 identities.append(safe)
# Metadata Git discovers external worktrees; no metadata-only enumeration shortcut.
wts=[]
for block in text(git('worktree','list','--porcelain')).split('\n\n'):
 d={}
 for line in block.splitlines():
  k,_,v=line.partition(' ');d[k]=v
 if'worktree'in d:wts.append(d);discovered.add(d['worktree'])
# Deployment procedures expose related persistent roots; extract paths only.
procedures=[BASE/'deploy/server/README.md',BASE/'deploy/vps/RUNBOOK.md',BASE/'deploy/beta/README.md',BASE/'deploy/beta/backup.py',BASE/'deploy/beta/install.py',BASE/'docs/LOT17_QUALITE_CONTINUITE.md']
procedures.extend(Path('/opt/talevyr-operations').glob('*/RUNBOOK.md'))
procedure_paths=[]
for p in procedures:
 if not p.is_file():continue
 content=p.read_text(errors='replace')
 paths=sorted(set(re.findall(r'/(?:opt|var/lib|var/backups|etc)/[A-Za-z0-9_./-]+',content)))
 procedure_paths.append({'source':str(p),'paths':paths})
 for s in paths:
  q=Path(s)
  if q.exists():discovered.add(s if q.is_dir()else str(q.parent))
# Known related data/backup parents, only if actually found by above roots.
# Climb to bounded Talevyr installation root under var/lib/backups for explanation.
external=set()
for val in discovered:
 q=Path(val)
 if str(q).startswith('/var/lib/'):
  parts=q.parts
  if len(parts)>=4 and'talevyr'in parts[3].lower():external.add(str(Path(*parts[:4])))
 elif str(q).startswith('/var/backups/'):
  parts=q.parts
  if len(parts)>=4 and'talevyr'in parts[3].lower():external.add(str(Path(*parts[:4])))
 elif str(q).startswith('/tmp/')and'talevyr'in str(q).lower():external.add(str(q))
 elif str(q).startswith('/etc/')and len(q.parts)>2 and'talevyr'in q.parts[2].lower():external.add(str(Path(*q.parts[:3])))
# Explicit path references outside /opt may contain restoration sets nested in roots.
external|={v for v in discovered if v.startswith('/var/backups/talevyr')}
# Start per-location rows; nested installed release/stage/tool root kept separate.
ROOTS=list(TOP)
for parent in ['talevyr-beta-releases','talevyr-operations','talevyr-recipes','talevyr-releases','talevyr-worktrees']:
 p=Path('/opt')/parent
 if p.exists():ROOTS.extend(q for q in p.iterdir()if q.is_dir()or q.is_symlink())
ROOTS.extend(Path(p)for p in sorted(external)if Path(p).exists())
# Add app and venv as distinct children for qualified server releases.
for p in Path('/opt/talevyr-releases').glob('*/app'):ROOTS.append(p)
for p in Path('/opt/talevyr-releases').glob('*/venv'):ROOTS.append(p)
for p in list(ROOTS):
 if str(p).startswith('/var/lib/'):
  if (p/'branch_demo/engine.py').is_file():pass
  ROOTS.extend(q.parent.parent for pattern in ['*/branch_demo/engine.py','*/*/branch_demo/engine.py']for q in p.glob(pattern))
ROOTS=list(dict.fromkeys(ROOTS));rows=[]
for root in ROOTS:
 row={'path':str(root),'physicalType':'symlink'if root.is_symlink()else'directory'if root.is_dir()else'file','size':sizes(root),'git':git_info(root)}
 if row['git']:row['nature']=[row['git']['type']]
 elif(root/'pyvenv.cfg').is_file():row['nature']=['environnement Python']
 elif str(root).startswith('/var/backups/'):row['nature']=['sauvegardes protegees']
 elif str(root).startswith('/var/lib/'):row['nature']=['donnees/stage/preuves; contenu metier non parcouru']
 else:row['nature']=['copie sans Git ou conteneur de copies : classification manuelle']
 candidate=None
 if root.parent.name=='talevyr-beta-releases'and re.fullmatch('[a-f0-9]{40}',root.name):candidate=root.name
 elif root.parent.name=='talevyr-recipes':
  rr=git('rev-parse','--verify',root.name.split('-')[0]+'^{commit}');candidate=text(rr)if rr.returncode==0 else None
 elif root.name=='app'and(root.parent/'manifest.json').exists():
  m=json.loads((root.parent/'manifest.json').read_text());candidate=m.get('application_sha')
 elif root.name=='beta13-1-final':candidate='e97c110f73c3dc888f675ca23db589563c4278de'
 if root==Path('/var/lib/talevyr-lot14')and(root/'release-manifest.json').is_file():candidate=json.loads((root/'release-manifest.json').read_text()).get('sha')
 if str(root)=='/var/lib/talevyr-lot15/movement/baseline-source':candidate='f638249f6e20642bc7cde1107bbd9bc89078196d'
 if str(root)=='/var/lib/talevyr-lot16/baseline-source':candidate='8d5dcb7f92f28285fbb6e1fa33e6791dc1722a62'
 if str(root)=='/var/lib/talevyr-lot17/fallback-baseline-source':candidate='f9a8f2c7b26d546349ba1221e23a98efb4fdcae1'
 if candidate:
  row['claimedReference']=candidate;row['physicalComparison']=compare(root,candidate);row['nature']=['release/copie sans Git comparee physiquement']
 uses=[]
 for unit in units:
  vals=[unit.get('WorkingDirectory',''),*unit.get('Launch',{}).get('knownPaths',[]),*unit.get('EnvironmentFilePaths',[])]
  if any(v==str(root)or v.startswith(str(root)+'/')for v in vals):uses.append({'type':'systemd','name':unit['unit'],'active':unit['ActiveState'],'pid':unit.get('MainPID')})
 for proc in processes:
  if proc.get('cwd')==str(root)or str(proc.get('cwd','')).startswith(str(root)+'/')or str(proc.get('interpreterOrExecutable','')).startswith(str(root)+'/'):uses.append({'type':'process','pid':proc['pid'],'unit':proc.get('unit')})
 for x in containers:
  if any(m.get('Source')==str(root)or str(m.get('Source','')).startswith(str(root)+'/')for m in x['mounts']):uses.append({'type':'docker-mount','container':x['name'],'running':x['running']})
 row['observedUsage']=uses;rows.append(row)
# Venv provenance via filesystem only, no interpreter import/execution.
venvs=[]
for row in rows:
 root=Path(row['path'])
 candidates=[root]if(root/'pyvenv.cfg').is_file()else [root/'.venv',root/'venv']
 for v in candidates:
  if not(v/'pyvenv.cfg').is_file()or any(r['path']==str(v)for r in venvs):continue
  config=dict(line.split(' = ',1)for line in (v/'pyvenv.cfg').read_text().splitlines()if' = 'in line)
  rec={'path':str(v),'config':{k:config[k]for k in ['home','version','executable','include-system-site-packages']if k in config},'pythonLink':str((v/'bin/python').resolve(strict=False)),'editableOrPathEntries':[],'installedDistributions':0}
  for site in v.glob('lib/python*/site-packages'):
   rec['installedDistributions']+=len(list(site.glob('*.dist-info')))
   for d in site.glob('*.dist-info/direct_url.json'):
    try:obj=json.loads(d.read_text());url=obj.get('url','');editable=obj.get('dir_info',{}).get('editable',False)
    except (ValueError,OSError):continue
    if editable or url.startswith('file:///opt/'):
     rec['editableOrPathEntries'].append({'metadata':str(d),'editable':editable,'localPath':url.removeprefix('file://')if url.startswith('file://')else'URL non locale non exportee'})
   for q in list(site.glob('*.pth'))+list(site.glob('*.egg-link')):
    lines=q.read_text(errors='replace').splitlines();paths=[line for line in lines if line.startswith('/')and re.fullmatch(r'/[A-Za-z0-9_./-]+',line)]
    rec['editableOrPathEntries'].append({'metadata':str(q),'localPaths':paths,'executablePythonLinesPresent':any(line.startswith(('import ','import\t'))for line in lines)})
   for q in site.glob('__editable__*finder.py'):
    try:node=ast.parse(q.read_text());found=[]
    except Exception:continue
    for stmt in node.body:
     if isinstance(stmt,(ast.Assign,ast.AnnAssign)):
      try:value=ast.literal_eval(stmt.value)
      except Exception:continue
      if isinstance(value,dict):found.extend(x for x in value.values()if isinstance(x,str)and x.startswith('/opt/'))
    if found:rec['editableOrPathEntries'].append({'metadata':str(q),'localPaths':found,'executed':False})
  venvs.append(rec)
# Docker storage rows from safe accounting, layer sizes not added to filesystem.
images=[];imageids=sorted({x['image']for x in containers})
for ident in imageids:
 x=json.loads(cmd(['docker','image','inspect',ident]).stdout)[0];images.append({'id':x['Id'],'sizeBytesApparent':x.get('Size'),'tags':x.get('RepoTags'),'layers':x.get('RootFS',{}).get('Layers',[]),'containersUsing':[c['name']for c in containers if c['image']==ident]})
df=cmd(['docker','system','df','--format','{{json .}}']);dockerSummary=[]
for line in df.stdout.decode(errors='replace').splitlines():
 try:obj=json.loads(line)
 except ValueError:continue
 dockerSummary.append({k:obj.get(k)for k in ['Type','TotalCount','Active','Size','Reclaimable']})
# Check end state/changes without locks or rewriting their index.
for row in rows:
 root=Path(row['path']);before=metadata_by_root.get(str(root),{});changes=[]
 for name,meta in before.items():
  try:s=(root/name).lstat();now=(s.st_size,s.st_mtime_ns,s.st_ino,s.st_dev,s.st_blocks*512,s.st_mode)
  except OSError:changes.append(name);continue
  if now!=meta:changes.append(name)
 row['changedDuringInventory']={'knownFilesChanged':len(changes),'categories':dict(collections.Counter(category(n)for n in changes)),'applicationPaths':safe_names([n for n in changes if is_app(n)]),'notice':'observations bornees; no stability/abandon inferred from absent process'}
# Protected detail lists are metadata only; no business state or raw environment.
fd=PRIV/'git-path-lists.json';fd.write_text(json.dumps(full_private,ensure_ascii=False,indent=2));fd.chmod(0o600)
global_scope_inodes={key:v for key,v in all_inodes.items()if any(p=='/opt' or p.startswith('/opt/')for p in v['paths'])}
manifest={'schema':1,'startedUtc':START,'finishedUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reference':{'main':REF,'freshness':'origin/main fetched once by integrator on2026-11-17 before worktree creation; no other clone fetched','commonGitDirectory':str((REPO/'.git').resolve())},'initialPhysicalSnapshot':json.loads((PRIV/'initial-physical.json').read_text()),'topLevelPaths':sorted(str(p)for p in TOP),'locations':rows,'units':units,'processes':processes,'containers':containers,'attestations':identities,'pythonEnvironments':venvs,'gitWorktrees':wts,'procedureReferences':procedure_paths,'discoveredExternalLocations':sorted(external),'storage':{'uniqueOptAllocatedBytes':sum(v['allocated']for v in global_scope_inodes.values()),'uniqueOptLogicalBytes':sum(v['logical']for v in global_scope_inodes.values()),'hardlinkedInodesAcrossListedPaths':sum(len(v['paths'])>1 for v in global_scope_inodes.values()),'method':'lstat across discovered /opt roots, device+inode globaldedup; nested roots and links not summed; logical != allocated != recoverable','dockerGlobalAccounting':dockerSummary,'dockerImages':images,'dockerNotice':'Apparent image sizes overlap shared layers; never added to /opt or called recoverable'},'errors':errors,'security':{'appImported':False,'providerCalls':0,'processInjected':False,'serviceChanged':False,'cleanupPerformed':False,'secretOrDatabaseContentsExported':False,'sensitiveFilesHashedForManifest':False,'gitFetchByCollector':False},'limitations':['Runtime provenance only attested when livingPID matches a startup record plus immutable modulefiles; CWD/HEAD alone insufficient.','No logical business comparison of live SQLite main files: WAL/activity intentionally not ignored.','File-size/mtime checks detect observed changes only, not all in-flight/new writes.','No complete semantic audit of historical code; patch-equivalence is not functional equivalence.']}
previous=OUT/'manifest.json'
if previous.exists():
 history=PRIV/'observations';history.mkdir(exist_ok=True,mode=0o700)
 saved=history/('before-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json');saved.write_bytes(previous.read_bytes());saved.chmod(0o600)
 manifest['previousMetadataPreservedPrivately']=str(saved)
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print(json.dumps({'topLevel':len(TOP),'locations':len(rows),'units':len(units),'processes':len(processes),'containers':len(containers),'pythonEnvironments':len(venvs),'attestations':len(identities),'allocatedOpt':manifest['storage']['uniqueOptAllocatedBytes'],'errors':len(errors)}))
