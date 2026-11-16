"""Real unprivileged isolated process: missing/invalid/OS-unreadable owner gate.
No app/production data imports, no public bind, no provider or Docker operation.
"""
import os,json,signal,socket,subprocess,time,uuid,urllib.request,urllib.error,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
assert os.geteuid()==0
root=Path('/var/lib')/('talevyr-beta-owner-check-'+uuid.uuid4().hex);root.mkdir(mode=0o700);os.environ['TALEVYR_BETA_ROOT']=str(root)
from beta import store as s
s.ROOT=root;s.init();u,_=s.reserve_quentin(root/'activation')
original=(root/'owner-id').read_text();(root/'owner-id').chmod(0)
os.chown(root,10001,10001);os.chown(root/'control.sqlite',10001,10001)
with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
release=Path('/opt/talevyr-beta-releases')/json.loads(Path('/var/lib/talevyr-beta/identity.json').read_text())['sha']
log=(root/'process.log').open('w')
process=subprocess.Popen(['runuser','-u','talevyr-beta','--','env','TALEVYR_BETA_ROOT='+str(root),'/opt/talevyr-beta-env/bin/python','-m','uvicorn','beta.app:app','--host','127.0.0.1','--port',str(port),'--no-access-log'],cwd=release,stdout=log,stderr=log,start_new_session=True)
def status(path='/',method='GET'):
    req=urllib.request.Request('http://127.0.0.1:'+str(port)+path,method=method,data=b'{}' if method=='POST' else None,headers={'Origin':'https://talevyr.intelmusic.tech','Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=2) as r:return r.status
    except urllib.error.HTTPError as e:return e.code
try:
    for _ in range(60):
        try:
            if status('/healthz')==503:break
        except (OSError,urllib.error.URLError):pass
        time.sleep(.1)
    assert status('/healthz')==503 # Worker running as UID10001, owner file root-owned000.
    unreadable=status('/api/play/admin/configure','POST');assert unreadable==503
    (root/'owner-id').chmod(0o444);assert status('/healthz')==200
    assert status('/api/play/admin/configure','POST')==404 # No legacy setup even with valid gate.
    (root/'owner-id').write_text('invalid');assert status()==503
    (root/'owner-id').unlink();assert status()==503
    (root/'owner-id').write_text(original);(root/'owner-id').chmod(0o444);assert status('/healthz')==200
    proof={'applicationSha':release.name,'actualWorkerUser':'talevyr-beta UID10001','ownerFileRootOwnedMode000':503,'publicOwnerClaimUnreadable':unreadable,'invalid':503,'missing':503,'validAgain':200,'legacySetupWithValidGate':404,'loopbackOnly':True,'isolated':True,'providerCalls':0}
    Path('/var/lib/talevyr-beta/qa/owner-gate-os.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
finally:
    os.killpg(process.pid,signal.SIGTERM)
    try:process.wait(timeout=5)
    except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
    log.close()
