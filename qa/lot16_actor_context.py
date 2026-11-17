"""Read actual isolated-state copy; inspect actor-known frames without provider I/O.
Does not claim a broader GM request is a character's personal knowledge.
"""
import copy,json,os,re,sqlite3,sys
from pathlib import Path
SHA=sys.argv[1];assert re.fullmatch('[0-9a-f]{40}',SHA);SOURCE=Path('/opt/talevyr-beta-releases')/SHA;BASE=Path('/var/lib/talevyr-lot16/stage');cfg=json.loads((BASE/'control/browser-context.json').read_text())
RUN=Path('/var/lib/talevyr-lot16/context-check');RUN.mkdir(mode=0o700,exist_ok=True)
os.environ.update(DB_PATH=str(RUN/'unused-game.sqlite'),TALEVYR_REGIE_DB=str(RUN/'unused-regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'unused-credentials.json'),TALEVYR_BETA_ROOT=str(RUN/'unused-control'),TALEVYR_BETA_SPACES=str(RUN/'unused-spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(RUN/'unused-transport'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1');sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from branch_demo import temporal_memory as tm
assert Path(tm.__file__).resolve().is_relative_to(SOURCE)
path=BASE/'spaces'/cfg['space']/'data/game.sqlite'
with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True) as c:state=json.loads(c.execute('SELECT workspace_state FROM sessions WHERE id=?',(cfg['native'],)).fetchone()[0])
known={}
for who in ('alice','bob'):
 actor=cfg[who]['actor'];known[who]={'actorFrame':tm.actor_temporal_prompt_frame(copy.deepcopy(state),actor,max_events=1000,max_facts=1000),'canonicalActorFrame':tm.canonical_temporal_prompt_frame(copy.deepcopy(state),actor_id=actor,max_events=1000,max_facts=1000)}
assert cfg['privateMarker'] not in json.dumps(known['alice'])
assert cfg['privateMarker'] in json.dumps(known['bob'])
assert 'BOB_CONFIDENTIEL_LOT16' not in json.dumps(known['alice'])
result={'sha':SHA,'native':cfg['native'],'temporalModule':tm.__file__,'source':'Actual persisted isolated Docker session read-only, frames from existing actor-scoped functions; no reconstructed historical prompt.','aliceV2AndPrivateQuestionAbsent':True,'bobV2Present':True,'noProviderCalls':True}
(RUN/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
