import os,json,subprocess,secrets,uuid
from pathlib import Path
candidate=json.loads(Path('/var/lib/talevyr-beta-13-1/candidate.json').read_text());parent=Path('/var/lib/talevyr-beta-13-1');os.chown(parent,0,10001);parent.chmod(0o750)
base=parent/'stage';base.mkdir(mode=0o750);os.chown(base,0,10001)
control=base/'control';control.mkdir(mode=0o700);os.chown(control,10001,10001)
spaces=base/'spaces';spaces.mkdir(mode=0o755)
policy=base/'approved-image.json';policy.write_text(json.dumps(candidate));policy.chmod(0o600)
os.environ['TALEVYR_BETA_ROOT']=str(control)
import sys
sys.path.insert(0,candidate['release']);from beta import store as s
s.init();uid=s.uid();pw=secrets.token_urlsafe(30)
with s.db() as c:
 c.execute("INSERT INTO users(id,name,pwh,status,level,super,synthetic) VALUES (?,?,?,'active','manager',1,1)",(uid,'qa131_admin',s.password(pw)));s.event(c,uid,'synthetic_local_owner_provisioned')
(control/'owner-id').write_text(uid);os.chown(control/'owner-id',10001,10001);(control/'owner-id').chmod(0o600);os.chown(control/'control.sqlite',10001,10001);(control/'control.sqlite').chmod(0o600)
(control/'qa-accounts.json').write_text(json.dumps({'a':{'id':uid,'name':'qa131_admin','password':pw}}));(control/'qa-accounts.json').chmod(0o600)
unit=f'''[Unit]
Description=Isolated Talevyr13.1 qualification (synthetic only)
[Service]
User=talevyr-beta
Group=talevyr-beta
SupplementaryGroups=talevyr-beta-runtime
WorkingDirectory={candidate['release']}
Environment=TALEVYR_BETA_ROOT={control}
Environment=TALEVYR_BETA_SPACES={spaces}
Environment=TALEVYR_BETA_URL=https://stage.talevyr.invalid
Environment=TALEVYR_APP_SHA={candidate['sha']}
ExecStart=/opt/talevyr-beta-env/bin/python -m uvicorn beta.app:app --host 127.0.0.1 --port 18131 --workers 1 --no-access-log
UMask=0077
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths={control}
ReadOnlyPaths={spaces}
InaccessiblePaths=/var/run/docker.sock /var/lib/talevyr-beta /var/lib/talevyr-beta-spaces /var/lib/talevyr/production-v2
'''
Path('/etc/systemd/system/talevyr-beta-13-1-test.service').write_text(unit);subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','start','talevyr-beta-13-1-test.service'],check=True)
print(json.dumps({'isolatedTestPortal':18131,'sha':candidate['sha'],'personalQuentinTouched':False}))
