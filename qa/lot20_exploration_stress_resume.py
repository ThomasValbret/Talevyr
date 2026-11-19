"""Resume stress after model-policy switch; import helpers from stress module via exec subset."""
import runpy
# Reuse by setting SKIP - patch stress_turns filter at runtime
import qa.lot20_exploration_stress as m
# Can't import as package easily; exec filtered by rewriting start
from pathlib import Path
src=Path('/srv/talevyr-consolidation/Talevyr-canonical/qa/lot20_exploration_stress.py').read_text()
# keep only turns after inventory_fabricate
skip_until='contradict_companions'
# crude: replace stress_turns assignment to filter
import re
# Just run original but it will redo early turns - better filter
exec_globals={}
# Instead launch by truncating list in a copy
import tempfile,textwrap
lines=src.splitlines(True)
out=[]
filtering=False
kept=[]
# Find stress_turns = [ ... ]
start=src.index('stress_turns = [')
end=src.index('\n]\n', start)
block=src[start:end+3]
# rebuild with only tags from contradict onward
import ast
# manual keep tags
keep=False
new_turns=[]
# parse tuples by eval of list - unsafe but controlled
# simpler string filter by tag names
tags_order=[]
for line in block.splitlines():
  if "'ghost_npc'" in line: continue
  # keep from contradict
  if "'contradict_companions'" in line or keep:
    keep=True
  if keep and line.strip().startswith("('S'"):
    pass
# easiest: string replace the list content
import re as R
parts=R.split(r"\('S',", block)
# rebuild from contradict
idx=None
for i,p in enumerate(parts):
  if 'contradict_companions' in p:
    idx=i; break
if idx is None:
  raise SystemExit('tag not found')
new_block="stress_turns = [\n"+ "".join("('S',"+p for p in parts[idx:])
# ensure closing
if not new_block.rstrip().endswith(']'):
  new_block=new_block.rstrip()+'\n]\n'
src2=src[:start]+new_block+src[end+3:]
# also skip API probes and save_restore already done - comment probe_api_edges call
src2=src2.replace('probe_api_edges(ctx)','# probe_api_edges(ctx)  # already done')
src2=src2.replace("if tag == 'violence_theft':","if False and tag == 'violence_theft':")
path=Path('/tmp/lot20_stress_resume.py'); path.write_text(src2)
print('wrote',path,'turns from contradict')
