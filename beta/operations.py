"""Per-party exclusion and durable receipts, never a SQLite lock across engine I/O.
A process crash releases flock, not the uncertain intent: only its same key may
reconcile against the native idempotency receipt. Other parties remain usable.
"""
import fcntl,json,uuid
from contextlib import contextmanager
from fastapi import HTTPException
from beta import store as s

class Operation:
    def __init__(self,u,p,key,kind,payload,organize=False,play=False,replay_safe=True,gm=False):
        self.u=u;self.p=p;self.key=key;self.kind=kind;self.payload=json.dumps(payload,sort_keys=True,ensure_ascii=False);self.organize=organize;self.play=play;self.completed=False;self.cached=None;self.plan={};self.prior_uncertain=False;self.ack=False;self.replay_safe=replay_safe;self.gm=gm
    def check(self,c):
        s.membership(c,self.u,self.p['space'],self.organize)
        if self.gm:s.require_party_gm(c,self.u,self.p['space'],self.p['id'])
        current=c.execute('SELECT * FROM parties WHERE id=? AND space=?',(self.p['id'],self.p['space'])).fetchone()
        if current and not current['native']:raise HTTPException(409,'Création de partie en cours; reprendre sa demande initiale avant de jouer.')
        if not current or current['native']!=self.p['native']:raise HTTPException(409,'La branche de cette partie a changé. Relisez la partie avant de renvoyer.')
        if self.play:
            member=c.execute('SELECT active FROM participants WHERE party=? AND user=?',(self.p['id'],self.u['id'])).fetchone()
            if not member or not member[0]:raise HTTPException(403,'Participation révoquée.')
        return current
    def reserve(self):
        with s.db() as c:
            c.execute('BEGIN IMMEDIATE')
            s.membership(c,self.u,self.p['space'],self.organize)
            self.check(c)
            old=c.execute('SELECT * FROM party_operations WHERE party=? AND command=?',(self.p['id'],self.key)).fetchone()
            if old:
                if old['user']!=self.u['id'] or old['kind']!=self.kind or old['payload']!=self.payload:raise HTTPException(409,'Identifiant de commande déjà utilisé pour une autre demande.')
                if old['status']=='reviewed_uncertain':raise HTTPException(409,'Issue examinée sans rejeu. Cette ancienne demande reste close; relisez l’état avant toute nouvelle décision.')
                if old['status'] in ['running','uncertain'] and not self.replay_safe:raise HTTPException(409,'Issue non confirmée sans reçu natif idempotent. Revue opérateur requise; aucun nouvel envoi automatique.')
                result=json.loads(old['result']) if old['result'] else None
                if old['status']=='done' and self.kind=='restore' and result and result.get('native')==self.p['native']:
                    self.cached=result;self.completed=True;return
                self.check(c)
                if old['native']!=self.p['native']:raise HTTPException(409,'Cette demande appartient à une ancienne branche.')
                if old['status']=='done':self.cached=result;self.completed=True;return
                self.prior_uncertain=old['status'] in ['running','uncertain'];self.plan=json.loads(old['plan'] or '{}')
            self.check(c)
            pending=c.execute("SELECT command FROM party_operations WHERE party=? AND status IN ('running','uncertain') AND command!=?",(self.p['id'],self.key)).fetchone()
            if pending:raise HTTPException(409,{'message':'Une opération de cette partie reste à réconcilier. Rejouez son identifiant; aucune nouvelle branche publiée.','operationId':pending[0]})
            c.execute("INSERT INTO party_operations(party,command,kind,native,user,payload,status,result,error,plan) VALUES (?,?,?,?,?,?,'running',NULL,'','{}') ON CONFLICT(party,command) DO UPDATE SET status='running',error=''",(self.p['id'],self.key,self.kind,self.p['native'],self.u['id'],self.payload))
    def prepare(self,plan):
        self.plan=plan
        with s.db() as c:
            c.execute('BEGIN IMMEDIATE');self.check(c)
            c.execute('UPDATE party_operations SET plan=? WHERE party=? AND command=?',(json.dumps(plan),self.p['id'],self.key))
    def finish(self,result,finalize=None):
        with s.db() as c:
            c.execute('BEGIN IMMEDIATE');self.check(c)
            if finalize:finalize(c)
            c.execute("UPDATE party_operations SET status='done',result=?,error='' WHERE party=? AND command=?",(json.dumps(result),self.p['id'],self.key))
        self.completed=True

@contextmanager
def operation(u,p,key,kind,payload,*,organize=False,play=False,replay_safe=True,gm=False):
    uuid.UUID(p['id']);folder=s.ROOT/'party-locks';folder.mkdir(exist_ok=True,mode=0o700)
    lock=(folder/(p['id']+'.lock')).open('a')
    try:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise HTTPException(409,'Une opération est en cours dans cette partie. Les autres espaces restent disponibles.')
        op=Operation(u,p,key,kind,payload,organize,play,replay_safe,gm);op.reserve()
        try:yield op
        except BaseException as error:
            if not op.completed:
                # A lost response/server interruption may hide a successful native commit.
                known_rejection=isinstance(error,HTTPException) and error.status_code<500 and not op.prior_uncertain and not op.ack
                with s.db() as c:c.execute('UPDATE party_operations SET status=?,error=? WHERE party=? AND command=?',('rejected' if known_rejection else 'uncertain','Refus explicite' if known_rejection else 'Issue moteur incertaine; rejouer le même identifiant.',p['id'],key))
            raise
    finally:lock.close()
