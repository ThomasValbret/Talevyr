"""Campaign cost projections over the SAME durable transport attempts as the guard."""
from datetime import datetime,timezone
import json,sqlite3
from decimal import Decimal,InvalidOperation
from branch_demo import regie
from db.database import get_db

ROLE_LABELS={'scenario_plan':'Conception','npc_and_cast':'Distribution','opening_frame':'Ouverture','gm_presenter':'MJ','npc_director':'PNJ','companion_director':'PJ IA','rules_arbiter':'Arbitrage','probe':'Validation de connexion'}

def attach_dedicated(run,sid):
    if not regie.enabled():return
    with regie.db() as c:
        # Reattribute only unowned attempts of this dedicated run; never duplicate
        # a preparation already owned by another campaign or charge copied slots.
        c.execute("UPDATE attempts SET sid=? WHERE run=? AND (sid IS NULL OR sid='')",(sid,run))

def raw_state(sid):
    c=get_db()
    try:
        row=c.execute('SELECT workspace_state,revision FROM sessions WHERE id=?',(sid,)).fetchone()
        if row is None:raise KeyError(sid)
        return json.loads(row['workspace_state']),int(row['revision'] or 0)
    finally:c.close()

def update_sharing(sid,enabled):
    state,_=raw_state(sid);state.setdefault('config',{})['shareAiCosts']=bool(enabled)
    c=get_db()
    try:c.execute('UPDATE sessions SET workspace_state=? WHERE id=?',(json.dumps(state,ensure_ascii=False),sid));c.commit()
    finally:c.close()
    return {'sessionId':sid,'sharingEnabled':bool(enabled)}

def projection(sid,filters=None,*,source_ids=None):
    filters=filters or {};s,revision=raw_state(sid);rows=[];first=None;complete=False
    if regie.enabled():
        with regie.db() as c:
            ids=list(dict.fromkeys(source_ids or [sid]))
            placeholders=','.join('?' for _ in ids)
            source=c.execute('SELECT * FROM attempts WHERE sid IN ('+placeholders+') ORDER BY started,id',ids).fetchall()
            complete=bool(c.execute("SELECT 1 FROM steps WHERE sid IN ("+placeholders+") AND payload LIKE '%/api/play/bootstrap%' LIMIT 1",ids).fetchone())
        for x in source:
            p=json.loads(x['payload'])
            if p.get('currency','USD')!='USD':raise ValueError('Devise non prise en charge : aucune conversion implicite')
            response=p.get('response') or {};usage=p.get('usage') or response.get('usage')
            context=p.get('context') or {};phase=x['phase'] or 'probe'
            group='diagnostic' if context.get('comparison') else ('préparation' if phase in ('scenario_plan','npc_and_cast','opening_frame','probe') else 'jeu')
            d=usage.get('prompt_tokens_details',{}) if isinstance(usage,dict) else {}
            duration=(datetime.fromisoformat(x['ended'])-datetime.fromisoformat(x['started'])).total_seconds() if x['ended'] else None
            row={'attempt_id':x['id'],'run_id':x['run'],'step_id':x['step'],'campaign_id':sid,'started_utc':x['started'],'ended_utc':x['ended'],
                'phase':group,'role':ROLE_LABELS.get(phase,'Autre fonction'),'role_id':phase,'provider':p.get('provider','openai'),'connection_alias':p.get('connectionAlias','Connexion non capturée'),
                'model':response.get('model') or p.get('request',{}).get('model') or 'non capturé','served_mode':response.get('service_tier') or 'non capturé',
                'requested_mode':p.get('request',{}).get('service_tier','non capturé'),'status':x['status'],'duration_seconds':duration,
                'currency':'USD','estimated_cost':x['cost'],'reservation':x['bound'] if x['cost'] is None else None,'usage_raw':usage,
                'input_tokens':usage.get('prompt_tokens') if isinstance(usage,dict) else None,'cached_input_tokens':d.get('cached_tokens'),
                'cache_write_tokens':d.get('cache_write_tokens'),'cache_write_duration':p.get('usageBreakdown',{}).get('cacheWriteDuration','non capturé'),
                'output_tokens':usage.get('completion_tokens') if isinstance(usage,dict) else None,
                'reasoning_tokens':(usage.get('completion_tokens_details') or {}).get('reasoning_tokens') if isinstance(usage,dict) else None,
                'simulation':bool(p.get('simulation',False)),'calculation':p.get('pricingApplied') or 'Borne historique : entrée hors cache lu au plafond 12h Standard .25 USD/M, cache lu .01 USD/M, sortie .50 USD/M; pas une facture','pricing_date':p.get('pricingDate','non capturé'),'pricing_applied':p.get('pricingApplied','borne Standard conservatrice historique'),
                'rates':p.get('ratesAppliedUSDPerMillion') or p.get('ratesStandardUSDPerMillion'),'compute_cost':'non évalué' if p.get('provider') in ('ollama','lm_studio','llama_cpp') else 'sans objet',
                'uncertainty':'usage ou coût non connu; réservation conservée' if x['cost'] is None else 'estimation, pas facture; durée de cache selon compteurs disponibles'}
            first=first or row['started_utc'];rows.append(row)
    origin=None
    if regie.enabled():
        with regie.db() as c:
            for step in c.execute("SELECT sid,payload FROM steps WHERE payload LIKE '%/save%' ORDER BY started"):
                receipt=json.loads(step['payload'])
                if receipt.get('path','').endswith('/save') and (receipt.get('response') or {}).get('sessionId')==sid:
                    origin={'reference':'source-'+__import__('hashlib').sha256(step['sid'].encode()).hexdigest()[:12], 'relationship':'copie de sauvegarde', 'historical_costs_reallocated':False,'source':'reçu natif de sauvegarde capturé'}
                    break
    return merge_projection({'campaign_id':sid,'revision':revision,'sharingEnabled':bool(s.get('config',{}).get('shareAiCosts',False)),'currency':'USD',
        'coverage':{'provenance':origin,'complete_for_this_run':complete,'first_captured_utc':first,'label':'Collecte active avant création; préparation dédiée incluse' if complete else ('Collecte partielle depuis le premier envoi capturé' if rows else 'Historique non instrumenté; aucun coût reconstitué'),
                    'reuse':'Les coûts historiques d’autres campagnes ne sont pas recopiés; aucune clé de répartition inventée.'},
        'rows':rows,'truth':'Estimations USD, jamais facture. Les montants inconnus ne valent pas zéro. Le raisonnement est inclus dans la sortie totale. Temps réel UTC distinct de la fiction et des tours.'},[],filters)

# This is a cost-only projection. Neither additional central ledger rows nor old
# archives may smuggle narrative diagnostics, transport requests, or credentials.
_ROW_FIELDS={'attempt_id','run_id','step_id','campaign_id','party','space','branch','started_utc','ended_utc','phase','role','role_id','provider','connection_alias','model','served_mode','requested_mode','status','duration_seconds','currency','estimated_cost','reservation','costUsd','reservationUsd','input_tokens','cached_input_tokens','cache_write_tokens','cache_write_duration','output_tokens','reasoning_tokens','simulation','calculation','pricing_date','pricing_applied','compute_cost','uncertainty','application','ledger_source'}
_FILTER_KEYS=('phase','role_id','provider','model','status','connection_alias','served_mode','attempt_id','simulation')
_USAGE_KEYS={'prompt_tokens','completion_tokens','total_tokens','input_tokens','output_tokens'}
_USAGE_DETAIL_KEYS={'cached_tokens','cache_write_tokens','reasoning_tokens','accepted_prediction_tokens','rejected_prediction_tokens','audio_tokens'}

def _number(value):
    if value is None:return None
    try:number=Decimal(str(value))
    except (InvalidOperation,ValueError,TypeError):raise ValueError('Montant financier invalide')
    if not number.is_finite() or number<0:raise ValueError('Montant financier invalide')
    return number

def _cost_row(source,campaign_id):
    row=regie.clean({k:v for k,v in source.items() if k in _ROW_FIELDS})
    if row.get('currency','USD')!='USD':raise ValueError('Devise non prise en charge : aucune conversion implicite')
    ident=str(row.get('attempt_id') or '')
    if not ident:raise ValueError('Référence de tentative manquante')
    role_id=row.get('role_id') or source.get('role') or 'probe'
    row.update(attempt_id=ident,currency='USD',role_id=role_id,role=ROLE_LABELS.get(role_id,'Autre fonction'))
    row.setdefault('campaign_id',campaign_id)
    row.setdefault('run_id','non capturé');row.setdefault('step_id',None)
    row.setdefault('phase','préparation' if role_id in ('scenario_plan','npc_and_cast','opening_frame','probe') else 'jeu')
    for k in ('provider','connection_alias','model','served_mode','requested_mode','status'):row.setdefault(k,'non capturé')
    for k in ('started_utc','ended_utc','duration_seconds'):row.setdefault(k,None)
    row['simulation']=bool(row.get('simulation',False))
    for key in ('input_tokens','cached_input_tokens','cache_write_tokens','output_tokens','reasoning_tokens'):
        value=row.get(key);row[key]=value if isinstance(value,int) and not isinstance(value,bool) and value>=0 else None
    duration=row.get('duration_seconds')
    row['duration_seconds']=float(_number(duration)) if duration is not None else None
    known=source.get('costUsd') if 'costUsd' in source else source.get('estimated_cost')
    held=source.get('reservationUsd') if 'reservationUsd' in source else source.get('reservation')
    amount=_number(known);reservation=_number(held) if amount is None else None
    row.update(estimated_cost=float(amount) if amount is not None else None,reservation=float(reservation) if reservation is not None else None,
               costUsd=str(amount) if amount is not None else None,reservationUsd=str(reservation) if reservation is not None else None)
    usage=source.get('usage_raw') or {}
    if isinstance(usage,dict):
        public_usage={k:v for k,v in usage.items() if k in _USAGE_KEYS and isinstance(v,int) and not isinstance(v,bool) and v>=0}
        for k in ('prompt_tokens_details','completion_tokens_details','input_tokens_details','output_tokens_details'):
            if isinstance(usage.get(k),dict):public_usage[k]={name:value for name,value in usage[k].items() if name in _USAGE_DETAIL_KEYS and isinstance(value,int) and not isinstance(value,bool) and value>=0}
        row['usage_raw']=public_usage
    else:row['usage_raw']=None
    # Tariff descriptions are controlled scalar data; no arbitrary diagnostic tree.
    rates=source.get('rates')
    if isinstance(rates,dict):row['rates']={str(k):v for k,v in rates.items() if k in ('input','cached_input','output','input_uncached','input_cached','cache_write_5m','cache_write_1h','cacheRead','cacheWrite30m','cacheWrite12h') and isinstance(v,(int,float,str)) and _number(v) is not None}
    return row

def _summary(rows):
    known=sum((_number(r['costUsd']) for r in rows if r['costUsd'] is not None),Decimal(0))
    held=sum((_number(r['reservationUsd']) for r in rows if r['reservationUsd'] is not None),Decimal(0))
    return {'estimated_subtotal':float(known),'estimated_subtotal_usd':str(known),'reservations':float(held),'reservations_usd':str(held),
            'unknown_attempts':sum(r['costUsd'] is None for r in rows),'attempts':len(rows),'duration_seconds':sum(r['duration_seconds'] or 0 for r in rows)}

def _timestamp(value):
    stamp=datetime.fromisoformat(str(value).replace('Z','+00:00'))
    if stamp.tzinfo is None:raise ValueError('Fuseau manquant pour une date de coût')
    return stamp

def merge_projection(data,additional,filters=None):
    """Pure federation of authorized archives and the central attempts authority.

    Call only after obtaining an UNFILTERED, authorized archive projection and
    party-scoped central rows. Central rows replace matching attempt identities,
    including later-known usage. No attempt is copied or changed in either DB.
    Apply all filters exactly once to this merged set for every view/export.
    """
    filters=filters or {};result={k:v for k,v in data.items() if k not in ('rows','summary','groups','cumulative','options','filters')}
    if data.get('currency','USD')!='USD':raise ValueError('Devise non prise en charge : aucune conversion implicite')
    by_id={}
    for origin,sources in [('space_archive',data.get('rows',[])),('central_authority',additional)]:
        for source in sources:
            row=_cost_row(source,data.get('campaign_id'));row.setdefault('ledger_source',origin);by_id[row['attempt_id']]=row
    all_rows=sorted(by_id.values(),key=lambda r:(_timestamp(r['started_utc']),r['attempt_id']))
    for row in all_rows:
        row['related_attempt_ids']=[r['attempt_id'] for r in all_rows if row['step_id'] and (r['run_id'],r['step_id'])==(row['run_id'],row['step_id']) and r['attempt_id']!=row['attempt_id']]
    rows=all_rows
    for key in _FILTER_KEYS:
        if filters.get(key) not in (None,''):
            wanted=filters[key]
            if key=='simulation' and isinstance(wanted,str):wanted=wanted.casefold()=='true'
            rows=[r for r in rows if r[key]==wanted]
    for key,compare in [('start',lambda a,b:a>=b),('end',lambda a,b:a<b)]:
        if filters.get(key):
            when=_timestamp(filters[key]);rows=[r for r in rows if compare(_timestamp(r['started_utc']),when)]
    def groups(key):return [{'key':value,**_summary([r for r in rows if r[key]==value])} for value in sorted({r[key] for r in rows},key=str)]
    total=Decimal(0);cumulative=[]
    for row in rows:
        if row['costUsd'] is not None:total+=_number(row['costUsd'])
        cumulative.append({'utc':row['started_utc'],'estimated_subtotal':float(total),'estimated_subtotal_usd':str(total),'cost_known':row['costUsd'] is not None,'attempt_id':row['attempt_id']})
    coverage=dict(data.get('coverage') or {})
    coverage['first_captured_utc']=all_rows[0]['started_utc'] if all_rows else None
    if additional:
        coverage['central_authority']='Tentatives lot14 fédérées par identifiant; archives conservées à leur source.'
        if not coverage.get('complete_for_this_run'):coverage['label']='Collecte centralisée lot14 et archives disponibles; couverture antérieure non attestée.'
    result.update(currency='USD',rows=rows,summary=_summary(rows),groups={key:groups(key) for key in ('role','phase','model','provider')},
                  cumulative=cumulative,options={key:sorted({r[key] for r in all_rows},key=str) for key in _FILTER_KEYS},filters=filters,coverage=coverage)
    return result
