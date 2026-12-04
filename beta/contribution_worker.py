"""Bounded inbox consumer. Serialized per party; never retries uncertain sends.

CLI: python -m beta.contribution_worker [--once]. No portal import: a consumer
must not overwrite the serving portal's identity. Provider authority stays14.
"""
import fcntl,hashlib,json,os,time,uuid
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
import httpx
from fastapi import HTTPException
from beta import store as s
from beta.operations import Operation
from beta.contributions import canonical,dependencies,actor_access,OPEN,CANCELLABLE


def bindings():
    def backend(space,path,method='GET',body=None,headers=None,context=None):
        uuid.UUID(space);root=s.SPACES_ROOT/space
        with s.db() as db:space_row=db.execute('SELECT status FROM spaces WHERE id=?',(space,)).fetchone()
        if not space_row or space_row['status']!='ready':raise HTTPException(503,'Espace indisponible.')
        token=(root/'bridge').read_text().strip()
        if context and context.get('party') and path.startswith('/api/play/sessions/'):
            from beta import finance
            context={**context,'policy':json.dumps(finance.policies(context['party']),separators=(',',':'))}
        with httpx.Client(transport=httpx.HTTPTransport(uds=str(root/'run/engine.sock')),base_url='http://engine',timeout=90) as c:
            return c.request(method,path,json=body,headers={'X-Beta-Bridge':token,**(headers or {}),**{'X-Beta-'+k:v for k,v in (context or {}).items()}})
    def checked(r):
        if r.status_code>=400:
            if r.status_code in (401,403,404,409,422):raise HTTPException(r.status_code,r.json().get('detail','Opération refusée.'))
            raise HTTPException(503,'Le moteur est indisponible; issue à vérifier.')
        return r.json()
    def call_party(p,suffix,method='GET',body=None,cap=None,headers=None,u=None):
        return backend(p['space'],'/api/play/sessions/'+p['native']+suffix,method,body,{'X-Table-Capability':cap or p['op'],**(headers or {})},{'account':u['id'] if u else '', 'space':p['space'],'party':p['id']})
    return SimpleNamespace(backend=backend,checked=checked,call_party=call_party)


def _resolution_belongs_to_contribution(lr, *, command_id='', contribution_id=''):
    """True only when lastResolution is attested for this contribution/command.

    A stale lastResolution left by a prior command must never decide the next
    contribution's outcome — neither success nor failure may leak across ids.
    """
    if not isinstance(lr,dict) or not lr:
        return False
    wanted={m for m in (str(command_id or '').strip(),str(contribution_id or '').strip()) if m}
    if not wanted:
        return False
    rid=str(lr.get('requestId') or lr.get('commandId') or lr.get('contributionId') or '').strip()
    return bool(rid) and rid in wanted


def _contribution_processing_outcome(result, *, command_id='', contribution_id=''):
    """Distinguish narrative success from recoverable unavailability notices.

    An HTTP 200 with fault_containment / technicalFailure is not a successful turn.
    Outcome is scoped to this contribution's resolution / requestId / commandId —
    never contaminated by an older contribution's failure or success.
    """
    if not isinstance(result,dict):
        return 'done','Traitement terminé; consultez le résultat et les éventuelles demandes de la table.'
    state=result.get('state') if isinstance(result.get('state'),dict) else {}
    lr=result.get('lastResolution') if isinstance(result.get('lastResolution'),dict) else None
    if lr is None:
        lr=state.get('lastResolution') if isinstance(state.get('lastResolution'),dict) else {}
    if not isinstance(lr,dict):
        lr={}
    # Markers are only the CURRENT contribution — never a stale lastResolution id.
    markers={m for m in (str(command_id or '').strip(),str(contribution_id or '').strip()) if m}
    if _resolution_belongs_to_contribution(lr,command_id=command_id,contribution_id=contribution_id):
        status=str(lr.get('status') or '')
        phase=str(lr.get('phase') or '')
        if status in {'unconfirmed_response','unconfirmed_mutation'} or phase=='technical_failure':
            return 'needs_confirmation','Réponse narrative non confirmée (indisponibilité récupérable). Reformulez ou réessayez; aucun tour réussi n’est enregistré.'
        beat=lr.get('conversationBeat') if isinstance(lr.get('conversationBeat'),dict) else {}
        if str(beat.get('status') or beat.get('responseRoute') or '')=='provider_unavailable':
            return 'needs_confirmation','Réponse de personnage indisponible. Aucune parole attribuée; réessayez lorsque le fournisseur est disponible.'
        # Owned, non-technical lastResolution belongs to THIS turn.
        if status or phase or beat:
            return 'done','Traitement terminé; consultez le résultat et les éventuelles demandes de la table.'
    hist=state.get('history') if isinstance(state.get('history'),list) else []
    scoped=[]
    for row in reversed(hist[-12:]):
        if not isinstance(row,dict):
            continue
        details=row.get('details') if isinstance(row.get('details'),dict) else {}
        rid=str(details.get('requestId') or details.get('commandId') or details.get('contributionId') or '').strip()
        if markers:
            if rid and rid in markers:
                scoped.append(row)
            # Unscoped or foreign history rows cannot decide this contribution's outcome.
            continue
        # Without markers, refuse to use global history for technical defaults.
    for row in scoped:
        source=str(row.get('source') or '')
        details=row.get('details') if isinstance(row.get('details'),dict) else {}
        if source=='fault_containment_minimum_continuity' or (details.get('technicalFailure') and row.get('kind')=='gm'):
            return 'needs_confirmation','Le MJ n’a pas pu confirmer la réponse. Contribution conservée sans tour narratif réussi.'
        if source=='provider_unavailable_notice':
            return 'needs_confirmation','Réponse de personnage indisponible. Aucune parole attribuée; réessayez.'
    return 'done','Traitement terminé; consultez le résultat et les éventuelles demandes de la table.'


def update(seq,status,reason,*,result=None):
    if result is not None:
        from branch_demo.regie import clean
        result=clean(result)
    with s.db() as c:
        row=c.execute('SELECT status,reason FROM contributions WHERE seq=?',(seq,)).fetchone()
        if not row or row['status']=='cancelled':return
        if row['status']==status and row['reason']==reason and result is None:return
        c.execute('UPDATE contributions SET status=?,reason=?,updated=?,result=coalesce(?,result),finished=CASE WHEN ? IN (\'done\',\'needs_confirmation\') THEN ? ELSE finished END WHERE seq=?',(status,reason,time.time(),canonical(result) if result is not None else None,status,time.time(),seq))


def fresh(row):
    with s.db() as c:
        u=c.execute('SELECT * FROM users WHERE id=?',(row['user'],)).fetchone()
        if not u:raise HTTPException(403,'Auteur indisponible.')
        u=dict(u);p,m=actor_access(c,u,row['space'],row['party'])
        if p['native']!=row['native']:raise HTTPException(409,{'code':'restored_branch','message':'Une reprise de sauvegarde a remplacé la version de la partie. Votre texte reste conservé; aucun traitement n’a été engagé.'})
        if m['actor']!=row['actor']:raise HTTPException(409,'Le personnage associé a changé. Confirmez une nouvelle intention.')
        return u,p,m


def mark_operation_uncertain(row):
    with s.db() as c:c.execute("UPDATE party_operations SET status='uncertain',error='Issue de contribution incertaine; aucun nouvel envoi automatique.' WHERE party=? AND command=? AND status='running'",(row['party'],row['native_command']))


def reconcile(api,row):
    """Only read an existing native receipt. Never call the command again."""
    try:u,p,m=fresh(row)
    except HTTPException:
        # Keep transport uncertainty separately; revoked users receive no result.
        update(row['seq'],'uncertain','Issue engagée à vérifier; droits ou branche modifiés. Aucun renvoi automatique.')
        return
    env=json.loads(row['envelope'] or '{}')
    if not env:
        update(row['seq'],'uncertain','Enveloppe engagée non attestée; intervention nécessaire, aucun renvoi automatique.');mark_operation_uncertain(row);return
    try:
        receipt=api.checked(api.backend(row['space'],'/__beta/contribution-receipt','POST',{'session':row['native'],'command':row['native_command'],'actor':row['actor'],'capability':env['capability']}))
    except (HTTPException,httpx.HTTPError,KeyError):
        update(row['seq'],'uncertain','Le reçu du traitement ne peut pas être vérifié; aucun renvoi automatique.');mark_operation_uncertain(row);return
    if receipt.get('commandStatus')!='completed':
        # A durable dispatch marker proves admission, not continuing execution.
        # Missing, abandoned or merely running SQL metadata after a process
        # restart cannot attest that the original transport is still alive.
        update(row['seq'],'uncertain','Issue du traitement non confirmée par un reçu achevé; aucun renvoi automatique.')
        mark_operation_uncertain(row)
        return
    try:
        fresh(row)
        from branch_demo.regie import clean
        recovered=clean(receipt.get('result') or {})
        status, reason = _contribution_processing_outcome(
            recovered, command_id=row['native_command'], contribution_id=row['id'],
        )
        if status == 'done':
            reason = 'Résultat retrouvé dans le reçu natif; aucun nouvel envoi.'
        with s.db() as c:
            # Rights are rechecked in the same short finalization transaction.
            actor_access(c,u,row['space'],row['party'])
            current=c.execute('SELECT native FROM parties WHERE id=?',(row['party'],)).fetchone()
            if current['native']!=row['native']:raise HTTPException(409,'Branche modifiée.')
            c.execute("UPDATE contributions SET status=?,reason=?,result=?,updated=?,finished=? WHERE seq=?",(status,reason,canonical(recovered),time.time(),time.time(),row['seq']))
            c.execute("UPDATE party_operations SET status='done',result=?,error='' WHERE party=? AND command=?",(canonical(recovered),row['party'],row['native_command']))
    except HTTPException:
        update(row['seq'],'uncertain','Résultat natif conservé; livraison bloquée par les droits ou le contexte actuels.')


def process_row(api,row):
    if (s.ROOT/'maintenance').exists():return
    if row['status'] in ('dispatching','uncertain'):
        reconcile(api,row);return
    try:
        u,p,m=fresh(row)
        if p['status'] not in ('playable',):
            update(row['seq'],'waiting','La partie est en préparation, pause ou recrutement.');return
        payload=json.loads(row['payload'])
        probe=api.checked(api.backend(p['space'],'/__beta/contribution-context','POST',{'session':p['native'],'actor':row['actor'],'type':row['type'],'payload':payload}))
        wanted=dependencies(json.loads(row['observed_context']),row['actor'],row['type'],payload)
        if probe.get('dependencies')!=wanted:
            update(row['seq'],'needs_confirmation','La scène, votre position ou votre destinataire a changé. Relisez la situation puis formulez une nouvelle intention.');return
        if not probe.get('eligible'):
            update(row['seq'],'waiting',str(probe.get('reason') or 'Une intervention de jeu est nécessaire avant le traitement.'));return
        # Re-read under the admission transaction, below: a probe itself grants
        # neither authority nor a native revision exemption.
        u,p,m=fresh(row)
    except HTTPException as exc:
        reason = exc.detail['message'] if isinstance(exc.detail,dict) and exc.detail.get('code')=='restored_branch' else ('Vos droits, votre personnage ou la branche ont changé; traitement non engagé.' if exc.status_code<500 else 'Moteur temporairement indisponible; contribution conservée.')
        update(row['seq'],'needs_confirmation' if exc.status_code<500 else 'waiting',reason);return
    except httpx.HTTPError:
        update(row['seq'],'waiting','Moteur temporairement indisponible; contribution conservée.');return
    suffix='/action' if row['type']=='scene' else '/round/question'
    body={'actorId':row['actor'],'text':row['text'],**payload}
    envelope={'native':p['native'],'path':suffix,'body':body,'capability':m['cap'],
              'headers':{'X-Command-Id':row['native_command'],'X-Expected-Revision':str(probe['revision']),'X-Contribution-Id':row['id']},
              'dependencies':probe['dependencies'],'preparedAt':time.time()}
    op=Operation(u,p,row['native_command'],'contribution:'+row['type'],{'id':row['id'],'native':row['native'],'body':body},play=True,replay_safe=False)
    try:
        # A prior process that died before the durable dispatch barrier could
        # not have sent the RPC. Do not confuse its short prepare intent with
        # an engaged/uncertain transport; retain all real financial attempts.
        with s.db() as c:
            c.execute("UPDATE party_operations SET status='rejected',error='Préparation interrompue avant engagement, aucun envoi.' WHERE party=? AND command=? AND status IN ('running','uncertain') AND EXISTS (SELECT 1 FROM contributions WHERE seq=? AND status IN ('received','waiting'))",(row['party'],row['native_command'],row['seq']))
        if (s.ROOT/'maintenance').exists():return
        op.reserve()
        if op.cached is not None:
            status, reason = _contribution_processing_outcome(
                op.cached, command_id=row['native_command'], contribution_id=row['id'],
            )
            update(row['seq'],status,'Reçu de traitement retrouvé.' if status=='done' else reason,result=op.cached);return
        op.prepare(envelope)
        with s.db() as c:
            c.execute('BEGIN IMMEDIATE');current,member=actor_access(c,u,p['space'],p['id'])
            if current['native']!=row['native'] or member['actor']!=row['actor']:raise HTTPException(409,'Contexte modifié avant engagement.')
            maintenance=(s.ROOT/'maintenance').exists()
            changed=0 if maintenance else c.execute("UPDATE contributions SET status='dispatching',reason='Traitement engagé.',envelope=?,dispatch_started=?,updated=? WHERE seq=? AND status IN ('received','waiting')",(canonical(envelope),time.time(),time.time(),row['seq'])).rowcount
        if not changed:
            if maintenance:
                with s.db() as c:c.execute("UPDATE party_operations SET status='rejected',error='Maintenance avant engagement; aucun envoi.' WHERE party=? AND command=?",(row['party'],row['native_command']))
            else:op.finish({'cancelledBeforeDispatch':True})
            return
        result=api.checked(api.call_party(p,suffix,'POST',body,cap=m['cap'],headers=envelope['headers'],u=u));op.ack=True
        from branch_demo.regie import clean
        result=clean(result)
        outcome_status,outcome_reason=_contribution_processing_outcome(
            result,command_id=str(row.get('native_command') or ''),contribution_id=str(row.get('id') or ''),
        )
        def finish(c):
            current,member=actor_access(c,u,p['space'],p['id'])
            if current['native']!=row['native'] or member['actor']!=row['actor']:raise HTTPException(409,'Contexte modifié après traitement.')
            c.execute("UPDATE contributions SET status=?,reason=?,result=?,updated=?,finished=? WHERE seq=?",(outcome_status,outcome_reason,canonical(result),time.time(),time.time(),row['seq']))
        op.finish(result,finish)
    except (HTTPException,httpx.HTTPError) as exc:
        with s.db() as c:stored=c.execute('SELECT * FROM contributions WHERE seq=?',(row['seq'],)).fetchone()
        if stored and stored['status']=='dispatching':
            if isinstance(exc,HTTPException) and exc.status_code<500 and not op.ack:
                # A definite native rejection is a decision, not an unknowable
                # lost response. Its frozen command is never silently retried.
                update(row['seq'],'needs_confirmation','Le moteur a refusé cette demande. Relisez la table et confirmez une nouvelle intention; aucun renvoi automatique.')
                with s.db() as c:c.execute("UPDATE party_operations SET status='rejected',error='Refus natif explicite; aucun rejeu automatique.' WHERE party=? AND command=?",(row['party'],row['native_command']))
            else:
                # A lost transport response may hide a committed effect. There
                # is no automatic resubmission or new expected revision.
                update(row['seq'],'uncertain','Issue du traitement non confirmée. Recherche du reçu natif, sans nouvel envoi.')
                mark_operation_uncertain(row)
                reconcile(api,dict(stored))
        elif not op.completed:
            if isinstance(exc,HTTPException) and exc.status_code==409:
                update(row['seq'],'waiting','Une opération de la partie doit être terminée ou réconciliée.')
            else:update(row['seq'],'needs_confirmation','Droits ou contexte modifiés avant traitement; aucune conséquence envoyée.')
            with s.db() as c:c.execute("UPDATE party_operations SET status='rejected',error='Non envoyé' WHERE party=? AND command=? AND status='running'",(row['party'],row['native_command']))


def process_party(api,party):
    """Take the existing exclusion for each candidate, releasing on a wait.

    Ineligible contributions do not hold a lock while awaiting a die, initiative
    or clarification. Subsequent candidates (including knowledge questions) may
    be eligible; there is no requirement to wait for every player.
    """
    if (s.ROOT/'maintenance').exists():return False
    folder=s.ROOT/'party-locks';folder.mkdir(exist_ok=True,mode=0o700)
    uuid.UUID(party)
    with s.db() as c:seqs=[x[0] for x in c.execute("SELECT seq FROM contributions WHERE party=? AND status IN ('received','waiting','dispatching','uncertain') ORDER BY seq LIMIT 100",(party,))]
    for seq in seqs:
        with (folder/(party+'.lock')).open('a') as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:return False
            with s.db() as c:row=c.execute('SELECT * FROM contributions WHERE seq=?',(seq,)).fetchone()
            if not row or row['status'] not in OPEN:continue
            try:process_row(api,dict(row))
            except Exception as exc:
                with s.db() as c:stored=c.execute('SELECT status FROM contributions WHERE seq=?',(seq,)).fetchone()
                if stored and stored['status'] in ('dispatching','uncertain'):
                    update(seq,'uncertain','Issue technique non confirmée; aucun nouvel envoi automatique.');mark_operation_uncertain(dict(row))
                elif stored and stored['status'] in CANCELLABLE:
                    update(seq,'needs_confirmation','Incident technique avant engagement; contribution conservée, intervention nécessaire.')
                    with s.db() as c:c.execute("UPDATE party_operations SET status='rejected',error='Incident avant engagement; aucun envoi.' WHERE party=? AND command=? AND status='running'",(row['party'],row['native_command']))
                with s.db() as c:s.event(c,row['user'],'contribution_fault',row['space'],row['party'],{'contribution':row['id'],'exceptionType':type(exc).__name__})
            with s.db() as c:status=c.execute('SELECT status FROM contributions WHERE seq=?',(seq,)).fetchone()[0]
            if status in ('dispatching','uncertain'):break
    return True


def run_once(api=None):
    api=api or bindings()
    with s.db() as c:parties=[x[0] for x in c.execute("SELECT DISTINCT party FROM contributions WHERE status IN ('received','waiting','dispatching','uncertain') ORDER BY party")]
    with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda p:process_party(api,p),parties))


def main():
    import sys
    s.init()
    if '--once' in sys.argv:run_once();return
    # Acquire the singleton before identity publication: a rejected second
    # daemon must not overwrite the actual serving worker's PID attestation.
    with (s.ROOT/'contribution-worker.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        from beta import contributions
        from beta.serving_identity import atomic_write_json
        source=Path(__file__).resolve();files=[source,Path(contributions.__file__).resolve(),Path(s.__file__).resolve(),source.with_name('operations.py'),source.with_name('contribution_context.py')]
        identity={'pid':os.getpid(),'sha':os.environ.get('TALEVYR_APP_SHA','development'),'modules':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
        # Published only after the singleton lock; import of this module never writes.
        atomic_write_json(s.ROOT/'contribution-worker-identity.json', identity)
        api=bindings();inflight={};cursor=0
        with ThreadPoolExecutor(max_workers=4) as pool:
            while True:
                if not (s.ROOT/'maintenance').exists():
                    with s.db() as c:parties=[x[0] for x in c.execute("SELECT DISTINCT party FROM contributions WHERE status IN ('received','waiting','dispatching','uncertain') ORDER BY party")]
                    # Reclaim finished slots first; rotate technical selection
                    # so four waiting parties cannot starve the fifth forever.
                    for party,future in list(inflight.items()):
                        if future.done():
                            try:future.result()
                            except Exception:pass
                            del inflight[party]
                    if parties:
                        start=cursor % len(parties)
                        ordered=parties[start:]+parties[:start]
                        examined=0
                        for party in ordered:
                            if len(inflight)>=4:break
                            examined+=1
                            if party not in inflight:inflight[party]=pool.submit(process_party,api,party)
                        cursor=(start+max(1,examined)) % len(parties)
                time.sleep(1)

if __name__=='__main__':main()
