from __future__ import annotations

from typing import Any

from branch_demo.content import PackRecord

_THEME_ALIASES = {
    'sunfall_realms_high_fantasy': 'fantasy',
    'emberfall_low_fantasy': 'fantasy',
    'grimreach_old_world': 'grimdark',
    'voidfront_transhuman': 'transhuman',
    'imperium_night_sector': 'grimdark_scifi',
    'black_lodge_mythos': 'mythos',
    'velvet_nocturne_court': 'urban_gothic',
    'noir_mirage_city': 'urban_noir',
}

def _pack_compat_tokens(pack: PackRecord | None) -> str:
    """Metadata used for compatibility inference — hints/tags/title/frame, not a world-id table."""
    if not pack:
        return ''
    frame = (pack.game or {}).get('frame') if isinstance((pack.game or {}).get('frame'), dict) else {}
    hints = [str(v).lower() for v in (getattr(pack.module, 'themeHints', None) or [])]
    tags = [str(v).lower() for v in ((pack.game or {}).get('sceneTags') or [])]
    return ' '.join(
        hints
        + tags
        + [
            str(frame.get('genre') or '').lower(),
            str(pack.title or '').lower(),
            str((pack.game or {}).get('summary') or '').lower()[:240],
        ]
    )


def setting_genre_from_pack(pack: PackRecord | None) -> str | None:
    """Infer a launch settingGenre from pack compatibility metadata.

    Explicit table choices must win elsewhere. This helper never looks up a
    hard-coded world id table — only frame / themeHints / sceneTags / title.
    """
    if not pack:
        return None
    frame = (pack.game or {}).get('frame') if isinstance((pack.game or {}).get('frame'), dict) else {}
    declared = str(frame.get('genre') or '').strip().lower().replace('-', '_')
    from branch_demo.launch_game_generation import SETTING_TO_WORLD_GENRE
    if declared in SETTING_TO_WORLD_GENRE:
        return declared
    joined = _pack_compat_tokens(pack)
    if not joined.strip():
        return None
    if 'steampunk' in joined:
        return 'steampunk'
    if 'cyberpunk' in joined or ' cyber' in f' {joined}':
        return 'cyberpunk'
    if 'hard_science' in joined or 'hard science' in joined:
        return 'hard_science'
    if any(token in joined for token in ('transhuman', 'eclipse', 'scifi', 'science_fiction', 'mesh', 'habitat', 'solar')):
        return 'science_fiction'
    if any(token in joined for token in ('noir', 'urban', 'mythos', 'gothic', 'contemporary', 'realistic', 'masquerade')):
        return 'realistic'
    if any(token in joined for token in ('fantasy', 'grim', 'medieval', 'd20')):
        return 'fantasy'
    return None


def _pack_theme(pack: PackRecord | None) -> str:
    if not pack:
        return 'generic'
    declared = str((pack.game.get('frame') or {}).get('genre') or '')
    declared_themes = {'fantasy':'fantasy', 'hard_science':'transhuman', 'science_fiction':'transhuman', 'cyberpunk':'transhuman', 'realistic':'urban_noir', 'steampunk':'urban_noir'}
    if declared in declared_themes:
        return declared_themes[declared]
    # Prefer metadata tokens; id aliases remain a last-resort compatibility aid for older packs.
    joined = _pack_compat_tokens(pack) + ' ' + str(pack.id or '').lower()
    if 'mythos' in joined or 'cthul' in joined or 'horror' in joined:
        return 'mythos'
    if 'urban_gothic' in joined or 'masquerade' in joined or 'vamp' in joined:
        return 'urban_gothic'
    if any(token in joined for token in ('transhuman', 'eclipse', 'scifi', 'science_fiction', 'hard_science', 'cyberpunk', 'mesh', 'habitat')):
        return 'transhuman'
    if 'grim' in joined and 'sci' in joined:
        return 'grimdark_scifi'
    if 'grim' in joined or 'old_world' in joined:
        return 'grimdark'
    if 'fantasy' in joined or 'd20' in joined:
        return 'fantasy'
    if 'noir' in joined:
        return 'urban_noir'
    if pack.id in _THEME_ALIASES:
        return _THEME_ALIASES[pack.id]
    return 'generic'

def _rules_family(pack: PackRecord | None) -> str:
    if not pack:
        return 'generic'
    rid = pack.id
    if rid in {'d20_light', 'graphwrite_adventure'}:
        return 'd20'
    if rid in {'edge_2d6', 'graphwrite_freeform', 'graphwrite_edge'}:
        return '2d6'
    if rid == 'rapid_d6':
        return 'd6'
    if rid in {'investigator_d100', 'graphwrite_investigation'}:
        return 'd100'
    if rid in {'gothic_hunger_d10', 'graphwrite_gothic'}:
        return 'd10_pool'
    joined = ' '.join([rid.lower(), pack.title.lower(), ' '.join(str(v).lower() for v in (pack.module.themeHints or []))])
    if 'd100' in joined:
        return 'd100'
    if 'd10' in joined or 'hunger' in joined or 'masquerade' in joined or 'vamp' in joined:
        return 'd10_pool'
    if '2d6' in joined:
        return '2d6'
    if 'd6' in joined:
        return 'd6'
    return 'd20'

def _warning(code: str, severity: str, text: str, *, source: str) -> dict[str, str]:
    return {'code': code, 'severity': severity, 'text': text, 'source': source}

def evaluate_selection(*, world: PackRecord | None, ruleset: PackRecord | None, cast: PackRecord | None, scenario: PackRecord | None, config: dict[str, Any] | None = None) -> dict[str, Any]:
    warnings: list[dict[str, str]] = []
    config = config or {}
    world_theme = _pack_theme(world)
    cast_theme = _pack_theme(cast)
    scenario_theme = _pack_theme(scenario)
    rules_family = _rules_family(ruleset)

    if world_theme != 'generic' and cast_theme != 'generic' and cast_theme != world_theme:
        warnings.append(_warning('cast_theme_mismatch', 'warning', f'Cast pack tone ({cast_theme}) differs from world tone ({world_theme}). This can still work, but expect a cross-genre table.', source='cast'))
    if world_theme != 'generic' and scenario_theme != 'generic' and scenario_theme != world_theme:
        warnings.append(_warning('scenario_theme_mismatch', 'warning', f'Scenario tone ({scenario_theme}) differs from world tone ({world_theme}). The branch will not block this, but the GM may need to bridge the fiction explicitly.', source='scenario'))

    if world_theme in {'mythos', 'urban_gothic'} and rules_family == 'd20':
        warnings.append(_warning('rules_tension', 'warning', f'{ruleset.title} is a more heroic rules family than the selected tone usually expects. Fragility and dread will rely more on GM pressure than on the rules alone.', source='ruleset'))
    if world_theme == 'fantasy' and rules_family == 'd100':
        warnings.append(_warning('rules_tension', 'info', f'{ruleset.title} will make this fantasy setup feel investigative and fragile rather than heroic. This is allowed on purpose.', source='ruleset'))
    if world_theme == 'transhuman' and rules_family == 'd20':
        warnings.append(_warning('rules_tension', 'info', f'{ruleset.title} is playable here, but the world will read more like action-adventure than high-detail transhuman intrigue.', source='ruleset'))
    if world_theme == 'urban_gothic' and rules_family == 'd10_pool':
        warnings.append(_warning('rules_fit', 'info', f'{ruleset.title} naturally supports coterie intrigue, hunger pressure, and social leverage in this selected tone.', source='ruleset'))
    if world_theme == 'mythos' and rules_family == 'd10_pool':
        warnings.append(_warning('rules_tension', 'info', f'{ruleset.title} will make the table read more as personal-political horror than ordinary investigative fragility.', source='ruleset'))

    human_players = int(config.get('humanPlayers') or 0)
    ai_players = int(config.get('aiPlayers') or 0)
    gm_mode = str(config.get('gmMode') or 'ai_gm')
    if human_players == 0 and ai_players == 0:
        warnings.append(_warning('empty_table', 'warning', 'No human or AI players are configured around the table. The branch will not silently fabricate a full party here.', source='table'))
    if gm_mode.startswith('human') and str(config.get('npcDensity') or 'normal') == 'high':
        warnings.append(_warning('npc_density', 'info', 'High NPC density under a human-led table can become noisy. NPC presence is still optional and remains at the GM’s discretion.', source='table'))

    severe = [row for row in warnings if row['severity'] == 'warning']
    status = 'aligned' if not warnings else ('mixed' if not severe else 'risky')
    score = max(40, 100 - 12 * len(severe) - 5 * (len(warnings) - len(severe)))
    return {
        'status': status,
        'score': score,
        'warnings': warnings,
        'selection': {
            'worldTheme': world_theme,
            'castTheme': cast_theme,
            'scenarioTheme': scenario_theme,
            'rulesFamily': rules_family,
        },
    }
