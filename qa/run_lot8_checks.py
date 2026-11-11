"""Run independent test processes: historical database imports are global."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'qa'/'artifacts'/'lot8';OUT.mkdir(parents=True,exist_ok=True)
SUITES=['test_talevyr_lot8','test_talevyr_lot7','test_talevyr_lot6','test_talevyr_character_templates','test_talevyr_lot5_integration','test_talevyr_lobby_characters',
        'test_talevyr_launch_workflow','test_talevyr_launch_integration','test_talevyr_provider_settings',
        'test_talevyr_connections_integration','test_v277_authoritative_session_boundary','test_v297_human_test_readiness_qa',
        'test_v280_longitudinal_character_agency','test_v283_character_development_from_canonical_history',
        'test_v287_rule_foundations','test_v290_genre_rule_systems_and_gm_doctrines',
        'test_launcher_display_fallback','test_v272_native_tkinter_launcher_restore','test_v266_browser_manager_launcher_fallback']
results=[]
for name in SUITES:
    run=subprocess.run([sys.executable,'-m','pytest',f'tests/{name}.py','-q','--tb=short'],cwd=ROOT,text=True,capture_output=True,timeout=180)
    (OUT/f'{name}.log').write_text(run.stdout+run.stderr)
    summary=next((line for line in reversed(run.stdout.splitlines()) if 'passed' in line or 'failed' in line),'no summary')
    results.append({'suite':name,'exitCode':run.returncode,'summary':summary});print(name,summary,flush=True)
for name in ['test_campaign_ui','test_table_ui','test_provider_settings_ui','test_lobby_characters_ui','test_lot5_sheet_ui','test_lot6_table_ui','test_lot7_http_ui','test_lot8_table_ui','test_lot8_http_ui']:
    run=subprocess.run(['node','--test',f'qa/{name}.cjs'],cwd=ROOT,text=True,capture_output=True,timeout=120)
    (OUT/f'{name}.log').write_text(run.stdout+run.stderr)
    summary='; '.join(x for x in run.stdout.splitlines() if 'tests ' in x or 'pass ' in x or 'fail ' in x)
    results.append({'suite':name,'exitCode':run.returncode,'summary':summary});print(name,summary,flush=True)
(OUT/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
sys.exit(1 if any(r['exitCode'] for r in results) else 0)
