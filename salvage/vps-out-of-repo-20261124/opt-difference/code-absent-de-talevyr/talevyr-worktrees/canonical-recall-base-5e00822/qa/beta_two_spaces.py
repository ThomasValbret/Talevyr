"""Normal invitation: manager A plays in B; no extra space or omniscience."""
exec(open('qa/beta_live_recipe.py').read().split("if not (R/'qa/context.json').exists():")[0])
from beta import store as s
x=json.loads((R/'qa/context.json').read_text());sp=x['b']['space'];base='/spaces/'+sp
p=call('b',base+'/parties','POST',{'name':'RECETTE SYNTHÉTIQUE deux appartenances','requestId':'qa13-two-memberships','humanPlayers':2,'settingGenre':'fantasy'});party=p['id'];pb=base+'/parties/'+party
invite=call('b',pb+'/invitations','POST',{});call('a','/redeem','POST',{'code':invite['code']})
call('b',pb+'/prepare','POST',{})
for who in ['a','b']:
    r=clients[who].get(BASE+'/play',params={'space':sp,'party':party});assert r.status_code==200
    with s.db() as c:
        native=c.execute('SELECT native FROM parties WHERE id=?',(party,)).fetchone()[0];seat=c.execute('SELECT seat FROM participants WHERE party=? AND user=?',(party,credentials[who]['id'])).fetchone()[0]
    e=pb+'/engine/api/play/sessions/'+native
    if call(who,pb)['status']!='playable':
        call(who,e+'/lobby/bio','POST',{'seatId':seat,'bio':'RECETTE SYNTHÉTIQUE : je participe comme joueur, sans droits narratifs.'});call(who,e+'/lobby/ready','POST',{'seatId':seat,'ready':True})
call('b',pb+'/launch','POST',{})
call('a',pb+'/prepare','POST',{},expected=403);call('a',pb+'/audit',expected=403)
assert call('a',pb)['organize'] is False
with s.db() as c:assert c.execute('SELECT count(*) FROM spaces').fetchone()[0]==2
x['player_b']={'space':sp,'party':party,'native':native};(R/'qa/context.json').write_text(json.dumps(x));print('Manager A is player in B, native action projection available; no organization/narrative elevation or third space.')
