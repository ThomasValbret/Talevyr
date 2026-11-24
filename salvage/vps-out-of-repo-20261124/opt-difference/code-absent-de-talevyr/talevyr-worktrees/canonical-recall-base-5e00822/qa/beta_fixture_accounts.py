"""Host administrator creates only labelled synthetic accounts; no Quentin activation."""
import json,os,secrets
from pathlib import Path
from beta import store as s
assert os.geteuid()==0
s.init();out=s.ROOT/'qa-credentials.json'
assert not out.exists(),'Existing fixture accounts preserved'
credentials={}
with s.db() as c:
    for key,level in [('a','manager'),('b','manager'),('c','player')]:
        name='qa13_'+key;assert not c.execute('SELECT 1 FROM users WHERE name=?',(name,)).fetchone()
        pw=secrets.token_urlsafe(24);ident=s.uid();c.execute("INSERT INTO users(id,name,pwh,status,level,synthetic) VALUES (?,?,?,'active',?,1)",(ident,name,s.password(pw),level));credentials[key]={'id':ident,'name':name,'password':pw}
    s.event(c,'local-admin','synthetic_fixture_accounts_created')
with out.open('x') as f:json.dump(credentials,f)
out.chmod(0o600)
print('Synthetic accounts prepared in protected file; real Quentin remains unactivated.')
