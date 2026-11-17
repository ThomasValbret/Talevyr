"""Replay only the original auxiliary contracts on isolated copies. No provider."""
import os,sys,json,sqlite3,copy,hashlib,subprocess,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
RUN=Path('/var/lib/talevyr-world-consequences/diagnosis');RUN.mkdir(parents=True,exist_ok=True,mode=0o700)
os.environ.update(DB_PATH=str(RUN/'unused.sqlite'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_BETA_SPACES=str(RUN/'spaces'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'transport'),TALEVYR_CREDENTIALS_FILE=str(RUN/'no-credentials.json'),TALEVYR_INFERENCE_PAUSED='1',TALEVYR_SERVER_PROFILE='rpg')
from branch_demo.canonical_consequences import split_gm_consequence_proposals,process_gm_consequence_proposals
from branch_demo.state_changes import split_changes
from branch_demo.narrative_adjudication import split_gm_ruling
BASE_SHA='89c63f59542c683461f067384df73d70c097bcbd'
base_source=subprocess.check_output(['git','show',BASE_SHA+':branch_demo/canonical_consequences.py'],text=True,cwd=Path(__file__).resolve().parents[1])
baseline=types.ModuleType('world_baseline_canonical_only');exec(compile(base_source,'git:'+BASE_SHA+':canonical_consequences.py','exec'),baseline.__dict__)
PRIVATE=Path('/var/lib/talevyr-lot17/stage/control')
references={'5dcc5776ea70467fa6503b1e2d17aea2':'appui_partiel','f5fe3acb15194dc8affede1e2f3ee1f0':'joint_annonce_repare','fa6d961da933469aaa2ca81b2a2de2e4':'offre_aide_limitee_acceptee','986b6c510f3e4065a5028671d616044c':'note_travaux_pas_entretien'}
seed=json.loads((PRIVATE/'captures/contribution-6.json').read_text())['canonical']['state'];results=[]
def hashstate(s):return hashlib.sha256(json.dumps({k:s.get(k)for k in ['canonicalFacts','canonicalTimeline','canonicalConsequenceLedger']},sort_keys=True,ensure_ascii=False).encode()).hexdigest()
with sqlite3.connect('file:'+str(PRIVATE/'finance.sqlite')+'?mode=ro',uri=True)as c:
 for aid,label in references.items():
  row=c.execute('SELECT a.payload,f.command FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE a.id=?',(aid,)).fetchone();payload=json.loads(row[0]);raw=payload['response']['choices'][0]['message']['content'];public,changes=split_changes(raw);public,ruling=split_gm_ruling(public);public,proposals=baseline.split_gm_consequence_proposals(public)
  sent='\n'.join(str(m.get('content')or'')for m in (payload.get('request')or{}).get('messages',[]))
  context_contract={'canonicalInstructionPresent':'grounded consequence proposal'in sent,'locationFamilyMentioned':'location_state'in sent,'conversationTextOnlyInstruction':'Return a short public GM reaction'in sent,'canonicalTagMentioned':'canonical_consequences'in sent}
  s=copy.deepcopy(seed);before=hashstate(s);parsed=baseline.process_gm_consequence_proposals(s,proposals,public_text=public,auto_commit_grounded_shared=True)
  current_state=copy.deepcopy(seed);current=process_gm_consequence_proposals(current_state,proposals,public_text=public,auto_commit_grounded_shared=True);assert current==parsed and hashstate(current_state)==before
  results.append({'source':'original real response lot17, replayed without editing','attemptId':aid,'applicationSha':payload.get('applicationSha'),'command':row[1],'label':label,'rawResponse':raw,'rawSha256':hashlib.sha256(raw.encode()).hexdigest(),'sentContextContract':context_contract,'parser':{'stateChanges':changes,'gmRuling':ruling,'canonicalProposals':proposals},'decision':parsed,'canonicalBeforeHash':before,'canonicalAfterHash':hashstate(s),'canonicalUnchanged':before==hashstate(s),'firstMissingLink':('Conversation orchestration asks for text only, not canonical proposals; current conversation caller also consumes only text.' if context_contract['conversationTextOnlyInstruction'] and not context_contract['canonicalInstructionPresent'] else 'No canonical_consequences block emitted despite generic optional instruction; parser and validator never receive a material/commitment proposal.'),'scope':'This auxiliary replay does not recreate the original command or claim the model will emit a fixed schema.'})
proof={'referenceApp':'See exact applicationSha on each original attempt','baselineSource':{'sha':BASE_SHA,'file':'branch_demo/canonical_consequences.py','sourceSha256':hashlib.sha256(base_source.encode()).hexdigest(),'scope':'Only pure parser and consequence processor on copied state; no old application/service started'},'currentRawReplayEquivalent':True,'results':results,'qualification':'Exact captured response auxiliary-parser replay; no semantic inference of repair state from prose.','engagementLimit':'Unnamed gardener is not an existing actor: only player_human_1,player_human_2,npc_1,npc_2. His offer is not accepted or fulfilled by the final note.','providerCalls':0,'historicalWrites':0}
Path('qa/artifacts/vps/world-consequences/diagnosis-before.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps({'responses':len(results),'allCanonicalUnchanged':all(r['canonicalUnchanged']for r in results),'providerCalls':0}))
