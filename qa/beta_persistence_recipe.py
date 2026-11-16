"""Native command idempotence, real container replacement, current-authority restore check."""
exec(open('qa/beta_live_recipe.py').read().split("if not (R/'qa/context.json').exists():")[0])
from beta import store as s
x=json.loads((R/'qa/context.json').read_text());a=x['a'];b=x['b'];base='/spaces/'+a['space']+'/parties/'+a['party'];engine=base+'/engine/api/play/sessions/'+a['native']
# Hostile id/capability substitution stays on the explicit pair and is refused.
call('a','/spaces/'+b['space'],expected=403)
call('a',base+'/engine/api/play/sessions/'+b['native']+'/view',expected=403)
view=call('a',engine+'/view');rev=view['authority']['revision'];command='qa13-first-contribution'
body={'actorId':a['actor'],'text':'Je me repose un moment pour reprendre mon souffle.'}
headers={'X-Command-Id':command,'X-Expected-Revision':str(rev)}
r=call('a',engine+'/action','POST',body,extra=headers);after=call('a',engine+'/view')
call('a',engine+'/action','POST',body,extra=headers);again=call('a',engine+'/view')
assert after['state']['history']==again['state']['history']
assert any('reprendre mon souffle' in str(row) for row in after['state']['history'])
save=call('a',base+'/save','POST',{'commandId':'qa13-save-once'})
assert call('a',base+'/save','POST',{'commandId':'qa13-save-once'})==save
# Multiple memberships; no new owner space is created by an invitation.
invite=call('b','/spaces/'+b['space']+'/parties/'+b['party']+'/invitations','POST',{})
joined=call('a','/redeem','POST',{'code':invite['code']});assert joined['space']==b['space']
with s.db() as db:assert db.execute('SELECT count(*) FROM spaces').fetchone()[0]==2
# Revocation survives a save/restore because all present authority lives outside the native save.
saved_b=call('b','/spaces/'+b['space']+'/parties/'+b['party']+'/save','POST',{'commandId':'qa13-save-b'})
call('b','/spaces/'+b['space']+'/members','PUT',{'user':credentials['a']['id'],'role':'player','active':False})
# Replace only our own labelled container; persistent data and portal sessions are retained.
subprocess.run([sys.executable,'-m','beta.controller',a['space'],'--replace'],check=True,capture_output=True)
resumed=call('a',engine+'/view');assert resumed['state']['history']==after['state']['history']
call('b','/spaces/'+b['space']+'/parties/'+b['party']+'/restore','POST',{'saveId':saved_b['id']})
call('a','/spaces/'+b['space'],expected=403)
call('a','/spaces/'+b['space']+'/parties/'+b['party'],expected=403)
proof={'firstActionIdempotent':True,'saveIdempotent':True,'realContainerReplacement':True,'historyAfterReplacementEqual':True,'revokedMembershipAfterFictionRestore':403,'spaces':2,'realProviderCalls':0,'saves':[save['id'],saved_b['id']]}
(R/'qa/persistence-proof.json').write_text(json.dumps(proof,indent=2));(R/'qa/action-after.json').write_text(json.dumps(after));print(json.dumps(proof))
