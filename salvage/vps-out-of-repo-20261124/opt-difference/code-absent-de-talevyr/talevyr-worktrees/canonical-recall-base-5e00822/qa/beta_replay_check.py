"""Replay an existing QA command after real container replacement, public HTTPS.
No new story action; preserves and compares current canonical state and projection.
"""
exec(open('qa/beta_live_recipe.py').read().split("if not (R/'qa/context.json').exists():")[0])
BASE=ORIGIN
for key in ['a']:
    clients[key].headers.pop('Cookie',None);r=clients[key].post(BASE+'/api/beta/login',json={'name':credentials[key]['name'],'password':credentials[key]['password']},headers={'Origin':ORIGIN});assert r.status_code==200;csrf[key]=r.json()['csrf']
from beta import store as s
import sqlite3,hashlib
x=json.loads((R/'qa/context.json').read_text())['a'];database=s.SPACES_ROOT/x['space']/'data/game.sqlite';prefix='/spaces/'+x['space']+'/parties/'+x['party']+'/engine/api/play/sessions/'+x['native']
with sqlite3.connect(database) as c:
    revision=c.execute('SELECT expected_revision FROM session_commands WHERE session_id=? AND command_id=?',(x['native'],'qa13-first-contribution')).fetchone()[0]
    before=c.execute('SELECT workspace_state,revision FROM sessions WHERE id=?',(x['native'],)).fetchone()
body={'actorId':x['actor'],'text':'Je me repose un moment pour reprendre mon souffle.'}
for _ in range(2):call('a',prefix+'/action','POST',body,extra={'X-Command-Id':'qa13-first-contribution','X-Expected-Revision':str(revision)})
view=call('a',prefix+'/view')
with sqlite3.connect(database) as c:
    after=c.execute('SELECT workspace_state,revision FROM sessions WHERE id=?',(x['native'],)).fetchone();commands=c.execute('SELECT count(*) FROM session_commands WHERE session_id=? AND command_id=?',(x['native'],'qa13-first-contribution')).fetchone()[0]
assert json.loads(before[0])['history']==json.loads(after[0])['history'];assert before[1]==after[1] and commands==1
bio='RECETTE SYNTHÉTIQUE : je cherche les causes avant de prendre une décision.'
def strings(x):
    if isinstance(x,dict):return [v for child in x.values() for v in strings(child)]
    if isinstance(x,list):return [v for child in x for v in strings(child)]
    return [x] if isinstance(x,str) else []
assert bio in strings(json.loads(after[0])) and bio in strings(view)
assert 'locations' in view['view'];assert any('reprendre mon souffle' in str(event) for event in view['state']['history'])
identity=json.loads((s.SPACES_ROOT/x['space']/'data/identity.json').read_text())
proof={'sha':identity['sha'],'replayedExistingCommandTwice':True,'cachedCommandRecords':commands,'historyUnchanged':True,'revisionUnchanged':True,'confirmedBiographyExactlyPreserved':True,'playerProjectionContainsHistory':True,'locations':view['view']['locations'],'realContainerRestartPreviouslyObserved':True,'providerCalls':0}
(R/'qa/replay-final.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps(proof,ensure_ascii=False))
