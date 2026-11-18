"""Flush only this recipe's authoritative cost outbox using its existing bridge.
No fiction or credential value is printed or placed into financial metadata.
"""
import importlib.util,json,os,shlex
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('autonomous_recipe',repo/'qa/autonomous_recipe.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
from beta.finance_telemetry import synchronize
source=Path('/root/.config/talevyr/chiasme-ai-cost.env')
config={}
if source.is_file()and not source.is_symlink():
 for line in source.read_text().splitlines():
  if not line.strip()or line.lstrip().startswith('#')or'='not in line:continue
  k,v=line.removeprefix('export ').split('=',1)
  if k.strip() in ['CHIASME_AI_COST_INGEST_URL','CHIASME_AI_COST_WRITE_TOKEN']:
   vals=shlex.split(v,comments=True);config[k.strip()]=vals[0]if vals else''
ready=bool(config.get('CHIASME_AI_COST_INGEST_URL')and config.get('CHIASME_AI_COST_WRITE_TOKEN'))
rows=synchronize(flush=ready,endpoint=config.get('CHIASME_AI_COST_INGEST_URL'),write_token=config.get('CHIASME_AI_COST_WRITE_TOKEN'))
allowed={'queued','acknowledged','attempt_id','run_id','reason','sent','status','ok','incomplete','ack'}
proof={'utc':q.now(),'source':'Existing protected Chiasme configuration, no values exported','configured':ready,'scope':'Only current isolated finance attempts, metadata schema2/project talevyr, existing outbox','results':[{k:v for k,v in r.items()if k in allowed}for r in rows],'inferenceCalls':0}
q.write(q.ROOT/('telemetry-'+q.now().replace(':','-')+'.json'),proof)
print(json.dumps(proof,ensure_ascii=False))
