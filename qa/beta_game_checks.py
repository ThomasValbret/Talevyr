"""Continue the existing synthetic beta recipe without recreating accounts/parties."""
exec(open('qa/beta_live_recipe.py').read().split("if not (R/'qa/context.json').exists():")[0])
from beta import store as s
contexts=json.loads((R/'qa/context.json').read_text());proof={}
for key in ['a','b']:
    x=contexts[key];base='/spaces/'+x['space']+'/parties/'+x['party'];r=clients[key].get(BASE+'/play',params={'space':x['space'],'party':x['party']});assert r.status_code==200,r.text[:300]
    with s.db() as db:
        p=dict(db.execute('SELECT * FROM parties WHERE id=?',(x['party'],)).fetchone());m=dict(db.execute('SELECT * FROM participants WHERE party=? AND user=?',(x['party'],credentials[key]['id'])).fetchone())
    x.update(native=p['native'],actor=m['actor'],seat=m['seat']);engine=base+'/engine/api/play/sessions/'+p['native']
    bio='RECETTE SYNTHÉTIQUE : je cherche les causes avant de prendre une décision.'
    if p['status']!='playable':
        call(key,engine+'/lobby/bio','POST',{'seatId':m['seat'],'bio':bio})
        call(key,engine+'/lobby/ready','POST',{'seatId':m['seat'],'ready':True})
        call(key,base+'/launch','POST',{})
    view=call(key,engine+'/view');(R/'qa'/('before-'+key+'.json')).write_text(json.dumps(view))
    # Organizer still has no narrative authority, despite owning this party.
    call(key,base+'/audit',expected=403)
    for route in ['','/gm-regie','/world-memory','/slots','/debug']:
        call(key,engine+route,expected=403)
    call(key,engine+'/ai-costs/%2e%2e/%2e%2e/gm-regie',expected=403)
    call('c',base,expected=403)
    proof[key]={'space':x['space'],'party':x['party'],'native':x['native'],'actor':x['actor'],'seat':x['seat'],'organizer_audit':403,'canonical_paths':403,'outsider':403}
(R/'qa/context.json').write_text(json.dumps(contexts));(R/'qa/game-api-proof.json').write_text(json.dumps(proof,indent=2));print('Two native parties opened, legitimate player projections and organizer/outsider denials verified.')
