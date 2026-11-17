"""Replay the exact privately captured provider response; zero transport.
Capture created read-only from attempt9c1aca51030f4db3abd82adf208f034a.
python qa/lot15_clue_replay.py CAPTURE.json OUTPUT.json
"""
import copy,hashlib,json,os,sys
from pathlib import Path
source=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
assert out.is_relative_to(Path('/var/lib/talevyr-lot15')) and not out.exists()
run=out.parent/'replay-runtime';run.mkdir(parents=True,exist_ok=True,mode=0o700)
os.environ.update(DB_PATH=str(run/'game.sqlite'),TALEVYR_REGIE_DB=str(run/'diagnostics.sqlite'),TALEVYR_BETA_ROOT=str(run/'control'),TALEVYR_BETA_SPACES=str(run/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(run/'transport'),TALEVYR_INFERENCE_PAUSED='1',TALEVYR_CREDENTIALS_FILE=str(run/'no-credentials.json'))
repo=Path(__file__).resolve().parents[1];sys.path.insert(0,str(repo))
from branch_demo import canonical_consequences as cc
assert Path(cc.__file__).resolve().is_relative_to(repo)
captured=json.loads(source.read_text());raw=captured['responseText'];state=copy.deepcopy(captured['beforeState'])
keys=['canonicalFacts','canonicalTimeline','canonicalConsequenceLedger'];before=copy.deepcopy({k:state.get(k) for k in keys})
public,proposals=cc.split_gm_consequence_proposals(raw)
result=cc.process_gm_consequence_proposals(state,proposals,public_text=public,auto_commit_grounded_shared=True)
queued_ids={r['id'] for r in result['queued']};decisions=[r for r in state['canonicalConsequenceProposals']['rows'] if r['id'] in queued_ids]
proof={'source':str(repo),'capturedApplicationSha':captured['applicationSha'],'historicalAttempt':captured['attempt'],'rawResponseSha256':hashlib.sha256(raw.encode()).hexdigest(),'parsedProposals':proposals,'decisions':decisions,'committed':result['committed'],'canonicalUnchanged':before=={k:state.get(k) for k in keys},'providerTransports':0,'privateRawCapture':str(source)}
out.write_text(json.dumps(proof,ensure_ascii=False,indent=2));out.chmod(0o600)
print(json.dumps({'historicalAttempt':proof['historicalAttempt'],'reasons':[r.get('reviewReason') for r in decisions],'canonicalUnchanged':proof['canonicalUnchanged'],'providerTransports':0}))
