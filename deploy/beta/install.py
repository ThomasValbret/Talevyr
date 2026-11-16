"""Root-only beta release installer. Never touches historical production or its data.
Usage: python deploy/beta/install.py SHA sha256:IMAGE [--publish]
Build only from git archive SHA at /opt/talevyr-beta-releases/SHA beforehand.
"""
import json,os,re,shutil,subprocess,sys,time
from pathlib import Path
assert os.geteuid()==0
sha,image=sys.argv[1:3];assert re.fullmatch('[a-f0-9]{40}',sha);assert re.fullmatch('sha256:[a-f0-9]{64}',image)
release=Path('/opt/talevyr-beta-releases')/sha;assert (release/'.release-sha').read_text().strip()==sha
embedded=subprocess.check_output(['docker','run','--rm','--network','none','--read-only','--entrypoint','cat',image,'/app/.release-sha'],text=True).strip();assert embedded==sha
backup=Path('/var/backups/talevyr/prompt13')/time.strftime('update-%Y%m%dT%H%M%SZ',time.gmtime());backup.mkdir(parents=True,mode=0o700)
for p in [Path('/etc/talevyr-beta/approved-image.json'),Path('/var/lib/talevyr-beta/release.env'),Path('/etc/systemd/system/talevyr-beta.service'),Path('/etc/systemd/system/talevyr-beta-controller.service')]:
    if p.exists():shutil.copy2(p,backup/p.name)
Path('/etc/talevyr-beta/approved-image.json').write_text(json.dumps({'sha':sha,'image':image}))
Path('/var/lib/talevyr-beta/release.env').write_text('TALEVYR_APP_SHA='+sha+'\n')
for name in ['talevyr-beta.service','talevyr-beta-controller.service','talevyr-beta-controller.timer']:
    Path('/etc/systemd/system',name).write_text((release/'deploy/beta'/name).read_text().replace('@RELEASE@',str(release)))
subprocess.run(['systemctl','daemon-reload'],check=True);subprocess.run(['systemctl','restart','talevyr-beta.service'],check=True)
# Explicit replacement preserves all persistent volumes. No old unlabelled containers touched.
sys.path.insert(0,str(release))
from beta import store as s
assert s.configured(),'Owner configuration unavailable: installation stopped'
with s.db() as c:ids=[r[0] for r in c.execute('SELECT id FROM spaces')]
for ident in ids:subprocess.run([sys.executable,'-m','beta.controller',ident,'--replace'],cwd=release,check=True)
subprocess.run([sys.executable,'-m','beta.preflight'],cwd=release,check=True)
subprocess.run(['systemctl','enable','--now','talevyr-beta.service','talevyr-beta-controller.timer'],check=True)
if '--publish' in sys.argv:
    cfg=Path('/etc/caddy/Caddyfile');old=cfg.read_text();shutil.copy2(cfg,backup/'Caddyfile')
    if '\ntalevyr.intelmusic.tech {' not in old:
        staged=Path('/etc/caddy/Caddyfile.beta-staged');staged.write_text(old+'\n'+(release/'deploy/beta/Caddyfile.fragment').read_text())
        subprocess.run(['caddy','validate','--config',str(staged),'--adapter','caddyfile'],check=True)
        cfg.write_text(staged.read_text())
        try:subprocess.run(['systemctl','reload','caddy'],check=True)
        except BaseException:cfg.write_text(old);subprocess.run(['systemctl','reload','caddy'],check=True);raise
print('Beta release installed; data preserved. Previous launch files:',backup)
