"""Bounded affected regressions; subprocess isolation before all app imports."""
import os,sys,json,time,subprocess,concurrent.futures,hashlib,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];RUN=Path('/var/lib/talevyr-faithful-intentions/checks')/time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());RUN.mkdir(parents=True,mode=0o700);os.umask(0o077)
PYTHON='/opt/talevyr-beta-env/bin/python'
groups=[
 ('native',[PYTHON,'-m','pytest','-q','--tb=short',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests').glob('test_faithful_*.py'))],'tests/test_ordinary_preparation.py','tests/test_world_consequences_contract.py','tests/test_world_engine_continuity.py']),
 ('durable-and-authority',[PYTHON,'-m','pytest','-q','--tb=short','tests/test_lot16_acceptance.py','tests/test_lot16_core.py','tests/test_lot16_ops.py','tests/test_lot16_native_boundary.py','tests/test_lot17_intention_recovery.py','tests/test_lot17_branch_reason.py','tests/test_beta_13_1.py','tests/test_lot14_preparation_admission.py','tests/test_lot15_movement.py','tests/test_lot15_clues_knowledge.py']),
 ('A',[PYTHON,'-m','pytest','-q','--tb=short','tests/test_talevyr_vps_regressions.py','-k','partial_seizure_at_full_acquisition_clock_requires_canonical_effect or partial_result_still_advances_a_non_acquisition_objective_with_cost']),
 ('B',[PYTHON,'-m','pytest','-q','--tb=short','tests/test_lot_b_rpg_authority_boundary.py']),
 ('D',[PYTHON,'qa/lot_d_recipe.py',str(RUN/'D/recipe')]),
 ('web',['node','--test','qa/test_lot_f_locations.cjs','qa/test_table_ui.cjs','qa/test_lot6_table_ui.cjs','qa/test_lot8_table_ui.cjs','qa/test_lot10_table_ui.cjs','qa/test_lot12_table_ui.cjs','qa/test_lot16_contributions_ui.cjs','qa/test_lot17_regie_lazy.cjs','qa/test_known_world_consequences_ui.cjs'])]

def run(item):
 name,cmd=item;p=RUN/name;p.mkdir(parents=True,mode=0o700,exist_ok=True);env={**os.environ,'DB_PATH':str(p/'game.sqlite'),'TALEVYR_BETA_ROOT':str(p/'control'),'TALEVYR_BETA_SPACES':str(p/'spaces'),'TALEVYR_BETA_TRANSPORT_ROOT':str(p/'transport'),'TALEVYR_REGIE_DB':str(p/'diagnostics.sqlite'),'TALEVYR_CREDENTIALS_FILE':str(p/'no-credentials.json'),'TALEVYR_TEST_RUNTIME_DIR':str(p/'runtime'),'TALEVYR_INFERENCE_PAUSED':'1','TALEVYR_SERVER_PROFILE':'rpg','NODE_PATH':'/tmp/talevyr-qa-jsdom26/node_modules'}
 for key in ['OPENAI_API_KEY','ANTHROPIC_API_KEY','TALEVYR_PROVIDER_SOCKET']:env.pop(key,None)
 t=time.monotonic();r=subprocess.run(cmd,cwd=ROOT,env=env,capture_output=True,text=True,timeout=300);log=p/'output.log';log.write_text(r.stdout+r.stderr);summary=[line for line in (r.stdout+r.stderr).splitlines()if re.search(r'\d+ passed|\d+ failed|^# (tests|pass|fail)|^FAILED|^ERROR',line)]
 return {'group':name,'command':cmd,'returncode':r.returncode,'seconds':round(time.monotonic()-t,2),'summary':summary,'log':str(log),'logSha256':hashlib.sha256(log.read_bytes()).hexdigest()}
with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(run,groups))
files=subprocess.check_output(['git','diff','--name-only','dfc4473','--','beta','branch_demo','branch_demo_static'],cwd=ROOT,text=True).splitlines()
proof={'headBeforeEvidenceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source':str(ROOT),'moduleOrigins':'B asserts app import origin; each test group uses this checkout with explicit isolated environment before imports','files':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in files},'realProviderCalls':0,'results':results,'historicalBaselineLimits':'Existing v281six exception unchanged; lobby missingcap andv214alternate legacyfixture compared separately, not included as newexceptions.'}
(RUN/'result.json').write_text(json.dumps(proof,indent=2));(ROOT/'qa/artifacts/vps/faithful-intentions/regressions.json').write_text(json.dumps(proof,indent=2));print(json.dumps({'result':str(RUN/'result.json'),'groups':[{k:r[k]for k in ['group','returncode','seconds','summary']}for r in results]}));sys.exit(int(any(r['returncode'] for r in results)))
