"""Root-only bounded controller. No Docker socket or arbitrary engine command in HTTP APIs."""
import fcntl,json,os,re,secrets,subprocess,sys,time
from pathlib import Path
from beta import store as s

def docker(*args,check=True):
    return subprocess.run(['docker',*args],capture_output=True,text=True,check=check).stdout

def provision(ident,replace=False):
    assert re.fullmatch('[a-f0-9-]{36}',ident)
    approved=json.loads(Path(os.environ.get('TALEVYR_BETA_IMAGE_POLICY','/etc/talevyr-beta/approved-image.json')).read_text());image=approved['image'];assert re.fullmatch('sha256:[a-f0-9]{64}',image)
    with s.db() as c:
        sp=c.execute('SELECT p.*,u.status account_status,u.level FROM spaces p JOIN users u ON u.id=p.owner WHERE p.id=?',(ident,)).fetchone()
        if not sp or sp['account_status']!='active' or sp['level']!='manager':return
        if c.execute('SELECT count(*) FROM spaces').fetchone()[0]>4:raise RuntimeError('Quota global dépassé')
        c.execute("UPDATE spaces SET status='provisioning',error='' WHERE id=?",(ident,))
    root=s.SPACES_ROOT/ident
    s.SPACES_ROOT.mkdir(parents=True,exist_ok=True)
    assert not s.SPACES_ROOT.is_symlink() and not root.is_symlink()
    root.mkdir(exist_ok=True);os.chown(root,0,10001);root.chmod(0o750)
    for folder in [root/'data',root/'run']:
        assert not folder.is_symlink()
        folder.mkdir(exist_ok=True);os.chown(folder,10001,10001);folder.chmod(0o700)
    token=root/'bridge'
    if not token.exists():token.write_text(secrets.token_urlsafe(48));os.chown(token,0,10001);token.chmod(0o440)
    name='talevyr-beta-'+ident
    existing=json.loads(docker('inspect',name,check=False) or '[]')
    if existing:
        info=existing[0]
        assert info['Config']['Labels'].get('talevyr.beta.space')==ident,'Foreign container preserved'
        assert info['HostConfig']['NetworkMode']=='none' and info['HostConfig']['Privileged'] is False
        if replace:
            docker('rm','-f',name)
        else:
            assert info['Image']==image,'Image drift: explicit replacement required'
            docker('start',name)
    if not existing or replace:
        sock=root/'run/engine.sock'
        if sock.exists():sock.unlink() # Only our own stale socket; never a volume/data cleanup.
        transport_dir=Path(os.environ.get('TALEVYR_BETA_TRANSPORT_ROOT',str(s.ROOT/'transport')))
        assert transport_dir.is_dir() and not transport_dir.is_symlink(), 'Private transport directory unavailable'
        docker('run','-d','--name',name,'--label','talevyr.beta.space='+ident,'--restart','unless-stopped','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','768m','--cpus','1','--pids-limit','128','--tmpfs','/tmp:rw,noexec,nosuid,size=64m','--user','10001:10001',
            '--mount',f'type=bind,src={root}/data,dst=/data', '--mount',f'type=bind,src={root}/run,dst=/run/talevyr','--mount',f'type=bind,src={token},dst=/run/secrets/bridge,readonly',
            '--mount',f'type=bind,src={transport_dir},dst=/run/provider,readonly',
            '-e','TALEVYR_PROVIDER_SOCKET=/run/provider/provider.sock',
            '-e','TALEVYR_SPACE_ID='+ident,'-e','TALEVYR_APP_SHA='+approved['sha'],'-e','TALEVYR_BETA_TEST_MODE='+str(sp['synthetic']),image)
    import httpx
    for _ in range(60):
        try:
            with httpx.Client(transport=httpx.HTTPTransport(uds=str(root/'run/engine.sock')),base_url='http://engine',timeout=1) as client:
                r=client.get('/healthz',headers={'X-Beta-Bridge':token.read_text().strip()});r.raise_for_status()
            break
        except (httpx.HTTPError,OSError):time.sleep(.2)
    else:raise RuntimeError('Le moteur ne devient pas disponible; données conservées.')
    with s.db() as c:c.execute("UPDATE spaces SET status='ready',image=?,error='' WHERE id=?",(image,ident))

def run_once():
    with s.db() as c:ids=[r['id'] for r in c.execute("SELECT id FROM spaces WHERE status IN ('queued','provisioning')")]
    for ident in ids:
        try:provision(ident)
        except Exception:
            with s.db() as c:c.execute("UPDATE spaces SET status='failed',error='Provisionnement interrompu; reprise disponible, données conservées.' WHERE id=?",(ident,))
if __name__=='__main__':
    assert os.geteuid()==0,'Controller requires host administrator'
    s.init();s.ROOT.mkdir(exist_ok=True);lock=(s.ROOT/'controller.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if len(sys.argv)>1:provision(sys.argv[1],replace='--replace' in sys.argv)
    else:run_once()
