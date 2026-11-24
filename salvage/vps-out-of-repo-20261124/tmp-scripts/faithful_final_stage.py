import importlib.util,json,hashlib,subprocess,sys
from pathlib import Path
repo=Path('/opt/talevyr-worktrees/faithful-intentions')
spec=importlib.util.spec_from_file_location('faithful_recipe',repo/'qa/faithful_recipe.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
digest=lambda x:hashlib.sha256(json.dumps(x,sort_keys=True,default=str).encode()).hexdigest()
before={'canon':digest(q.native_state()),'ledger':digest(q.ledger())}
p=q.ROOT/'final-stage-before.json';q.write(p,before)
