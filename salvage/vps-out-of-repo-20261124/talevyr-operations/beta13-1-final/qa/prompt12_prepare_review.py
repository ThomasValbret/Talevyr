"""One-off reproducible recipe snapshot + frozen source, no production access.
python qa/prompt12_prepare_review.py APPLICATION_SHA
Refuses an existing destination; never overwrites the historical Prompt11 instance.
"""
import hashlib,json,os,shutil,sqlite3,subprocess,sys,tarfile,io
from pathlib import Path
os.umask(0o077)
REPO=Path(__file__).resolve().parents[1];SOURCE=Path('/var/lib/talevyr-prompt11');REVIEW=SOURCE/'prompt12-review';BACKUP=Path('/var/backups/talevyr/prompt12-recipe-before-update')
sha=subprocess.check_output(['git','-C',str(REPO),'rev-parse',sys.argv[1]+'^{commit}'],text=True).strip();ARTIFACT=Path('/opt/talevyr-recipes')/(sha[:7]+'-prompt12')
assert not REVIEW.exists() and not BACKUP.exists() and not ARTIFACT.exists(),'Existing preparation preserved; inspect it instead of overwriting'
assert 'TALEVYR_INFERENCE_PAUSED=1' in (SOURCE/'instance.env').read_text()
with sqlite3.connect('file:'+str(SOURCE/'db/campaign.sqlite')+'?mode=ro',uri=True) as db:assert db.execute("SELECT count(*) FROM sessions WHERE coalesce(active_command_id,'')!=''").fetchone()[0]==0,'Recipe command still running'
with sqlite3.connect('file:'+str(SOURCE/'regie.sqlite')+'?mode=ro',uri=True) as db:assert db.execute("SELECT count(*) FROM attempts WHERE status='reserved'").fetchone()[0]==0,'Inference outcome not settled'
BACKUP.mkdir(parents=True,mode=0o700);REVIEW.mkdir(mode=0o700);manifest={}
for name in ['db/campaign.sqlite','regie.sqlite']:
    dest=BACKUP/name;dest.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect('file:'+str(SOURCE/name)+'?mode=ro',uri=True) as src,sqlite3.connect(str(dest)) as dst:
        src.backup(dst);assert dst.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    target=REVIEW/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dest,target)
# Authentication is a persistent sidecar, not a SQLite table. Never bootstrap a copied instance.
for source in (SOURCE/'db').glob('*.json'):
    dest=BACKUP/'db'/source.name;shutil.copy2(source,dest);shutil.copy2(dest,REVIEW/'db'/source.name)
assert (REVIEW/'db/_play_admin_auth.json').exists(), 'Missing existing administration; do not publish'
for name in ['host-config','library','registry','cost-outbox']:
    if (SOURCE/name).exists():shutil.copytree(SOURCE/name,BACKUP/name);shutil.copytree(BACKUP/name,REVIEW/name)
for name in ['context.json','admin-password','manager-code','instance.env','chiasme-result.json']:
    if (SOURCE/name).exists():shutil.copy2(SOURCE/name,BACKUP/name);shutil.copy2(BACKUP/name,REVIEW/name)
for f in BACKUP.rglob('*'):
    if f.is_file():manifest[str(f.relative_to(BACKUP))]={'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
(BACKUP/'manifest.json').write_text(json.dumps({'files':manifest,'consistency':'SQLite online backup per database; inference paused and no active recipe command; no claim of a global transaction across databases.'},indent=2))
archive=subprocess.check_output(['git','-C',str(REPO),'archive',sha]);ARTIFACT.mkdir(parents=True)
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:tar.extractall(ARTIFACT,filter='data')
paths=['main.py','branch_demo','branch_demo_static','qa/prompt11_server.py'];files=subprocess.check_output(['git','-C',str(REPO),'ls-tree','-r','--name-only',sha,'--',*paths],text=True).splitlines();hashes={}
for name in files:
    expected=subprocess.check_output(['git','-C',str(REPO),'show',sha+':'+name]);actual=(ARTIFACT/name).read_bytes();assert expected==actual;hashes[name]=hashlib.sha256(actual).hexdigest()
(REVIEW/'source-manifest.json').write_text(json.dumps({'sha':sha,'root':str(ARTIFACT),'files':hashes}))
lines=[]
for line in (REVIEW/'instance.env').read_text().splitlines():
    if '=' not in line:lines.append(line);continue
    key,value=line.split('=',1)
    if value.startswith(str(SOURCE)):value=str(REVIEW)+value[len(str(SOURCE)):]
    if key=='TALEVYR_APP_SHA':value=sha
    if key=='TALEVYR_REGIE_RUN':value='prompt12-review-20261116'
    if key=='TALEVYR_INFERENCE_PAUSED':value='1'
    lines.append(key+'='+value)
(REVIEW/'instance.env').write_text('\n'.join(lines)+'\n')
shutil.copy2('/var/lib/talevyr-prompt12/reference-before.json',REVIEW/'reference-before.json')
(REVIEW/'preparation.json').write_text(json.dumps({'sha':sha,'artifact':str(ARTIFACT),'review':str(REVIEW),'backup':str(BACKUP),'backup_manifest_sha256':hashlib.sha256((BACKUP/'manifest.json').read_bytes()).hexdigest()},indent=2))
print('Protected snapshot restored, integrity OK; frozen recipe artifact '+str(ARTIFACT))
