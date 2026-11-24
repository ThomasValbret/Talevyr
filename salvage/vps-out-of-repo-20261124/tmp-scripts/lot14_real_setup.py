import os,json,secrets,uuid
from pathlib import Path
root=Path('/var/lib/talevyr-lot14');root.chmod(0o751)
stage=root/'real';stage.mkdir(exist_ok=True);stage.chmod(0o751)
control=stage/'control';spaces=stage/'spaces'
for p,mode,uid,gid in [(control,0o700,10001,979),(spaces,0o751,0,0),(control/'transport',0o750,10001,10001)]:
 p.mkdir(exist_ok=True);os.chown(p,uid,gid);p.chmod(mode)
os.environ.update(TALEVYR_BETA_ROOT=str(control),TALEVYR_BETA_SPACES=str(spaces))
from beta import store as s
s.init()
with s.db() as c:
 old=c.execute("SELECT id FROM users WHERE name='qa14real_admin'").fetchone()
 if not old:
  uid=str(uuid.uuid4());pw=secrets.token_urlsafe(32)
  c.execute("INSERT INTO users(id,name,pwh,status,level,super,synthetic) VALUES (?,?,?,'active','manager',1,1)",(uid,'qa14real_admin',s.password(pw)))
  (control/'owner-id').write_text(uid)
  q=control/'qa-accounts.json';q.write_text(json.dumps({'a':{'id':uid,'name':'qa14real_admin','password':pw}}));q.chmod(0o600)
for p in [control/'control.sqlite',control/'owner-id']:os.chown(p,10001,979);p.chmod(0o600)
sha='59c3f03d693f035502fb71c3c451b038686b7429';image=Path('/var/lib/talevyr-lot14/image-qualified.txt').read_text().strip()
(stage/'image.json').write_text(json.dumps({'sha':sha,'image':image}));(stage/'image.json').chmod(0o600)
for unit,app,listen in [('talevyr-lot14-real-portal','beta.app:app','--host 127.0.0.1 --port 18135'),('talevyr-lot14-real-provider','beta.provider_transport:app','--uds '+str(control/'transport/provider.sock'))]:
 text=f'''[Unit]\nDescription=Isolated Talevyr lot14 qualification\n[Service]\nUser=talevyr-beta\nGroup=talevyr-beta-runtime\nSupplementaryGroups=talevyr-beta\nWorkingDirectory=/opt/talevyr-beta-releases/{sha}\nEnvironment=TALEVYR_APP_SHA={sha}\nEnvironment=TALEVYR_BETA_ROOT={control}\nEnvironment=TALEVYR_BETA_SPACES={spaces}\nEnvironment=TALEVYR_BETA_URL=http://127.0.0.1:18135\nEnvironment=TALEVYR_LOT14_SIMULATION=0\nExecStart=/opt/talevyr-beta-env/bin/python -m uvicorn {app} {listen} --workers 1 --no-access-log --no-proxy-headers\nUMask=0007\nNoNewPrivileges=yes\n'''
 Path('/etc/systemd/system/'+unit+'.service').write_text(text)
print(json.dumps({'stage':str(stage),'sha':sha,'syntheticOnly':True}))
