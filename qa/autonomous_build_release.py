"""Freeze committed code and build offline on the unchanged qualified dependency image.
Root CLI only: python qa/autonomous_build_release.py FULL_SHA
No service replacement, credential lookup, provider call or live-data access.
"""
import subprocess,tarfile,io,re,sys,json,hashlib
from pathlib import Path
SHA=sys.argv[1];assert re.fullmatch('[0-9a-f]{40}',SHA)
ROOT=Path(__file__).resolve().parents[1]
PARENT='sha256:6971ec609c44e1a680b3ed6969174f91d9d9fdbe1047a64275e6a5a414134f67'
TAG='talevyr-beta:491d25f-faithful'
assert subprocess.check_output(['docker','image','inspect',TAG,'--format','{{.Id}}'],text=True).strip()==PARENT,'Required qualified parent unavailable; do not substitute silently'
dest=Path('/opt/talevyr-beta-releases')/SHA
if not dest.exists():
 dest.mkdir();data=subprocess.check_output(['git','archive',SHA],cwd=ROOT)
 tarfile.open(fileobj=io.BytesIO(data)).extractall(dest,filter='data');(dest/'.release-sha').write_text(SHA+'\n')
assert (dest/'.release-sha').read_text().strip()==SHA
files=subprocess.check_output(['git','ls-tree','-r','--name-only',SHA],cwd=ROOT,text=True).splitlines()
for name in files:
 assert (dest/name).read_bytes()==subprocess.check_output(['git','show',SHA+':'+name],cwd=ROOT),name
old=Path('/opt/talevyr-beta-releases/491d25f0ed4b4ef6f5a2d8b6bdb6b65d5404a37c')
assert (dest/'deploy/beta/requirements.lock').read_bytes()==(old/'deploy/beta/requirements.lock').read_bytes()
proof=Path('/var/lib/talevyr-autonomous-gm');proof.mkdir(exist_ok=True)
dockerfile=proof/'Dockerfile';dockerfile.write_text('FROM '+TAG+'\nCOPY . /app\n')
tag='talevyr-beta:'+SHA[:7]+'-autonomous'
subprocess.run(['docker','build','--pull=false','--network=none','-f',str(dockerfile),'-t',tag,str(dest)],check=True)
image=subprocess.check_output(['docker','image','inspect',tag,'--format','{{.Id}}'],text=True).strip()
print(json.dumps({'sha':SHA,'image':image,'source':str(dest),'qualifiedDependencyParent':PARENT,'requirementsLockSha256':hashlib.sha256((dest/'deploy/beta/requirements.lock').read_bytes()).hexdigest(),'providerCalls':0}))
