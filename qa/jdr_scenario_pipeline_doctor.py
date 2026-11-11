#!/usr/bin/env python3
"""v297 launch/scenario/provider wiring doctor.

No provider network call is made. The script verifies that minimal host choices survive
normalization, automatic game generation, session creation and the player projection.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DB = Path('/tmp/graphwrite_rpg_v297_scenario_doctor.db')
DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from db.database import init_db
from core.provider_contracts import provider_default_api_base_url, provider_default_api_key_env
from branch_demo.launch_game_generation import (
    generate_scenario_from_minimal_intent,
    generate_world_from_minimal_intent,
    generation_preview,
    normalize_launch_intent,
    recommended_ruleset_id,
)
import branch_demo.engine as engine

init_db()

CASES = [
    dict(id='investigation_horror', gameTypes=['investigation', 'horror'], settingGenre='realistic', era='industrial', profile='economy', humans=1, ai=2, provider='ollama', model='qwen-test', expectedRules='graphwrite_investigation'),
    dict(id='fantasy_adventure', gameTypes=['adventure'], settingGenre='fantasy', era='medieval', profile='balanced', humans=2, ai=3, provider='lm_studio', model='local-test', expectedRules='graphwrite_adventure'),
    dict(id='cyberpunk_edge', gameTypes=['adventure'], settingGenre='cyberpunk', era='near_future', profile='rich', humans=1, ai=2, provider='ollama_cloud', model='gpt-oss:test', expectedRules='graphwrite_edge'),
    dict(id='steampunk_investigation', gameTypes=['investigation', 'adventure'], settingGenre='steampunk', era='industrial', profile='balanced', humans=1, ai=1, provider='openai_compat', model='compat-test', baseUrl='http://127.0.0.1:9999/v1', expectedRules='graphwrite_investigation'),
    dict(id='hard_science', gameTypes=['adventure'], settingGenre='hard_science', era='near_future', profile='economy', humans=1, ai=0, provider='llama_cpp', model='gguf-test', expectedRules='graphwrite_edge'),
]

reports = []
for index, case in enumerate(CASES):
    payload = {
        'gameTypes': case['gameTypes'], 'settingGenre': case['settingGenre'], 'era': case['era'],
        'scenarioMode': 'generate', 'generationCostPolicy': {'profile': case['profile']},
        'humanPlayers': case['humans'], 'aiPlayers': case['ai'],
    }
    intent = normalize_launch_intent(payload)
    rules = recommended_ruleset_id(intent)
    world = generate_world_from_minimal_intent(intent, seed=29700 + index, language='fr')
    scenario = generate_scenario_from_minimal_intent(intent, world=world, ruleset_id=rules, seed=29700 + index, language='fr')
    preview = generation_preview(intent, world, scenario, rules)
    base_url = case.get('baseUrl', provider_default_api_base_url(case['provider']))
    api_env = provider_default_api_key_env(case['provider'])
    created = engine.create_game_session({
        'campaignName': f"v297 {case['id']}", 'humanPlayers': case['humans'], 'aiPlayers': case['ai'],
        'npcEnabled': True, 'npcDensity': 'normal', 'gmMode': 'ai_gm', 'stagedLaunch': True,
        'provider': case['provider'], 'model': case['model'], 'baseUrl': base_url, 'apiKeyEnv': api_env,
        'providerValidationOk': True, 'generationCostPolicy': {'profile': case['profile']},
        'scenarioMode': 'generate', 'gameTypes': case['gameTypes'], 'settingGenre': case['settingGenre'],
        'era': case['era'], 'language': 'fr', 'seed': 29700 + index,
    })
    state = created['state']
    prepared = state.get('preparedScenario') or {}
    generated = state.get('automaticGameGeneration') or {}
    actor_id = str(((state.get('actors') or {}).get('humans') or [{}])[0].get('id') or '')
    player_view = engine.get_game_view(created['sessionId'], actor_id=actor_id, seat_id='')
    public_lobby = engine.get_lobby_state(created['sessionId'], public=True)
    public_sync = engine.get_table_sync(created['sessionId'])
    hidden_truth = str(prepared.get('hiddenTruth') or '')
    player_blob = json.dumps(player_view, ensure_ascii=False)
    lobby_blob = json.dumps(public_lobby, ensure_ascii=False)
    sync_blob = json.dumps(public_sync, ensure_ascii=False)
    provider_state = state.get('provider') or {}
    launch = (state.get('meta') or {}).get('launchIntent') or (state.get('config') or {}).get('launchIntent') or {}
    party = prepared.get('partyIntegration') or {}
    checks = {
        'intentPreserved': launch.get('gameTypes') == case['gameTypes'] and launch.get('settingGenre') == case['settingGenre'] and launch.get('era') == case['era'],
        'partyPreserved': int((state.get('config') or {}).get('humanPlayers') or 0) == case['humans'] and int((state.get('config') or {}).get('aiPlayers') or 0) == case['ai'],
        'rulesPreserved': rules == case['expectedRules'] and ((state.get('content') or {}).get('ruleset') or {}).get('id') == case['expectedRules'],
        'providerPreserved': provider_state.get('provider') == case['provider'] and provider_state.get('model') == case['model'] and provider_state.get('baseUrl', '') == base_url and provider_state.get('apiKeyEnv', '') == api_env,
        'richMinimum': bool(preview.get('completeMinimum') and generated.get('completeMinimum') and len(prepared.get('fronts') or []) >= 2 and len(prepared.get('narrativeBeats') or []) >= 3 and len(prepared.get('contingencyRoutes') or []) >= 2 and len(prepared.get('entryFrames') or []) >= 1),
        'partyIntegrated': int(party.get('partySize') or 0) == case['humans'] + case['ai'] and len(party.get('spotlightOrder') or []) == case['humans'] + case['ai'],
        'hiddenTruthNotInPlayerView': not hidden_truth or hidden_truth not in player_blob,
        'hiddenTruthNotInPublicLobby': (not hidden_truth or hidden_truth not in lobby_blob) and not any(key in lobby_blob for key in ('campaignFoundry', 'worldFoundry', 'promptDossier', 'preparedScenario')),
        'hiddenTruthNotInPublicSync': (not hidden_truth or hidden_truth not in sync_blob) and 'secret_gm_roll' not in sync_blob and 'Résolution secrète MJ' not in sync_blob,
        'scenarioDoctrineBound': bool((prepared.get('ruleDoctrineBinding') or {}).get('scenarioDoctrine')),
    }
    reports.append({
        'case': case['id'], 'rules': rules, 'provider': case['provider'], 'baseUrl': base_url,
        'fronts': len(prepared.get('fronts') or []), 'beats': len(prepared.get('narrativeBeats') or []),
        'routes': len(prepared.get('contingencyRoutes') or []), 'leads': len(prepared.get('leadWeb') or []),
        'partySize': party.get('partySize'), 'checks': checks, 'ok': all(checks.values()),
    })

spec = next(row for row in engine._ASYNC_PREPARATION_TASK_SPECS if row['id'] == 'npc_and_cast')
provider_probe = engine._normalize_provider_scenario_plan({
    'summary': 'v297 provider enrichment',
    'fronts': [{'id': 'provider_front', 'name': 'Provider front', 'summary': 'provider pressure'}],
    'beats': [{'id': 'provider_beat', 'name': 'Provider beat', 'summary': 'provider beat'}],
})
provider_merged = engine._merge_provider_scenario_plan(
    {'fronts': [], 'narrativeBeats': [], 'scenarioGenerationPlan': {}},
    provider_probe,
)
provider_summary = engine._summarize_generation_plan(provider_merged.get('scenarioGenerationPlan') or {})
pipeline_checks = {
    'npcWaitsForScenarioPlan': spec.get('dependsOn') == ['scenario_plan'],
    'providerOverlayMergeAvailable': callable(getattr(engine, '_merge_provider_scenario_plan', None)),
    'scenarioSummaryConsumesOverlay': 'v297 provider enrichment' in provider_summary and 'Provider front' in provider_summary,
}
output = {
    'status': 'ok' if all(row['ok'] for row in reports) and all(pipeline_checks.values()) else 'failed',
    'scope': 'deterministic_launch_scenario_provider_wiring', 'providerNetworkCalls': 0,
    'cases': reports, 'pipeline': pipeline_checks,
}
print(json.dumps(output, ensure_ascii=False, indent=2))
DB.unlink(missing_ok=True)
if output['status'] != 'ok':
    raise SystemExit(1)
