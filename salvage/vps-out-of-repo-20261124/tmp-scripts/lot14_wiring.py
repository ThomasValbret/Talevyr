p='beta/finance.py';t=open(p).read().replace("'run','step']}\n", "'run','step']}\n    ctx['timeoutSeconds']=float(context.get('timeoutSeconds',180))\n")
t=t.replace("old=c.execute('SELECT a.*", "prior=c.execute(\"SELECT 1 FROM financial_context f JOIN attempts a ON a.id=f.attempt WHERE f.space=? AND f.party=? AND f.native=? AND f.command=? AND f.phase=? AND f.request_hash!=? AND a.status IN ('reserved','engaged','uncertain')\",(ctx['space'],ctx['party'],ctx['sid'],ctx['command'],ctx['phase'],request_hash)).fetchone()\n        if prior:raise HTTPException(409,'Une tentative de cette commande a une issue non confirmée. Aucun nouvel envoi.')\n        old=c.execute('SELECT a.*")
t=t.replace("p.update(response=regie.clean(response)", "p.update(simulation=bool((response or {}).get('_talevyr_simulation')),response=regie.clean(response)")
t+='''\n\ndef policies(party):
    result={}
    with db() as c:
        for r in c.execute("SELECT s.role,s.model,s.mode FROM selections s JOIN grants g ON s.grant_id=g.id WHERE s.party=? AND g.state='active'",(party,)):
            result[r['role']]={'model':r['model'],'serviceTier':r['mode']}
    return result
'''
open(p,'w').write(t)
p='beta/app.py';t=open(p).read();t=t.replace("token=(root/'bridge').read_text().strip()", "token=(root/'bridge').read_text().strip()\n    if context and context.get('party') and path.startswith('/api/play/sessions/'):\n        context={**context,'policy':json.dumps(finance.policies(context['party']),separators=(',',':'))}")
t=t.replace("'gmMode':setup.get('gmMode','human_gm')", "'gmMode':'human_gm','provider':'openai','model':'gpt-6-luna','baseUrl':'https://api.openai.com/v1'")
t=t.replace("result=checked(call_party(p,'/preparation/tick','POST',{'forceComplete':True},u=u))", "configure_financed(p,u,key)\n        result=checked(call_party(p,'/preparation/tick','POST',{'forceComplete':True},headers={'X-Command-Id':key},u=u))")
t=t.replace("        checked(call_party(p,'/preparation/tick','POST',{'forceComplete':True},u=u));op.ack=True", "        configure_financed(p,u,key)\n        checked(call_party(p,'/preparation/tick','POST',{'forceComplete':True},headers={'X-Command-Id':key},u=u));op.ack=True")
pos=t.index("@app.post('/api/beta/spaces/{space}/parties/{party}/prepare')")
t=t[:pos]+'''def configure_financed(p,u,key):
    with s.db() as cp:
        row=cp.execute('SELECT payload FROM party_setup WHERE party=?',(p['id'],)).fetchone()
    setup=json.loads(row[0]) if row else {}
    if setup.get('gmMode','human_gm')!='ai_gm':return
    policies=finance.policies(p['id'])
    if not all(r in policies for r in ['scenario_plan','npc_and_cast','opening_frame','gm_presenter']):raise HTTPException(409,'Sans financement : autorisez et sélectionnez conception, distribution, ouverture et MJ.')
    checked(backend(p['space'],'/__beta/finance-configure','POST',{'session':p['native'],'gmMode':'ai_gm','policy':policies,'command':key},context={'account':u['id'],'space':p['space'],'party':p['id']}))

'''+t[pos:];open(p,'w').write(t)
p='branch_demo/regie.py';t=open(p).read();t=t.replace("p=policy(phase,((s.get('config') or {}).get('generationCostPolicy') or {}).get('phases'))", "source=((s.get('config') or {}).get('generationCostPolicy') or {}).get('phases') or {}\n        source={**source,**((prior.get('beta') or {}).get('policy') or {})}\n        p=policy(phase,source)")
t=t.replace("return re.sub(r'(?i)sk-(?:proj-)?[A-Za-z0-9_-]{12,}|Bearer\\s+\\S+', '[expurgé]', value)", "value=re.sub(r'(?i)(\\b(?:authorization|proxy-authorization|x-beta-bridge|x-table-capability|x-api-key)\\b[\\\"\\\']?\\s*[:=]\\s*)(?:[\\\"]([^\\\"]*)[\\\"]|(?:Bearer|Basic)\\s+[^\\s,;}\\]]+|[^\\s,;}\\]]+)',r'\\1[expurgé]',value)\n        return re.sub(r'(?i)sk-(?:proj-)?[A-Za-z0-9_-]{12,}|Bearer\\s+\\S+', '[expurgé]', value)")
open(p,'w').write(t)
p='beta/engine_app.py';t=open(p).read();line="scope.setdefault('state',{})['beta_context']={k:headers.get(('x-beta-'+k).encode(),b'').decode() for k in ['account','space','party']}";t=t.replace(line,line+"\n        if headers.get(b'x-beta-policy'):\n            scope['state']['beta_context']['policy']=json.loads(headers[b'x-beta-policy'])")
pos=t.index("# Root-controlled fixture only")
t=t[:pos]+'''@inner.post('/__beta/finance-configure')
async def finance_configure(request:Request):
    b=await request.json();context=request.state.beta_context
    if not os.environ.get('TALEVYR_PROVIDER_SOCKET'):raise HTTPException(409,'Transport indisponible.')
    return _configure_financed(b['session'],b,context)

@engine.session_guard
def _configure_financed(sid,b,context):
    state=engine._load_session_state(sid)
    if state.get('meta',{}).get('betaContext',{}).get('party')!=context.get('party'):raise HTTPException(403,'Autre partie interdite.')
    signature=hashlib.sha256(json.dumps(b['policy'],sort_keys=True).encode()).hexdigest()
    if state.get('meta',{}).get('financingPolicy')==signature:return {'configured':True,'reused':True}
    # One accounted launch validation; no uncharged/global-key probe or fake token.
    token=regie.CURRENT.set({'sid':sid,'command':b['command']+':provider-validation','phase':'scenario_plan','step':b['command']+':validation','beta':context,'policy':regie.policy('scenario_plan',b['policy'])})
    try:
        from branch_demo.providers import validate_provider_for_ai_mj
        probe=validate_provider_for_ai_mj(provider='openai',model=b['policy']['scenario_plan']['model'],base_url='https://api.openai.com/v1')
    finally:regie.CURRENT.reset(token)
    engine._apply_recovery_provider_to_runtime(state,provider='openai',model=b['policy']['scenario_plan']['model'],base_url='https://api.openai.com/v1')
    state['config']['gmMode']=b['gmMode'];state['config']['generationCostPolicy']={'phases':b['policy']}
    state.setdefault('meta',{})['financingPolicy']=signature
    engine._persist_preparation_checkpoint(state)
    return {'configured':True,'probeAccounted':True}

'''+t[pos:];open(p,'w').write(t)
