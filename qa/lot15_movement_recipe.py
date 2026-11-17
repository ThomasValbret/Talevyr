"""Replay captured Lot14 movement on isolated in-memory state, zero transport.

The capture is a protected input prepared by read-only extraction; this script
never opens historical or beta databases. To compare the reference, extract its
Git tree below /var/lib/talevyr-lot15 and pass --source. Raw state stays private.
"""
import argparse,copy,hashlib,json,os,sys
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--capture',type=Path,required=True)
parser.add_argument('--runtime',type=Path,required=True)
parser.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
parser.add_argument('--output',default='movement-result.json')
parser.add_argument('--manual-endpoint',default='',help='Explicit witness alteration, never a captured supplier response')
args=parser.parse_args();root=Path('/var/lib/talevyr-lot15').resolve();runtime=args.runtime.resolve();source=args.source.resolve()
assert runtime.is_relative_to(root) and runtime!=root,'Use an isolated lot15 runtime'
assert args.capture.resolve().is_relative_to(root),'Never import application against the historical source'
assert source==Path(__file__).resolve().parents[1] or source.is_relative_to(root),'Use the isolated worktree or an extracted immutable reference'
assert Path(args.output).name==args.output,'Result is confined to runtime'
os.umask(0o077);runtime.mkdir(parents=True,exist_ok=True,mode=0o700)
os.environ.update(DB_PATH=str(runtime/'game.sqlite'),TALEVYR_REGIE_DB=str(runtime/'diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(runtime/'credentials.json'),TALEVYR_BETA_ROOT=str(runtime/'control'),TALEVYR_BETA_SPACES=str(runtime/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(runtime/'transport'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
sys.path.insert(0,str(source))
from branch_demo import state_changes as sc,engine
from branch_demo.table_intents import intent_kind,physical_declaration
capture=json.loads(args.capture.read_text());state=copy.deepcopy(capture['before']['state']);before=copy.deepcopy(state)
public,rows=sc.split_changes(capture['rawProviderResponse']);public,ruling=engine.split_gm_ruling(public)
if '<gm_opportunities>' in public:public,_=engine.split_gm_opportunity_directives(public,max_items=2)
if '<canonical_consequences>' in public:public,_=engine.split_gm_consequence_proposals(public,max_items=1)
public=engine.normalize_role_output('gm_presenter',public)['text']
def replay(proposals):
    trial=copy.deepcopy(before)
    try:sc.apply_changes(trial,proposals,actor_id=capture['actorId'],action_text=capture['actionText'],public_text=public,outcome='automatic action');error=None
    except ValueError as exc:error=str(exc)
    actor=sc.actors(trial).get(capture['actorId'],{})
    other_unchanged=all(sc.actors(trial).get(aid,{}).get('currentLocation')==row.get('currentLocation') for aid,row in sc.actors(before).items() if aid!=capture['actorId'])
    return {'validatorError':error,'stateUnchanged':trial==before,'actingLocation':actor.get('currentLocation'),'otherActorLocationsUnchanged':other_unchanged}
exact=replay(rows);altered=None
if args.manual_endpoint:
    variant=copy.deepcopy(rows);variant[0]['location']=args.manual_endpoint
    altered={'identification':'Only parsed row.location manually changed to supplied endpoint; not a historical provider response','parsedRows':variant,**replay(variant)}
result={'historicalApplicationSha':capture['historicalSha'],'module':sc.__file__,'moduleSha256':hashlib.sha256(Path(sc.__file__).read_bytes()).hexdigest(),'rawResponseSha256':hashlib.sha256(capture['rawProviderResponse'].encode()).hexdigest(),'actorId':capture['actorId'],'declaration':capture['actionText'],'rawResponse':capture['rawProviderResponse'],'parsedRows':rows,'classification':{'intentKind':intent_kind(capture['actionText']),'physicalDeclaration':physical_declaration(capture['actionText']),'requestedChange':sc.requested_change(capture['actionText'])},'gmRuling':ruling,'exactReplay':exact,'catalogLookedUpByMovementValidator':False,'manualVariant':altered,'isolation':{'runtime':str(runtime),'source':str(source),'providerCalls':0}}
(runtime/args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({'output':str(runtime/args.output),'exactReplay':exact,'manualVariant':altered,'providerCalls':0},ensure_ascii=False))
