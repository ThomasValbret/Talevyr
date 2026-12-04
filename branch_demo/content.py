from __future__ import annotations

import json
from copy import deepcopy
import random
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from core.provider_contracts import selectable_provider_options, normalize_provider, provider_default_api_base_url, provider_requires_api_key_env, provider_default_api_key_env
from core.schemas import ModuleLibraryEntry
from branch_demo.director_stack import RUNTIME_ALLOCATION_MODES, NPC_MEDIATION_MODES, PROVIDER_ROUTING_MODES, ACTOR_RAG_MODES, SCENE_SPEAKER_ROUTING_MODES, DIRECT_SPEECH_POLICIES, AI_INITIATIVE_POLICIES, list_director_role_blueprint
from branch_demo.ai_launch_plan import AI_POWER_TIERS, ai_role_options
from branch_demo.turn_wait_truth import build_turn_wait_truth_manifest, wait_state_rows
from branch_demo.continuity_nudge_truth import build_continuity_nudge_truth_manifest, continuity_nudge_rows
from branch_demo.micro_nudge_shape_truth import build_micro_nudge_shape_truth_manifest, micro_nudge_shape_rows
from branch_demo.micro_nudge_cooldown_truth import build_micro_nudge_cooldown_truth_manifest, micro_nudge_cooldown_rows
from branch_demo.wait_texture_policy import build_wait_texture_policy_manifest, wait_texture_policy_rows
from branch_demo.wait_texture_reset_truth import build_wait_texture_reset_truth_manifest, wait_texture_reset_rows
from branch_demo.wait_voice_reentry_truth import build_wait_voice_reentry_truth_manifest, wait_voice_reentry_rows
from branch_demo.table_buffer_events import build_table_buffer_event_manifest, table_buffer_event_rows

CONTENT_ROOT = Path(__file__).resolve().parent.parent / 'branch_demo_content'
CONTENT_TYPES = ('worlds', 'rulesets', 'casts', 'scenarios')
LOCAL_PROVIDER_ORDER = ('ollama', 'ollama_cloud', 'lm_studio', 'llama_cpp', 'openai_compat', 'openai')
PROMPT_PROFILE_FOLDER = CONTENT_ROOT / 'prompt_profiles'
USER_LIBRARY_ROOT = CONTENT_ROOT / 'user_library'
SAFE_LIBRARY_ID_RE = re.compile(r'[^a-z0-9_\-]+')


@dataclass(frozen=True)
class PackRecord:
    id: str
    kind: str
    title: str
    description: str
    module: ModuleLibraryEntry
    game: dict[str, Any]
    raw: dict[str, Any]

    def catalog_row(self) -> dict[str, Any]:
        game = self.game if isinstance(self.game, dict) else {}
        char_opts = game.get('characterOptions') if isinstance(game.get('characterOptions'), dict) else {}
        return {
            'id': self.id,
            'kind': self.kind,
            'title': self.title,
            'description': self.description,
            'moduleId': self.module.id,
            'themeHints': list(self.module.themeHints or []),
            'recommendedProfile': self.module.recommendedProfile,
            'summary': game.get('summary') or game.get('objective') or '',
            'sceneTags': list(game.get('sceneTags') or []),
            'playRegime': str(game.get('playRegime') or ''),
            'ruleContractId': str(game.get('ruleContractId') or ''),
            'archetypes': list(char_opts.get('archetypes') or []),
            'builtin': not bool(self.raw.get('_userLibrary')),
            **({'worldVersionId': (game.get('publishedWorld') or {}).get('versionId'), 'publicationKind': 'sealed_world'} if isinstance(game.get('publishedWorld'), dict) else {}),
        }


@dataclass(frozen=True)
class PromptProfileRecord:
    id: str
    title: str
    description: str
    guidance: dict[str, Any]
    raw: dict[str, Any]

    def catalog_row(self) -> dict[str, Any]:
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'summary': str(self.guidance.get('summary') or ''),
            'styleTags': list(self.guidance.get('styleTags') or []),
        }


def _load_folder(kind: str, folder: Path, *, mark_user: bool = False) -> dict[str, PackRecord]:
    rows: dict[str, PackRecord] = {}
    if not folder.exists():
        return rows
    for path in sorted(folder.glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        if mark_user:
            data = {**data, '_userLibrary': True}
        module_payload = data.get('module') if isinstance(data.get('module'), dict) else {}
        if not module_payload.get('id') or not module_payload.get('name'):
            fallback_id = _sanitize_library_id(str(data.get('id') or path.stem))
            module_payload = {
                'id': str(module_payload.get('id') or f'module_{fallback_id}'),
                'name': str(module_payload.get('name') or f"{data.get('title') or path.stem} Module"),
                'description': str(module_payload.get('description') or data.get('description') or ''),
                'category': str(module_payload.get('category') or {'worlds': 'world', 'rulesets': 'rules', 'casts': 'party', 'scenarios': 'utility'}.get(kind, 'mixed')),
                'lineage': str(module_payload.get('lineage') or 'branch_overlay'),
                'branchTargets': list(module_payload.get('branchTargets') or ['jdr_demo']),
                'recommendedProfile': str(module_payload.get('recommendedProfile') or 'tabletop_demo'),
                'themeHints': list(module_payload.get('themeHints') or []),
                'compatibilityNotes': str(module_payload.get('compatibilityNotes') or 'Recovered user-library module metadata.'),
                'promptStrips': list(module_payload.get('promptStrips') or []),
                'promptAssignments': list(module_payload.get('promptAssignments') or []),
                'subagentGroups': list(module_payload.get('subagentGroups') or []),
                'starterArtifacts': list(module_payload.get('starterArtifacts') or []),
                'runtimeContext': list(module_payload.get('runtimeContext') or []),
            }
        module = ModuleLibraryEntry(**module_payload)
        record = PackRecord(
            id=str(data.get('id') or path.stem),
            kind=str(data.get('kind') or kind[:-1]),
            title=str(data.get('title') or path.stem),
            description=str(data.get('description') or ''),
            module=module,
            game=data.get('game') if isinstance(data.get('game'), dict) else {},
            raw=data,
        )
        rows[record.id] = record
    return rows


@lru_cache(maxsize=1)
def load_content_bank() -> dict[str, dict[str, PackRecord]]:
    bank: dict[str, dict[str, PackRecord]] = {kind: {} for kind in CONTENT_TYPES}
    for kind in CONTENT_TYPES:
        builtins = _load_folder(kind, CONTENT_ROOT / kind, mark_user=False)
        user_rows = _load_folder(kind, USER_LIBRARY_ROOT / kind, mark_user=True)
        bank[kind].update(builtins)
        bank[kind].update(user_rows)
    return bank


@lru_cache(maxsize=1)
def load_prompt_profiles() -> dict[str, PromptProfileRecord]:
    profiles: dict[str, PromptProfileRecord] = {}
    if not PROMPT_PROFILE_FOLDER.exists():
        return profiles
    for path in sorted(PROMPT_PROFILE_FOLDER.glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        record = PromptProfileRecord(
            id=str(data.get('id') or path.stem),
            title=str(data.get('title') or path.stem),
            description=str(data.get('description') or ''),
            guidance=data.get('guidance') if isinstance(data.get('guidance'), dict) else {},
            raw=data,
        )
        profiles[record.id] = record
    return profiles


def _records(kind: str) -> dict[str, PackRecord]:
    bank = load_content_bank()
    if kind not in bank:
        raise KeyError(f'Unsupported content kind: {kind}')
    return bank[kind]


def list_catalog() -> dict[str, list[dict[str, Any]] | dict[str, Any]]:
    bank = load_content_bank()
    return {
        'worlds': [item.catalog_row() for item in bank['worlds'].values()],
        'rulesets': [item.catalog_row() for item in bank['rulesets'].values()],
        'casts': [item.catalog_row() for item in bank['casts'].values()],
        'scenarios': [item.catalog_row() for item in bank['scenarios'].values()],
        'promptProfiles': [item.catalog_row() for item in load_prompt_profiles().values()],
        'providers': list_local_first_provider_options(),
        'aiLaunchRoles': ai_role_options(),
        'aiPowerTiers': deepcopy(AI_POWER_TIERS),
        'embeddingMemoryModes': [
            {'value': 'session_ephemeral', 'label': 'Session éphémère'},
            {'value': 'campaign_persistent', 'label': 'Campagne persistante'},
            {'value': 'table_shared', 'label': 'Mémoire partagée de table'},
            {'value': 'off', 'label': 'Désactivée'},
        ],
        'embeddingRetrievalModes': [
            {'value': 'optional', 'label': 'Retrieval optionnel'},
            {'value': 'light', 'label': 'Retrieval léger'},
            {'value': 'standard', 'label': 'Retrieval standard'},
            {'value': 'off', 'label': 'Sans retrieval'},
        ],
        'gmModes': [
            {'value': 'ai_gm', 'label': 'AI GM'},
            {'value': 'co_gm_ai_support', 'label': 'Human table + AI support GM'},
            {'value': 'human_gm_ai_team', 'label': 'Human GM with AI team'},
            {'value': 'human_facilitated', 'label': 'Human-facilitated'},
            {'value': 'all_ai_table', 'label': 'All AI table'},
        ],
        'interactionModes': [
            {'value': 'shared_text', 'label': 'Shared text table'},
            {'value': 'seat_whispers', 'label': 'Seat whispers / private dispatches'},
            {'value': 'browser_voice', 'label': 'Browser voice input'},
            {'value': 'spoken_ai_gm', 'label': 'Spoken AI GM bridge'},
        ],
        'features': {
            'tableDice': True,
            'sceneSketches': True,
            'browserVoiceInput': True,
            'browserSpeechOutput': True,
            'characterStudio': True,
            'aiTableAdvance': True,
            'userLibrarySave': True,
            'characterAssetLibrary': True,
            'compatibilityWarnings': True,
            'worldStudio': True,
            'campaignStudio': True,
            'adminAuthoring': True,
            'directorStack': True,
            'seatViews': True,
            'memoryStudio': True,
            'worldFoundry': True,
            'campaignFoundry': True,
        },
        'directorRoles': list_director_role_blueprint(),
        'slotReadinessStates': [
            {'value': 'hot_active', 'label': 'Hot active'},
            {'value': 'loaded_standby', 'label': 'Loaded standby'},
            {'value': 'warm_cold_ambiguous', 'label': 'Warm/cold ambiguous'},
            {'value': 'configured_cold', 'label': 'Configured / cold'},
            {'value': 'configured_unassigned', 'label': 'Configured / unassigned'},
            {'value': 'missing_provider', 'label': 'Missing provider'},
            {'value': 'missing_model', 'label': 'Missing model'},
            {'value': 'blocked_missing_api_key', 'label': 'Blocked: missing API key env'},
            {'value': 'blocked_missing_base_url', 'label': 'Blocked: missing base URL'},
        ],
        'slotReachabilityStates': [
            {'value': 'probe_deferred_to_runtime', 'label': 'Probe deferred to runtime'},
            {'value': 'credential_ready_unprobed', 'label': 'Credential-ready / unprobed'},
            {'value': 'bounded_probe_reachable', 'label': 'Bounded probe reachable'},
            {'value': 'bounded_probe_unreachable', 'label': 'Bounded probe unreachable'},
            {'value': 'bounded_probe_inconclusive', 'label': 'Bounded probe inconclusive'},
            {'value': 'launch_truth_limited', 'label': 'Launch truth limited'},
            {'value': 'runtime_truth_limited', 'label': 'Runtime truth limited'},
            {'value': 'configured_unassigned', 'label': 'Configured / unassigned'},
            {'value': 'missing_provider', 'label': 'Missing provider'},
            {'value': 'missing_model', 'label': 'Missing model'},
            {'value': 'blocked_missing_api_key', 'label': 'Blocked: missing API key env'},
            {'value': 'blocked_missing_base_url', 'label': 'Blocked: missing base URL'},
        ],
        'slotModelTruthStates': [
            {'value': 'role_bearing_confident', 'label': 'Role-bearing confidence bounded'},
            {'value': 'role_bearing_limited', 'label': 'Role-bearing truth limited'},
            {'value': 'reachable_endpoint_model_unconfirmed', 'label': 'Reachable endpoint / model unconfirmed'},
            {'value': 'configured_model_only', 'label': 'Configured model only'},
            {'value': 'unreachable_role_path', 'label': 'Unreachable role path'},
            {'value': 'configured_unassigned', 'label': 'Configured / unassigned'},
            {'value': 'missing_provider', 'label': 'Missing provider'},
            {'value': 'missing_model', 'label': 'Missing model'},
            {'value': 'blocked_missing_api_key', 'label': 'Blocked: missing API key env'},
            {'value': 'blocked_missing_base_url', 'label': 'Blocked: missing base URL'},
        ],
        'roleBearingConfidenceStates': [
            {'value': 'high', 'label': 'High bounded confidence'},
            {'value': 'medium', 'label': 'Medium bounded confidence'},
            {'value': 'low', 'label': 'Low bounded confidence'},
            {'value': 'blocked', 'label': 'Blocked confidence'},
            {'value': 'idle', 'label': 'No live confidence needed'},
        ],
        'turnWaitTruthStates': wait_state_rows(),
        'turnWaitTruthConfig': build_turn_wait_truth_manifest(),
        'continuityNudgeTruthStates': continuity_nudge_rows(),
        'continuityNudgeTruthConfig': build_continuity_nudge_truth_manifest(),
        'microNudgeShapeTruthStates': micro_nudge_shape_rows(),
        'microNudgeShapeTruthConfig': build_micro_nudge_shape_truth_manifest(),
        'microNudgeCooldownTruthStates': micro_nudge_cooldown_rows(),
        'microNudgeCooldownTruthConfig': build_micro_nudge_cooldown_truth_manifest(),
        'waitTexturePolicyStates': wait_texture_policy_rows(),
        'waitTexturePolicyConfig': build_wait_texture_policy_manifest(),
        'waitTextureResetStates': wait_texture_reset_rows(),
        'waitTextureResetConfig': build_wait_texture_reset_truth_manifest(),
        'waitVoiceReentryStates': wait_voice_reentry_rows(),
        'waitVoiceReentryConfig': build_wait_voice_reentry_truth_manifest(),
        'tableBufferEventStates': table_buffer_event_rows(),
        'tableBufferEventConfig': build_table_buffer_event_manifest(),
        'runtimeAllocationModes': deepcopy(RUNTIME_ALLOCATION_MODES),
        'npcMediationModes': deepcopy(NPC_MEDIATION_MODES),
        'providerRoutingModes': deepcopy(PROVIDER_ROUTING_MODES),
        'sceneSpeakerRoutingModes': deepcopy(SCENE_SPEAKER_ROUTING_MODES),
        'directSpeechPolicies': deepcopy(DIRECT_SPEECH_POLICIES),
        'aiInitiativePolicies': deepcopy(AI_INITIATIVE_POLICIES),
        'actorRagModes': deepcopy(ACTOR_RAG_MODES),
        'authoringOptions': {
            'worldStudio': {'options': {'era': ['ancient', 'medieval', 'early_modern', 'industrial', 'near_future', 'far_future'], 'genre': ['fantasy', 'grim_fantasy', 'transhuman_scifi', 'grim_scifi', 'mythos_horror', 'urban_gothic'], 'magicLevel': ['none', 'low', 'medium', 'high'], 'techLevel': ['stone', 'iron', 'powder', 'modern', 'hard_science', 'posthuman'], 'tone': ['heroic', 'grim', 'mystic', 'paranoid', 'decadent', 'survival'], 'horrorMode': ['none', 'uncanny', 'body', 'cosmic', 'psychological'], 'secrecy': ['open', 'hidden_orders', 'occult_underworld', 'state_secrets'], 'detailDepth': ['light', 'table_ready', 'deep'], 'surpriseMode': ['declared', 'hidden_to_players', 'ai_curated'], 'coherenceBias': ['strict', 'balanced', 'wild_but_bounded']}},
            'campaignStudio': {'options': {'skeletonType': ['investigation', 'heist', 'frontier_expedition', 'occult_descent', 'warband', 'survival', 'court_intrigue'], 'revelationPace': ['slow', 'steady', 'sharp'], 'difficulty': ['forgiving', 'standard', 'realistic'], 'partyBond': ['shared_contract', 'fragile_alliance', 'family', 'cell', 'crew'], 'mysteryOpacity': ['public_hook_hidden_truth', 'fog_of_war', 'mostly_open'], 'prepDepth': ['light', 'table_ready', 'deep'], 'twistBudget': ['low', 'medium', 'high']}},
        },
        'counts': {kind: len(bank[kind]) for kind in CONTENT_TYPES},
    }


def get_pack(kind: str, pack_id: str) -> PackRecord:
    return _records(kind)[pack_id]


def get_prompt_profile(profile_id: str | None) -> PromptProfileRecord | None:
    if not profile_id:
        return None
    return load_prompt_profiles().get(profile_id)


def resolve_selection(kind: str, chosen_id: str | None, *, randomize: bool = False, rng: random.Random | None = None) -> PackRecord:
    records = list(_records(kind).values())
    if not records:
        raise ValueError(f'No content available for {kind}')
    if randomize and not chosen_id:
        rng = rng or random.Random()
        return rng.choice(records)
    if chosen_id:
        return _records(kind)[chosen_id]
    return records[0]


def _affinity_tokens(pack: PackRecord | None) -> set[str]:
    """Return coarse thematic tokens for safe default pack matching.

    This is deliberately small and deterministic.  It is used only when the
    user selected a reference world/ruleset but left cast/scenario unspecified;
    explicit selections always win.
    """
    if pack is None:
        return set()
    game = pack.game if isinstance(pack.game, dict) else {}
    raw = [pack.id, pack.title]
    raw.extend(str(item) for item in (pack.module.themeHints or []))
    raw.extend(str(item) for item in (game.get('sceneTags') or []))
    joined = ' '.join(raw).lower().replace('-', '_')
    aliases = {
        'high_fantasy': 'fantasy', 'low_fantasy': 'fantasy', 'd20': 'fantasy',
        'transhuman': 'scifi', 'habitat': 'scifi', 'mesh': 'scifi',
        'urban_gothic': 'gothic', 'vampire': 'gothic', 'night': 'gothic',
        'noir': 'noir', 'mythos': 'mythos', 'horror': 'mythos',
        'grimdark': 'grimdark', 'old_world': 'grimdark',
        'adventure': 'adventure', 'dungeon': 'adventure', 'vault': 'adventure',
        'investigation': 'investigation', 'mystery': 'investigation',
    }
    tokens: set[str] = set()
    for source, canonical in aliases.items():
        if source in joined:
            tokens.add(canonical)
    for part in re.findall(r'[a-z0-9_]+', joined):
        if len(part) >= 4:
            tokens.add(part)
    return tokens


def resolve_affinity_selection(kind: str, *, anchors: list[PackRecord | None], rng: random.Random | None = None) -> PackRecord:
    """Choose the most thematically aligned default without overriding intent."""
    records = list(_records(kind).values())
    if not records:
        raise ValueError(f'No content available for {kind}')
    anchor_tokens: set[str] = set()
    for anchor in anchors:
        anchor_tokens.update(_affinity_tokens(anchor))
    if not anchor_tokens:
        return records[0]
    scored: list[tuple[int, int, PackRecord]] = []
    for index, record in enumerate(records):
        score = len(anchor_tokens & _affinity_tokens(record))
        scored.append((score, -index, record))
    best_score = max(score for score, _, _ in scored)
    if best_score <= 0:
        return records[0]
    best = [record for score, _, record in scored if score == best_score]
    if len(best) == 1:
        return best[0]
    rng = rng or random.Random(0)
    return rng.choice(best)


def build_inline_pack(kind: str, payload: dict[str, Any] | None, *, fallback_id: str, fallback_title: str) -> PackRecord | None:
    if not isinstance(payload, dict):
        return None
    cleaned = {**payload}
    module_payload = cleaned.get('module') if isinstance(cleaned.get('module'), dict) else {}
    game_payload = cleaned.get('game') if isinstance(cleaned.get('game'), dict) else {}
    title = str(cleaned.get('title') or fallback_title).strip() or fallback_title
    description = str(cleaned.get('description') or '').strip()
    record_id = str(cleaned.get('id') or fallback_id).strip() or fallback_id
    default_category = {'world': 'world', 'ruleset': 'rules', 'cast': 'party', 'scenario': 'utility'}.get(kind, 'mixed')
    module_defaults = {
        'id': str(module_payload.get('id') or f'module_{record_id}'),
        'name': str(module_payload.get('name') or f'{title} Module'),
        'description': str(module_payload.get('description') or description),
        'category': str(module_payload.get('category') or default_category),
        'lineage': 'branch_overlay',
        'branchTargets': list(module_payload.get('branchTargets') or ['jdr_demo']),
        'recommendedProfile': str(module_payload.get('recommendedProfile') or 'tabletop_demo'),
        'themeHints': list(module_payload.get('themeHints') or []),
        'compatibilityNotes': str(module_payload.get('compatibilityNotes') or 'Inline campaign-prep asset for the JDR demo branch.'),
        'promptStrips': list(module_payload.get('promptStrips') or []),
        'promptAssignments': list(module_payload.get('promptAssignments') or []),
        'subagentGroups': list(module_payload.get('subagentGroups') or []),
        'starterArtifacts': list(module_payload.get('starterArtifacts') or []),
        'runtimeContext': list(module_payload.get('runtimeContext') or []),
    }
    module = ModuleLibraryEntry(**module_defaults)
    return PackRecord(
        id=record_id,
        kind=kind,
        title=title,
        description=description,
        module=module,
        game=game_payload,
        raw=cleaned,
    )


def resolve_or_inline_selection(kind_plural: str, *, chosen_id: str | None, custom_payload: dict[str, Any] | None, randomize: bool = False, rng: random.Random | None = None) -> PackRecord:
    singular = kind_plural[:-1] if kind_plural.endswith('s') else kind_plural
    inline = build_inline_pack(singular, custom_payload, fallback_id=f'custom_{singular}', fallback_title=f'Custom {singular.title()}')
    if inline is not None:
        return inline
    return resolve_selection(kind_plural, chosen_id, randomize=randomize, rng=rng)


def _sanitize_library_id(text: str) -> str:
    lowered = SAFE_LIBRARY_ID_RE.sub('_', text.lower()).strip('_')
    return lowered[:64] or 'custom_pack'


def save_user_pack(kind_plural: str, payload: dict[str, Any]) -> dict[str, Any]:
    if kind_plural not in CONTENT_TYPES:
        raise KeyError(kind_plural)
    singular = kind_plural[:-1]
    title = str(payload.get('title') or f'Custom {singular.title()}').strip() or f'Custom {singular.title()}'
    requested_id = _sanitize_library_id(str(payload.get('id') or title))
    fallback_id = requested_id if requested_id.startswith('user_') else f'user_{requested_id}'
    if kind_plural == 'worlds' and fallback_id.startswith(('user_worldv_', 'user_worlddraft_')):
        raise ValueError('Une version publiée du Studio est immuable; publiez une nouvelle version.')
    payload = {**payload, 'id': fallback_id}
    record = build_inline_pack(singular, payload, fallback_id=fallback_id, fallback_title=title)
    if record is None:
        raise ValueError('Expected a JSON object payload for a library pack.')
    target_dir = USER_LIBRARY_ROOT / kind_plural
    target_dir.mkdir(parents=True, exist_ok=True)
    serializable = {**record.raw}
    serializable['id'] = record.id
    serializable['kind'] = singular
    serializable['title'] = record.title
    serializable['description'] = record.description
    serializable['module'] = record.module.model_dump()
    serializable['game'] = record.game
    (target_dir / f'{record.id}.json').write_text(json.dumps(serializable, indent=2, ensure_ascii=False), encoding='utf-8')
    load_content_bank.cache_clear()
    return {'saved': True, 'kind': kind_plural, 'record': get_pack(kind_plural, record.id).catalog_row()}


def list_local_first_provider_options() -> list[dict[str, str]]:
    # JDR play exposes only providers that branch_demo.providers.call_chat_provider
    # can actually call today, including local and direct cloud transports. Hiding generic providers avoids a
    # misleading setup surface where a provider is selectable but not wired to
    # the AI MJ runtime.
    options_by_value = {item['value']: item for item in selectable_provider_options()}
    ordered: list[dict[str, str]] = []
    for provider in LOCAL_PROVIDER_ORDER:
        row = options_by_value.get(provider)
        if row:
            ordered.append({
                'value': provider,
                'label': row['label'],
                'defaultBaseUrl': provider_default_api_base_url(provider),
                'normalizedProvider': normalize_provider(provider),
                'requiresApiKeyEnv': provider_requires_api_key_env(provider),
                'defaultApiKeyEnv': provider_default_api_key_env(provider),
                'playBranchSupported': True,
                'playBranchNote': 'Wired to the JDR AI MJ call path.',
            })
    return ordered
