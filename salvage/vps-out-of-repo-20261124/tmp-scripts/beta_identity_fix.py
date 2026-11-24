from pathlib import Path
p=Path('beta/app.py');v=p.read_text();needle="BASE=os.environ.get('TALEVYR_BETA_URL'";idx=v.index('class Body',v.index(needle));v=v[:idx]+"""# Private provenance written by the actual serving process, from loaded source paths.
import hashlib
(s.ROOT/'identity.json').write_text(json.dumps({'pid':os.getpid(),'sha':os.environ.get('TALEVYR_APP_SHA','development'),'modules':{str(CODE_ROOT/f):hashlib.sha256((CODE_ROOT/f).read_bytes()).hexdigest() for f in ['beta/app.py','beta/store.py','beta/game_bridge.js','beta/portal.html']}}))
"""+v[idx:];v=v.replace("new=s.password(b.newPassword)","new=s.password(b.newPassword)")
needle="c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(u['id'],))\n    return {'changed'"
# revoke recovery codes explicitly in change password's transaction
old="c.execute('UPDATE users SET pwh=? WHERE id=?',(new,u['id']));c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(u['id'],));s.event"
new="c.execute('UPDATE users SET pwh=? WHERE id=?',(new,u['id']));c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(u['id'],));c.execute(\"UPDATE codes SET revoked=1 WHERE target=? AND kind IN ('activation','recovery')\",(u['id'],));s.event"
assert old in v;v=v.replace(old,new);p.write_text(v)
p=Path('beta/store.py');v=p.read_text().replace("    code=secrets.token_urlsafe", "    if kind in ['activation','recovery']:c.execute(\"UPDATE codes SET revoked=1 WHERE target=? AND kind IN ('activation','recovery')\",(target,))\n    code=secrets.token_urlsafe");p.write_text(v)
p=Path('beta/engine_app.py');v=p.read_text().replace('import os,json,secrets,asyncio','import os,json,secrets,asyncio,hashlib');v=v.replace("'engine':engine.__file__,", "'engine':engine.__file__,'engineSha256':hashlib.sha256(Path(engine.__file__).read_bytes()).hexdigest(),");p.write_text(v)
