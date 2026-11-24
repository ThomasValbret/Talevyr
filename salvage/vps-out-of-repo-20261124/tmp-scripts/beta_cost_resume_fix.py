from pathlib import Path
p=Path('beta/store.py');v=p.read_text().replace('        CREATE TABLE IF NOT EXISTS party_policy', '        CREATE TABLE IF NOT EXISTS party_sources(party TEXT REFERENCES parties(id),native TEXT,PRIMARY KEY(party,native));\n        CREATE TABLE IF NOT EXISTS party_policy');p.write_text(v)
p=Path('beta/app.py');v=p.read_text().replace("c.execute(\"UPDATE parties SET native=?,op=?,status='preparation' WHERE id=? AND native=''\",(result['sessionId'],result['operatorCapability']['token'],ident));s.event", "c.execute(\"UPDATE parties SET native=?,op=?,status='preparation' WHERE id=? AND native=''\",(result['sessionId'],result['operatorCapability']['token'],ident));c.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)',(ident,result['sessionId']));s.event")
needle="    response=await run_in_threadpool(call_party,p,suffix+('?' + urlencode(query) if query else ''),req.method,body,cap=p['op'] if organization else m['cap'],headers=headers,u=u)\n    data=checked(response)"
new="""    if cost and req.method=='GET':
        with s.db() as c:
            sources=[row[0] for row in c.execute('SELECT native FROM party_sources WHERE party=?',(party,))]
        data=checked(await run_in_threadpool(backend,space,'/__beta/costs','POST',{'session':p['native'],'sources':list(set(sources+[p['native']])),'filters':query,'manage':organization,'attempt':suffix.split('/')[-1] if '/attempts/' in suffix else None}))
    else:
        response=await run_in_threadpool(call_party,p,suffix+('?' + urlencode(query) if query else ''),req.method,body,cap=p['op'] if organization else m['cap'],headers=headers,u=u)
        data=checked(response)"""
assert needle in v;v=v.replace(needle,new)
# Capture current canonical source before every save and restore, never move costs.
v=v.replace("    return {'restored':True}","    return {'restored':True}")
needle="        c.execute('UPDATE parties SET native=?,op=? WHERE id=?',(result['sessionId'],oldop['token'],party));"
v=v.replace(needle,"        c.executemany('INSERT OR IGNORE INTO party_sources VALUES (?,?)',[(party,p['native']),(party,result['sessionId'])]);\n"+needle)
# Show an explicit fixture banner for synthetic spaces in both clients.
v=v.replace("'spaceName':sp['name'],'partyName':p['name']}","'spaceName':sp['name'],'partyName':p['name'],'synthetic':bool(sp['synthetic'])}")
v=v.replace("'costs':True}","'costs':True,'synthetic':bool(space_detail(space,req)['space']['synthetic'])}")
p.write_text(v)
p=Path('beta/engine_app.py');v=p.read_text();needle="# Root-controlled fixture only:"
insert="""@inner.post('/__beta/costs')
async def cost_projection(request:Request):
    # This private RPC accepts only the control-plane's verified party lineage.
    # Same durable attempts and projector as the normal RPG routes, no new ledger.
    from branch_demo.ai_costs import projection
    b=await request.json()
    try:data=projection(b['session'],b.get('filters'),source_ids=b['sources'])
    except (ValueError,OverflowError):raise HTTPException(422,'Filtres invalides.')
    if b.get('attempt'):
        row=next((r for r in data['rows'] if r['attempt_id']==b['attempt']),None)
        if row is None:raise HTTPException(404,'Tentative introuvable.')
        return row
    data['canManage']=bool(b.get('manage'))
    return data

"""
v=v.replace(needle,insert+needle);p.write_text(v)
p=Path('branch_demo/ai_costs.py');v=p.read_text().replace('def projection(sid,filters=None):','def projection(sid,filters=None,*,source_ids=None):');old="            source=c.execute('SELECT * FROM attempts WHERE sid=? ORDER BY started,id',(sid,)).fetchall()\n            complete=bool(c.execute(\"SELECT 1 FROM steps WHERE sid=? AND payload LIKE '%/api/play/bootstrap%' LIMIT 1\",(sid,)).fetchone())"
new="""            ids=list(dict.fromkeys(source_ids or [sid]))
            placeholders=','.join('?' for _ in ids)
            source=c.execute('SELECT * FROM attempts WHERE sid IN ('+placeholders+') ORDER BY started,id',ids).fetchall()
            complete=bool(c.execute("SELECT 1 FROM steps WHERE sid IN ("+placeholders+") AND payload LIKE '%/api/play/bootstrap%' LIMIT 1",ids).fetchone())"""
assert old in v;v=v.replace(old,new);p.write_text(v)
p=Path('beta/game_bridge.js');v=p.read_text().replace("document.body.prepend(nav)","if(ctx.synthetic){const note=document.createElement('strong');note.textContent='RECETTE SYNTHÉTIQUE · fournisseurs simulés, aucun appel réel';nav.append(note)}document.body.prepend(nav)");p.write_text(v)
