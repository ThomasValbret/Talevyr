"""Local beta response sampling during an explicitly authorized publication."""
import datetime,json,os,time
from pathlib import Path
import httpx
os.umask(0o077)
root=Path('/var/lib/talevyr-faithful-intentions/publication')
assert root.is_dir() and root.resolve()==root and not root.is_symlink()
log=root/'availability.jsonl';assert not log.exists(),'Preserve existing measurement'
end=time.monotonic()+300
with httpx.Client(trust_env=False,timeout=.5)as c,log.open('x')as output:
 while time.monotonic()<end and not(root/'availability.stop').exists():
  at=datetime.datetime.now(datetime.timezone.utc).isoformat();start=time.monotonic()
  try:r=c.get('http://127.0.0.1:18130/');status=r.status_code
  except httpx.HTTPError:status=None
  output.write(json.dumps({'utc':at,'status':status,'seconds':round(time.monotonic()-start,4)})+'\n');output.flush();time.sleep(.25)
