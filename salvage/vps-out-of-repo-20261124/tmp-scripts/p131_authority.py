from pathlib import Path
p=Path('beta/store.py');v=p.read_text().replace("        CREATE TABLE IF NOT EXISTS rate(","""        CREATE TABLE IF NOT EXISTS membership_state(space TEXT,user TEXT,status TEXT,PRIMARY KEY(space,user));
        CREATE TABLE IF NOT EXISTS party_operations(party TEXT,command TEXT,kind TEXT,native TEXT,user TEXT,payload TEXT,status TEXT,result TEXT,error TEXT,PRIMARY KEY(party,command));
        CREATE TABLE IF NOT EXISTS save_bindings(save TEXT,user TEXT,seat TEXT,actor TEXT,PRIMARY KEY(save,user));
        CREATE TABLE IF NOT EXISTS participant_state(party TEXT,user TEXT,status TEXT,PRIMARY KEY(party,user));
        CREATE TABLE IF NOT EXISTS rate(""")
v=v.replace("SELECT s.csrf,s.expires,s.revoked,u.*", "SELECT s.hash AS _session,s.csrf,s.expires,s.revoked,u.*")
needle='def membership(c,u,space,organize=False):\n    active(u);'
v=v.replace(needle,"""def current(c,u):
    row=c.execute('SELECT * FROM users WHERE id=?',(u['id'],)).fetchone()
    if not row:raise HTTPException(401,'Compte indisponible.')
    if u.get('_session'):
        session=c.execute('SELECT revoked,expires FROM sessions WHERE hash=?',(u['_session'],)).fetchone()
        if not session or session['revoked'] or session['expires']<time.time():raise HTTPException(401,'Session révoquée.')
    fresh=dict(row);active(fresh);return fresh

def membership(c,u,space,organize=False):
    u=current(c,u);""")
p.write_text(v)
p=Path('beta/app.py');v=p.read_text().replace("class Member(Body):user:str;role:str='player';active:bool=True", "class Member(Body):user:str;role:str='player';active:bool=True;transition:str|None=None").replace("class AccountUpdate(Body):status:str;level:str='player'", "class AccountUpdate(Body):status:str|None=None;level:str|None=None").replace("class Restore(Body):saveId:str", "class Restore(Body):saveId:str;commandId:str=Field(default_factory=lambda:uuid.uuid4().hex,min_length=8,max_length=80)")
v=v.replace("    if req.method not in ['GET','HEAD'] and (req.headers", "    if (s.ROOT/'maintenance').exists() and req.url.path!='/healthz':\n        return JSONResponse({'detail':'Mise à jour de la bêta en cours. Vos données sont conservées.'},status_code=503)\n    if req.method not in ['GET','HEAD'] and (req.headers")
v=v.replace("if b.status not in ['active','pending','suspended'] or b.level not in ['player','manager']:", "if (b.status is not None and b.status not in ['active','pending','suspended']) or (b.level is not None and b.level not in ['player','manager']):")
v=v.replace("        if target['super']:raise", "        status=b.status if b.status is not None else target['status'];level=b.level if b.level is not None else target['level']\n        if status==target['status'] and level==target['level']:return {'updated':False}\n        if target['super']:raise",1)
v=v.replace("target['status']=='activation' and b.status=='active'", "target['status']=='activation' and status=='active'").replace("(b.status,b.level,ident)","(status,level,ident)").replace("        if b.status!='active':", "        if status!=target['status'] and status!='active':").replace("'status':b.status,'level':b.level", "'status':status,'level':level")
start=v.index("        c.execute('INSERT INTO memberships VALUES",v.index('def update_member'));end=v.index("    return {'updated':True}",start)
v=v[:start]+'''        old=c.execute('SELECT * FROM memberships WHERE space=? AND user=?',(space,b.user)).fetchone()
        transition=b.transition or ('grant' if b.active else 'revoke')
        if transition not in ['grant','suspend','resume','revoke']:raise HTTPException(422,'Transition non disponible.')
        if transition in ['suspend','resume'] and not old:raise HTTPException(409,'Aucune appartenance à suspendre ou reprendre.')
        if transition=='resume':
            state=c.execute('SELECT status FROM membership_state WHERE space=? AND user=?',(space,b.user)).fetchone()
            if not state or state[0]!='suspended':raise HTTPException(409,'Une révocation exige une nouvelle attribution explicite.')
        role=old['role'] if transition in ['suspend','resume'] else b.role
        enabled=transition in ['grant','resume']
        c.execute('INSERT INTO memberships VALUES (?,?,?,?) ON CONFLICT(space,user) DO UPDATE SET role=excluded.role,active=excluded.active',(space,b.user,role,int(enabled)))
        c.execute('INSERT INTO membership_state VALUES (?,?,?) ON CONFLICT(space,user) DO UPDATE SET status=excluded.status',(space,b.user,'active' if enabled else ('suspended' if transition=='suspend' else 'revoked')))
        if transition=='revoke':
            c.execute('UPDATE gm SET active=0 WHERE user=? AND party IN (SELECT id FROM parties WHERE space=?)',(b.user,space))
            c.execute('UPDATE participants SET active=0 WHERE user=? AND party IN (SELECT id FROM parties WHERE space=?)',(b.user,space))
        s.event(c,u['id'],'membership_changed',space,payload={'target':b.user,'active':enabled,'role':role,'transition':transition})
''' +v[end:]
start=v.index("        c.execute('BEGIN IMMEDIATE');r=s.consume",v.index('def redeem'));end=v.index("    return {'space':",start)
v=v[:start]+'''        c.execute('BEGIN IMMEDIATE');r=s.consume(c,b.code,'party')
        old=c.execute('SELECT * FROM memberships WHERE space=? AND user=?',(r['space'],u['id'])).fetchone()
        state=c.execute('SELECT status FROM membership_state WHERE space=? AND user=?',(r['space'],u['id'])).fetchone()
        if state and state[0]=='suspended':raise HTTPException(409,'Appartenance suspendue : reprise explicite par le gestionnaire requise.')
        role=old['role'] if old and old['active'] else 'player'
        if old and not old['active']:
            c.execute('UPDATE gm SET active=0 WHERE user=? AND party IN (SELECT id FROM parties WHERE space=?)',(u['id'],r['space']))
            c.execute('UPDATE participants SET active=0 WHERE user=? AND party IN (SELECT id FROM parties WHERE space=?)',(u['id'],r['space']))
        c.execute('INSERT INTO memberships VALUES (?,?,?,1) ON CONFLICT(space,user) DO UPDATE SET role=excluded.role,active=1',(r['space'],u['id'],role))
        c.execute("INSERT INTO membership_state VALUES (?,?,'active') ON CONFLICT(space,user) DO UPDATE SET status='active'",(r['space'],u['id']))
        c.execute('INSERT INTO participants(party,user) VALUES (?,?) ON CONFLICT(party,user) DO UPDATE SET active=1',(r['target'],u['id']));s.event(c,u['id'],'party_invite_redeemed',r['space'],r['target'])
''' +v[end:]
v=v.replace("        s.membership(c,dict(target),p['space'])\n        c.execute('INSERT INTO gm", "        if b.active:s.membership(c,dict(target),p['space'])\n        c.execute('INSERT INTO gm")
p.write_text(v)
