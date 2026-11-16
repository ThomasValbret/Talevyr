"""Mandatory local owner/campaign proof before switching the HTTPS recipe upstream."""
import json,urllib.request
from pathlib import Path
R=Path('/var/lib/talevyr-prompt11/prompt12-review');BASE='http://127.0.0.1:18032';c=json.loads((R/'context.json').read_text())
def call(path,body=None,headers=None):
    req=urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json',**(headers or {})})
    with urllib.request.urlopen(req,timeout=90) as response:return json.load(response)
assert call('/api/play/admin/status')['configured'] is True,'Never expose an uninitialized copied instance'
a=call('/api/play/admin/login',{'password':(R/'admin-password').read_text()});assert a['token']
b=call('/api/play/regie',headers={'X-Admin-Token':a['token']});assert b['available'] is True
p=call('/api/play/sessions/'+c['sid']+'/ai-costs/overview',headers={'X-Table-Capability':c['host']});assert p['summary']['attempts']==15
print('Existing owner login, protected regie, historical capability and all 15 attempts verified on local candidate; no bootstrap.')
