"""Quiescent backup of ONLY beta control plane and labelled beta spaces.
Root CLI, no production import, no secret output. Own services are resumed in finally.
"""
import datetime,fcntl,hashlib,json,os,shutil,sqlite3,subprocess,time,uuid
from pathlib import Path
assert os.geteuid()==0
os.umask(0o077);root=Path('/var/lib/talevyr-beta');spaces=Path('/var/lib/talevyr-beta-spaces')
lock=(root/'controller.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
with sqlite3.connect(root/'control.sqlite') as c:ids=[r[0] for r in c.execute('SELECT id FROM spaces')]
for ident in ids:uuid.UUID(ident)
run=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');backup=Path('/var/backups/talevyr/prompt13')/('sealed-'+run);backup.mkdir(mode=0o700)
restore=Path('/var/lib/talevyr-beta-restore-check')/run;restore.mkdir(parents=True,mode=0o700)
started=time.monotonic();stopped=[];services_stopped=False
try:
    subprocess.run(['systemctl','stop','talevyr-beta-controller.timer','talevyr-beta-controller.service','talevyr-beta.service'],check=True);services_stopped=True
    for ident in ids:
        name='talevyr-beta-'+ident;info=json.loads(subprocess.check_output(['docker','inspect',name],text=True))[0]
        assert info['Config']['Labels'].get('talevyr.beta.space')==ident
        if info['State']['Running']:
            subprocess.run(['docker','stop','--time','20',name],check=True,capture_output=True);stopped.append(name)
    def snapshot(source,destination):
        destination.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with sqlite3.connect('file:'+str(source)+'?mode=ro',uri=True) as src,sqlite3.connect(destination) as dst:
            src.backup(dst);assert dst.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        checked=restore/destination.relative_to(backup);checked.parent.mkdir(parents=True,exist_ok=True,mode=0o700);shutil.copy2(destination,checked)
        with sqlite3.connect(checked) as c:assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    snapshot(root/'control.sqlite',backup/'control/control.sqlite')
    for name in ['owner-id','release.env','quentin-activation']:
        p=root/name
        if p.exists():shutil.copy2(p,backup/'control'/name)
    for ident in ids:
        folder=spaces/ident;dest=backup/'spaces'/ident;dest.mkdir(parents=True)
        shutil.copy2(folder/'bridge',dest/'bridge')
        for p in (folder/'data').rglob('*'):
            assert not p.is_symlink(),'Symlink requires review, no host-following copy'
            if not p.is_file():continue
            target=dest/p.relative_to(folder)
            if p.suffix in ['.sqlite','.db']:snapshot(p,target)
            elif any(p.name.endswith(x) for x in ['-wal','-shm','-journal']):continue
            else:target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
    shutil.copy2('/etc/talevyr-beta/approved-image.json',backup/'approved-image.json')
    files=[p for p in backup.rglob('*') if p.is_file()]
    manifest={'createdUtc':run,'scope':'beta only, writers stopped; no historical production','files':[{'path':str(p.relative_to(backup)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
    text=json.dumps(manifest,indent=2);(backup/'manifest.json').write_text(text)
    proof={'backup':str(backup),'restoredIntegrityCheck':str(restore),'files':len(files),'bytes':sum(p.stat().st_size for p in files),'manifestSha256':hashlib.sha256(text.encode()).hexdigest(),'allSqliteIntegrity':'ok','scope':'only new beta','coherence':'beta writers quiesced together','secrets':'private backup, never exported'}
finally:
    for name in stopped:subprocess.run(['docker','start',name],check=True,capture_output=True)
    if services_stopped:
        subprocess.run(['systemctl','start','talevyr-beta.service'],check=True)
    fcntl.flock(lock,fcntl.LOCK_UN)
    if services_stopped:subprocess.run(['systemctl','start','talevyr-beta-controller.timer'],check=True)
proof['stopStartElapsedSeconds']=round(time.monotonic()-started,3)
(root/'qa/backup-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
