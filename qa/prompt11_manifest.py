"""Prepare a verified source manifest outside the recipe's masked Git directory."""
import hashlib,json,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DATA=Path(os.environ.get('TALEVYR_RECIPE_ROOT','/var/lib/talevyr-prompt11')).resolve()
assert DATA.is_relative_to('/var/lib/talevyr-prompt11'), 'Recipe manifest must stay in its isolated storage'
paths=['main.py','branch_demo','branch_demo_static','qa/prompt11_server.py']
subprocess.run(['git','-C',str(ROOT),'diff','--exit-code','HEAD','--',*paths],check=True)
files=subprocess.check_output(['git','-C',str(ROOT),'ls-files','--',*paths],text=True).splitlines()
value={'sha':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),'root':str(ROOT),'files':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}
(DATA/'source-manifest.json').write_text(json.dumps(value));(DATA/'source-manifest.json').chmod(0o600)
env=DATA/'instance.env';env.write_text('\n'.join(('TALEVYR_APP_SHA='+value['sha']) if line.startswith('TALEVYR_APP_SHA=') else line for line in env.read_text().splitlines())+'\n')
print('Manifest prepared for committed source',value['sha'],'files',len(files))
