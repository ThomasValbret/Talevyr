"""Run independent test processes: historical database imports are global."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'qa'/'artifacts'/'lot13';OUT.mkdir(parents=True,exist_ok=True)
# HTTP/DOM checks spawn python3; inherit the interpreter environment used by
# this runner rather than an unrelated system Python without app dependencies.
os.environ['PATH'] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get('PATH', '')
os.environ['PYTHONPATH'] = str(ROOT) + os.pathsep + os.environ.get('PYTHONPATH', '')
SUITES=['test_cost_telemetry','test_talevyr_vps_regressions','test_talevyr_lot13_deploy','test_talevyr_lot13','test_talevyr_lot12','test_talevyr_lot11','test_v254_provider_recovery_first_scenario_plan','test_v255_provider_budgets_npc_opening_branching','test_v282_canonical_consequences_and_generation_cost','test_v298_living_campaign_gameplay','test_talevyr_lot10','test_talevyr_lot8','test_talevyr_lot7','test_talevyr_lot6','test_talevyr_character_templates','test_talevyr_lot5_integration','test_talevyr_lobby_characters',
        'test_talevyr_launch_workflow','test_talevyr_launch_integration','test_talevyr_provider_settings',
        'test_talevyr_connections_integration','test_v108_character_assets_compatibility_and_sync','test_v277_authoritative_session_boundary','test_v297_human_test_readiness_qa',
        'test_v280_longitudinal_character_agency','test_v283_character_development_from_canonical_history',
        'test_v287_rule_foundations','test_v290_genre_rule_systems_and_gm_doctrines',
        'test_launcher_display_fallback','test_v272_native_tkinter_launcher_restore','test_v266_browser_manager_launcher_fallback']
selected=set(sys.argv[1:])
previous={r['suite']:r for r in json.loads((OUT/'results.json').read_text())} if selected and (OUT/'results.json').exists() else {}
results=[]
def checkpoint():
    current = {**previous, **{r['suite']:r for r in results}}
    (OUT/'results.json').write_text(json.dumps(list(current.values()),ensure_ascii=False,indent=2))
for name in SUITES:
    if selected and name not in selected:
        if name in previous: results.append(previous[name])
        continue
    # v108's other tests predate explicit roster sizes and the shared DB authority.
    # Keep this API's existing advisory contract; current roster/authority suites run above.
    case='::test_compatibility_endpoint_returns_advisory_warnings' if name=='test_v108_character_assets_compatibility_and_sync' else ''
    run=subprocess.run([sys.executable,'-m','pytest',f'tests/{name}.py'+case,'-q','--tb=short'],cwd=ROOT,text=True,capture_output=True,timeout=180)
    (OUT/f'{name}.log').write_text(run.stdout+run.stderr)
    summary=next((line for line in reversed(run.stdout.splitlines()) if 'passed' in line or 'failed' in line),'no summary')
    results.append({'suite':name,'selection':case or 'all','exitCode':run.returncode,'summary':summary});print(name,summary,flush=True)
    checkpoint()
for name in ['test_lot12_table_ui','test_lot10_table_ui','test_campaign_ui','test_table_ui','test_provider_settings_ui','test_lobby_characters_ui','test_lot5_sheet_ui','test_lot6_table_ui','test_lot7_http_ui','test_lot8_table_ui','test_lot8_http_ui','test_lot9_setup_http_ui']:
    if selected and name not in selected:
        if name in previous: results.append(previous[name])
        continue
    run=subprocess.run(['node','--test',f'qa/{name}.cjs'],cwd=ROOT,text=True,capture_output=True,timeout=120)
    (OUT/f'{name}.log').write_text(run.stdout+run.stderr)
    summary='; '.join(x for x in run.stdout.splitlines() if x.startswith(('ℹ tests ', 'ℹ pass ', 'ℹ fail ')))
    results.append({'suite':name,'exitCode':run.returncode,'summary':summary});print(name,summary,flush=True)
    checkpoint()
(OUT/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
sys.exit(1 if any(r['exitCode'] for r in results) else 0)
