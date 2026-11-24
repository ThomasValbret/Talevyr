import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from branch_demo.launch_game_generation import normalize_launch_intent, recommended_ruleset_id, generate_world_from_minimal_intent, generate_scenario_from_minimal_intent, generation_preview

rows=[]
for name, payload in [
    ('investigation_horror', {'gameTypes':['investigation','horror'],'settingGenre':'realistic','era':'industrial'}),
    ('fantasy_adventure', {'gameTypes':['adventure'],'settingGenre':'fantasy','era':'medieval'}),
    ('cyberpunk', {'gameTypes':['adventure'],'settingGenre':'cyberpunk','era':'near_future'}),
]:
    intent=normalize_launch_intent({**payload,'scenarioMode':'generate','generationCostPolicy':{'profile':'balanced'},'humanPlayers':1,'aiPlayers':2})
    rules=recommended_ruleset_id(intent)
    world=generate_world_from_minimal_intent(intent, seed=2920+len(rows), language='fr')
    scenario=generate_scenario_from_minimal_intent(intent, world=world, ruleset_id=rules, seed=2920+len(rows), language='fr')
    preview=generation_preview(intent,world,scenario,rules)
    rows.append({'case':name,'rules':rules,**preview['world'],**{f'scenario_{k}':v for k,v in preview['scenario'].items() if k not in {'id','title'}},'complete':preview['completeMinimum']})
print({'status':'ok','scope':'deterministic_minimal_intent_rich_generation','providerCalls':0,'rows':rows})
