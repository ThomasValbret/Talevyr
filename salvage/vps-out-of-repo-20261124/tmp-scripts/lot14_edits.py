p='beta/finance.py';s=open(p).read();s=s.replace("@app.get('/api/beta/finance')","@app.get('/finance-ui.js')\n    def script(req:Request):api.user(req);return FileResponse(api.CODE_ROOT/'beta/finance_ui.js',media_type='application/javascript')\n    @app.get('/api/beta/finance')")
s=s.replace("'selections':selections,'catalog':CATALOG", "'selections':selections,'selection':{x['role']:x['grant_id'] for x in selections},'canManage':s.party_access(u,space,party,organize=True) is not None,'catalog':CATALOG") # fix canManage nonmanager separately
s=s.replace("u=api.user(req);s.party_access(u,space,party)\n        with db() as c:grants=", "u=api.user(req);s.party_access(u,space,party)\n        try:s.party_access(u,space,party,organize=True);can_manage=True\n        except HTTPException:can_manage=False\n        with db() as c:grants=")
s=s.replace("'canManage':s.party_access(u,space,party,organize=True) is not None", "'canManage':can_manage")
s=s.replace("d['ceilingUsd']=usd(d.pop('ceiling'));return d\n\ndef cp_authority", "d['ceilingUsd']=usd(d.pop('ceiling'));d['expiresAt']=datetime.fromtimestamp(d['expires'],timezone.utc).isoformat() if d['expires'] else None;return d\n\ndef cp_authority")
s+='''\n\ndef recheck(ident):
    with admission_db() as c:
        row=c.execute('SELECT a.*,f.context,f.grant_id FROM attempts a JOIN financial_context f ON a.id=f.attempt WHERE a.id=?',(ident,)).fetchone()
        if not row:raise HTTPException(404,'Tentative inconnue.')
        allowed=True
        try:cp_authority(c,json.loads(row['context']))
        except HTTPException:allowed=False
        g=c.execute('SELECT state FROM grants WHERE id=?',(row['grant_id'],)).fetchone()
        if not g or g[0]!='active':allowed=False
        return {'applicationAllowed':allowed,'status':row['status']}
'''
open(p,'w').write(s)
p='beta/app.py';s=open(p).read();s+='\nfrom beta import regie_portal\nregie_portal.install(sys.modules[__name__])\n';s=s.replace("settingGenre:str='fantasy'", "settingGenre:str='fantasy';gmMode:str='human_gm';aiPlayers:int=Field(default=0,ge=0,le=1)")
s=s.replace("'aiPlayers':0,'settingGenre':setup['settingGenre']", "'aiPlayers':setup.get('aiPlayers',0),'settingGenre':setup['settingGenre']").replace("'gmMode':'human_gm','stagedLaunch'", "'gmMode':setup.get('gmMode','human_gm'),'stagedLaunch'")
s=s.replace("u=user(req)\n    with s.db() as c:\n        c.execute('BEGIN IMMEDIATE');s.membership(c,u,space,True);sp=", "u=user(req)\n    if b.gmMode not in ['human_gm','ai_gm']:raise HTTPException(422,'Mode MJ indisponible.')\n    with s.db() as c:\n        c.execute('BEGIN IMMEDIATE');s.membership(c,u,space,True);sp=")
s=s.replace("Sans financement : aucune IA réelle. Ateliers et dépôt de clés non ouverts.","Sans délégation explicite : aucune IA réelle. Les ateliers enrichis ne sont pas ouverts.")
open(p,'w').write(s)
