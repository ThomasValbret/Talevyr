from pathlib import Path
p=Path('beta/store.py');v=p.read_text().replace('        CREATE TABLE IF NOT EXISTS participants(','''        CREATE TABLE IF NOT EXISTS party_setup(party TEXT PRIMARY KEY REFERENCES parties(id),payload TEXT);
        CREATE TABLE IF NOT EXISTS party_policy(party TEXT PRIMARY KEY REFERENCES parties(id),cost_sharing INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS participants(''');p.write_text(v)
p=Path('beta/app.py');v=p.read_text();v=v.replace("            c.execute('INSERT INTO participants(party,user) VALUES (?,?)',(ident,u['id']))\n            s.event", "            c.execute('INSERT INTO participants(party,user) VALUES (?,?)',(ident,u['id']))\n            c.execute('INSERT INTO party_setup VALUES (?,?)',(ident,json.dumps({**b.model_dump(),'language':json.loads(u['preferences']).get('language','fr')})))\n            s.event",1)
v=v.replace("    cfg={'campaignName':b.name", "    with s.db() as c:\n        setup=json.loads(c.execute('SELECT payload FROM party_setup WHERE party=?',(ident,)).fetchone()[0])\n    cfg={'campaignName':setup['name']",1).replace("'humanPlayers':b.humanPlayers,'aiPlayers':0,'settingGenre':b.settingGenre", "'humanPlayers':setup['humanPlayers'],'aiPlayers':0,'settingGenre':setup['settingGenre']",1).replace("'language':json.loads(u['preferences']).get('language','fr'),'gmMode'", "'language':setup['language'],'gmMode'",1)
needle="    if not organization:p,m=await run_in_threadpool(player_context,u,space,party)"
v=v.replace(needle,"""    if cost and not organization:
        with s.db() as c:policy=c.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
        if not policy or not policy[0]:raise HTTPException(403,'Le partage des coûts est désactivé.')
"""+needle)
v=v.replace("    if cost:\n        from branch_demo.regie import clean", "    if cost:\n        if suffix=='/ai-cost-sharing' and req.method=='PATCH':\n            with s.db() as c:\n                c.execute('INSERT INTO party_policy VALUES (?,?) ON CONFLICT(party) DO UPDATE SET cost_sharing=excluded.cost_sharing',(party,int(data.get('sharingEnabled',False))))\n                s.event(c,u['id'],'cost_sharing_changed',space,party,{'enabled':bool(data.get('sharingEnabled',False))})\n        from branch_demo.regie import clean")
p.write_text(v)
p=Path('beta/portal.html');v=p.read_text();v=v.replace("e.preventDefault();Promise.resolve(fn(Object.fromEntries(new FormData(e.target)))).catch(e=>message(e.message))", "e.preventDefault();const b=e.target.querySelector('button');if(b?.disabled)return;if(b)b.disabled=true;Promise.resolve(fn(Object.fromEntries(new FormData(e.target)))).catch(e=>message(e.message)).finally(()=>{if(b)b.disabled=false})")
v=v.replace("'preparation':'Préparation'", "'preparation':'Préparation'") # label supplemented below
v=v.replace("queued:'préparation'", "creating:'création récupérable',queued:'préparation'");p.write_text(v)
p=Path('branch_demo/regie.py');v=p.read_text().replace("'password','passwordhash'", "'password','pwh','cookie','set-cookie','csrf','invitation','activationcode','recoverycode','passwordhash'");p.write_text(v)
