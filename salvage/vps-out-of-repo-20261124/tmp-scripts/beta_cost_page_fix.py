from pathlib import Path
p=Path('beta/app.py');v=p.read_text();old="    except HTTPException:p,m=player_context(u,space,party)\n    page=(CODE_ROOT/'branch_demo_static/ai-costs.html').read_text();"
new="""    except HTTPException:
        p,m=player_context(u,space,party)
        with s.db() as c:policy=c.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
        if not policy or not policy[0]:return HTMLResponse('<html lang="fr"><h1>Partage des coûts désactivé</h1><p>Le gestionnaire peut autoriser cette consultation.</p><a href="/">Retour au portail</a></html>',status_code=403)
    page=(CODE_ROOT/'branch_demo_static/ai-costs.html').read_text()
    page=page.replace("'?session='+encodeURIComponent(s.campaign)+'&view='+view", "'?space="+space+"&party="+party+"&view='+view")
    """
assert old in v;v=v.replace(old,new,1);p.write_text(v)
