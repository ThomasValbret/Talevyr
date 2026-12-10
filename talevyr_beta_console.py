"""Interactive beta portal client. No native bypass, automatic dice or provider key."""
from __future__ import annotations
import argparse
import getpass
import json
import re
import sys
import time
import uuid
from urllib.parse import quote

import httpx
from talevyr_console import clean_terminal, display, safe_server, ConsoleError

MODES={'/action':'declared_intent','/parole':'roleplay_utterance','/table':'table_talk'}
HELP="""Texte libre : interprétation auto. /action texte · /parole texte · /table texte
/pnj ID texte : parole adressée (PNJ ou PJ) · /question texte? : savoir privé
/voir · /fiche · /recu ID · /boite · /des [ID] : jet demandé, explicitement
/bio texte · /pret · /preparer : un tick · /lancer
/sauver · /restaurer ID · /reconnecter : relire la branche active
/aide · /quitter
Aucun envoi automatique ni réémission après perte de réponse. /recu ID ou /boite pour relire."""
class BetaError(ConsoleError):
    pass

def ident(value):
    try:
        if str(uuid.UUID(value)) != value:
            raise ValueError()
    except (ValueError,TypeError,AttributeError):
        raise BetaError('UUID espace/partie/sauvegarde invalide.') from None
    return value

class BetaConsole:
    def __init__(self, server, space, party, *, ca=True, transport=None, emit=print):
        self.server=safe_server(server)
        if not self.server.startswith('https://'):
            raise BetaError('La bêta utilise HTTPS (cookie sécurisé).')
        self.space,self.party=ident(space),ident(party)
        self.base='/api/beta/spaces/'+space+'/parties/'+party
        self.http=httpx.Client(base_url=self.server,verify=ca,follow_redirects=False,
                               trust_env=False,timeout=650,transport=transport)
        self.csrf='';self.ctx={};self.actor='';self.emit=emit

    def close(self):
        self.http.close()

    def call(self, method, path, *, body=None, expected=200, command=None, revision=None, raw=False):
        headers={'Origin':self.server,'X-Beta-CSRF':self.csrf}
        if command:
            headers['X-Command-Id']=command
        if revision is not None:
            headers['X-Expected-Revision']=str(revision)
        try:
            response=self.http.request(method,path,json=body,headers=headers)
        except httpx.HTTPError:
            raise BetaError('Réponse non confirmée. Ne renvoyez pas la commande ; consultez son reçu ou le portail.') from None
        if response.status_code!=expected:
            # Never print a server body (it might echo an input or a secret).
            raise BetaError(f'HTTP {response.status_code}. Relisez le reçu, la branche ou les droits ; aucun rejeu automatique.')
        if raw:
            return response.text
        try:
            return response.json()
        except ValueError:
            raise BetaError('Réponse illisible ; aucun rejeu automatique.') from None

    def login(self,name,password):
        row=self.call('POST','/api/beta/login',body={'name':name,'password':password})
        self.csrf=row['csrf']
        return self.reconnect()

    def reconnect(self):
        # Same immutable binding as the browser. No capability ever leaves the portal.
        from urllib.parse import urlencode
        html=self.call('GET','/play?'+urlencode({'space':self.space,'party':self.party}),raw=True)
        match=re.search(r'const ctx=(\{.*?\});',html)
        if not match:
            raise BetaError('Contexte de jeu absent ; ouvrez la partie dans le portail.')
        ctx=json.loads(match.group(1))
        if ctx.get('space')!=self.space or ctx.get('party')!=self.party or not ctx.get('actor') or not ctx.get('native'):
            raise BetaError('Contexte de siège incompatible.')
        self.ctx=ctx;self.actor=ctx['actor']
        return self.view()

    def ep(self,suffix):
        return self.base+'/engine/api/play/sessions/'+quote(self.ctx['native'],safe='')+suffix

    def view(self):
        return self.call('GET',self.ep('/view'))

    def receipt(self,receipt_id):
        if not re.fullmatch(r'[A-Za-z0-9_-]{8,80}',receipt_id):
            raise BetaError('Identifiant de contribution invalide.')
        return self.call('GET',self.base+'/contributions/'+receipt_id)

    def submit(self,text,*,mode='auto',target='',private=False):
        if not text.strip() or len(text)>2000 or (private and not text.strip().endswith('?')):
            raise BetaError('Texte requis (2000 caractères maximum) ; question privée terminée par ?.')
        v=self.view()
        rid=uuid.uuid4().hex
        payload={} if private else {'expressionMode':mode}
        if target:
            payload['addressedToActorId']=target
        body={'id':rid,'native':self.ctx['native'],'actorId':self.actor,
              'type':'private_question' if private else 'scene','text':text,
              'revision':v['authority']['revision'],'payload':payload,
              'audience':'private_self' if private else 'table'}
        # Print before POST so a lost response can be reconciled, even on Ctrl-C.
        self.emit('Contribution '+rid+' — conserver cet identifiant.')
        result=self.call('POST',self.base+'/contributions',body=body,expected=201)
        return result

    def wait(self,receipt_id,*,seconds=650):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            row=self.receipt(receipt_id)
            if row['status'] not in {'received','dispatching'}:
                return row # waiting may require a human die, clarification or explicit yield
            time.sleep(1)
        raise BetaError('Reçu non terminal ; /recu '+receipt_id+' pour poursuivre la lecture.')

    def write(self,path,body,*,engine=False,revision=None):
        command=uuid.uuid4().hex
        self.emit('Commande '+command+' — aucun renvoi automatique.')
        if engine and revision is None:
            revision=self.view()['authority']['revision']
        return self.call('POST',self.ep(path) if engine else self.base+path,
                         body=body,command=command,revision=revision)

    def roll(self,rid=''):
        view=self.view()
        pending=[r for r in view.get('view',{}).get('pendingRollRequests',[])
                 if r.get('actorId')==self.actor and (not rid or r.get('id')==rid)]
        if len(pending)!=1:
            raise BetaError('Aucun jet unique demandé : /voir puis /des ID.')
        row=pending[0]
        return self.write('/roll',{'actorId':self.actor,'requestId':row['id'],'formula':row['formula']},engine=True,revision=view['authority']['revision'])

    def execute(self,line):
        op,_,rest=line.strip().partition(' ')
        rest=rest.strip()
        if op=='/voir':return self.view()
        if op=='/reconnecter':return self.reconnect()
        if op=='/fiche':
            from talevyr_console import own_actor
            return {'character':own_actor(self,self.view())}
        if op=='/boite':return self.call('GET',self.base+'/contributions')
        if op=='/recu':return self.receipt(rest)
        if op=='/des':return self.roll(rest)
        if op=='/bio':
            if not rest:raise BetaError('Biographie requise.')
            return self.write('/lobby/bio',{'seatId':self.ctx['seat'],'bio':rest},engine=True)
        if op=='/pret':return self.write('/lobby/ready',{'seatId':self.ctx['seat'],'ready':True},engine=True)
        if op=='/preparer':return self.write('/prepare',{})
        if op=='/lancer':return self.write('/launch',{})
        if op=='/sauver':
            cid=uuid.uuid4().hex;self.emit('Sauvegarde commande '+cid)
            return self.call('POST',self.base+'/save',body={'commandId':cid})
        if op=='/restaurer':
            cid=uuid.uuid4().hex;self.emit('Restauration commande '+cid)
            result=self.call('POST',self.base+'/restore',body={'saveId':ident(rest),'commandId':cid})
            self.emit('Branche changée ; /reconnecter avant une autre contribution.')
            return result
        if op=='/question':result=self.submit(rest,private=True)
        elif op=='/pnj':
            target,_,words=rest.partition(' ')
            if not target or not words:raise BetaError('/pnj ID texte')
            result=self.submit(words,mode='roleplay_utterance',target=target)
        elif op in MODES:result=self.submit(rest,mode=MODES[op])
        elif op.startswith('/'):raise BetaError('Commande inconnue. /aide')
        else:result=self.submit(line.strip())
        return self.wait(result['id'])

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('server','space','party','user'):
        p.add_argument('--'+name,required=True)
    p.add_argument('--ca',help='CA de confiance pour une instance de recette')
    args=p.parse_args(argv)
    client=None
    try:
        client=BetaConsole(args.server,args.space,args.party,ca=args.ca or True)
        display(client.login(args.user,getpass.getpass('Mot de passe bêta : ')))
        print(HELP)
        while True:
            try:line=input('Talevyr > ').strip()
            except (EOFError,KeyboardInterrupt):break
            if line=='/quitter':break
            if line=='/aide':print(HELP);continue
            if not line:continue
            try:
                result=client.execute(line)
                if isinstance(result,dict) and 'state' in result:display(result)
                else:print(clean_terminal(json.dumps(result,ensure_ascii=False,indent=2)))
            except (ConsoleError,KeyboardInterrupt) as exc:
                print(clean_terminal(str(exc) or 'Interruption : consultez le reçu avant toute nouvelle action.'),file=sys.stderr)
        return 0
    except (ConsoleError,KeyError,ValueError) as exc:
        print(clean_terminal(str(exc) if isinstance(exc,ConsoleError) else 'Contexte bêta invalide.'),file=sys.stderr)
        return 1
    finally:
        if client:client.close()

if __name__=='__main__':raise SystemExit(main())
