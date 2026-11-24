"""Metadata-only bridge from authoritative attempts to the existing Chiasme outbox.

Unknown usage remains reserved locally. Schema 2 has no qualified replacement
contract for an already acknowledged unknown event: it is therefore not exported
as a second, newly billed event once usage arrives. We finalize each known
attempt once with a stable run and attempt ID; delivery retries reuse that batch.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from beta import finance, store
from qa.cost_telemetry import CostRun, JsonlQueue, _to_chiasme_batch, _file_lock


def spool():return store.ROOT/'finance-cost-outbox'


def queue_attempt(ident):
    with finance.db() as c:
        row=c.execute('SELECT a.*,f.owner,f.space,f.party,f.native,f.credential,f.grant_id,f.cost_nusd,f.bound_nusd,f.command FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE a.id=?',(ident,)).fetchone()
    if not row:return {'queued':False,'reason':'attempt_missing'}
    if row['status']=='not_sent':return {'queued':False,'reason':'proven_not_sent'}
    if row['cost_nusd'] is None:
        return {'queued':False,'reason':'usage_unknown_retained_locally','attempt_id':ident,'reservation_nusd':row['bound_nusd']}
    payload=json.loads(row['payload']);request=payload.get('request') or {};response=payload.get('response') or {}
    run_id='beta-attempt-'+ident
    out=spool();out.mkdir(parents=True,exist_ok=True,mode=0o700)
    # Serializes creation/finalization of this exact immutable delivery envelope.
    with _file_lock(out/(run_id+'.bridge.lock')):
        run=CostRun(run_id=run_id,runner_id='beta-controlled-transport',scenario='Inférence de partie bêta — métadonnées financières uniquement',spool=out)
        if run.already_acked:return {'queued':False,'acknowledged':True,'attempt_id':ident,'run_id':run_id}
        current=run._read()
        if current.get('report') is None:
            meta={'owner_user_id':row['owner'],'space_id':row['space'],'party_id':row['party'],'branch_id':row['native'],'credential_id':row['credential'],'grant_id':row['grant_id'],'estimated_nusd':row['cost_nusd'],'reservation_nusd':0,'currency':'USD','pricing_date':payload.get('pricingDate'),'requested_mode':request.get('service_tier','default'),'simulation':bool(payload.get('simulation')),'source_run_hash':hashlib.sha256(str(row['run']).encode()).hexdigest(),'command_hash':hashlib.sha256(str(row['command']).encode()).hexdigest(),'source_step_hash':hashlib.sha256(str(row['step'] or '').encode()).hexdigest()}
            run.record_attempt(attempt_id=ident,role=row['phase'],step_id=('step-'+hashlib.sha256(str(row['step']).encode()).hexdigest()) if ':' in str(row['step']) else row['step'] or 'step-uncaptured',provider='openai',model=response.get('model') or request.get('model') or 'unknown',mode=response.get('service_tier') or 'unknown',status=row['status'],provider_request_id=None,usage=payload.get('usage') or response.get('usage'),occurred_at=row['started'],financial_meta=meta)
            run.finalize('Métadonnées financières de la tentative '+ident+'. Estimation locale, pas une facture. Fiction, requêtes, réponses, alias et secrets exclus.',incomplete=False)
        JsonlQueue(run.queue_path).enqueue(_to_chiasme_batch(run._read()))
    return {'queued':True,'attempt_id':ident,'run_id':run_id}


def synchronize(*, flush=False, endpoint=None, write_token=None, sender=None):
    """Network only when explicitly requested by the existing delivery runner."""
    with finance.db() as c:ids=[r[0] for r in c.execute('SELECT a.id FROM attempts a JOIN financial_context f ON f.attempt=a.id ORDER BY a.started,a.id')]
    results=[]
    for ident in ids:
        result=queue_attempt(ident)
        if flush and result.get('queued'):
            run=CostRun(run_id=result['run_id'],runner_id='beta-controlled-transport',scenario='Inférence de partie bêta — métadonnées financières uniquement',spool=spool())
            result.update(run.flush(endpoint=endpoint,write_token=write_token,sender=sender))
        results.append(result)
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--flush',action='store_true');args=parser.parse_args()
    print(json.dumps(synchronize(flush=args.flush),ensure_ascii=False))
