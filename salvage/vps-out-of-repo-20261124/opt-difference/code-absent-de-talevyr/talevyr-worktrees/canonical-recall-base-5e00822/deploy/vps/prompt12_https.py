"""Install/remove only the dedicated recipe block; preserve unrelated Caddy hosts.
Use as root: python deploy/vps/prompt12_https.py install|remove|check
An occupied hostname with a different block is a hard conflict, never overwritten.
"""
import sys,subprocess,shutil,os
from pathlib import Path
from datetime import datetime,timezone
os.umask(0o077)
path=Path('/etc/caddy/Caddyfile');block=Path(__file__).with_name('talevyr-recette.caddy').read_text();text=path.read_text();mode=sys.argv[1]
assert mode in ('install','remove','check')
if mode=='check':
    assert block in text,'Expected exact dedicated block not found'
    subprocess.run(['caddy','validate','--config',str(path)],check=True);sys.exit()
if mode=='install':
    if block in text:sys.exit('Already installed; no reload')
    assert 'talevyr-recette.intelmusic.tech {' not in text,'Hostname already occupied by another configuration'
    subprocess.run([sys.executable,str(Path(__file__).resolve().parents[2]/'qa/prompt12_local_check.py')],check=True)
    updated=text+block
else:
    assert text.count(block)==1,'Dedicated block changed; inspect before removal'
    updated=text.replace(block,'',1)
backup=Path('/var/backups/talevyr/prompt12-https')/('Caddyfile.'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,backup)
path.write_text(updated)
result=subprocess.run(['caddy','validate','--config',str(path)])
if result.returncode:
    path.write_text(text);sys.exit('Invalid candidate; previous file restored without reload')
subprocess.run(['systemctl','reload','caddy'],check=True)
print('Dedicated recipe route '+mode+' complete; backup '+str(backup))
