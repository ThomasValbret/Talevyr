"""Campaign cost projections over the SAME durable transport attempts as the guard."""
from datetime import datetime,timezone
import json,sqlite3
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
    for row in rows:
        row['related_attempt_ids']=[other['attempt_id'] for other in rows if row['step_id'] and other['step_id']==row['step_id'] and other['attempt_id']!=row['attempt_id']]
    all_rows=rows
    for key in ('phase','role_id','provider','model','status','connection_alias','served_mode','attempt_id'):
        if filters.get(key):rows=[r for r in rows if r[key]==filters[key]]
    for name,compare in [('start',lambda a,b:a>=b),('end',lambda a,b:a<b)]:
        if filters.get(name):
            date=datetime.fromisoformat(filters[name].replace('Z','+00:00'));rows=[r for r in rows if compare(datetime.fromisoformat(r['started_utc']),date)]
    def summary(records):return {'estimated_subtotal':sum(r['estimated_cost'] for r in records if r['estimated_cost'] is not None),'reservations':sum(r['reservation'] or 0 for r in records),'unknown_attempts':sum(r['estimated_cost'] is None for r in records),'attempts':len(records),'duration_seconds':sum(r['duration_seconds'] or 0 for r in records)}
    def groups(key):return [{'key':v,**summary([r for r in rows if r[key]==v])} for v in sorted({r[key] for r in rows})]
    cumulative=[];total=0.
    for r in rows:
        if r['estimated_cost'] is not None:total+=r['estimated_cost']
        cumulative.append({'utc':r['started_utc'],'estimated_subtotal':total,'cost_known':r['estimated_cost'] is not None,'attempt_id':r['attempt_id']})
    return {'campaign_id':sid,'revision':revision,'sharingEnabled':bool(s.get('config',{}).get('shareAiCosts',False)),'currency':'USD','summary':summary(rows),
        'coverage':{'provenance':origin,'complete_for_this_run':complete,'first_captured_utc':first,'label':'Collecte active avant création; préparation dédiée incluse' if complete else ('Collecte partielle depuis le premier envoi capturé' if all_rows else 'Historique non instrumenté; aucun coût reconstitué'),
                    'reuse':'Les coûts historiques d’autres campagnes ne sont pas recopiés; aucune clé de répartition inventée.'},
        'filters':filters,'options':{key:sorted({r[key] for r in all_rows}) for key in ('phase','role_id','provider','model','status','connection_alias','served_mode','attempt_id')},
        'rows':rows,'groups':{'role':groups('role'),'phase':groups('phase'),'model':groups('model'),'provider':groups('provider')},'cumulative':cumulative,
        'truth':'Estimations USD, jamais facture. Les montants inconnus ne valent pas zéro. Le raisonnement est inclus dans la sortie totale. Temps réel UTC distinct de la fiction et des tours.'}
