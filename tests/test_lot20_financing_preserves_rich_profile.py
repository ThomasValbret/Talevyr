"""Lot20 regression: financing must not wipe generationCostPolicy.profile."""
from pathlib import Path


def _merge_generation_cost_policy(prior, phases, gm_mode='ai_gm', ai_players=2):
    prior = prior if isinstance(prior, dict) else {}
    merged = dict(prior)
    merged['phases'] = phases
    if not merged.get('profile'):
        merged['profile'] = (
            'rich'
            if gm_mode in ('ai_gm', 'co_gm_ai_support', 'human_gm_ai_team', 'all_ai_table') or ai_players > 0
            else 'balanced'
        )
    return merged


def test_merge_preserves_rich_and_pregame_budget():
    prior = {'profile': 'rich', 'preGame': {'maxCalls': 9}}
    phases = {'scenario_plan': {'model': 'gpt-6-luna', 'serviceTier': 'flex'}}
    merged = _merge_generation_cost_policy(prior, phases)
    assert merged['profile'] == 'rich'
    assert merged['preGame']['maxCalls'] == 9
    assert merged['phases']['scenario_plan']['model'] == 'gpt-6-luna'


def test_engine_app_financing_preserves_profile_in_source():
    source = Path('beta/engine_app.py').read_text()
    assert 'Preserve bootstrap profile' in source
    assert "merged['phases']=b['policy']" in source.replace(' ', '')
    # Old destructive assignment must not remain as the sole policy write.
    assert "generationCostPolicy']={'phases':b['policy']}" not in source.replace(' ', '')


def test_world_theme_hints_slugify_free_text_era():
    from branch_demo.world_studio import _sid
    assert _sid('veiled_city') == 'veiled_city'
    slug = _sid('cité contemporaine voilée')
    assert slug
    assert ' ' not in slug
    assert all(c.isalnum() or c == '_' for c in slug)
