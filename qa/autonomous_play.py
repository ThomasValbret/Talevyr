"""One explicit Codex-pilot browser gesture, then read-only receipt polling.
No resend after uncertainty; the actual outgoing browser ID is saved before ACK.
Decision file contains only that pilot's text, requested mode and observations.
"""
import importlib.util,json,os,subprocess,sys,time
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('q',repo/'qa/autonomous_recipe.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
who,decision_path=sys.argv[1:3];assert who in ['alice','bob']
p=Path(decision_path);assert p.resolve().is_relative_to(q.ROOT/'pilots')
d=json.loads(p.read_text());assert isinstance(d['text'],str) and d['text'].strip()
env={**os.environ,'AUTONOMOUS_EXPRESSION_MODE':d.get('mode','auto'),'AUTONOMOUS_BROWSER_WIDTH':'390'if who=='bob'else'1280'}
phase='clarify' if d.get('clarification') else 'text'
if phase=='clarify':q.choose_clarification(who)
subprocess.run(['node',str(repo/'qa/autonomous_browser.cjs'),phase,who,d['text']],env=env,check=True)
rows=q.collect_browser();latest=[r for r in q.cfg['contributions']if r['who']==who][-1];ident=latest['id']
deadline=time.monotonic()+650
while True:
 r=q.call(who,q.pb()+'/contributions/'+ident)
 if r['status'] not in ['received','dispatching']:break
 assert time.monotonic()<deadline,'Original receipt retained; no automatic resend'
 time.sleep(.3)
q.collect_browser();q.snapshot('after-'+ident)
v=q.clean(q.view(who));q.write(q.ROOT/'pilots'/who/'projection.json',v)
print(json.dumps({'who':who,'id':ident,'status':r['status'],'nativeCommandId':r.get('nativeCommandId'),'hint':r.get('reason'),'realBrowserGesture':True},ensure_ascii=False))
