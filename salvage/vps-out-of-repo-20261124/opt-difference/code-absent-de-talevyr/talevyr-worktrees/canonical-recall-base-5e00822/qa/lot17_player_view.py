"""Copy ONLY an authorized actor projection to an exact pilot input path.
No canon/diagnostics/other actor private views. Never used as engine context.
"""
import sys,json,subprocess,pathlib,os
who=sys.argv[1];assert who in ['alice','bob']
recipe=pathlib.Path(__file__).with_name('lot17_recipe.py')
r=subprocess.run(['/opt/talevyr-beta-env/bin/python',str(recipe),'view',who],capture_output=True,text=True,check=True)
x=json.loads(r.stdout);v=x.get('view',{});s=x.get('state',{});actor=next((a for a in s.get('actors',{}).get('humans',[]) if a.get('id')==v.get('actorId')),None)
summary={'source':'current authenticated player projection ONLY; not critical journal','actor':actor,'scene':s.get('scene'),'history':s.get('history',[])[-12:],'locations':v.get('locations'),'pendingRollRequests':v.get('pendingRollRequests'),'actorTurnState':v.get('actorTurnState'),'clarification':v.get('clarification'),'tableExposition':v.get('tableExposition'),'tableNarrative':v.get('tableNarrative'),'knowledge':v.get('knowledge'),'private':v.get('private'),'canonicalConsequences':v.get('canonicalConsequences'),'socialOppositions':v.get('socialOppositions'),'actionCatalog':v.get('actionCatalog'),'authority':x.get('authority')}
p=pathlib.Path('/var/lib/talevyr-lot17/player-views');p.mkdir(mode=0o700,exist_ok=True)
path=p/(who+'.json');path.write_text(json.dumps(summary,ensure_ascii=False,indent=2));path.chmod(0o600);print(json.dumps({'who':who,'path':str(path),'authorizedProjectionBytes':len(r.stdout),'pilotBytes':path.stat().st_size,'actorName':(actor or {}).get('name'),'revision':x.get('authority',{}).get('revision')}))
