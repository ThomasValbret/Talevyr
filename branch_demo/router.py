from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StrictInt, field_validator

from branch_demo.content import get_pack, list_catalog, save_user_pack
from branch_demo.provider_settings import require_local_settings
from branch_demo.provider_credentials import validate_references
from branch_demo.admin import admin_status, change_admin_password, configure_admin_password, create_delegate_code, login_admin, logout_admin, redeem_delegate_code, require_admin
from branch_demo.server_instance import (
    server_instance_status,
    configure_server_settings,
    register_player_account,
    login_player_account,
    logout_player_account,
    get_player_profile,
    create_play_group,
    list_player_groups,
    get_play_group,
    create_group_invite,
    redeem_group_invite,
    link_group_session,
)
from branch_demo.world_studio import generate_world_frame, world_options
from branch_demo.campaign_studio import generate_campaign_frame, campaign_options
from branch_demo.generation_manifest import generation_docs_manifest
from branch_demo.character_assets import list_character_assets, save_character_asset
from branch_demo.compatibility import evaluate_selection
from branch_demo.providers import ProviderCallError, provider_validation_token_matches, validate_provider_for_ai_mj
from branch_demo.ai_launch_plan import build_ai_launch_plan, director_stack_request_from_plan, merge_director_stack_request
from branch_demo.session_authority import (
    AuthorityError,
    AuthorityForbidden,
    authorize_manager,
    authority_snapshot,
    command_diagnostics,
    execute_authoritative_command,
    issue_capability,
    validate_capability,
    recover_stale_session_work,
)
from branch_demo.engine import (
    advance_ai_table,
    continue_table_conversation,
    create_game_session,
    generate_character_studio_bundle,
    get_game_asset_library,
    get_game_debug,
    get_game_session,
    get_memory_cluster_bundle,
    get_memory_connector_bundle,
    ingest_session_memory,
    search_session_memory,
    get_human_gm_assist_bundle,
    request_human_gm_assist_generation,
    edit_human_gm_assist_proposal,
    accept_human_gm_assist_proposal,
    create_ordinary_npc_direct,
    get_gm_regie_bundle,
    update_director_runtime_bundle,
    update_live_npc,
    get_game_view,
    get_generation_cost_bundle,
    update_session_generation_cost,
    get_canonical_consequence_bundle,
    commit_session_canonical_consequence,
    get_table_sync,
    join_table_seat,
    leave_table_seat,
    get_scene_sketch_bundle,
    list_character_studio_options,
    list_game_slots,
    load_game_slot,
    roll_dice_on_table,
    request_table_roll,
    save_game_session,
    open_next_campaign_scenario_for_session,
    arbitrate_intent,
    share_table_free_roll,
    get_world_memory_bundle,
    get_world_continuity_bundle,
    clear_world_memory,
    reframe_scene,
    transition_scene,
    submit_action,
    submit_reaction,
    skip_current_turn,
    cast_clarification_skip_vote,
    get_lobby_state,
    join_lobby_player,
    cast_lobby_vote,
    submit_lobby_bio,
    get_lobby_character,
    propose_lobby_biographies,
    set_lobby_ready,
    advance_lobby_phase,
    advance_async_preparation_for_session,
    recover_provider_and_retry_preparation,
    get_preparation_stream_bundle,
    get_turn_stream_bundle,
    append_lobby_chat_message,
    set_lobby_manager_character_controls,
)

_PUBLIC_SESSION_PATHS = {
    ('GET', '/lobby'),
    ('POST', '/lobby/join'),
    ('POST', '/authorize-manager'),
}

_PLAYER_COMMAND_SCOPES = {
    '/character/ability': 'command:action',
    '/table/free-roll-share': 'command:roll',
    '/round': 'command:action',
    '/roll-request': 'command:roll_request',
    '/roll': 'command:roll',
    '/arbitrate-intent': 'command:action',
    '/action': 'command:action',
    '/reaction': 'command:reaction',
    '/turn/skip': 'command:skip_turn',
    '/clarification/vote-skip': 'command:clarification_vote',
    '/advance-ai': 'command:advance_ai',
    '/conversation/continue': 'command:conversation_continue',
    '/memory/search': 'view:player',
}



def _session_authority_scope(request: Request) -> str | None:
    """Return the minimum capability required before a session route runs.

    Endpoints that already authenticate a public join or manager code are
    explicitly listed above. Every other session endpoint is deny-by-default:
    player commands retain their command scope, reads require a player or host
    capability, and unmatched writes require the operator wildcard.
    """
    session_id = str(request.path_params.get('session_id') or '')
    if not session_id:
        return None
    path = request.url.path
    prefix = f'/api/play/sessions/{session_id}'
    suffix = path[len(prefix):] or '/'
    method = request.method.upper()
    if (method, suffix) in _PUBLIC_SESSION_PATHS:
        return None
    if method == 'GET':
        if suffix == '/turn/stream' or suffix == '/sync' or suffix == '/world-continuity' or suffix == '/memory' or suffix == '/memory/search':
            return 'view:player'
        if suffix == '/canonical-consequences':
            return 'view:player'  # handler additionally binds actorId or requires canonical scope
        if suffix == '/gm-assist' or suffix.startswith('/gm-assist/'):
            return 'command:gm_assist'
        if any(suffix == item or suffix.startswith(item) for item in (
            '/preparation/stream', '/debug', '/gm-regie',
            '/authority/diagnostics', '/generation-cost', '/slots',
            '/assets', '/scene-sketch', '/world-memory',
        )) or suffix == '/':
            return 'view:canonical'
        return 'view:player'
    for route_suffix, scope in _PLAYER_COMMAND_SCOPES.items():
        if suffix == route_suffix or suffix.startswith(route_suffix + '/'):
            return scope
    if suffix in {'/lobby/chat', '/lobby/vote', '/lobby/ready', '/lobby/bio', '/lobby/bio/propose'} or suffix.startswith('/lobby/character/'):
        return 'view:player'  # handlers also bind the seat to this capability
    if suffix == '/leave-seat':
        return 'view:player'
    if suffix == '/gm-assist/generate' or (suffix.startswith('/gm-assist/proposals/') and method == 'PATCH'):
        return 'command:gm_assist'
    if suffix.startswith('/gm-assist/proposals/') and suffix.endswith('/accept'):
        return 'command:gm_assist_apply'
    if suffix == '/gm-assist/npc/create':
        return 'command:gm_npc_create'
    if method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
        return 'authority:manage_session'
    return 'view:player'


def _enforce_session_authority(request: Request) -> None:
    scope = _session_authority_scope(request)
    if scope is None:
        return
    session_id = str(request.path_params.get('session_id') or '')
    actor_id = request.query_params.get('actorId', '')
    seat_id = request.query_params.get('seatId', '')
    try:
        validate_capability(
            session_id,
            request.headers.get('X-Table-Capability', ''),
            required_scope=scope,
            actor_id=actor_id,
            seat_id=seat_id,
        )
    except AuthorityError as exc:
        _raise_authority_http(exc)


router = APIRouter(
    prefix='/api/play', tags=['play'],
    dependencies=[Depends(_enforce_session_authority)],
)


def _raise_authority_http(exc: AuthorityError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


def _legacy_trusted_local_enabled() -> bool:
    profile = str(os.environ.get('TALEVYR_SERVER_PROFILE') or 'rpg').strip().lower()
    if profile == 'rpg':
        return False
    return str(os.environ.get('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY') or '').strip().lower() in {'1', 'true', 'yes', 'on'}


def _command_meta(command_id: str, expected_revision: int | None) -> tuple[str, int]:
    cid = str(command_id or '').strip()
    if not cid:
        raise HTTPException(status_code=428, detail='X-Command-Id is required for authoritative session mutations')
    if expected_revision is None:
        raise HTTPException(status_code=428, detail='X-Expected-Revision is required for authoritative session mutations')
    return cid, int(expected_revision)


def _attach_capability(payload: dict[str, Any], key: str, capability: dict[str, Any]) -> dict[str, Any]:
    payload[key] = capability
    payload['authority'] = {
        **(payload.get('authority') if isinstance(payload.get('authority'), dict) else {}),
        'revision': int(capability.get('revision') or (payload.get('authority') or {}).get('revision') or 0),
    }
    return payload


def _execute_session_command_http(
    session_id: str,
    *,
    command_id: str,
    expected_revision: int | None,
    capability_token: str,
    command_type: str,
    required_scope: str,
    handler,
    actor_id: str = '',
    seat_id: str = '',
    effect_kind: str = '',
) -> dict[str, Any]:
    if _legacy_trusted_local_enabled() and (not str(capability_token or '').strip() or not str(command_id or '').strip() or expected_revision is None):
        return handler()
    cid, revision = _command_meta(command_id, expected_revision)
    try:
        capability = validate_capability(session_id, capability_token, required_scope=required_scope, actor_id=actor_id, seat_id=seat_id)
        result = execute_authoritative_command(
            session_id,
            command_id=cid,
            expected_revision=revision,
            capability_token=capability_token,
            command_type=command_type,
            required_scope=required_scope,
            handler=handler,
            actor_id=actor_id,
            seat_id=seat_id,
            effect_kind=effect_kind,
        )
        from branch_demo.player_commands import project_receipt
        return project_receipt(session_id, result, capability)
    except AuthorityError as exc:
        _raise_authority_http(exc)


class PlayBootstrapRequest(BaseModel):
    imposedCharacters: bool | None = None
    startingLevel: int = Field(default=1,ge=1,le=10)
    characterAllocationMode: Literal['point_buy','random','fixed'] = 'point_buy'
    allowedCharacterRoles: list[str] | None = Field(default=None,max_length=40)
    campaignName: str = ''
    saveSlotName: str = 'autosave'
    humanPlayers: int = Field(default=1, ge=0, le=6)
    aiPlayers: int = Field(default=0, ge=0, le=6)
    npcEnabled: bool = True
    npcDensity: str = 'normal'
    worldId: str | None = None
    selectionModes: dict[str, Literal['automatic','manager_choice','random','player_vote']] | None = None
    worldWorkshop: bool = False
    campaignMode: Literal['autonomous_scenario','campaign'] = 'autonomous_scenario'
    worldComplexity: Literal['','minimal','basic','medium','major','extended'] = ''
    sessionDurationMinutes: int | None = Field(default=None,ge=15,le=720)
    rulesetId: str | None = None
    castId: str | None = None
    scenarioId: str | None = None
    scenarioMode: Literal['library','generate'] = 'library'
    gameTypes: list[str] | None = None
    settingGenre: str = ''  # empty → unspecified in normalize; not a silent fantasy choice
    era: str = ''
    promptProfileId: str = 'structured_ai_gm'
    language: Literal['fr', 'en'] = 'fr'
    openingStyle: Literal['standard','social','mission','journey','mystery','crisis','scenario'] = 'standard'
    customWorld: dict[str, Any] | None = None
    customRuleset: dict[str, Any] | None = None
    ruleCustomization: dict[str, Any] | None = None
    customCast: dict[str, Any] | None = None
    customScenario: dict[str, Any] | None = None
    customPromptBundle: dict[str, Any] | None = None
    characterAssetId: str = ''
    prepNotes: str = ''
    playerCharacters: list[dict[str, Any]] | None = None
    aiCharacterRoster: list[dict[str, Any]] | None = None
    npcCharacterRoster: list[dict[str, Any]] | None = None
    gmMode: str = 'ai_gm'
    randomize: bool = False
    seed: int | None = None
    provider: str = 'ollama'
    model: str = ''
    baseUrl: str = ''
    apiKeyEnv: str = ''
    temperature: float = 0.4
    providerValidationToken: str = ''
    providerValidationOk: bool = False
    aiLaunchSlots: list[dict[str, Any]] | None = None
    aiSelectionDelegatedToPlayers: bool = False
    embeddingPlan: dict[str, Any] | None = None
    aiHyperparameters: dict[str, Any] | None = None
    interactionMode: str = 'shared_text'
    interactionPolicy: dict[str, Any] | None = None
    directorStack: dict[str, Any] | None = None
    stagedLaunch: bool = False
    launchPreparationMode: Literal['', 'complete', 'essential'] = ''
    waitForPlayers: bool = True
    characterAuthorshipMode: Literal['', 'player_authored_only', 'ai_assisted_partial', 'ai_assisted_background_only', 'ai_full_biography', 'hybrid_prompted'] = ''
    characterProvisionMode: Literal['', 'player_selected', 'pregenerated_optional', 'pregenerated_imposed', 'gm_curated'] = ''
    asyncPreparationSpeed: str = 'visible'
    providerCallBudgets: dict[str, Any] | None = None
    turnComputationPolicy: dict[str, Any] | None = None
    clarificationPolicy: dict[str, Any] | None = None
    behaviorPolicy: dict[str, Any] | None = None
    generationCostPolicy: dict[str, Any] | None = None
    narrativeAdjudicationPolicy: dict[str, Any] | None = None
    characterEvolutionPolicy: dict[str, Any] | None = None
    preGameAcceptedMinutes: float = 60.0
    canRunOvernight: bool = False
    providerStreamingMode: str = 'observe'
    managerCode: str = ''
    joinCode: str = ''
    simpleCharacterProfile: str = ''
    runtimeCapabilityHint: str = ''
    tableAutonomyHint: str = ''
    tableStyleMode: str = ''
    personalHistoryMode: str = ''
    worldMemoryPolicy: str = 'session_ephemeral'
    personalHistoryIntensity: str = ''
    adversityMode: str = ''
    adversityIntensity: str = ''
    adversityScope: str = ''
    playerBiographySubmissionMode: str = ''
    setupVoteCategories: list[str] = Field(default_factory=list)
    voteCategoriesAllowed: list[str] | None = None
    parameterDecisionModes: dict[str, str] | None = None
    randomCharacterCategories: list[str] | None = None
    randomizeCharacterParametersTogether: bool = False


class GenerationCostUpdateRequest(BaseModel):
    phases: dict[str, Any] | None = None
    profile: str | None = None
    preGame: dict[str, Any] | None = None
    live: dict[str, Any] | None = None
    canonicalization: dict[str, Any] | None = None


class CanonicalConsequenceRequest(BaseModel):
    family: str = Field(min_length=1, max_length=48)
    consequenceId: str = Field(default='', max_length=160)
    summary: str = Field(default='', max_length=1200)
    actorId: str = Field(default='', max_length=160)
    targetActorIds: list[str] = Field(default_factory=list)
    visibility: str = 'shared'
    visibleActorIds: list[str] = Field(default_factory=list)
    source: str = 'operator_consequence'
    data: dict[str, Any] = Field(default_factory=dict)


class ProviderValidationRequest(BaseModel):
    provider: str = 'ollama'
    model: str = Field(default='', max_length=160)
    baseUrl: str = ''
    apiKeyEnv: str = ''
    temperature: float = 0.2
    worldSeed: str = ''


class PlayActionRequest(BaseModel):
    actorId: str
    text: str = ''
    roll: dict[str, Any] | None = None
    actionId: str = ''
    targetActorId: str = ''
    addressedToActorId: str = ''
    expressionClass: str = ''
    expressionMode: str = ''


class PlayReactionRequest(BaseModel):
    actorId: str = ''
    text: str = ''
    roll: dict[str, Any] | None = None
    skip: bool = False


class PlaySaveRequest(BaseModel):
    slotName: str = Field(default='manual save', min_length=1, max_length=80)
    note: str = ''


class PlayNextScenarioRequest(BaseModel):
    title: str = Field(default='', max_length=120)
    seed: int = Field(default=0, ge=0, le=2_147_483_647)


class PlayLoadSlotRequest(BaseModel):
    slotName: str = ''
    sessionId: str = ''
    resumeKey: str = Field(default='',max_length=160)


class PlayRollRequest(BaseModel):
    formula: str = Field(default='1d20', min_length=0, max_length=32)
    label: str = ''
    actorId: str = ''
    shareToHistory: bool = True
    visibility: str = 'public'
    requestId: str = ''
    forcedRolls: list[int] = Field(default_factory=list)


class PlayRollRequestCreate(BaseModel):
    actorId: str = ''
    formula: str = Field(default='1d20', min_length=2, max_length=32)
    label: str = ''
    visibility: str = 'public'
    requestedBy: str = 'gm'
    reason: str = ''
    difficulty: str = ''
    stat: str = ''
    skill: str = ''


class PlayTableFreeRollShareRequest(BaseModel):
    seatId: str = ''
    actorId: str = ''
    formula: str = Field(default='1d20', min_length=2, max_length=32)
    label: str = ''
    reason: str = 'free table toss'
    rolls: list[int] = Field(default_factory=list)
    total: int | None = None
    count: int = Field(default=1, ge=1, le=10)
    sides: int = Field(default=20, ge=2, le=100)
    modifier: int = Field(default=0, ge=-100, le=100)
    natural: int | None = None
    source: str = 'frontend_free_roll'


class PlaySketchRequest(BaseModel):
    reason: str = ''


class PlaySceneReframeRequest(BaseModel):
    location: str = ''
    objective: str = ''
    danger: str = ''
    reason: str = ''
    completionRequirements: list[dict[str, Any]] | None = Field(default=None, max_length=8)

    @field_validator('completionRequirements')
    @classmethod
    def bounded_requirements(cls, value):
        from branch_demo.canonical_consequences import canonical_requirement_valid
        if value is not None and not all(canonical_requirement_valid(row) for row in value):
            raise ValueError('Condition canonique invalide ; préciser une famille, une identité, un champ et une valeur autorisés.')
        return value


class PlaySceneTransitionRequest(BaseModel):
    location: str
    objective: str = ''
    danger: str = ''
    reason: str = ''
    elapsedMinutes: int | None = Field(default=None, ge=0, le=43200)
    travelMode: str = 'auto'
    npcMoves: list[dict[str, Any]] = Field(default_factory=list)


class PlayWorldMemoryClearRequest(BaseModel):
    preserveSeeds: bool = True


class PlayAiAdvanceRequest(BaseModel):
    steps: int = Field(default=1, ge=1, le=6)


class PlayConversationContinueRequest(BaseModel):
    actorId: str = ''
    reason: str = ''


class PlayTurnSkipRequest(BaseModel):
    actorId: str = ''
    reason: str = ''


class ClarificationSkipVoteRequest(BaseModel):
    voterActorId: str = Field(min_length=1, max_length=128)
    seatId: str = Field(min_length=1, max_length=128)


class AsyncPreparationTickRequest(BaseModel):
    forceComplete: bool = False
    executeReady: bool = False


class ProviderRecoveryRequest(BaseModel):
    managerCode: str = ''
    provider: str = 'ollama'
    model: str = Field(default='', max_length=160)
    baseUrl: str = ''
    apiKeyEnv: str = ''
    temperature: float = 0.35
    worldSeed: str = ''


class LibrarySaveRequest(BaseModel):
    adminToken: str = ''
    payload: dict[str, Any]


class CharacterAssetSaveRequest(BaseModel):
    adminToken: str = ''
    payload: dict[str, Any]


class TableSeatRequest(BaseModel):
    seatId: str = ''
    displayName: str = ''
    actorId: str = ''
    role: str = 'player'


class LobbyJoinRequest(BaseModel):
    seatName: str = Field(default='Seat', min_length=1, max_length=64)
    password: str = ''
    actorId: str = ''
    bio: str = ''


class ManagerAuthorizeRequest(BaseModel):
    managerCode: str = Field(min_length=1, max_length=128)


class LobbyVoteRequest(BaseModel):
    seatId: str = Field(min_length=1, max_length=64)
    category: str = Field(pattern='^(world|ruleset|characterAuthorshipMode|characterProvisionMode|partyKnowledgeMode|secretObjectiveMode|parameterAuthorityMode|tableStyleMode|secretRevealMode|privateBriefingMode|relationshipDramaMode|simpleCharacterProfile|personalHistoryMode|personalHistoryIntensity|adversityMode|adversityIntensity|adversityScope|playerBiographySubmissionMode)$')
    optionId: str = Field(min_length=1, max_length=128)


class LobbyManagerCharacterControlsRequest(BaseModel):
    managerCode: str = Field(default='', max_length=64)
    selected: dict[str, Any] | None = None
    decisionModes: dict[str, str] | None = None
    voteCategoriesAllowed: list[str] | None = None
    randomizeCategories: list[str] | None = None
    randomizeAll: bool = False


class LobbyBioRequest(BaseModel):
    seatId: str = Field(min_length=1, max_length=64)
    bio: str = ''


class LobbyBioProposalRequest(BaseModel):
    seatId: str = Field(min_length=1, max_length=64)
    inspiration: str = Field(default='', max_length=600)


class LobbyChatRequest(BaseModel):
    seatId: str = ''
    displayName: str = ''
    text: str = Field(min_length=1, max_length=1200)


class LobbyReadyRequest(BaseModel):
    seatId: str = Field(min_length=1, max_length=64)
    ready: bool = True


class LobbyAdvanceRequest(BaseModel):
    managerCode: str = Field(default='', max_length=64)
    phase: str = Field(pattern='^(world_vote|rules_vote|character_build|ready_check|in_play)$')


class CharacterGenerateRequest(BaseModel):
    worldId: str
    rulesetId: str
    roleType: str = Field(default='player', pattern='^(player|ai|npc|player_human|player_ai|npc_figure_support|npc_figure_threat|npc_major_support|npc_major_threat|antagonist)$')
    count: int = Field(default=1, ge=1, le=8)
    archetype: str = ''
    seed: int | None = None
    names: list[str] | None = None
    language: str | None = None
    namingLedger: dict[str, Any] | None = None
    reservedNames: list[str] | None = None
    creationNonce: str | None = None


class PlayAdminPasswordRequest(BaseModel):
    password: str = Field(min_length=4, max_length=128)


class PlayAdminChangePasswordRequest(BaseModel):
    token: str
    newPassword: str = Field(min_length=4, max_length=128)


class PlayAdminDelegateRequest(BaseModel):
    token: str
    label: str = ''


class PlayAdminRedeemRequest(BaseModel):
    code: str


class ServerSettingsRequest(BaseModel):
    adminToken: str = ''
    allowSelfRegistration: bool | None = None
    allowGroupCreation: bool | None = None
    allowInviteRedemption: bool | None = None
    allowPlayerSessionLaunch: bool | None = None
    allowPlayerSessionLinking: bool | None = None


class PlayerRegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)
    email: str = ''
    displayName: str = ''


class PlayerLoginRequest(BaseModel):
    login: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=128)


class PlayerTokenRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)


class PlayerGroupCreateRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=3, max_length=120)
    slug: str = ''


class PlayerGroupInviteRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    label: str = ''
    role: str = Field(default='member', pattern='^(member|manager)$')


class PlayerGroupRedeemRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=1, max_length=128)


class PlayerGroupSessionLinkRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    sessionId: str = Field(min_length=1, max_length=128)
    label: str = ''


class DirectorRuntimeUpdateRequest(BaseModel):
    allocationMode: str = ''
    allowAutoUnload: bool | None = None
    warmRoles: list[str] | None = None
    activateRole: str = ''
    routingMode: str = ''
    providerPool: list[dict[str, Any]] | None = None
    actorRagPolicy: dict[str, Any] | None = None
    sceneSpeakerPolicy: dict[str, Any] | None = None
    roles: dict[str, dict[str, Any]] = Field(default_factory=dict)


class NpcRegieUpdateRequest(BaseModel):
    enabled: bool | None = None
    agenda: str = ''
    gmNotes: str = ''
    promptOverride: str = ''
    mediation: str = ''
    temperament: str = ''


class AuthoringGenerateRequest(BaseModel):
    adminToken: str = ''
    payload: dict[str, Any] = Field(default_factory=dict)
    saveToLibrary: bool = False
    previewId: str = ''


class CampaignGenerateRequest(BaseModel):
    adminToken: str = ''
    payload: dict[str, Any] = Field(default_factory=dict)
    worldId: str | None = None
    customWorld: dict[str, Any] | None = None
    saveToLibrary: bool = False


class MemoryIngestRequest(BaseModel):
    collectionKey: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    sourceKind: str = 'note'
    sourceLabel: str = ''


class MemorySearchRequest(BaseModel):
    query: str = ''
    collectionKeys: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    topK: int = Field(default=8, ge=1, le=20)


@router.get('/catalog')
def api_play_catalog():
    return list_catalog()



@router.post('/provider/validate')
def api_play_provider_validate(body: ProviderValidationRequest, request: Request):
    if body.apiKeyEnv.startswith('talevyr-key:'):
        require_local_settings(request, Response())
    try:
        return validate_provider_for_ai_mj(
            provider=body.provider,
            model=body.model.strip(),
            base_url=body.baseUrl.strip(),
            api_key_env=body.apiKeyEnv.strip(),
            temperature=body.temperature,
            world_seed=body.worldSeed.strip(),
        )
    except ProviderCallError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc



@router.get('/memory/connectors')
def api_play_memory_connectors():
    return get_memory_connector_bundle()


@router.get('/generation/docs')
def api_play_generation_docs():
    return generation_docs_manifest()


@router.get('/admin/status')
def api_play_admin_status():
    return admin_status()


@router.post('/admin/configure')
def api_play_admin_configure(body: PlayAdminPasswordRequest, request: Request):
    require_local_settings(request, Response())
    try:
        return configure_admin_password(body.password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/admin/login')
def api_play_admin_login(body: PlayAdminPasswordRequest):
    try:
        return login_admin(body.password)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post('/admin/change-password')
def api_play_admin_change_password(body: PlayAdminChangePasswordRequest):
    try:
        return change_admin_password(body.token, body.newPassword)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/admin/delegate')
def api_play_admin_delegate(body: PlayAdminDelegateRequest):
    try:
        return create_delegate_code(body.token, label=body.label)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post('/admin/redeem')
def api_play_admin_redeem(body: PlayAdminRedeemRequest):
    try:
        return redeem_delegate_code(body.code)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post('/admin/logout')
def api_play_admin_logout(body: PlayAdminDelegateRequest):
    return logout_admin(body.token)


@router.get('/server/status')
def api_play_server_status():
    return server_instance_status()


@router.post('/server/admin/settings')
def api_play_server_admin_settings(body: ServerSettingsRequest):
    try:
        patch = {
            'allowSelfRegistration': body.allowSelfRegistration,
            'allowGroupCreation': body.allowGroupCreation,
            'allowInviteRedemption': body.allowInviteRedemption,
            'allowPlayerSessionLaunch': body.allowPlayerSessionLaunch,
            'allowPlayerSessionLinking': body.allowPlayerSessionLinking,
        }
        patch = {key: value for key, value in patch.items() if value is not None}
        return configure_server_settings(admin_token=body.adminToken, patch=patch)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post('/server/register')
def api_play_server_register(body: PlayerRegisterRequest):
    try:
        return register_player_account(username=body.username, password=body.password, email=body.email, display_name=body.displayName)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/server/login')
def api_play_server_login(body: PlayerLoginRequest):
    try:
        return login_player_account(login=body.login, password=body.password)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post('/server/logout')
def api_play_server_logout(body: PlayerTokenRequest):
    return logout_player_account(token=body.token)


@router.post('/server/me')
def api_play_server_me(body: PlayerTokenRequest):
    try:
        return get_player_profile(token=body.token)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post('/server/groups')
def api_play_server_groups_create(body: PlayerGroupCreateRequest):
    try:
        return create_play_group(token=body.token, name=body.name, slug=body.slug)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/server/groups/list')
def api_play_server_groups_list(body: PlayerTokenRequest):
    try:
        return list_player_groups(token=body.token)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post('/server/groups/{group_id}')
def api_play_server_group_detail(group_id: str, body: PlayerTokenRequest):
    try:
        return get_play_group(token=body.token, group_id=group_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play group not found') from exc


@router.post('/server/groups/{group_id}/invites')
def api_play_server_group_invite(group_id: str, body: PlayerGroupInviteRequest):
    try:
        return create_group_invite(token=body.token, group_id=group_id, label=body.label, role=body.role)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play group not found') from exc


@router.post('/server/group-invites/redeem')
def api_play_server_group_redeem(body: PlayerGroupRedeemRequest):
    try:
        return redeem_group_invite(token=body.token, code=body.code)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/server/groups/{group_id}/sessions')
def api_play_server_group_session_link(group_id: str, body: PlayerGroupSessionLinkRequest):
    try:
        get_game_session(body.sessionId)
        return link_group_session(token=body.token, group_id=group_id, session_id=body.sessionId, label=body.label)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        detail = 'Play session not found' if exc.args and exc.args[0] == body.sessionId else 'Play group not found'
        raise HTTPException(status_code=404, detail=detail) from exc


@router.get('/world-studio/options')
def api_world_studio_options():
    return world_options()


@router.post('/world-studio/generate')
def api_world_studio_generate(body: AuthoringGenerateRequest):
    try:
        require_admin(body.adminToken)
        from branch_demo.world_library import generate_preview, publish_preview
        if body.previewId:
            if not body.saveToLibrary:
                raise ValueError('La référence d’aperçu sert à publier une version existante.')
            return publish_preview(body.previewId, owner='native_admin')
        draft = generate_preview(body.payload, owner='native_admin')
        if body.saveToLibrary:
            # Legacy single-request generate+save remains explicit and atomic.
            return publish_preview(draft['previewId'], owner='native_admin')
        return draft
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get('/campaign-studio/options')
def api_campaign_studio_options():
    return campaign_options()


@router.post('/campaign-studio/generate')
def api_campaign_studio_generate(body: CampaignGenerateRequest):
    try:
        require_admin(body.adminToken)
        world = None
        if body.worldId:
            world = get_pack('worlds', body.worldId)
        elif isinstance(body.customWorld, dict):
            from branch_demo.content import build_inline_pack
            if body.customWorld.get('module') and body.customWorld.get('game'):
                world = build_inline_pack('world', body.customWorld, fallback_id='custom_world', fallback_title=str(body.customWorld.get('title') or 'Custom World'))
            else:
                from branch_demo.world_studio import generate_world_frame as _gw
                generated_world = _gw(body.customWorld)
                world = build_inline_pack('world', generated_world['record'], fallback_id='custom_world', fallback_title='Custom World')
        generated = generate_campaign_frame(body.payload, world=world)
        saved = None
        if body.saveToLibrary:
            saved = save_user_pack('scenarios', generated['record'])
        return {'generated': generated, 'saved': saved}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'Unknown content id: {exc.args[0]}') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/bootstrap')
def api_play_bootstrap(body: PlayBootstrapRequest, request: Request):
    if 'talevyr-key:' in json.dumps(body.model_dump()):
        require_local_settings(request, Response())
    try:
        payload = body.model_dump()
        # Only the authenticated, private beta bridge can provide this context.
        beta_context = getattr(request.state, 'beta_context', None)
        if isinstance(beta_context, dict) and beta_context.get('party'):
            from db.sessions import list_sessions
            for previous in reversed(list_sessions()):
                old_state = json.loads(previous.get('workspace_state') or '{}')
                if old_state.get('meta', {}).get('betaContext', {}).get('party') == beta_context['party']:
                    return {'sessionId': previous['id'], 'operatorCapability': issue_capability(previous['id'], role='operator')}
            payload['_betaContext'] = dict(beta_context)
        payload['_explicitFields'] = sorted(body.model_fields_set)
        validate_references(payload)
        model = str(payload.get('model') or '').strip()
        gm_mode = str(payload.get('gmMode') or 'ai_gm')
        if gm_mode == 'ai_gm' and model:
            token = str(payload.get('providerValidationToken') or '').strip()
            if not token or not provider_validation_token_matches(
                token,
                provider=str(payload.get('provider') or ''),
                model=model,
                base_url=str(payload.get('baseUrl') or ''),
                api_key_env=str(payload.get('apiKeyEnv') or ''),
            ):
                raise ValueError('AI MJ launch requires a successful validation of the selected provider/model before players can join.')
            payload['providerValidationOk'] = True
        incoming_slots = payload.get('aiLaunchSlots') if isinstance(payload.get('aiLaunchSlots'), list) else []
        primary_override = next(
            (slot for slot in incoming_slots if isinstance(slot, dict) and str(slot.get('id') or slot.get('slotId') or '') == 'primary_ai'),
            {},
        )
        primary_ai_slot = {
            'id': 'primary_ai',
            'label': 'IA MJ principale',
            'provider': str(payload.get('provider') or primary_override.get('provider') or ''),
            'model': model or str(primary_override.get('model') or ''),
            'baseUrl': str(payload.get('baseUrl') or primary_override.get('baseUrl') or ''),
            'apiKeyEnv': str(payload.get('apiKeyEnv') or primary_override.get('apiKeyEnv') or ''),
            'roles': primary_override.get('roles') if isinstance(primary_override.get('roles'), list) else ['all'],
            'powerTier': str(primary_override.get('powerTier') or ''),
            'validationOk': bool(payload.get('providerValidationOk')),
            'validationToken': str(payload.get('providerValidationToken') or primary_override.get('validationToken') or ''),
            'hyperparametersEnabled': bool(primary_override.get('hyperparametersEnabled')),
            'hyperparameters': primary_override.get('hyperparameters') if isinstance(primary_override.get('hyperparameters'), dict) else (payload.get('aiHyperparameters') if isinstance(payload.get('aiHyperparameters'), dict) else {'temperature': payload.get('temperature')}),
        }
        extra_slots = [slot for slot in incoming_slots if not (isinstance(slot, dict) and str(slot.get('id') or slot.get('slotId') or '') == 'primary_ai')]
        from branch_demo.launch_round import embedding_defaults
        payload['embeddingPlan'] = embedding_defaults(payload.get('embeddingPlan'), payload)
        ai_launch_plan = build_ai_launch_plan(
            primary=primary_ai_slot,
            slots=extra_slots,
            delegated_to_players=bool(payload.get('aiSelectionDelegatedToPlayers')),
            embedding_plan=payload.get('embeddingPlan') if isinstance(payload.get('embeddingPlan'), dict) else {},
        )
        payload['aiLaunchPlan'] = ai_launch_plan
        payload['embeddingPlan'] = ai_launch_plan.get('embeddingPlan') or payload.get('embeddingPlan')
        payload['directorStack'] = merge_director_stack_request(
            payload.get('directorStack') if isinstance(payload.get('directorStack'), dict) else {},
            director_stack_request_from_plan(ai_launch_plan),
        )
        session = create_game_session(payload)
        operator = issue_capability(session['sessionId'], role='operator')
        return _attach_capability(session, 'operatorCapability', operator)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'Unknown content id: {exc.args[0]}') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get('/character/options')
def api_character_options(worldId: str | None = Query(default=None), rulesetId: str | None = Query(default=None)):
    try:
        return list_character_studio_options(world_id=worldId, ruleset_id=rulesetId)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'Unknown content id: {exc.args[0]}') from exc


@router.post('/character/generate')
def api_character_generate(body: CharacterGenerateRequest):
    try:
        world = get_pack('worlds', body.worldId)
        ruleset = get_pack('rulesets', body.rulesetId)
        return generate_character_studio_bundle(
            world=world,
            ruleset=ruleset,
            count=body.count,
            role_type=body.roleType,
            archetype=body.archetype,
            seed=body.seed,
            names=body.names,
            language=body.language,
            naming_ledger=body.namingLedger,
            reserved_names=body.reservedNames,
            creation_nonce=body.creationNonce,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'Unknown content id: {exc.args[0]}') from exc


@router.get('/character/library')
def api_character_library_list():
    return {'items': list_character_assets()}


@router.post('/character/library')
def api_character_library_save(body: CharacterAssetSaveRequest):
    try:
        require_admin(body.adminToken)
        return save_character_asset(body.payload)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.get('/compatibility')
def api_play_compatibility(worldId: str = Query(default=''), rulesetId: str = Query(default=''), castId: str = Query(default=''), scenarioId: str = Query(default=''), humanPlayers: int = Query(default=1), aiPlayers: int = Query(default=0), npcDensity: str = Query(default='normal'), gmMode: str = Query(default='ai_gm')):
    try:
        # Empty means generated/automatic. Never substitute the first library pack.
        selection = {'world': ('worlds', worldId), 'ruleset': ('rulesets', rulesetId), 'cast': ('casts', castId), 'scenario': ('scenarios', scenarioId)}
        packs = {name: get_pack(kind, value) if value else None for name, (kind, value) in selection.items()}
        result = evaluate_selection(**packs, config={'humanPlayers': humanPlayers, 'aiPlayers': aiPlayers, 'npcDensity': npcDensity, 'gmMode': gmMode})
        automatic = [name for name, pack in packs.items() if pack is None]
        result.update(automatic=automatic, complete=not automatic)
        if automatic:
            result['status'] = 'pending_generation'
            result['score'] = None  # A generated world cannot already be certified as aligned.
        return result
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'Unknown content id: {exc.args[0]}') from exc


@router.post('/library/{kind_plural}')
def api_save_user_library_pack(kind_plural: str, body: LibrarySaveRequest):
    try:
        require_admin(body.adminToken)
        return save_user_pack(kind_plural, body.payload)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'Unsupported library kind: {exc.args[0]}') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get('/sessions/{session_id}/lobby')
def api_play_session_lobby(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        # Before joining, the lobby is intentionally public but minimal.  A
        # player capability receives the same safe projection.  Only an
        # operator capability (or the explicit legacy-test flag) may read the
        # detailed preparation corridor used by the host UI.
        if _legacy_trusted_local_enabled() and not x_table_capability:
            return get_lobby_state(session_id, public=False)
        if x_table_capability:
            try:
                validate_capability(session_id, x_table_capability, required_scope='view:canonical')
                return get_lobby_state(session_id, public=False)
            except AuthorityError:
                cap = validate_capability(session_id, x_table_capability, required_scope='view:player')
                result = get_lobby_state(session_id, public=True)
                if cap.seat_id:
                    try:
                        result['ownCharacter'] = get_lobby_character(session_id, seat_id=cap.seat_id)
                    except ValueError as exc:
                        result['characterIssue'] = str(exc)
                return result
        return get_lobby_state(session_id, public=True)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc




@router.get('/sessions/{session_id}/preparation/stream')
async def api_play_session_preparation_stream(session_id: str, since: int = Query(default=0), limit: int = Query(default=180, ge=5, le=900)):
    async def event_source():
        last_seq = int(since or 0)
        sent_heartbeat = 0
        for _ in range(int(limit)):
            try:
                bundle = get_preparation_stream_bundle(session_id, since_seq=last_seq)
            except KeyError:
                yield f"event: error\ndata: {json.dumps({'detail': 'Play session not found'})}\n\n"
                return
            events = bundle.get('events') if isinstance(bundle.get('events'), list) else []
            for row in events:
                if not isinstance(row, dict):
                    continue
                last_seq = max(last_seq, int(row.get('seq') or 0))
                yield f"event: preparation\ndata: {json.dumps(row, ensure_ascii=False)}\n\n"
            stream = bundle.get('stream') if isinstance(bundle.get('stream'), dict) else {}
            prep = bundle.get('asyncPreparation') if isinstance(bundle.get('asyncPreparation'), dict) else {}
            if not events:
                sent_heartbeat += 1
                if sent_heartbeat >= 4:
                    sent_heartbeat = 0
                    heartbeat = {'seq': last_seq, 'kind': 'heartbeat', 'streamStatus': stream.get('status'), 'preparationStatus': prep.get('status'), 'percent': prep.get('percent')}
                    yield f"event: heartbeat\ndata: {json.dumps(heartbeat, ensure_ascii=False)}\n\n"
            if str(prep.get('status') or '') in {'done', 'blocked_recoverable'} and str(stream.get('status') or '') not in {'streaming'}:
                yield f"event: status\ndata: {json.dumps({'seq': last_seq, 'kind': 'closed_when_stable', 'preparationStatus': prep.get('status'), 'streamStatus': stream.get('status')}, ensure_ascii=False)}\n\n"
                return
            await asyncio.sleep(0.5)
    return StreamingResponse(event_source(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@router.post('/sessions/{session_id}/preparation/tick')
def api_play_session_preparation_tick(session_id: str, body: AsyncPreparationTickRequest):
    try:
        summary = advance_async_preparation_for_session(session_id, force_complete=body.forceComplete, execute_ready=body.executeReady)
        lobby = get_lobby_state(session_id)
        return {'sessionId': session_id, 'asyncPreparation': summary, 'lobby': lobby.get('lobby') or {}}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc




def _authenticated_manager_code(session_id: str, code: str, request: Request) -> str:
    token = request.headers.get('X-Table-Capability', '')
    if token:
        try:
            validate_capability(session_id, token, required_scope='view:canonical')
        except AuthorityError as exc:
            _raise_authority_http(exc)
        return str(get_game_session(session_id)['state'].get('lobby', {}).get('managerCode') or '')
    return code.strip()


@router.post('/sessions/{session_id}/provider/recover')
def api_play_session_provider_recover(session_id: str, body: ProviderRecoveryRequest, request: Request):
    if body.apiKeyEnv.startswith('talevyr-key:'):
        require_local_settings(request, Response())
    try:
        return recover_provider_and_retry_preparation(
            session_id,
            manager_code=_authenticated_manager_code(session_id, body.managerCode, request),
            provider=body.provider.strip(),
            model=body.model.strip(),
            base_url=body.baseUrl.strip(),
            api_key_env=body.apiKeyEnv.strip(),
            temperature=body.temperature,
            world_seed=body.worldSeed.strip(),
        )
    except ProviderCallError as exc:
        raise HTTPException(status_code=422, detail=f'Provider recovery probe failed: {exc}') from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/lobby/join')
def api_play_session_lobby_join(session_id: str, body: LobbyJoinRequest, request: Request):
    try:
        result = join_lobby_player(session_id, seat_name=body.seatName.strip(), password=body.password, actor_id=body.actorId.strip(), bio=body.bio, account_id=(getattr(request.state,'beta_context',None) or {}).get('account',''))
        capability = issue_capability(
            session_id,
            role='player',
            seat_id=str(result.get('joinedSeatId') or ''),
            actor_id=str(result.get('joinedActorId') or ''),
        )
        return _attach_capability(result, 'playerCapability', capability)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/authorize-manager')
def api_play_session_authorize_manager(session_id: str, body: ManagerAuthorizeRequest):
    try:
        capability = authorize_manager(session_id, body.managerCode)
        return {'sessionId': session_id, 'operatorCapability': capability, 'authority': authority_snapshot(session_id)}
    except AuthorityError as exc:
        _raise_authority_http(exc)



@router.post('/sessions/{session_id}/lobby/chat')
def api_play_session_lobby_chat(session_id: str, body: LobbyChatRequest,
                                x_table_capability: str = Header(default='', alias='X-Table-Capability')):
    try:
        _require_lobby_seat(session_id, body.seatId.strip(), x_table_capability)
        return append_lobby_chat_message(session_id, seat_id=body.seatId.strip(), display_name=body.displayName.strip(), text=body.text)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/lobby/vote')
def api_play_session_lobby_vote(session_id: str, body: LobbyVoteRequest, request: Request):
    _require_lobby_seat(session_id, body.seatId, request.headers.get('X-Table-Capability', ''))
    try:
        return cast_lobby_vote(session_id, seat_id=body.seatId.strip(), category=body.category, option_id=body.optionId.strip())
    except PermissionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


def _require_lobby_seat(session_id: str, seat_id: str, token: str) -> None:
    try:
        cap = validate_capability(session_id, token, required_scope='view:player', seat_id=seat_id)
        if cap.role != 'operator' and cap.seat_id != seat_id:
            raise HTTPException(status_code=403, detail='Ce siège ne vous appartient pas.')
    except AuthorityError as exc:
        _raise_authority_http(exc)


class CharacterEditRequest(BaseModel):
    seatId: str = Field(min_length=1,max_length=64)
    roleId: str = Field(default='',max_length=80)
    speciesId: str = Field(default='',max_length=80)
    allocation: dict[str,StrictInt] | None = None
    randomize: bool = False
    rollSeed: int = Field(default=0,ge=0,le=2147483647)
    expectedRevision: int = Field(ge=1)


class CharacterAbilityRequest(BaseModel):
    actorId: str = Field(min_length=1,max_length=128)
    abilityId: str = Field(min_length=1,max_length=80)


@router.post('/sessions/{session_id}/lobby/character/{operation}')
def api_character_edit(session_id: str, operation: Literal['preview','save'], body: CharacterEditRequest,
                       x_table_capability: str = Header(default='',alias='X-Table-Capability')):
    _require_lobby_seat(session_id,body.seatId,x_table_capability)
    from branch_demo.character_service import edit
    try:return edit(session_id,body.seatId,body.model_dump(),save=operation=='save')
    except ValueError as exc:raise HTTPException(status_code=422,detail=str(exc)) from exc
    except KeyError as exc:raise HTTPException(status_code=404,detail='Session ou fiche introuvable') from exc


@router.post('/sessions/{session_id}/character/ability')
def api_character_ability(session_id: str, body: CharacterAbilityRequest,
                          x_table_capability: str = Header(default='',alias='X-Table-Capability'),
                          x_command_id: str = Header(default='',alias='X-Command-Id'),
                          x_expected_revision: int | None = Header(default=None,alias='X-Expected-Revision')):
    from branch_demo.character_service import use_ability
    try:
        return _execute_session_command_http(session_id,command_id=x_command_id,expected_revision=x_expected_revision,
            capability_token=x_table_capability,command_type='CharacterAbility',required_scope='command:action',
            actor_id=body.actorId,handler=lambda:use_ability(session_id,body.actorId,body.abilityId))
    except ValueError as exc:raise HTTPException(status_code=422,detail=str(exc)) from exc
    except KeyError as exc:raise HTTPException(status_code=404,detail='Session ou fiche introuvable') from exc


@router.post('/sessions/{session_id}/lobby/bio/propose')
def api_play_session_bio_propose(session_id: str, body: LobbyBioProposalRequest,
                                x_table_capability: str = Header(default='', alias='X-Table-Capability')):
    _require_lobby_seat(session_id, body.seatId.strip(), x_table_capability)
    try:
        return propose_lobby_biographies(session_id, seat_id=body.seatId.strip(), inspiration=body.inspiration)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/lobby/bio')
def api_play_session_lobby_bio(session_id: str, body: LobbyBioRequest,
                              x_table_capability: str = Header(default='', alias='X-Table-Capability')):
    _require_lobby_seat(session_id, body.seatId.strip(), x_table_capability)
    try:
        result = submit_lobby_bio(session_id, seat_id=body.seatId.strip(), bio=body.bio)
        result['ownCharacter'] = get_lobby_character(session_id, seat_id=body.seatId.strip())
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/lobby/ready')
def api_play_session_lobby_ready(session_id: str, body: LobbyReadyRequest,
                                x_table_capability: str = Header(default='', alias='X-Table-Capability')):
    _require_lobby_seat(session_id, body.seatId.strip(), x_table_capability)
    try:
        result = set_lobby_ready(session_id, seat_id=body.seatId.strip(), ready=body.ready)
        result['ownCharacter'] = get_lobby_character(session_id, seat_id=body.seatId.strip())
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


class ManagerOperationRequest(BaseModel):
    managerCode: str = Field(default='', max_length=64)


@router.post('/sessions/{session_id}/lobby/disable-votes')
def api_play_session_disable_votes(session_id: str, body: ManagerOperationRequest, request: Request):
    from branch_demo import engine as e
    from branch_demo.lobby_lock import session_guard
    @session_guard
    def apply(session_id):
        code = _authenticated_manager_code(session_id, body.managerCode, request)
        state = get_game_session(session_id)['state']
        e._require_lobby_manager(state, code)
        if state.get('lobby', {}).get('phase') == 'in_play':
            raise HTTPException(422, 'La partie a déjà commencé.')
        state['config']['setupVoteCategories'] = []
        state['config']['voteCategoriesAllowed'] = []
        gov = state['lobby'].setdefault('parameterGovernance', {})
        gov['voteCategoriesAllowed'] = []
        gov['decisionModes'] = {k: ('manager_choice' if v == 'player_vote' else v) for k, v in gov.get('decisionModes', {}).items()}
        state['lobby']['votes'] = {}
        if state['lobby']['phase'] in {'world_vote', 'rules_vote'}:
            from branch_demo.preparation_choices import finish_vote
            finish_vote(state, 'world' if state['lobby']['phase'] == 'world_vote' else 'ruleset')
        e._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
        e.start_async_preparation_worker(session_id)
        return get_lobby_state(session_id)
    try:
        return apply(session_id)
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(404, 'Partie introuvable.') from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post('/sessions/{session_id}/lobby/advance')
def api_play_session_lobby_advance(session_id: str, body: LobbyAdvanceRequest, request: Request):
    try:
        return advance_lobby_phase(session_id, manager_code=_authenticated_manager_code(session_id, body.managerCode, request), phase=body.phase)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/lobby/manager/character-controls')
def api_play_session_lobby_manager_character_controls(session_id: str, body: LobbyManagerCharacterControlsRequest, request: Request):
    try:
        return set_lobby_manager_character_controls(
            session_id,
            manager_code=_authenticated_manager_code(session_id, body.managerCode, request),
            selected=body.selected,
            decision_modes=body.decisionModes,
            vote_categories_allowed=body.voteCategoriesAllowed,
            randomize_categories=body.randomizeCategories,
            randomize_all=body.randomizeAll,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.get('/sessions/{session_id}')
def api_play_session(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='view:canonical')
        return get_game_session(session_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.get('/sessions/{session_id}/view')
def api_play_session_view(
    session_id: str,
    actorId: str = Query(default=''),
    seatId: str = Query(default=''),
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if _legacy_trusted_local_enabled() and not x_table_capability:
            return get_game_view(session_id, actor_id=actorId, seat_id=seatId)
        capability = validate_capability(
            session_id,
            x_table_capability,
            required_scope='view:player',
            actor_id=actorId,
            seat_id=seatId,
        )
        resolved_actor = actorId or capability.actor_id
        resolved_seat = seatId or capability.seat_id
        return get_game_view(session_id, actor_id=resolved_actor, seat_id=resolved_seat)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.get('/sessions/{session_id}/sync')
def api_play_session_sync(session_id: str):
    try:
        return get_table_sync(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc




@router.get('/sessions/{session_id}/turn/stream')
async def api_play_session_turn_stream(session_id: str, since: int = Query(default=0), limit: int = Query(default=900, ge=10, le=1800)):
    async def event_source():
        last_seq = int(since or 0)
        sent_heartbeat = 0
        for _ in range(int(limit)):
            try:
                bundle = get_turn_stream_bundle(session_id, since_seq=last_seq)
            except KeyError:
                yield f"event: error\ndata: {json.dumps({'detail': 'Play session not found'})}\n\n"
                return
            events = bundle.get('events') if isinstance(bundle.get('events'), list) else []
            for row in events:
                if not isinstance(row, dict):
                    continue
                last_seq = max(last_seq, int(row.get('seq') or 0))
                yield f"event: turn\ndata: {json.dumps(row, ensure_ascii=False)}\n\n"
            stream = bundle.get('stream') if isinstance(bundle.get('stream'), dict) else {}
            compute = bundle.get('turnComputation') if isinstance(bundle.get('turnComputation'), dict) else {}
            if not events:
                sent_heartbeat += 1
                if sent_heartbeat >= 4:
                    sent_heartbeat = 0
                    heartbeat = {'seq': last_seq, 'kind': 'heartbeat', 'streamStatus': stream.get('status'), 'computeStatus': compute.get('status'), 'queuedCount': compute.get('queuedCount')}
                    yield f"event: heartbeat\ndata: {json.dumps(heartbeat, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.5)
    return StreamingResponse(event_source(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@router.post('/sessions/{session_id}/table/free-roll-share')
def api_play_session_free_roll_share(
    session_id: str,
    body: PlayTableFreeRollShareRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        validate_capability(
            session_id, x_table_capability, required_scope='command:roll',
            actor_id=body.actorId.strip(), seat_id=body.seatId.strip(),
        )
        return share_table_free_roll(
            session_id,
            seat_id=body.seatId.strip(),
            actor_id=body.actorId.strip(),
            formula=body.formula.strip(),
            label=body.label.strip(),
            reason=body.reason.strip(),
            rolls=list(body.rolls or []),
            total=body.total,
            count=body.count,
            sides=body.sides,
            modifier=body.modifier,
            natural=body.natural,
            source=body.source.strip(),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/sessions/{session_id}/join-seat')
def api_play_session_join_seat(session_id: str, body: TableSeatRequest):
    try:
        return join_table_seat(session_id, seat_id=body.seatId.strip(), display_name=body.displayName.strip(), actor_id=body.actorId.strip(), role=body.role.strip())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/leave-seat')
def api_play_session_leave_seat(
    session_id: str,
    body: TableSeatRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        _require_lobby_seat(session_id, body.seatId.strip(), x_table_capability)
        return leave_table_seat(session_id, seat_id=body.seatId.strip())
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.get('/sessions/{session_id}/memory')
def api_play_session_memory(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        capability = validate_capability(session_id, x_table_capability, required_scope='view:player')
        viewer_actor_id = capability.actor_id if capability.role != 'operator' else ''
        return get_memory_cluster_bundle(session_id, viewer_actor_id=viewer_actor_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/memory/ingest')
def api_play_session_memory_ingest(session_id: str, body: MemoryIngestRequest):
    try:
        return ingest_session_memory(
            session_id,
            collection_key=body.collectionKey.strip(),
            title=body.title.strip(),
            text=body.text,
            tags=[str(tag).strip() for tag in body.tags if str(tag).strip()],
            source_kind=body.sourceKind.strip() or 'note',
            source_label=body.sourceLabel.strip(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session or memory collection not found') from exc


@router.post('/sessions/{session_id}/memory/search')
def api_play_session_memory_search(
    session_id: str,
    body: MemorySearchRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        capability = validate_capability(session_id, x_table_capability, required_scope='view:player')
        viewer_actor_id = capability.actor_id if capability.role != 'operator' else ''
        return search_session_memory(
            session_id,
            query=body.query,
            collection_keys=[str(key).strip() for key in body.collectionKeys if str(key).strip()],
            tags=[str(tag).strip() for tag in body.tags if str(tag).strip()],
            top_k=body.topK,
            viewer_actor_id=viewer_actor_id,
        )
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.get('/sessions/{session_id}/debug')
def api_play_session_debug(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='view:canonical')
        return get_game_debug(session_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc

@router.get('/sessions/{session_id}/gm-assist')
def api_play_session_gm_assist(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='command:gm_assist')
        return get_human_gm_assist_bundle(session_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc

@router.post('/sessions/{session_id}/gm-assist/generate')
def api_play_session_gm_assist_generate(
    session_id: str,
    payload: dict[str, Any] | None = None,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='command:gm_assist')
        return request_human_gm_assist_generation(session_id, payload or {})
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.patch('/sessions/{session_id}/gm-assist/proposals/{proposal_id}')
def api_play_session_gm_assist_edit(
    session_id: str,
    proposal_id: str,
    payload: dict[str, Any] | None = None,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='command:gm_assist')
        return edit_human_gm_assist_proposal(session_id, proposal_id, payload or {})
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='proposal not found') from exc


@router.post('/sessions/{session_id}/gm-assist/proposals/{proposal_id}/accept')
def api_play_session_gm_assist_accept(
    session_id: str,
    proposal_id: str,
    payload: dict[str, Any] | None = None,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='command:gm_assist_apply')
        return accept_human_gm_assist_proposal(session_id, proposal_id, payload or {})
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='proposal not found') from exc


@router.post('/sessions/{session_id}/gm-assist/npc/create')
def api_play_session_gm_assist_npc_create(
    session_id: str,
    payload: dict[str, Any] | None = None,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='command:gm_npc_create')
        return create_ordinary_npc_direct(session_id, payload or {})
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc

@router.get('/sessions/{session_id}/gm-regie')
def api_play_session_gm_regie(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='view:canonical')
        return get_gm_regie_bundle(session_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc

@router.get('/sessions/{session_id}/authority/diagnostics')
def api_play_session_authority_diagnostics(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        validate_capability(session_id, x_table_capability, required_scope='view:canonical')
        return command_diagnostics(session_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)


@router.post('/sessions/{session_id}/authority/recover-stale')
def api_play_session_authority_recover_stale(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        return recover_stale_session_work(session_id, capability_token=x_table_capability)
    except AuthorityError as exc:
        _raise_authority_http(exc)


@router.get('/sessions/{session_id}/generation-cost')
def api_play_session_generation_cost(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            validate_capability(session_id, x_table_capability, required_scope='view:canonical')
        return get_generation_cost_bundle(session_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.patch('/sessions/{session_id}/generation-cost')
def api_play_session_generation_cost_update(
    session_id: str,
    body: GenerationCostUpdateRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        patch = {key: value for key, value in body.model_dump().items() if value is not None}
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='UpdateGenerationCostPolicy',
            required_scope='authority:configure_generation',
            handler=lambda: update_session_generation_cost(session_id, patch),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get('/sessions/{session_id}/canonical-consequences')
def api_play_session_canonical_consequences(
    session_id: str,
    actorId: str = Query(default=''),
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        if actorId:
            capability = validate_capability(session_id, x_table_capability, required_scope='view:player', actor_id=actorId)
            return get_canonical_consequence_bundle(session_id, actor_id=actorId or capability.actor_id)
        validate_capability(session_id, x_table_capability, required_scope='view:canonical')
        return get_canonical_consequence_bundle(session_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/canonical-consequences')
def api_play_session_canonical_consequence_commit(
    session_id: str,
    body: CanonicalConsequenceRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        payload = body.model_dump()
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='CommitCanonicalConsequence',
            required_scope='authority:commit_consequence',
            actor_id=body.actorId.strip(),
            handler=lambda: commit_session_canonical_consequence(session_id, payload),
        )
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.patch('/sessions/{session_id}/director-runtime')
def api_play_session_director_runtime(session_id: str, body: DirectorRuntimeUpdateRequest):
    try:
        return update_director_runtime_bundle(session_id, body.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.patch('/sessions/{session_id}/npcs/{npc_id}')
def api_play_session_update_npc(session_id: str, npc_id: str, body: NpcRegieUpdateRequest):
    try:
        return update_live_npc(session_id, npc_id, body.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'NPC not found: {npc_id}') from exc


@router.get('/sessions/{session_id}/slots')
def api_play_session_slots(
    session_id: str,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        validate_capability(session_id, x_table_capability, required_scope='command:save')
        return list_game_slots(session_id)
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/load-slot')
def api_play_session_load_slot(
    session_id: str,
    body: PlayLoadSlotRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        validate_capability(session_id, x_table_capability, required_scope='command:save')
        return load_game_slot(session_id, slot_name=body.slotName.strip(), target_session_id=body.sessionId.strip(), resume_key=body.resumeKey.strip())
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'Play slot not found: {exc.args[0]}') from exc


@router.get('/sessions/{session_id}/assets')
def api_play_session_assets(session_id: str):
    try:
        return get_game_asset_library(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.get('/sessions/{session_id}/scene-sketch')
def api_play_session_scene_sketch(session_id: str):
    try:
        return get_scene_sketch_bundle(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/scene-sketch')
def api_play_session_capture_scene_sketch(session_id: str, body: PlaySketchRequest):
    try:
        return get_scene_sketch_bundle(session_id, capture=True, reason=body.reason.strip())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/scene/reframe')
def api_play_session_reframe_scene(session_id: str, body: PlaySceneReframeRequest):
    try:
        return reframe_scene(session_id, location=body.location.strip(), objective=body.objective.strip(), danger=body.danger.strip(), reason=body.reason.strip(), completion_requirements=body.completionRequirements)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/sessions/{session_id}/scene/transition')
def api_play_session_transition_scene(
    session_id: str,
    body: PlaySceneTransitionRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='TransitionScene',
            required_scope='command:scene_transition',
            effect_kind='world_scene_transition',
            handler=lambda: transition_scene(
                session_id,
                location=body.location.strip(),
                objective=body.objective.strip(),
                danger=body.danger.strip(),
                reason=body.reason.strip(),
                elapsed_minutes=body.elapsedMinutes,
                travel_mode=body.travelMode.strip(),
                npc_moves=body.npcMoves,
            ),
        )
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get('/sessions/{session_id}/world-continuity')
def api_play_session_world_continuity(
    session_id: str,
    actor_id: str = Query(default='', alias='actorId'),
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
):
    try:
        capability = validate_capability(
            session_id, x_table_capability, required_scope='view:player', actor_id=actor_id.strip(),
        )
        return get_world_continuity_bundle(
            session_id, public=True, actor_id=actor_id.strip() or capability.actor_id,
        )
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.get('/sessions/{session_id}/world-memory')
def api_play_session_world_memory(session_id: str):
    try:
        return get_world_memory_bundle(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/world-memory/clear')
def api_play_session_world_memory_clear(session_id: str, body: PlayWorldMemoryClearRequest):
    try:
        return clear_world_memory(session_id, preserve_seeds=body.preserveSeeds)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/roll-request')
def api_play_roll_request(
    session_id: str,
    body: PlayRollRequestCreate,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='RequestRoll',
            required_scope='command:roll_request',
            actor_id=body.actorId.strip(),
            handler=lambda: request_table_roll(
                session_id,
                actor_id=body.actorId.strip(),
                formula=body.formula.strip(),
                label=body.label.strip(),
                visibility=body.visibility.strip(),
                requested_by=body.requestedBy.strip(),
                reason=body.reason.strip(),
                difficulty=body.difficulty.strip(),
                stat=body.stat.strip(),
                skill=body.skill.strip(),
            ),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post('/sessions/{session_id}/roll')
def api_play_roll(
    session_id: str,
    body: PlayRollRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        effective_actor = body.actorId.strip()
        if not (_legacy_trusted_local_enabled() and not x_table_capability):
            capability = validate_capability(session_id, x_table_capability, required_scope='command:roll', actor_id=effective_actor)
            effective_actor = effective_actor or capability.actor_id
            if capability.role != 'operator' and (body.forcedRolls or body.visibility != 'public'):
                raise AuthorityForbidden('Les joueurs ne peuvent pas imposer un résultat ni lancer un jet secret du MJ.')
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='ResolveRoll',
            required_scope='command:roll',
            actor_id=effective_actor,
            handler=lambda: roll_dice_on_table(
                session_id,
                formula=body.formula.strip(),
                actor_id=effective_actor,
                label=body.label.strip(),
                share_to_history=body.shareToHistory,
                visibility=body.visibility.strip(),
                request_id=body.requestId.strip(),
                forced_rolls=body.forcedRolls,
            ),
        )
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post('/sessions/{session_id}/arbitrate-intent')
def api_play_arbitrate_intent(
    session_id: str,
    body: PlayActionRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='ArbitrateIntent',
            required_scope='command:action',
            actor_id=body.actorId.strip(),
            effect_kind='gm_arbitration',
            handler=lambda: arbitrate_intent(session_id, body.model_dump()),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post('/sessions/{session_id}/action')
def api_play_action(
    session_id: str,
    body: PlayActionRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        payload = body.model_dump()
        # Attach the authoritative command id so population decisions bind actor+command.
        if x_command_id and not payload.get('commandId'):
            payload['commandId'] = str(x_command_id).strip()
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='SubmitIntent',
            required_scope='command:action',
            actor_id=body.actorId.strip(),
            effect_kind='intent_pipeline',
            handler=lambda: submit_action(session_id, payload),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post('/sessions/{session_id}/reaction')
def api_play_reaction(
    session_id: str,
    body: PlayReactionRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='SubmitReaction',
            required_scope='command:reaction',
            actor_id=body.actorId.strip(),
            effect_kind='reaction_pipeline',
            handler=lambda: submit_reaction(session_id, body.model_dump()),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post('/sessions/{session_id}/turn/skip')
def api_play_turn_skip(
    session_id: str,
    body: PlayTurnSkipRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='SkipTurn',
            required_scope='command:skip_turn',
            actor_id=body.actorId.strip(),
            handler=lambda: skip_current_turn(session_id, actor_id=body.actorId.strip(), reason=body.reason.strip()),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post('/sessions/{session_id}/clarification/vote-skip')
def api_play_clarification_vote_skip(
    session_id: str,
    body: ClarificationSkipVoteRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='ClarificationVoteSkip',
            required_scope='command:clarification_vote',
            actor_id=body.voterActorId.strip(),
            seat_id=body.seatId.strip(),
            handler=lambda: cast_clarification_skip_vote(session_id, voter_actor_id=body.voterActorId.strip(), seat_id=body.seatId.strip()),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post('/sessions/{session_id}/advance-ai')
def api_play_advance_ai(
    session_id: str,
    body: PlayAiAdvanceRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='AdvanceAI',
            required_scope='command:advance_ai',
            effect_kind='ai_turn',
            handler=lambda: advance_ai_table(session_id, steps=body.steps),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc

@router.post('/sessions/{session_id}/conversation/continue')
def api_play_conversation_continue(
    session_id: str,
    body: PlayConversationContinueRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='ContinueConversation',
            required_scope='command:conversation_continue',
            actor_id=body.actorId.strip(),
            effect_kind='conversation_turn',
            handler=lambda: continue_table_conversation(session_id, actor_id=body.actorId.strip(), reason=body.reason.strip()),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post('/sessions/{session_id}/save')
def api_play_save(
    session_id: str,
    body: PlaySaveRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    try:
        result = _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='SaveSession',
            required_scope='command:save',
            handler=lambda: save_game_session(session_id, slot_name=body.slotName.strip(), note=body.note),
        )
        target_session_id = str(result.get('sessionId') or '')
        if target_session_id and target_session_id != session_id:
            capability = issue_capability(target_session_id, role='operator')
            result['operatorCapability'] = capability
            result['targetAuthority'] = authority_snapshot(target_session_id)
        return result
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc


@router.post('/sessions/{session_id}/campaign/next-scenario')
def api_play_campaign_next_scenario(
    session_id: str,
    body: PlayNextScenarioRequest,
    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
    x_command_id: str = Header(default='', alias='X-Command-Id'),
    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision'),
):
    """Open the next campaign scenario from current continuity (table path A → A2)."""
    try:
        return _execute_session_command_http(
            session_id,
            command_id=x_command_id,
            expected_revision=x_expected_revision,
            capability_token=x_table_capability,
            command_type='OpenNextCampaignScenario',
            required_scope='command:save',
            handler=lambda: open_next_campaign_scenario_for_session(
                session_id, seed=int(body.seed or 0), title=body.title.strip(),
            ),
        )
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Play session not found') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class TableRoundRequest(BaseModel):
    actorId: str
    text: str = Field(default='', max_length=2000)
    topicId: str = Field(default='', max_length=120)
    answerId: str = Field(default='', max_length=120)
    typing: bool = True
    enabled: bool = True
    readingSeconds: int = Field(default=45, ge=15, le=120)


@router.post('/sessions/{session_id}/round/{operation}')
def api_table_round(session_id: str, operation: Literal['question','share','yield','auto','activity','automation','pacing'], body: TableRoundRequest,
                    x_table_capability: str = Header(default='', alias='X-Table-Capability'),
                    x_command_id: str = Header(default='', alias='X-Command-Id'),
                    x_expected_revision: int | None = Header(default=None, alias='X-Expected-Revision')):
    from branch_demo import table_round
    try:
        validate_capability(session_id, x_table_capability, required_scope='command:action', actor_id=body.actorId)
        if operation == 'activity':
            return table_round.activity(session_id, body.actorId, body.typing)
        if operation == 'auto' and not table_round.auto_may_run(session_id):
            return {'sessionId': session_id, 'advanced': False}
        handlers = {
            'pacing': lambda: table_round.configure_pacing(session_id, body.readingSeconds),
            'automation': lambda: table_round.automation(session_id, body.actorId, body.enabled),
            'question': lambda: table_round.question(session_id, body.actorId, body.text, body.topicId),
            'share': lambda: table_round.share_knowledge(session_id, body.actorId, body.answerId),
            'yield': lambda: table_round.yield_turn(session_id, body.actorId),
            'auto': lambda: table_round.auto_step(session_id),
        }
        return _execute_session_command_http(session_id, command_id=x_command_id, expected_revision=x_expected_revision,
            capability_token=x_table_capability, command_type='TableRound:' + operation,
            required_scope='command:action', actor_id=body.actorId,
            effect_kind='ai_turn' if operation == 'auto' else '', handler=handlers[operation])
    except AuthorityError as exc:
        _raise_authority_http(exc)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail='Partie introuvable') from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

# Cost views use the normal session capabilities, never a narrative projection.
class AiCostSharingRequest(BaseModel):
    enabled: bool


def _cost_access(session_id, request):
    from branch_demo.ai_costs import raw_state
    try:
        cap=validate_capability(session_id,request.headers.get('X-Table-Capability',''),required_scope='view:player')
        state,_=raw_state(session_id)
        if cap.role!='operator' and not state.get('config',{}).get('shareAiCosts',False):
            raise HTTPException(403,'Le gestionnaire ne partage pas les coûts de cette partie.')
        return cap
    except AuthorityError as exc:_raise_authority_http(exc)


@router.get('/sessions/{session_id}/ai-costs/{view_name}')
def api_ai_costs(session_id: str, view_name: str, request: Request):
    from branch_demo.ai_costs import projection
    from fastapi.responses import JSONResponse,HTMLResponse
    cap=_cost_access(session_id,request)
    if view_name not in {'overview','roles','models','journal','export.json','page'}:raise HTTPException(404,'Vue inconnue')
    if view_name=='page':
        return HTMLResponse((Path(__file__).resolve().parent.parent/'branch_demo_static/ai-costs.html').read_text(),headers={'Cache-Control':'no-store'})
    try:data=projection(session_id,{k:v for k,v in request.query_params.items() if k in {'start','end','phase','role_id','provider','model','status','connection_alias','served_mode','attempt_id'}})
    except (ValueError,OverflowError):raise HTTPException(422,'Filtres invalides')
    data['canManage']=cap.role=='operator'
    if cap.role=='operator':
        for row in data['rows']:
            if row.get('step_id'):row['regie_href']='/regie#step-'+row['step_id']
    # No prompts, response bodies, NPC names, settings, private events or credentials
    # are present even for the operator in this accounting projection.
    return JSONResponse(data,headers={'Cache-Control':'no-store'})


@router.get('/sessions/{session_id}/ai-costs/attempts/{attempt_id}')
def api_ai_cost_attempt(session_id: str, attempt_id: str, request: Request):
    from branch_demo.ai_costs import projection
    _cost_access(session_id,request)
    row=next((r for r in projection(session_id)['rows'] if r['attempt_id']==attempt_id),None)
    if row is None:raise HTTPException(404,'Tentative introuvable dans cette partie')
    from fastapi.responses import JSONResponse
    return JSONResponse(row,headers={'Cache-Control':'no-store'})


@router.patch('/sessions/{session_id}/ai-cost-sharing')
def api_ai_cost_sharing(session_id: str, body: AiCostSharingRequest, request: Request,
    x_table_capability: str=Header(default='',alias='X-Table-Capability'),
    x_command_id: str=Header(default='',alias='X-Command-Id'),
    x_expected_revision: int|None=Header(default=None,alias='X-Expected-Revision')):
    from branch_demo.ai_costs import update_sharing
    return _execute_session_command_http(session_id,command_id=x_command_id,expected_revision=x_expected_revision,
        capability_token=x_table_capability,command_type='UpdateAiCostSharing',required_scope='authority:configure_generation',
        handler=lambda:update_sharing(session_id,body.enabled))
