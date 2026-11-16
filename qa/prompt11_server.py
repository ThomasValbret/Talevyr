"""Private recipe entry point: environment paths must be set before imports."""
import os,sys,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
DATA=Path(os.environ['TALEVYR_RECIPE_ROOT']).resolve()
assert str(DATA).startswith('/var/lib/talevyr-prompt11')
assert Path(os.environ['DB_PATH']).resolve().is_relative_to(DATA)
assert Path(os.environ['TALEVYR_REGIE_DB']).resolve().is_relative_to(DATA)
assert os.environ['TALEVYR_SERVER_PROFILE']=='rpg'
from branch_demo import content,character_assets
from core import artifact_registry
content.USER_LIBRARY_ROOT=DATA/'library';character_assets.USER_ROOT=DATA/'library/character_rosters';artifact_registry.REGISTRY_ROOT=DATA/'registry'
assert subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()==os.environ['TALEVYR_APP_SHA']
subprocess.run(['git','-C',str(ROOT),'diff','--exit-code','HEAD','--','main.py','branch_demo','branch_demo_static'],check=True,stdout=subprocess.DEVNULL)
from main import app
from branch_demo import engine,providers,regie
assert all(Path(m.__file__).resolve().is_relative_to(ROOT) for m in (engine,providers,regie))
(DATA/'instance.json').write_text(__import__('json').dumps({'pid':os.getpid(),'sha':os.environ['TALEVYR_APP_SHA'],'root':str(ROOT),'database':os.environ['DB_PATH'],'diagnostics':os.environ['TALEVYR_REGIE_DB'],'profile':'rpg','module_hashes':{str(Path(m.__file__).relative_to(ROOT)):hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in (engine,providers,regie)}}))
