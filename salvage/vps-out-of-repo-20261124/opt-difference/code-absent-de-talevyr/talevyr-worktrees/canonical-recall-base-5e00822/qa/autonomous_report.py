"""Produce an allowlisted report from durable, isolated recipe records.

Explicit root invocation only:
  python qa/autonomous_report.py --write-reviewed-report
No app imports, provider transport, HTTP, service operations or data mutations.
The result is a derived snapshot, never an accounting authority. Prompts,
responses, contribution text, errors, accounts and credentials are not exported.
"""
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime,timezone
from decimal import Decimal
from collections import Counter,defaultdict
import argparse,json,os,re,sqlite3,tempfile
BASE=Path('/var/lib/talevyr-autonomous-gm/stage')
ROOT=BASE/'control'
OUT=Path(__file__).resolve().parent/'artifacts/vps/autonomous-gm/result.json'


def identifier(v):
    return v if isinstance(v,str)and re.fullmatch(r'[A-Za-z0-9_.:/-]{1,200}',v)else None


def timestamp(v):
    if isinstance(v,(int,float))and not isinstance(v,bool):
        try:return datetime.fromtimestamp(v,timezone.utc).isoformat()
        except (OverflowError,ValueError):return None
    if isinstance(v,str):
        try:return datetime.fromisoformat(v.replace('Z','+00:00')).astimezone(timezone.utc).isoformat()
        except ValueError:return None
    return None


def elapsed(start,end):
    a,b=timestamp(start),timestamp(end)
    return round((datetime.fromisoformat(b)-datetime.fromisoformat(a)).total_seconds(),6)if a and b else None


def usd(nusd):return str(Decimal(int(nusd))/Decimal(1_000_000_000))


@contextmanager
def db(name):
    p=ROOT/name
    assert p.is_file()and not p.is_symlink()
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=3)as c:
        c.row_factory=sqlite3.Row;c.execute('BEGIN')
        yield c


def lifecycle():
    with db('control.sqlite')as c:
        rows=[dict(r)for r in c.execute('SELECT id,seq,space,party,native,actor,type,received,dispatch_started,finished,updated,status,native_command,supersedes,superseded_by FROM contributions ORDER BY seq')]
        parts=[{k:identifier(v)for k,v in dict(r).items()}for r in c.execute('SELECT id,space,native,status FROM parties ORDER BY id')]
        sources=[dict(r)for r in c.execute('SELECT party,native FROM party_sources ORDER BY party,native')]
        saves=[dict(r)for r in c.execute('SELECT id,party,native,slot,created FROM saves ORDER BY created,id')]
    safe=[]
    for r in rows:
        row={k:identifier(r[k])for k in ['id','space','party','native','actor','type','status','native_command','supersedes','superseded_by']}
        row.update(receiveOrder=r['seq'],receivedUtc=timestamp(r['received']),engagedUtc=timestamp(r['dispatch_started']),finishedUtc=timestamp(r['finished']),updatedUtc=timestamp(r['updated']),waitSeconds=elapsed(r['received'],r['dispatch_started']),processingSeconds=elapsed(r['dispatch_started'],r['finished']),receiveToResultSeconds=elapsed(r['received'],r['finished']))
        safe.append(row)
    return {'count':len(rows),'statusCounts':dict(Counter(r['status']for r in rows)),'rows':safe,'parties':parts,'branches':[{k:identifier(v)for k,v in r.items()}for r in sources],'saves':[{k:(timestamp(v)if k=='created'else v if isinstance(v,int)else identifier(v))for k,v in r.items()}for r in saves]}


def finance():
    with db('finance.sqlite')as c:
        query="""SELECT a.id,a.phase,a.status,a.started,a.ended,a.cancelled,
 f.bound_nusd,f.cost_nusd,f.space,f.party,f.native,f.command,f.application,
 json_extract(a.payload,'$.simulation') simulation,
 json_extract(a.payload,'$.request.model') requestedModel,
 json_extract(a.payload,'$.request.service_tier') requestedMode,
 json_extract(a.payload,'$.servedModel') servedModel,
 json_extract(a.payload,'$.servedTier') servedMode,
 json_extract(a.payload,'$.usage.prompt_tokens') inputTokens,
 json_extract(a.payload,'$.usage.completion_tokens') outputTokens,
 json_extract(a.payload,'$.usage.prompt_tokens_details.cached_tokens') cacheReadTokens,
 json_extract(a.payload,'$.usage.completion_tokens_details.reasoning_tokens') reasoningSubset
 FROM attempts a LEFT JOIN financial_context f ON f.attempt=a.id ORDER BY a.started,a.id"""
        rows=[dict(r)for r in c.execute(query)]
        grants=[dict(r)for r in c.execute('SELECT id,party,state,revision,ceiling,starts,expires FROM grants ORDER BY id')]
    known=sum(r['cost_nusd']for r in rows if r['cost_nusd']is not None)
    reserved=sum(r['bound_nusd']or 0 for r in rows if r['cost_nusd']is None and r['status']!='not_sent')
    summary=defaultdict(lambda:{'count':0,'knownNusd':0,'reservedNusd':0,'unknownUsageCount':0})
    safe=[]
    for r in rows:
        group=summary[r['phase']];group['count']+=1
        if r['cost_nusd']is not None:group['knownNusd']+=r['cost_nusd']
        elif r['status']!='not_sent':group['reservedNusd']+=r['bound_nusd']or 0
        if r['cost_nusd']is None and r['status']in ['uncertain','completed']:group['unknownUsageCount']+=1
        row={k:identifier(r[k])for k in ['id','phase','status','space','party','native','command','application','requestedModel','requestedMode','servedModel','servedMode']}
        row.update(startedUtc=timestamp(r['started']),endedUtc=timestamp(r['ended']),durationSeconds=elapsed(r['started'],r['ended']),boundUsd=usd(r['bound_nusd'])if r['bound_nusd']is not None else None,estimatedUsd=usd(r['cost_nusd'])if r['cost_nusd']is not None else None,reservationUsd=usd(r['bound_nusd']or 0)if r['cost_nusd']is None and r['status']!='not_sent'else'0',simulation=bool(r['simulation']),cancelled=bool(r['cancelled']))
        row['tokens']={k:r[k]if isinstance(r[k],int)and r[k]>=0 else None for k in ['inputTokens','outputTokens','cacheReadTokens','reasoningSubset']};safe.append(row)
    roles=[{'role':identifier(role),'count':v['count'],'estimatedUsd':usd(v['knownNusd']),'reservationUsd':usd(v['reservedNusd']),'unknownUsageCount':v['unknownUsageCount']}for role,v in sorted(summary.items())]
    return {'authority':'Isolated finance.sqlite attempts LEFT JOIN financial_context; integer nano-USD, display only converted here','currency':'USD','count':len(rows),'statusCounts':dict(Counter(r['status']for r in rows)),'knownEstimatedUsd':usd(known),'reservationsUsd':usd(reserved),'knownPlusReservedUsd':usd(known+reserved),'unknownUsageCount':sum(v['unknownUsageCount']for v in summary.values()),'pendingUsageCount':sum(r['cost_nusd']is None and r['status']in ['reserved','engaged']for r in rows),'roles':roles,'attempts':safe,'grants':[{'id':identifier(r['id']),'party':identifier(r['party']),'state':identifier(r['state']),'revision':r['revision'],'ceilingUsd':usd(r['ceiling']),'startsUtc':timestamp(r['starts']),'expiresUtc':timestamp(r['expires'])}for r in grants],'notice':'Estimation haute du registre local, pas une facture. Une réservation connue remplace sa borne sur la même ligne; aucune duplication. Raisonnement inclus dans la sortie totale.'}


def browser():
    rows=[]
    for p in sorted(ROOT.glob('browser-*.json')):
        if not re.fullmatch(r'browser-[a-zA-Z0-9_-]+\.json',p.name)or p.is_symlink()or '-session.'in p.name:continue
        d=json.loads(p.read_text());events=[]
        for e in [*d.get('rows',[]),*d.get('events',[])]:
            action=e.get('action')
            if action=='actual outbound mutation':continue
            events.append({'who':e.get('who')if e.get('who')in ['alice','bob','admin']else None,'action':action if action in ['actual browser creation','actual browser prepare','actual browser launch','actual browser contribution','actual concurrent browser contribution','actual browser clarification successor','actual authenticated DOM read','actual known-state DOM','actual browser restore','actual browser save','actual browser save request accepted','actual browser requested mode','explicit pilot-authorized actual browser dice gesture','actual browser yield or decline reaction']else'Other browser observation','width':e.get('width')if e.get('width')in [1280,390]else e.get('inputWidth')if e.get('inputWidth')in [1280,390]else None,'overflow':e.get('overflow')if isinstance(e.get('overflow'),bool)else None,'ackMs':e.get('ackMs')if isinstance(e.get('ackMs'),(int,float))else None,'submittedUtc':timestamp(e.get('submittedUtc')),'ackUtc':timestamp(e.get('ackUtc')),'status':e.get('status')if isinstance(e.get('status'),int)else None})
        rows.append({'file':p.name,'utc':timestamp(d.get('utc')or d.get('started')),'phase':identifier(d.get('phase')),'space':identifier(d.get('space')),'party':identifier(d.get('party')),'errorCount':len(d.get('errors',[])),'events':events,'receptionWhileAliceDispatching':d.get('receptionWhileAliceDispatching')if isinstance(d.get('receptionWhileAliceDispatching'),bool)else None})
    return {'source':'Existing capture metadata only; no narrative, DOM text, outbound bodies or session files exported','captures':rows,'screenshots':[p.name for p in sorted(ROOT.glob('browser-*.png'))if not p.is_symlink()and re.fullmatch(r'browser-[A-Za-z0-9_-]+\.png',p.name)]}


def restarts():
    p=ROOT/'recipe.json'
    if not p.exists():return []
    # Read no accounts, activation, credential stores or session files. Only the
    # existing orchestration metadata is selected; no context is persisted back.
    d=json.loads(p.read_text());rows=[]
    for r in d.get('restarts',[]):
        rows.append({'utc':timestamp(r.get('utc')),'oldEnginePid':r.get('oldEnginePid'),'newEnginePid':r.get('newEnginePid'),'ledgerUnchanged':r.get('ledgerUnchanged'),'beforePids':{k:v for k,v in r.get('beforePids',{}).items()if re.fullmatch('talevyr-autonomous-(portal|provider|contributions)-test.service',k)},'afterPids':{k:v for k,v in r.get('afterPids',{}).items()if re.fullmatch('talevyr-autonomous-(portal|provider|contributions)-test.service',k)}})
    return rows


def telemetry(attempts):
    out=ROOT/'finance-cost-outbox';rows=[]
    for a in attempts:
        ident=a['id'];run='beta-attempt-'+ident;p=out/('talevyr.'+run+'.acked.json');pending=out/('talevyr.'+run+'.pending.json');ack=None
        if p.is_file()and not p.is_symlink():
            d=json.loads(p.read_text());ack={'run':identifier(d.get('run_id')),'acknowledgedUtc':timestamp(d.get('acknowledged_at')),'file':p.name,'durableFilePresent':True}
        rows.append({'attempt':ident,'ack':ack,'pendingFilePresent':pending.is_file()and not pending.is_symlink(),'status':'durable ACK observed'if ack else'ACK not attested'})
    return {'source':'Existing per-attempt durable outbox ACK notes only; no flush, requeue or network','attempts':rows,'ackCount':sum(r['ack']is not None for r in rows),'notAttestedCount':sum(r['ack']is None for r in rows)}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write-reviewed-report',action='store_true');args=parser.parse_args()
    if not args.write_reviewed_report:parser.error('Explicit --write-reviewed-report required; no report generated')
    assert os.geteuid()==0 and BASE.resolve()==BASE and ROOT.resolve()==ROOT and not BASE.is_symlink()and not ROOT.is_symlink()
    begun=datetime.now(timezone.utc).isoformat();policy=json.loads((BASE/'approved-image.json').read_text());f=finance()
    result={'generatedUtc':datetime.now(timezone.utc).isoformat(),'collectionStartedUtc':begun,'sourceSha':identifier(policy.get('sha')),'sourceImage':identifier(policy.get('image')),'contributions':lifecycle(),'finance':f,'browser':browser(),'restarts':restarts(),'telemetry':telemetry(f['attempts']),'scope':'Derived metadata snapshot of isolated autonomous-GM recipe. No fiction or secret export; no inference/HTTP/service operation. Read-only transactions per SQLite DB, not a simultaneous cross-database snapshot; active recipe may advance after collection.','extraInferenceByReport':0}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=OUT.parent,prefix='result-',suffix='.tmp',delete=False)as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2);handle.write('\n');handle.flush();os.fsync(handle.fileno());temp=Path(handle.name)
    os.replace(temp,OUT);OUT.chmod(0o644)
    print(json.dumps({'report':str(OUT),'contributions':result['contributions']['count'],'attempts':f['count'],'estimatedUsd':f['knownEstimatedUsd'],'reservedUsd':f['reservationsUsd'],'extraInferenceByReport':0}))

if __name__=='__main__':main()
