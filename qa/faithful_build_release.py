"""Freeze committed code and build offline on the unchanged qualified dependency image.
Root CLI only: python qa/faithful_build_release.py FULL_SHA
No service replacement, credential lookup, provider call or live-data access.
"""
import subprocess,tarfile,io,re,sys,json,hashlib
from pathlib import Path
SHA=sys.argv[1];assert re.fullmatch('[0-9a-f]{40}',SHA)
ROOT=Path(__file__).resolve().parents[1]
PARENT='sha256:f88a739252d790c6099dd668a53a5a332c99e5db54b16b62ec36f2e988090066'
TAG='talevyr-beta:f377062-ordinary'
assert subprocess.check_output(['docker','image','inspect',TAG,'--format','{{.Id}}'],text=True).strip()==PARENT,'Required qualified parent unavailable; do not substitute silently'
dest=Path('/opt/talevyr-beta-releases')/SHA
if not dest.exists():
 dest.mkdir();data=subprocess.check_output(['git','archive',SHA],cwd=ROOT)
 tarfile.open(fileobj=io.BytesIO(data)).extractall(dest,filter='data');(dest/'.release-sha').write_text(SHA+'\n')
assert (dest/'.release-sha').read_text().strip()==SHA
files=subprocess.check_output(['git','ls-tree','-r','--name-only',SHA],cwd=ROOT,text=True).splitlines()
for name in files:
 assert (dest/name).read_bytes()==subprocess.check_output(['git','show',SHA+':'+name],cwd=ROOT),name
old=Path('/opt/talevyr-beta-releases/f37706289a72e84f16e1ce20448d49dc63f8e239')
assert (dest/'deploy/beta/requirements.lock').read_bytes()==(old/'deploy/beta/requirements.lock').read_bytes()
proof=Path('/var/lib/talevyr-faithful-intentions');proof.mkdir(exist_ok=True)
dockerfile=proof/'Dockerfile';dockerfile.write_text('FROM '+TAG+'\nCOPY . /app\n')
tag='talevyr-beta:'+SHA[:7]+'-faithful'
subprocess.run(['docker','build','--pull=false','--network=none','-f',str(dockerfile),'-t',tag,str(dest)],check=True)
image=subprocess.check_output(['docker','image','inspect',tag,'--format','{{.Id}}'],text=True).strip()
print(json.dumps({'sha':SHA,'image':image,'source':str(dest),'qualifiedDependencyParent':PARENT,'requirementsLockSha256':hashlib.sha256((dest/'deploy/beta/requirements.lock').read_bytes()).hexdigest(),'providerCalls':0}))
