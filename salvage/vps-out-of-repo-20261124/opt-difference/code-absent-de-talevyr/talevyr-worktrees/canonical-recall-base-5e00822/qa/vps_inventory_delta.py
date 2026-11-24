"""Bounded read-only additions after the initial physical inventory.
Usage: python3 qa/vps_inventory_delta.py staging|published [SEALED_BETA_BACKUP]
Only new release children, the explicitly authorized world recipe, and serving
identity deltas are read. No app import, restart, API call or inference.
"""
import datetime,hashlib,json,os,re,stat,subprocess,sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1];OUT=BASE/'qa/artifacts/vps/inventory-20261117';old=json.loads((OUT/'manifest.json').read_text());phase=sys.argv[1];assert phase in ['staging','published'];now=datetime.datetime.now(datetime.timezone.utc);stamp=now.strftime('%Y%m%dT%H%M%S%fZ');env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}
def run(args):return subprocess.run(args,env=env,capture_output=True,text=True)
def safe(rel):
 x=str(rel).lower();return not(any(v in x for v in ['credential','secret','_play_admin_auth.json','activation','accounts.json'])or x.endswith(('.sqlite','.sqlite3','.db','.key','.pem','.env','-wal','-shm')))
def app(rel):return rel.startswith(('branch_demo/','branch_demo_content/','branch_demo_static/','beta/','api/','core/','client/','templates/','deploy/','scripts/'))or('/'not in rel and Path(rel).suffix in ['.py','.pyw','.sh','.bat','.ps1'])or(rel.startswith('db/')and Path(rel).suffix=='.py')
def size(root):
 totals={'logicalBytes':0,'allocatedBytes':0,'files':0,'symlinks':0,'errors':[]};seen=set();pending=[root];before={}
 while pending:
  p=pending.pop()
  try:s=p.lstat()
  except OSError as e:totals['errors'].append({'path':str(p),'type':type(e).__name__});continue
  key=(s.st_dev,s.st_ino)
  if key not in seen:totals['logicalBytes']+=s.st_size;totals['allocatedBytes']+=s.st_blocks*512;seen.add(key)
  if stat.S_ISDIR(s.st_mode):
   try:pending.extend(p.iterdir())
   except OSError as e:totals['errors'].append({'path':str(p),'type':type(e).__name__})
  else:
   totals['files']+=1;before[str(p)]=(s.st_size,s.st_mtime_ns,s.st_ino)
   if stat.S_ISLNK(s.st_mode):totals['symlinks']+=1
 changes=0
 for name,meta in before.items():
  try:s=Path(name).lstat()
  except OSError:changes+=1;continue
  changes+=(s.st_size,s.st_mtime_ns,s.st_ino)!=meta
 totals['knownFilesChangedDuringRead']=changes;totals['method']='lstat without symlink follow, device/inode dedup per root; parent-child sizes are NOT additive';return totals

def compare(root,ref):
 r=run(['git','-C','/opt/Talevyr','-c','core.fsmonitor=false','ls-tree','-rz',ref]);expected=set();d={'reference':ref,'objectAvailable':r.returncode==0,'same':0,'changed':[],'missing':[],'sensitiveExcluded':0,'modeDifferences':0}
 if r.returncode:return d
 for item in r.stdout.split('\0'):
  if not item:continue
  fields,name=item.split('\t',1);mode,typ,oid=fields.split();expected.add(name)
  if typ!='blob'or not safe(name):d['sensitiveExcluded']+=1;continue
  p=root/name
  try:
   s=p.lstat()
   if mode=='120000':b=os.readlink(p).encode();h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
   else:
    h=hashlib.sha1(b'blob '+str(s.st_size).encode()+b'\0')
    with p.open('rb')as f:
     for b in iter(lambda:f.read(1048576),b''):h.update(b)
    h=h.hexdigest();d['modeDifferences']+=bool(s.st_mode&0o111)!=(mode=='100755')
   if h==oid:d['same']+=1
   else:d['changed'].append(name)
  except FileNotFoundError:d['missing'].append(name)
 actual={str(p.relative_to(root))for p in root.rglob('*')if p.is_file()or p.is_symlink()};extra=actual-expected-{'.release-sha'};d['outsideReferenceCount']=len(extra);d['applicationAdded']=[n for n in sorted(extra)if app(n)and safe(n)and '__pycache__'not in n];d['applicationDifferences']=[n for n in d['changed']+d['missing']if app(n)];d['scope']='Byte comparison of non-sensitive tracked files; outside-reference data/config/archives remain unqualified';return d

def identity(p,pid=None):
 if not p.is_file():return {'path':str(p),'captured':False}
 try:x=json.loads(p.read_text())
 except ValueError:return {'path':str(p),'captured':False,'invalid':True}
 d={k:x[k]for k in ['sha','pid','profile','engine','engineSha256','module','moduleSha256']if k in x};d['path']=str(p);d['moduleMatches']={}
 for name,digest in(x.get('modules')or{}).items():
  q=Path(name)
  if str(q).startswith('/opt/')and q.suffix=='.py'and q.is_file():d['moduleMatches'][name]=hashlib.sha256(q.read_bytes()).hexdigest()==digest
 if pid is not None:d['matchesServingPid']=x.get('pid')==pid
 return d
units=[]
for name in ['talevyr-beta.service','talevyr-beta-provider.service','talevyr-beta-contributions.service','talevyr-world-portal-test.service','talevyr-world-provider-test.service','talevyr-world-contributions-test.service','talevyr-world-caddy-test.service']:
 props=dict(line.split('=',1)for line in run(['systemctl','show',name,'--property=MainPID,User,ActiveState,SubState,WorkingDirectory,FragmentPath,DropInPaths,ExecMainStartTimestamp,IPAddressDeny,RestrictAddressFamilies']).stdout.splitlines()if'='in line)
 props['unit']=name;pid=int(props.get('MainPID')or 0)
 if pid:
  for key in ['cwd','exe']:
   try:props['process'+key.capitalize()]=os.readlink('/proc/'+str(pid)+'/'+key)
   except OSError:props['process'+key.capitalize()]='non accessible'
 units.append(props)
containers=[]
ids=run(['docker','ps','-aq']).stdout.splitlines()
if ids:
 for c in json.loads(run(['docker','inspect',*ids]).stdout):
  mounts=[{k:m.get(k)for k in ['Type','Source','Destination','RW']}for m in c.get('Mounts',[])]
  if not any(str(m.get('Source','')).startswith('/var/lib/talevyr-world-consequences/')for m in mounts):continue
  d={'name':c['Name'].lstrip('/'),'id':c['Id'],'image':c['Image'],'running':c['State']['Running'],'hostPid':c['State']['Pid'],'startedAt':c['State']['StartedAt'],'mounts':mounts,'networkMode':c['HostConfig']['NetworkMode'],'readOnlyRootfs':c['HostConfig']['ReadonlyRootfs'],'memoryBytes':c['HostConfig']['Memory']}
  data=next((Path(m['Source'])for m in mounts if m['Destination']=='/data'),None)
  if data:
   d['startupIdentity']=identity(data/'identity.json');ep=str(d['startupIdentity'].get('engine',''))
   if d['running']and ep.startswith('/app/'):
    q=Path('/proc',str(d['hostPid']),'root',ep.lstrip('/'));d['processRootEngineMatchesStartup']=q.is_file()and hashlib.sha256(q.read_bytes()).hexdigest()==d['startupIdentity'].get('engineSha256')
  containers.append(d)
known={r['path']for r in old['locations']};locations=[]
for p in Path('/opt/talevyr-beta-releases').iterdir():
 if not p.is_dir()or str(p)in known:continue
 d={'path':str(p),'nature':'nouvelle release/copie sansGit, creee par voletB','size':size(p),'usage':'candidat de recette ou candidat qualifie selon preuve B; pas deduit du nom','decision':'donnees ou preuves uniques : preserver','uncertainty':'Les versions intermediaires peuvent contenir un defaut reproduit; ne pas les presenter toutes comme qualifiees.'}
 if re.fullmatch('[a-f0-9]{40}',p.name):d['physicalComparison']=compare(p,p.name)
 else:d['provenance']='non attestee'
 locations.append(d)
data=Path('/var/lib/talevyr-world-consequences')
if data.exists():locations.append({'path':str(data),'nature':'stage/recette et donnees synthetiques voletB; comptes/finances/diagnostics separes','size':size(data),'usage':'unites world + Docker rattaches explicitement; aucun secret ou contenu metier exporte','decision':'actif : conserver','uncertainty':'Donnees de recette actives/changeantes, captures0USDsimulees selon preuveB; aucune inference physique depuis un fichierSQLite seul.'})
# Optional fresh sealed backup requested explicitly by the coordinator. Metadata
# only: no database/auth payload or hash of a secret is read or exported.
if len(sys.argv)>2:
 backup=Path(sys.argv[2]);assert phase=='published' and backup.parent==Path('/var/backups/talevyr/prompt13') and backup.name.startswith('sealed-') and backup.is_dir()
 b={'path':str(backup),'nature':'nouvelle sauvegarde beta privee et restauree pour controle; metadonnees seulement','size':size(backup),'usage':'jeu final pris avant publication B; parent /var/backups/talevyr deja compte, ne pas sommer','decision':'donnees ou preuves uniques : preserver','uncertainty':'Aucune base ni autorisation inspectee ou exportee; integrite seulement selon preuve operationnelle attribuee.'}
 report=Path('/var/lib/talevyr-world-consequences/publication/backup.json')
 if report.is_file():
  try:source=json.loads(report.read_text())
  except ValueError:source={}
  b['operationalProofMetadata']={k:source.get(k)for k in ['backup','status','files','bytes','allSqliteIntegrity','coherence','backupComplete','recoveryRequired']}
  b['operationalProofSource']=str(report)
 locations.append(b)
identities=[]
for root,prefix in [(Path('/var/lib/talevyr-beta'),'talevyr-beta'),(data/'stage/control','talevyr-world')]:
 for role,file in [('portal','identity.json'),('provider','transport/identity.json'),('contributions','contribution-worker-identity.json')]:
  unit=prefix+('-test'if False else'')
  name=('talevyr-beta.service'if role=='portal'else'talevyr-beta-'+role+'.service')if prefix=='talevyr-beta'else'talevyr-world-'+role+'-test.service'
  p=next(u for u in units if u['unit']==name);d=identity(root/file,int(p.get('MainPID')or 0));d['unit']=name;d['active']=p.get('ActiveState');identities.append(d)
top=[e.path for e in os.scandir('/opt')if'talevyr'in e.name.casefold()]
result={'phase':phase,'utc':now.isoformat(),'initialManifestUtc':old['finishedUtc'],'topLevelNow':sorted(top),'newTopLevelEntries':sorted(set(top)-set(old['topLevelPaths'])),'newLocations':locations,'countInitialLocations':len(old['locations']),'countNewDetailedLocations':len(locations),'units':units,'newRecipeContainers':containers,'identities':identities,'writesByInventory':'Only this expurgated metadata file; creation/start/update of these services and releases belongs to the explicitly authorized product voletB.','oldObservationsPreserved':True,'oldBusinessOrSecretContentsRead':False,'appsImported':False,'providerCallsByInventory':0,'cleanupPerformed':False,'referenceFreshness':'Fixed initial main89c63f5 plus local Git object of each newly discovered release; no fetch by this tool.'}
p=OUT/('delta-'+phase+'-'+stamp+'.json');p.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({'path':str(p),'newRoots':[d['path']for d in locations],'worldContainers':len(containers),'betaSha':next((d.get('sha')for d in identities if d['unit']=='talevyr-beta.service'),None),'newOptRootEntries':result['newTopLevelEntries']}))
