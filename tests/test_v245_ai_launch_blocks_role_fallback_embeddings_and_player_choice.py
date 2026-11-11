from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branch_demo.ai_launch_plan import build_ai_launch_plan, director_stack_request_from_plan, infer_power_tier
from branch_demo.director_stack import DIRECTOR_ROLE_ORDER

PLAY_HTML = ROOT / 'branch_demo_static' / 'play.html'
PLAY_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.js'
ROUTER = ROOT / 'branch_demo' / 'router.py'
ENGINE = ROOT / 'branch_demo' / 'engine.py'
CONTENT = ROOT / 'branch_demo' / 'content.py'
AI_PLAN = ROOT / 'branch_demo' / 'ai_launch_plan.py'


def test_ai_launch_blocks_are_visible_in_ai_gm_setup_surface():
    play_html = PLAY_HTML.read_text(encoding='utf-8')
    play_js = PLAY_JS.read_text(encoding='utf-8')
    content = CONTENT.read_text(encoding='utf-8')
    assert 'ai-launch-section' in play_html
    assert 'primary-ai-role' in play_html
    assert 'add-ai-launch-slot' in play_html
    assert 'ai-selection-delegated' in play_html
    assert 'embedding-launch-section' in play_html
    assert 'embedding-provider' in play_html
    assert 'embedding-retrieval-mode' in play_html
    assert 'apiKeyEnv' in play_html and 'apiKeyEnv' in play_js
    assert 'all · MJ généraliste' in play_js or 'all · MJ généraliste' in content
    assert 'collectAiLaunchSlots' in play_js
    assert 'previewAiLaunchPlan' in play_js
    assert 'Tester cette IA' in play_js


def test_backend_builds_ai_launch_plan_and_stores_memory_plan():
    router = ROUTER.read_text(encoding='utf-8')
    engine = ENGINE.read_text(encoding='utf-8')
    ai_plan = AI_PLAN.read_text(encoding='utf-8')
    assert 'build_ai_launch_plan' in router
    assert 'director_stack_request_from_plan' in router
    assert 'merge_director_stack_request' in router
    assert 'aiLaunchPlan' in engine
    assert 'embeddingPlan' in engine
    assert 'AI_POWER_TIERS' in ai_plan
    assert 'API / haute capacité' in ai_plan
    assert 'local_high_b' in ai_plan and 'local_low_b' in ai_plan


def test_ai_launch_plan_assigns_specialists_and_falls_back_to_strongest_generalist():
    plan = build_ai_launch_plan(
        primary={
            'id': 'primary_ai',
            'label': 'OpenAI generalist',
            'provider': 'openai',
            'model': 'gpt-4o-mini',
            'roles': ['all'],
            'validationOk': True,
            'powerTier': 'api',
        },
        slots=[
            {
                'id': 'world_slot',
                'label': 'Local scénariste',
                'provider': 'ollama',
                'model': 'qwen2.5:7b',
                'roles': ['world_foundry'],
                'validationOk': True,
                'powerTier': 'local_low_b',
            }
        ],
        delegated_to_players=True,
        embedding_plan={'enabled': True, 'provider': 'ollama', 'model': 'nomic-embed-text', 'topK': 9, 'chunkSize': 1200},
    )
    assert plan['launchValidated'] is True
    assert plan['selectionDelegatedToPlayers'] is True
    assert plan['strongestGeneralistSlotId'] == 'primary_ai'
    assert plan['explicitRoleAssignments']['world_foundry'] == 'world_slot'
    assert plan['effectiveRoleAssignments']['world_foundry'] == 'world_slot'
    for role in DIRECTOR_ROLE_ORDER:
        assert plan['effectiveRoleAssignments'][role]
    fallback_roles = set(plan['fallbackRoles'])
    assert 'npc_director' in fallback_roles or 'rules_arbiter' in fallback_roles
    assert plan['embeddingPlan']['enabled'] is True
    assert plan['embeddingPlan']['topK'] == 9


def test_planned_missing_specialized_ai_does_not_block_one_valid_generalist():
    plan = build_ai_launch_plan(
        primary={
            'id': 'primary_ai',
            'provider': 'ollama',
            'model': 'llama3:8b',
            'roles': ['all'],
            'validationOk': True,
            'powerTier': 'local_low_b',
        },
        slots=[
            {'id': 'npc_slot', 'label': 'PNJ prévu', 'provider': '', 'model': '', 'roles': ['npc_director'], 'planned': True},
        ],
    )
    assert plan['canLaunchWithOneAI'] is True
    assert plan['launchValidated'] is True
    assert plan['plannedMissingSlotCount'] == 1
    assert plan['effectiveRoleAssignments']['npc_director'] == 'primary_ai'
    assert 'npc_director' in plan['fallbackRoles']


def test_plan_exports_director_stack_routing_for_deep_runtime_contract():
    plan = build_ai_launch_plan(
        primary={
            'id': 'primary_ai',
            'provider': 'openai',
            'model': 'gpt-4o-mini',
            'roles': ['all'],
            'validationOk': True,
        },
        slots=[{'id': 'rules_ai', 'provider': 'lm_studio', 'model': 'qwen2.5-14b', 'roles': ['rules_arbiter'], 'validationOk': True}],
    )
    request = director_stack_request_from_plan(plan)
    assert request['routing']['mode'] == 'manual_per_role'
    assert request['routing']['perRoleSlot']['rules_arbiter'] == 'rules_ai'
    assert request['routing']['perRoleSlot']['npc_director'] == 'primary_ai'
    assert request['providers']['rules_arbiter']['provider'] == 'lm_studio'
    assert any(slot['id'] == 'primary_ai' for slot in request['providerPool'])


def test_power_tier_inference_matches_requested_order():
    assert infer_power_tier(provider='openai', model='gpt-4o-mini') == 'api'
    assert infer_power_tier(provider='ollama', model='mixtral-8x7b') == 'local_high_b'
    assert infer_power_tier(provider='ollama', model='qwen2.5:14b') == 'local_mid_b'
    assert infer_power_tier(provider='ollama', model='llama3:8b') == 'local_low_b'
