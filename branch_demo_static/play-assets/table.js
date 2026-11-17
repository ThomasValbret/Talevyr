
// Inert compatibility vocabulary for historical table QA. These labels remain
// available to diagnostics/recovery code but are deliberately not rendered on
// the player-first v297 table.
const LEGACY_TABLE_QA_CONTRACT = Object.freeze({
  lastNarrativeReply: 'Dernière réponse MJ/PNJ',
  lastNarrativeReplyMarkup: '<strong>Dernière réponse MJ/PNJ :</strong>',
  gmMarkup: '<strong>MJ</strong>',
  narrativeReplyClass: 'tabletop-narrative-reply',
  regieDetailsClass: 'tabletop-regie-details',
  regieDisclosure: 'Afficher la régie technique',
  momentumClass: 'tabletop-momentum-prompt',
  momentumLabel: 'Suite naturelle',
  momentumMoves: 'momentum.suggestedMoves',
  computeLabel: 'Calcul réparti',
  hiddenNpcRegie: 'Régie PNJ cachée',
  preGameCompute: 'Préparation avant partie',
  hiddenRegieKey: 'hiddenRegie',
  turnComputationKey: 'turnComputation',
  gmBufferEvents: 'Relances tampon MJ',
});

const els = {
  form: document.getElementById('table-join-form'),
  sessionId: document.getElementById('table-session-id'),
  seatName: document.getElementById('table-seat-name'),
  joinCode: document.getElementById('table-join-code'),
  actorId: document.getElementById('table-actor-id'),
  bio: document.getElementById('table-bio'),
  bioEdit: document.getElementById('table-bio-edit'),
  refresh: document.getElementById('table-refresh'),
  joinStatus: document.getElementById('table-join-status'),
  lobbyStatus: document.getElementById('table-lobby-status'),
  liveState: document.getElementById('table-live-state'),
  worldVote: document.getElementById('table-world-vote'),
  rulesVote: document.getElementById('table-rules-vote'),
  voteWorld: document.getElementById('vote-world'),
  voteRules: document.getElementById('vote-rules'),
  saveBio: document.getElementById('save-bio'),
  markReady: document.getElementById('mark-ready'),
  markNotReady: document.getElementById('mark-not-ready'),
  phaseCallout: document.getElementById('table-phase-callout'),
  primaryPanel: document.getElementById('table-primary-panel'),
  statePanel: document.getElementById('table-state-panel'),
  launchTransition: document.getElementById('table-launch-transition'),
  joinedSummary: document.getElementById('table-joined-summary'),
  joinPanel: document.getElementById('table-join-panel'),
  voteSection: document.getElementById('table-vote-section'),
  bioSection: document.getElementById('table-bio-section'),
  detailsPanel: document.getElementById('table-details-panel'),
  toggleJoinDetails: document.getElementById('toggle-table-join-details'),
  toggleTableDetails: document.getElementById('toggle-table-details'),
  themeSelect: document.getElementById('table-theme-select'),
  sceneIllustrationDraft: document.getElementById('table-scene-illustration-draft'),
  worldVoteWrap: document.getElementById('table-world-vote-wrap'),
  rulesVoteWrap: document.getElementById('table-rules-vote-wrap'),
  parameterVotes: document.getElementById('table-parameter-votes'),
  lobbyChat: document.getElementById('table-lobby-chat'),
  lobbyChatInput: document.getElementById('table-lobby-chat-input'),
  lobbyChatSend: document.getElementById('table-lobby-chat-send'),
  playSection: document.getElementById('table-play-section'),
  liveMirrorSummary: document.getElementById('table-live-mirror-summary'),
  liveTurnStream: document.getElementById('table-live-turn-stream'),
  narrativeFeed: document.getElementById('table-narrative-feed'),
  runtimeActivity: document.getElementById('table-runtime-activity'),
  turnLoop: document.getElementById('table-turn-loop'),
  clarificationLoop: document.getElementById('table-clarification-loop'),
  advanceAiTurn: document.getElementById('table-advance-ai-turn'),
  continueConversation: document.getElementById('table-continue-conversation'),
  skipTurn: document.getElementById('table-skip-turn'),
  voteSkipClarification: document.getElementById('table-vote-skip-clarification'),
  skipReaction: document.getElementById('table-skip-reaction'),
  sceneExposition: document.getElementById('table-scene-exposition'),
  lastRoll: document.getElementById('table-last-roll'),
  resolutionTruth: document.getElementById('table-resolution-truth'),
  transcript: document.getElementById('table-transcript'),
  pendingRolls: document.getElementById('table-pending-rolls'),
  freeRollStatus: document.getElementById('table-free-roll-status'),
  freeRollButtons: document.getElementById('table-free-roll-buttons'),
  freeRollFormula: document.getElementById('table-free-roll-formula'),
  freeRollCustom: document.getElementById('table-free-roll-custom'),
  freeRollTray: document.getElementById('table-free-roll-tray'),
  sharedFreeRolls: document.getElementById('table-shared-free-rolls'),
  playerHint: document.getElementById('table-player-hint'),
  declarationInput: document.getElementById('table-declaration-input'),
  declarationAids: document.getElementById('table-declaration-aids'),
  assistedDeclarationEnabled: document.getElementById('table-assisted-declaration-enabled'),
  assistedDeclarationFields: document.getElementById('table-assisted-declaration-fields'),
  assistedDeclarationHint: document.getElementById('table-assisted-declaration-hint'),
  expressionClass: document.getElementById('table-expression-class'),
  addressedActor: document.getElementById('table-addressed-actor'),
  mechanicalTarget: document.getElementById('table-mechanical-target'),
  sendDeclaration: document.getElementById('table-send-declaration'),
  refreshLive: document.getElementById('table-refresh-live'),
  campaignTitle: document.getElementById('table-campaign-title'),
  characterSheet: document.getElementById('table-character-sheet'),
  playerInventory: document.getElementById('table-player-inventory'),
  playerNotes: document.getElementById('table-player-notes'),
  notesStatus: document.getElementById('table-notes-status'),
  actionStatus: document.getElementById('table-action-status'),
  recoveryTools: document.getElementById('table-recovery-tools'),
};

const state = {
  sessionId: '',
  seatId: window.localStorage.getItem('play_table_seat') || '',
  capabilityToken: '',
  authorityRevision: 0,
  lobby: null,
  joined: false,
  declarationPending: false,
  rollPending: false,
  launchTransition: null,
  ui: {
    showJoinDetails: false,
    showTableDetails: false,
    assistedDeclaration: false,
    themeId: '',
    themeExplicit: Boolean(window.localStorage.getItem('table_visual_theme')),
    playerNotesKey: '',
    playerNotesTimer: null,
  },
  live: {
    view: null,
    sync: null,
    pollHandle: null,
    refreshing: false,
    turnStreamSource: null,
    turnStreamSeq: 0,
    turnStreamRows: [],
    turnStreamActive: null,
  },
  activity: {
    pending: 0,
    timer: null,
    tickHandle: null,
    visible: false,
    message: '',
    startedAt: 0,
    waitState: 'none',
    waitSnapshot: null,
    continuityNudgeSnapshot: null,
    microNudgeSnapshot: null,
    microNudgeCooldownSnapshot: null,
    waitTextureSnapshot: null,
    microNudgeHistory: [],
    lastMicroNudgeLine: '',
    lastMicroNudgeAt: 0,
    lastMicroNudgeSceneSignature: '',
    lastMicroNudgeCauseKey: '',
    waitTextureResetSnapshot: null,
    waitVoiceReentrySnapshot: null,
    lastWaitVoiceResetAt: 0,
    lastWaitVoiceResetOwner: '',
    lastWaitTextureSceneSignature: '',
    lastWaitTextureHintOwner: '',
    lastVisibleWaitState: 'none',
  },
  frontendDice: {
    seq: 0,
    history: [],
  },
};


const TABLETOP_THEME_IDS = new Set(['obsidian', 'parchment', 'orbital']);

function requestedTableTheme() {
  const params = new URLSearchParams(window.location.search || '');
  const fromUrl = String(params.get('theme') || '').trim().toLowerCase();
  if (TABLETOP_THEME_IDS.has(fromUrl)) return fromUrl;
  const stored = String(window.localStorage.getItem('table_visual_theme') || '').trim().toLowerCase();
  if (TABLETOP_THEME_IDS.has(stored)) return stored;
  return 'obsidian';
}

function applyTableTheme(themeId = '') {
  const resolved = TABLETOP_THEME_IDS.has(String(themeId || '').trim().toLowerCase())
    ? String(themeId || '').trim().toLowerCase()
    : 'obsidian';
  state.ui.themeId = resolved;
  if (document.body) {
    document.body.dataset.tableTheme = resolved;
  }
  if (els.themeSelect && els.themeSelect.value !== resolved) {
    els.themeSelect.value = resolved;
  }
  try {
    window.localStorage.setItem('table_visual_theme', resolved);
  } catch (_) {
    // Visual preference persistence is optional and must never block play.
  }
  return resolved;
}

function currentDiceSkinClass() {
  const theme = String(state.ui.themeId || document.body?.dataset?.tableTheme || 'obsidian');
  if (theme === 'parchment') return 'die-skin-bone';
  if (theme === 'orbital') return 'die-skin-orbital';
  return 'die-skin-obsidian';
}


function suggestedTableTheme(viewData = null) {
  const meta = viewData?.state?.meta || {};
  const intent = meta.launchIntent || viewData?.state?.config?.launchIntent || {};
  const setting = String(intent.settingGenre || '').toLowerCase();
  const rules = String(viewData?.state?.ruleSystem?.id || meta.ruleSystemId || '').toLowerCase();
  const gameTypes = Array.isArray(intent.gameTypes) ? intent.gameTypes.map((row) => String(row || '').toLowerCase()) : [];
  if (['cyberpunk', 'hard_science', 'science_fiction'].includes(setting) || rules.includes('edge')) return 'orbital';
  if (['fantasy', 'steampunk'].includes(setting) || rules.includes('gothic') || gameTypes.includes('adventure')) return 'parchment';
  return 'obsidian';
}

function currentPlayerActor(viewData = null) {
  const actorId = currentActorId();
  const buckets = viewData?.state?.actors || {};
  const rows = ['humans', 'aiPlayers', 'npcs'].flatMap((key) => Array.isArray(buckets?.[key]) ? buckets[key] : []);
  return rows.find((row) => String(row?.id || '') === String(actorId || '')) || null;
}

function tableLocationPresentation(viewData) {
  const locations = viewData?.view?.locations || {};
  const passage = locations.lastPassage || {};
  const playerLocation = String(locations.playerLocation || '').trim();
  const sceneLocation = String(locations.sceneLocation || '').trim();
  return { playerLocation, sceneLocation,
    transitionLocation: String(passage.location || '').trim(),
    passageRecorded: Boolean(passage.recorded), passageText: String(passage.text || ''),
    differs: Boolean(playerLocation && sceneLocation && playerLocation !== sceneLocation) };
}

function notesStorageKey() {
  return `graphwrite_rpg_player_notes:${currentSessionId() || 'session'}:${currentActorId() || state.seatId || 'seat'}`;
}

function loadPlayerNotes() {
  if (!els.playerNotes) return;
  const key = notesStorageKey();
  if (state.ui.playerNotesKey === key) return;
  state.ui.playerNotesKey = key;
  try {
    els.playerNotes.value = window.localStorage.getItem(key) || '';
  } catch (_) {
    els.playerNotes.value = '';
  }
  if (els.notesStatus) els.notesStatus.textContent = 'locales · non partagées';
}

function persistPlayerNotes() {
  if (!els.playerNotes) return;
  const key = notesStorageKey();
  try {
    window.localStorage.setItem(key, els.playerNotes.value || '');
    state.ui.playerNotesKey = key;
    if (els.notesStatus) els.notesStatus.textContent = 'enregistrées dans ce navigateur';
  } catch (_) {
    if (els.notesStatus) els.notesStatus.textContent = 'non enregistrées';
  }
}

function setTableActionStatus(kind = '', title = '', text = '') {
  if (!els.actionStatus) return;
  const visible = Boolean(title || text);
  setHidden(els.actionStatus, !visible);
  els.actionStatus.className = `tabletop-action-status${kind ? ` status-${kind}` : ''}${visible ? '' : ' hidden'}`;
  els.actionStatus.innerHTML = visible
    ? `<strong>${escapeHtml(title || 'Information')}</strong>${text ? `<span>${escapeHtml(text)}</span>` : ''}`
    : '';
  if (kind === 'success') {
    const markup=els.actionStatus.innerHTML;
    window.setTimeout(()=>{if(els.actionStatus.innerHTML===markup)setHidden(els.actionStatus,true);},4500);
  }
}

function playerLabel(value) {
  if ((state.live.view?.state?.config?.language || 'fr').startsWith('en')) return String(value || '');
  const labels={health:'Santé',stress:'Stress',resolve:'Détermination',composure:'Sang-froid',willpower:'Volonté',wounded:'Blessé',shaken:'Ébranlé',off_balance:'Déséquilibré',incapacitated:'Incapacité',wound:'Blessure',human:'Humain',strength:'Force',dexterity:'Adresse',constitution:'Endurance',intelligence:'Analyse',wisdom:'Vigilance',charisma:'Présence'};
  const text=String(value || '');
  return labels[text.toLowerCase()] || text.replace(/^Wound\b/i,'Blessure');
}

function renderPlayerDock(viewData = null) {
  const actor = currentPlayerActor(viewData);
  if (!els.characterSheet || !els.playerInventory) return;
  if (!actor) {
    els.characterSheet.innerHTML = '<div class="tabletop-character-empty">Aucun personnage lié à ce siège.</div>';
    els.playerInventory.innerHTML = '';
    loadPlayerNotes();
    return;
  }
  const resources = Array.isArray(actor.resources) ? actor.resources : [];
  const conditions = Array.isArray(actor.conditions) ? actor.conditions.filter(Boolean) : [];
  const wounds = Array.isArray(actor.wounds) ? actor.wounds.filter(Boolean) : [];
  const skills = Array.isArray(actor.rulesSheet?.skills) ? actor.rulesSheet.skills : [];
  const attributes = Array.isArray(actor.rulesSheet?.attributes) ? actor.rulesSheet.attributes : [];
  const tacticalEdges = Array.isArray(viewData?.view?.tacticalEdges) ? viewData.view.tacticalEdges : [];
  const initials = String(actor.name || '?').split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]?.toUpperCase() || '').join('');
  const resourceMarkup = resources.length ? resources.map((row) => {
    const current = Number(row?.current ?? row?.value ?? 0);
    const max = Math.max(1, Number(row?.max ?? current ?? 1));
    const ratio = Math.max(0, Math.min(100, (current / max) * 100));
    return `<div class="tabletop-resource-row"><div><span>${escapeHtml(playerLabel(row?.label || row?.id || 'Ressource'))}</span><strong>${current}/${max}</strong></div><div class="tabletop-resource-track"><i style="width:${ratio}%"></i></div></div>`;
  }).join('') : '<div class="hint">Aucune ressource suivie.</div>';
  const conditionRows = [...conditions.filter(c=>!wounds.length || c!=='wounded'), ...wounds].slice(0, 6);
  const statsMarkup = [...attributes, ...skills].map((row) => `<span><b>${escapeHtml(playerLabel(row?.name || ''))}</b> ${escapeHtml(row?.value ?? row?.rank ?? '')}</span>`).join('');
  const sheetMarkup = `
    <header class="tabletop-character-head">
      <span class="tabletop-character-token" aria-hidden="true">${escapeHtml(initials || '?')}</span>
      <div><h3>${escapeHtml(actor.name || 'Personnage')}</h3><p>${escapeHtml([actor.archetype, actor.species, actor.rulesSheet?.profileLabel || actor.rulesProfile?.label].filter(Boolean).join(' · '))}</p></div>
    </header>
    <div class="tabletop-resource-list">${resourceMarkup}</div>
    ${conditionRows.length ? `<div class="tabletop-condition-list">${conditionRows.map((row) => `<span>${escapeHtml(playerLabel(typeof row === 'string' ? row : row?.label || row?.name || 'état'))}</span>`).join('')}</div>` : ''}
    ${tacticalEdges.length ? `<div class="tabletop-condition-list tactical">${tacticalEdges.slice(0, 5).map((row) => `<span>${escapeHtml(row?.label || row?.kind || 'avantage')} ${row?.value ? `+${escapeHtml(row.value)}` : ''}</span>`).join('')}</div>` : ''}
    ${window.talevyrSheet?.liveMarkup(actor) || ''}
    ${actor.biography ? `<details class="tabletop-sheet-details"><summary>Mon histoire et ma place dans le groupe</summary><p>${escapeHtml(actor.biography).replace(/\n/g,'<br>')}</p></details>` : ''}
    ${statsMarkup ? `<details class="tabletop-sheet-details" open><summary>Caractéristiques et compétences</summary><div class="tabletop-stat-cloud">${statsMarkup}</div></details>` : ''}
  `;
  if (els.characterSheet.dataset.rendered !== sheetMarkup) {
    const wasOpen = els.characterSheet.querySelector('details')?.open;
    els.characterSheet.innerHTML = sheetMarkup;
    els.characterSheet.dataset.rendered = sheetMarkup;
    const disclosure = els.characterSheet.querySelector('details');
    if (disclosure && wasOpen !== undefined) disclosure.open = wasOpen;
  }
  const inventory = Array.isArray(actor.inventory) ? actor.inventory : [];
  const equipped = Array.isArray(actor.equipment?.equipped) ? actor.equipment.equipped : [];
  const bag = Array.isArray(actor.equipment?.bag) ? actor.equipment.bag : inventory.filter((item) => !equipped.includes(item));
  const capacity = Number(actor.equipment?.capacity || 0);
  els.playerInventory.innerHTML = `
    <header class="tabletop-card-heading"><h3>Inventaire</h3>${capacity ? `<span class="hint">${inventory.length}/${capacity}</span>` : ''}</header>
    ${equipped.length ? `<div class="tabletop-inventory-group"><strong>Équipé</strong><div>${equipped.map((item) => `<span>${escapeHtml(item)}</span>`).join('')}</div></div>` : ''}
    <div class="tabletop-inventory-group"><strong>Emporté</strong><div>${bag.length ? bag.map((item) => `<span>${escapeHtml(item)}</span>`).join('') : '<span class="empty">Rien de noté</span>'}</div></div>
  `;
  loadPlayerNotes();
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}

function setHidden(element, hidden) {
  if (!element) return;
  element.classList.toggle('hidden', !!hidden);
}

function tableRuntimeActivityMessage(url, label = '') {
  if (label) return label;
  const path = String(url || '');
  const rows = {
    declaration: 'Le monde répond…',
    roll: 'Le jet public se résout…',
    refresh: 'Actualisation de la table…',
    prep: 'La table se prépare…',
  };
  if (path.includes('/action')) return rows.declaration;
  if (path.includes('/roll')) return rows.roll;
  if (path.includes('/view') || path.includes('/sync')) return rows.refresh;
  return rows.prep;
}

function tableWaitTruthConfig() {
  const cfg = (state.catalog && state.catalog.turnWaitTruthConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    perceptible: Number(thresholds.perceptible || 320),
    sustained: Number(thresholds.sustained || 1800),
    softStall: Number(thresholds.soft_stall || thresholds.softStall || 4800),
  };
}

function tableContinuityNudgeTruthConfig() {
  const cfg = (state.catalog && state.catalog.continuityNudgeTruthConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    eligibleAfterLongWait: Number(thresholds.eligible_after_long_wait || thresholds.eligibleAfterLongWait || 7600),
  };
}

function tableMicroNudgeShapeTruthConfig() {
  const cfg = (state.catalog && state.catalog.microNudgeShapeTruthConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    repeatCooldown: Number(thresholds.repeat_cooldown || thresholds.repeatCooldown || 11000),
    maxChars: Number(thresholds.max_chars || thresholds.maxChars || 52),
    maxWords: Number(thresholds.max_words || thresholds.maxWords || 8),
  };
}

function tableMicroNudgeCooldownTruthConfig() {
  const cfg = (state.catalog && state.catalog.microNudgeCooldownTruthConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    sameSceneRepeatCooldown: Number(thresholds.same_scene_repeat_cooldown || thresholds.sameSceneRepeatCooldown || 15000),
    causeShiftMinGap: Number(thresholds.cause_shift_min_gap || thresholds.causeShiftMinGap || 4200),
    sceneLoopWindow: Number(thresholds.scene_loop_window || thresholds.sceneLoopWindow || 32000),
    maxNudgesPerSceneWindow: Number(thresholds.max_nudges_per_scene_window || thresholds.maxNudgesPerSceneWindow || 2),
  };
}

function tableWaitTexturePolicyConfig() {
  const cfg = (state.catalog && state.catalog.waitTexturePolicyConfig) || {};
  return {
    hintPriority: Array.isArray(cfg.hintPriority) ? cfg.hintPriority.slice() : ['micro_nudge', 'continuity_watch', 'wait_surface'],
    lineBanks: cfg.lineBanks || {},
    preferSingleHintOwner: cfg.preferSingleHintOwner !== false,
    noDuelingWaitSurfaces: cfg.noDuelingWaitSurfaces !== false,
  };
}


function tableWaitTextureResetTruthConfig() {
  const cfg = (state.catalog && state.catalog.waitTextureResetConfig) || {};
  return {
    sceneBoundaryAware: cfg.sceneBoundaryAware !== false,
    continuityBoundaryAware: cfg.continuityBoundaryAware !== false,
    noCarryoverWaitVoice: cfg.noCarryoverWaitVoice !== false,
    resetSceneScopedHistory: cfg.resetSceneScopedHistory !== false,
  };
}

function tableWaitVoiceReentryTruthConfig() {
  const cfg = (state.catalog && state.catalog.waitVoiceReentryConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    firstHintRestraint: Number(thresholds.first_hint_restraint || thresholds.firstHintRestraint || 2600),
    resumedCadenceGuard: Number(thresholds.resumed_cadence_guard || thresholds.resumedCadenceGuard || 9000),
    freshWaitVoiceAfterReset: cfg.freshWaitVoiceAfterReset !== false,
    firstHintRestraintEnabled: cfg.firstHintRestraint !== false,
    noResumedCadence: cfg.noResumedCadence !== false,
  };
}

function deriveTableWaitTextureResetSnapshot(waitSnapshot = null, currentSceneSignature = '') {
  const cfg = tableWaitTextureResetTruthConfig();
  const previousSceneSignature = String(state.activity.lastWaitTextureSceneSignature || '');
  const previousHintOwner = String(state.activity.lastWaitTextureHintOwner || '');
  const previousWaitState = String(state.activity.lastVisibleWaitState || 'none');
  const currentWaitState = String(waitSnapshot?.waitState || 'none');
  if (!previousHintOwner) {
    return { waitTextureResetState: 'none', resetHistory: false, clearCarryoverWaitVoice: false, sceneBoundaryAware: cfg.sceneBoundaryAware, continuityBoundaryAware: cfg.continuityBoundaryAware, noCarryoverWaitVoice: cfg.noCarryoverWaitVoice };
  }
  if (cfg.sceneBoundaryAware && previousSceneSignature && currentSceneSignature && previousSceneSignature !== currentSceneSignature) {
    if (previousHintOwner !== 'wait_surface' && cfg.noCarryoverWaitVoice) {
      return { waitTextureResetState: 'carryover_wait_voice_blocked', resetHistory: cfg.resetSceneScopedHistory, clearCarryoverWaitVoice: true, sceneBoundaryAware: true, continuityBoundaryAware: cfg.continuityBoundaryAware, noCarryoverWaitVoice: true };
    }
    return { waitTextureResetState: 'scene_break_reset', resetHistory: cfg.resetSceneScopedHistory, clearCarryoverWaitVoice: true, sceneBoundaryAware: true, continuityBoundaryAware: cfg.continuityBoundaryAware, noCarryoverWaitVoice: cfg.noCarryoverWaitVoice };
  }
  const visibleStates = ['perceptible_wait', 'sustained_wait', 'soft_stall_watch'];
  if (cfg.continuityBoundaryAware && visibleStates.includes(previousWaitState) && !visibleStates.includes(currentWaitState)) {
    return { waitTextureResetState: 'continuity_boundary_reset', resetHistory: false, clearCarryoverWaitVoice: true, sceneBoundaryAware: cfg.sceneBoundaryAware, continuityBoundaryAware: true, noCarryoverWaitVoice: cfg.noCarryoverWaitVoice };
  }
  return { waitTextureResetState: 'none', resetHistory: false, clearCarryoverWaitVoice: false, sceneBoundaryAware: cfg.sceneBoundaryAware, continuityBoundaryAware: cfg.continuityBoundaryAware, noCarryoverWaitVoice: cfg.noCarryoverWaitVoice };
}

function applyTableWaitTextureReset(snapshot = null) {
  state.activity.waitTextureResetSnapshot = snapshot;
  if (!snapshot) return;
  if (snapshot.resetHistory) {
    state.activity.microNudgeHistory = [];
    state.activity.lastMicroNudgeLine = '';
    state.activity.lastMicroNudgeAt = 0;
    state.activity.lastMicroNudgeSceneSignature = '';
    state.activity.lastMicroNudgeCauseKey = '';
  }
  if (snapshot.waitTextureResetState && snapshot.waitTextureResetState !== 'none') {
    state.activity.lastWaitVoiceResetAt = Date.now();
    state.activity.lastWaitVoiceResetOwner = String(state.activity.lastWaitTextureHintOwner || '');
  }
  if (snapshot.clearCarryoverWaitVoice) {
    state.activity.waitTextureSnapshot = null;
    state.activity.lastWaitTextureHintOwner = '';
  }
}

function deriveTableMicroNudgeSceneSignature() {
  const scene = state.live?.view?.scene || {};
  const parts = [scene.location || '', scene.objective || '', scene.status || ''].map((value) => String(value || '').trim()).filter(Boolean);
  return parts.join('|') || String(state.sessionId || 'scene');
}

function deriveTableMicroNudgeCauseKey(waitSnapshot = null) {
  const message = String(state.activity.message || '').toLowerCase();
  if (message.includes('réaction')) return 'delayed_reaction_hold';
  if (message.includes('jet')) return 'roll_resolution_hold';
  if (message.includes('avance')) return 'scene_transition_hold';
  if (message.includes('prépare')) return 'gm_prep_hold';
  if (String(waitSnapshot?.waitState || 'none') === 'soft_stall_watch') return 'long_wait_hold';
  return 'gm_prep_hold';
}

function tableMicroNudgeLineForSeed(seed = '', causeKey = 'long_wait_hold') {
  const lang = currentLanguage();
  const cfg = tableWaitTexturePolicyConfig();
  const lineBanks = cfg.lineBanks || {};
  const langRows = lineBanks[lang] || lineBanks.en || {};
  const rows = Array.isArray(langRows[causeKey]) ? langRows[causeKey] : (Array.isArray(langRows.long_wait_hold) ? langRows.long_wait_hold : []);
  let total = 0;
  const value = String(seed || `${causeKey}|scene`);
  for (let i = 0; i < value.length; i += 1) total += value.charCodeAt(i);
  return rows[total % rows.length] || rows[0] || '';
}

function tableMicroNudgeWordCount(text = '') {
  return String(text || '').trim().split(/\s+/).filter(Boolean).length;
}

function deriveTableMicroNudgeCooldownSnapshot(continuitySnapshot = null, waitSnapshot = null) {
  const cfg = tableMicroNudgeCooldownTruthConfig();
  const continuityState = String(continuitySnapshot?.continuityNudgeState || 'none');
  const sceneSignature = deriveTableMicroNudgeSceneSignature();
  const causeKey = deriveTableMicroNudgeCauseKey(waitSnapshot);
  if (continuityState !== 'bounded_nudge_eligible') {
    return { microNudgeCooldownState: 'none', allowNudge: false, band: 'idle', sceneSignature, causeKey };
  }
  const history = Array.isArray(state.activity.microNudgeHistory) ? state.activity.microNudgeHistory : [];
  const recent = history
    .map((row) => ({
      sceneSignature: String(row?.sceneSignature || ''),
      causeKey: String(row?.causeKey || ''),
      ageMs: Math.max(0, Date.now() - Number(row?.at || 0)),
    }))
    .filter((row) => row.ageMs < cfg.sceneLoopWindow)
    .sort((a, b) => a.ageMs - b.ageMs);
  const sameScene = recent.filter((row) => row.sceneSignature === sceneSignature);
  const lastSameScene = sameScene[0] || null;
  if (sameScene.length >= cfg.maxNudgesPerSceneWindow) {
    return { microNudgeCooldownState: 'withheld_rhythmic_loop_guard', allowNudge: false, band: 'watch', sceneSignature, causeKey, antiRhythmicWaitLoop: true };
  }
  if (lastSameScene && lastSameScene.causeKey === causeKey && lastSameScene.ageMs < cfg.sameSceneRepeatCooldown) {
    return { microNudgeCooldownState: 'withheld_scene_cooldown', allowNudge: false, band: 'watch', sceneSignature, causeKey, sceneAwareCooldown: true };
  }
  if (lastSameScene && lastSameScene.causeKey !== causeKey && lastSameScene.ageMs >= cfg.causeShiftMinGap) {
    return { microNudgeCooldownState: 'varied_cause_ready', allowNudge: true, band: 'ready', sceneSignature, causeKey, causeSensitiveVariation: true };
  }
  if (lastSameScene && lastSameScene.causeKey !== causeKey) {
    return { microNudgeCooldownState: 'withheld_scene_cooldown', allowNudge: false, band: 'watch', sceneSignature, causeKey, sceneAwareCooldown: true };
  }
  return { microNudgeCooldownState: 'fresh_scene_ready', allowNudge: true, band: 'ready', sceneSignature, causeKey, sceneAwareCooldown: true };
}

function deriveTableMicroNudgeSnapshot(continuitySnapshot = null, waitSnapshot = null) {
  const cfg = tableMicroNudgeShapeTruthConfig();
  const cooldown = deriveTableMicroNudgeCooldownSnapshot(continuitySnapshot, waitSnapshot);
  const sceneSignature = String(cooldown.sceneSignature || deriveTableMicroNudgeSceneSignature());
  const causeKey = String(cooldown.causeKey || deriveTableMicroNudgeCauseKey(waitSnapshot));
  if (!cooldown.allowNudge) {
    const stateName = String(cooldown.microNudgeCooldownState || 'withheld_scene_cooldown');
    return { microNudgeShapeState: stateName === 'withheld_rhythmic_loop_guard' ? 'withheld_repeat_guard' : 'keep_wait_surface_only', line: '', band: 'watch', antiRepetitionGuard: true, microNudgeCooldownState: stateName, sceneSignature, causeKey };
  }
  const seed = `${sceneSignature}|${causeKey}`;
  const line = String(tableMicroNudgeLineForSeed(seed, causeKey) || '').slice(0, cfg.maxChars);
  const recentSame = state.activity.lastMicroNudgeLine === line
    && state.activity.lastMicroNudgeSceneSignature === sceneSignature
    && (Date.now() - Number(state.activity.lastMicroNudgeAt || 0)) < cfg.repeatCooldown;
  if (recentSame || tableMicroNudgeWordCount(line) > cfg.maxWords) {
    return { microNudgeShapeState: 'withheld_repeat_guard', line: '', band: 'watch', antiRepetitionGuard: true, microNudgeCooldownState: String(cooldown.microNudgeCooldownState || ''), sceneSignature, causeKey };
  }
  return {
    microNudgeShapeState: 'one_breath_diegetic_nudge',
    line,
    band: 'ready',
    antiRepetitionGuard: true,
    diegeticOnly: true,
    noFakeTurnAdvance: true,
    microNudgeCooldownState: String(cooldown.microNudgeCooldownState || ''),
    sceneSignature,
    causeKey,
  };
}

function deriveTableContinuityNudgeSnapshot(waitSnapshot = null, elapsedMs = 0, pending = 0) {
  const turnState = state.live?.view?.runtimeTurnState || {};
  const reactionWindow = turnState.reactionWindow || {};
  const cfg = tableContinuityNudgeTruthConfig();
  const elapsed = Math.max(0, Number(elapsedMs || 0));
  const count = Math.max(0, Number(pending || 0));
  const waitState = String(waitSnapshot?.waitState || 'none');
  if (count <= 0) return { continuityNudgeState: 'none', eligible: false, preserveTurnOwnership: true, noFakeTurnAdvance: true, hint: '', band: 'idle' };
  if (reactionWindow.open) {
    return { continuityNudgeState: 'blocked_reaction_window', eligible: false, preserveTurnOwnership: true, noFakeTurnAdvance: true, band: 'watch', hint: 'La fenêtre de réaction garde la main sur le tour en cours.' };
  }
  if (!turnState.activeActorId) {
    return { continuityNudgeState: 'blocked_missing_turn_owner', eligible: false, preserveTurnOwnership: true, noFakeTurnAdvance: true, band: 'watch', hint: 'La table évite tout faux avancement tant que le porteur du tour reste implicite.' };
  }
  if (waitState !== 'soft_stall_watch' || elapsed < cfg.eligibleAfterLongWait) {
    return { continuityNudgeState: 'hold_turn_owner', eligible: false, preserveTurnOwnership: true, noFakeTurnAdvance: true, band: 'watch', hint: 'Le tour en cours reste le même pendant cette attente.' };
  }
  return { continuityNudgeState: 'bounded_nudge_eligible', eligible: true, preserveTurnOwnership: true, noFakeTurnAdvance: true, band: 'ready', hint: 'Un très léger rappel de continuité peut arriver, sans voler le tour ni prétendre qu’il a avancé.' };
}

function deriveTableWaitSnapshot(elapsedMs = 0, pending = 0) {
  const cfg = tableWaitTruthConfig();
  const elapsed = Math.max(0, Number(elapsedMs || 0));
  const count = Math.max(0, Number(pending || 0));
  if (count <= 0) return { waitState: 'none', visible: false, title: '', hint: '', band: 'idle' };
  if (elapsed < cfg.perceptible) return { waitState: 'grace_window', visible: false, title: '', hint: '', band: 'idle' };
  if (elapsed < cfg.sustained) {
    return {
      waitState: 'perceptible_wait',
      visible: true,
      band: 'watch',
      title: 'Patientez',
      hint: 'La table ne montre ni nom de modèle ni présence technique cachée pendant cette attente.',
    };
  }
  if (elapsed < cfg.softStall) {
    return {
      waitState: 'sustained_wait',
      visible: true,
      band: 'watch',
      title: 'Encore un instant',
      hint: 'La table garde le fil sans afficher de faux progrès techniques.',
    };
  }
  return {
    waitState: 'soft_stall_watch',
    visible: true,
    band: 'watch',
    title: 'La table attend encore un peu…',
    hint: 'La suite arrive encore, sans ETA, pourcentage ni faux chargement de modèle.',
  };
}

function scheduleTableRuntimeActivityTick() {
  if (state.activity.tickHandle) window.clearTimeout(state.activity.tickHandle);
  if (state.activity.pending <= 0) {
    state.activity.tickHandle = null;
    return;
  }
  const elapsed = Math.max(0, Date.now() - Number(state.activity.startedAt || Date.now()));
  const snapshot = deriveTableWaitSnapshot(elapsed, state.activity.pending);
  state.activity.waitState = snapshot.waitState;
  state.activity.waitSnapshot = snapshot;
  const sceneSignature = deriveTableMicroNudgeSceneSignature();
  const waitTextureResetSnapshot = deriveTableWaitTextureResetSnapshot(snapshot, sceneSignature);
  applyTableWaitTextureReset(waitTextureResetSnapshot);
  state.activity.continuityNudgeSnapshot = deriveTableContinuityNudgeSnapshot(snapshot, elapsed, state.activity.pending);
  state.activity.microNudgeCooldownSnapshot = deriveTableMicroNudgeCooldownSnapshot(state.activity.continuityNudgeSnapshot, snapshot);
  state.activity.microNudgeSnapshot = deriveTableMicroNudgeSnapshot(state.activity.continuityNudgeSnapshot, snapshot);
  state.activity.waitTextureSnapshot = deriveTableWaitTextureSnapshot(snapshot, state.activity.continuityNudgeSnapshot, state.activity.microNudgeSnapshot);
  state.activity.visible = Boolean(snapshot.visible);
  renderTableRuntimeActivity();
  const cfg = tableWaitTruthConfig();
  const nextDelay = snapshot.waitState === 'grace_window'
    ? Math.max(40, cfg.perceptible - elapsed)
    : snapshot.waitState === 'perceptible_wait'
      ? Math.max(160, cfg.sustained - elapsed)
      : snapshot.waitState === 'sustained_wait'
        ? Math.max(300, cfg.softStall - elapsed)
        : 900;
  state.activity.tickHandle = window.setTimeout(scheduleTableRuntimeActivityTick, nextDelay);
}

function deriveTableWaitVoiceReentrySnapshot(waitSnapshot = null, textureSnapshot = null) {
  const cfg = tableWaitVoiceReentryTruthConfig();
  const reset = state.activity.waitTextureResetSnapshot || {};
  const resetState = String(reset.waitTextureResetState || 'none');
  const waitState = String(waitSnapshot?.waitState || 'none');
  const proposedHintOwner = String(textureSnapshot?.hintOwner || 'wait_surface');
  const previousResetHintOwner = String(state.activity.lastWaitVoiceResetOwner || '');
  const elapsedSinceReset = Math.max(0, Date.now() - Number(state.activity.lastWaitVoiceResetAt || 0));
  const visibleStates = ['perceptible_wait', 'sustained_wait', 'soft_stall_watch'];
  if (!cfg.freshWaitVoiceAfterReset || !visibleStates.includes(waitState) || !['scene_break_reset', 'continuity_boundary_reset', 'carryover_wait_voice_blocked'].includes(resetState) || !state.activity.lastWaitVoiceResetAt) {
    return { waitVoiceReentryState: 'none', allowProposedOwner: true, fallbackHintOwner: proposedHintOwner, band: 'idle', sharedAcrossPlayAndTable: true, freshWaitVoiceAfterReset: true, firstHintRestraint: true, noResumedCadence: true };
  }
  if (proposedHintOwner === 'wait_surface') {
    return { waitVoiceReentryState: 'fresh_wait_voice_ready', allowProposedOwner: true, fallbackHintOwner: 'wait_surface', band: 'ready', sharedAcrossPlayAndTable: true, freshWaitVoiceAfterReset: true, firstHintRestraint: true, noResumedCadence: true };
  }
  if (cfg.firstHintRestraintEnabled && elapsedSinceReset < cfg.firstHintRestraint) {
    return { waitVoiceReentryState: 'first_hint_restrained', allowProposedOwner: false, fallbackHintOwner: 'wait_surface', band: 'watch', sharedAcrossPlayAndTable: true, freshWaitVoiceAfterReset: true, firstHintRestraint: true, noResumedCadence: true };
  }
  if (cfg.noResumedCadence && previousResetHintOwner && proposedHintOwner === previousResetHintOwner && elapsedSinceReset < cfg.resumedCadenceGuard) {
    return { waitVoiceReentryState: 'resumed_cadence_blocked', allowProposedOwner: false, fallbackHintOwner: 'wait_surface', band: 'watch', sharedAcrossPlayAndTable: true, freshWaitVoiceAfterReset: true, firstHintRestraint: true, noResumedCadence: true };
  }
  return { waitVoiceReentryState: 'fresh_wait_voice_ready', allowProposedOwner: true, fallbackHintOwner: proposedHintOwner, band: 'ready', sharedAcrossPlayAndTable: true, freshWaitVoiceAfterReset: true, firstHintRestraint: true, noResumedCadence: true };
}

function deriveTableWaitTextureSnapshot(waitSnapshot = null, continuitySnapshot = null, microSnapshot = null) {
  const cfg = tableWaitTexturePolicyConfig();
  const waitVisible = Boolean(waitSnapshot && waitSnapshot.visible);
  const waitHint = String(waitSnapshot?.hint || '');
  const continuityState = String(continuitySnapshot?.continuityNudgeState || 'none');
  const continuityHint = String(continuitySnapshot?.hint || '');
  const microState = String(microSnapshot?.microNudgeShapeState || 'none');
  const microLine = String(microSnapshot?.line || '');
  let hintOwner = 'wait_surface';
  let hintText = waitHint;
  let waitTextureState = 'wait_surface_only';
  let band = waitVisible && waitHint ? 'watch' : 'idle';
  const priority = Array.isArray(cfg.hintPriority) ? cfg.hintPriority : ['micro_nudge', 'continuity_watch', 'wait_surface'];
  for (const owner of priority) {
    if (owner === 'micro_nudge' && microLine && microState === 'one_breath_diegetic_nudge') {
      hintOwner = 'micro_nudge';
      hintText = microLine;
      waitTextureState = 'micro_nudge_overlay';
      band = 'ready';
      break;
    }
    if (owner === 'continuity_watch' && continuityHint && continuityState !== 'bounded_nudge_eligible') {
      hintOwner = 'continuity_watch';
      hintText = continuityHint;
      waitTextureState = 'continuity_watch_only';
      band = 'watch';
      break;
    }
    if (owner === 'wait_surface' && waitHint) {
      hintOwner = 'wait_surface';
      hintText = waitHint;
      waitTextureState = 'wait_surface_only';
      band = waitVisible ? 'watch' : 'idle';
      break;
    }
  }
  let snapshot = {
    waitTextureState,
    hintOwner,
    hintText,
    band,
    preferSingleHintOwner: cfg.preferSingleHintOwner !== false,
    noDuelingWaitSurfaces: cfg.noDuelingWaitSurfaces !== false,
    sharedAcrossPlayAndTable: true,
  };
  const reentry = deriveTableWaitVoiceReentrySnapshot(waitSnapshot, snapshot);
  state.activity.waitVoiceReentrySnapshot = reentry;
  if (!reentry.allowProposedOwner && snapshot.hintOwner !== 'wait_surface') {
    snapshot = {
      ...snapshot,
      waitTextureState: 'wait_surface_only',
      hintOwner: 'wait_surface',
      hintText: waitHint,
      band: waitVisible && waitHint ? 'watch' : 'idle',
    };
  }
  return snapshot;
}

function renderTableRuntimeActivity() {
  if (!els.runtimeActivity) return;
  const snapshot = state.activity.waitSnapshot || deriveTableWaitSnapshot(0, 0);
  const visible = Boolean(snapshot.visible && state.activity.pending > 0 && state.activity.message);
  els.runtimeActivity.classList.toggle('hidden', !visible);
  els.runtimeActivity.classList.toggle('wait-watch', snapshot.band === 'watch');
  els.runtimeActivity.classList.toggle('wait-soft-stall', snapshot.waitState === 'soft_stall_watch');
  if (!visible) {
    els.runtimeActivity.innerHTML = '';
    return;
  }
  const elapsed = Math.max(0, Math.round((Date.now() - Number(state.activity.startedAt || Date.now())) / 1000));
  const longWait = snapshot.waitState === 'soft_stall_watch';
  const assurance = longWait
    ? 'La réponse prend plus longtemps que prévu. Votre déclaration reste conservée ; les outils de reprise sont disponibles plus bas si rien ne revient.'
    : 'Votre déclaration est conservée. Ne la renvoyez pas pendant que la table répond.';
  els.runtimeActivity.innerHTML = `
    <span class="tabletop-wait-orbit" aria-hidden="true"></span>
    <div><strong>${escapeHtml(snapshot.title || 'La table répond')}</strong><div>${escapeHtml(state.activity.message || '')}</div><div class="hint">${escapeHtml(assurance)} · ${elapsed}s</div></div>
  `;
}

function beginTableRuntimeActivity(message = '') {
  state.activity.pending = Math.max(0, Number(state.activity.pending || 0)) + 1;
  state.activity.message = String(message || state.activity.message || '').trim();
  if (state.activity.pending === 1) state.activity.startedAt = Date.now();
  scheduleTableRuntimeActivityTick();
}

function endTableRuntimeActivity() {
  state.activity.pending = Math.max(0, Number(state.activity.pending || 0) - 1);
  if (state.activity.pending <= 0) {
    if (state.activity.timer) window.clearTimeout(state.activity.timer);
    if (state.activity.tickHandle) window.clearTimeout(state.activity.tickHandle);
    state.activity.timer = null;
    state.activity.tickHandle = null;
    state.activity.visible = false;
    state.activity.message = '';
    state.activity.startedAt = 0;
    state.activity.waitState = 'none';
    state.activity.waitSnapshot = null;
    state.activity.continuityNudgeSnapshot = null;
    state.activity.microNudgeCooldownSnapshot = null;
    state.activity.microNudgeSnapshot = null;
    state.activity.waitTextureSnapshot = null;
    state.activity.waitTextureResetSnapshot = null;
    state.activity.waitVoiceReentrySnapshot = null;
    state.activity.lastWaitVoiceResetAt = 0;
    state.activity.lastWaitVoiceResetOwner = '';
    state.activity.lastWaitTextureSceneSignature = '';
    state.activity.lastWaitTextureHintOwner = '';
    state.activity.lastVisibleWaitState = 'none';
  } else {
    scheduleTableRuntimeActivityTick();
  }
  renderTableRuntimeActivity();
}

function tableCapabilityStorageKey(sessionId) {
  return `graphwrite_rpg_player_capability:${String(sessionId || '').trim()}`;
}

function commandId() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  return `cmd-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function sessionIdFromApiUrl(url) {
  const match = String(url || '').match(/\/api\/play\/sessions\/([^/?]+)/);
  return match ? decodeURIComponent(match[1]) : '';
}

function isAuthoritativeMutation(url, method) {
  if (!['POST', 'PATCH', 'PUT', 'DELETE'].includes(String(method || 'GET').toUpperCase())) return false;
  return /\/(round\/(?:question|share|yield|auto|automation|pacing)|character\/ability|action|reaction|roll|roll-request|arbitrate-intent|advance-ai|conversation\/continue|turn\/skip|clarification\/vote-skip|save)(?:$|\?)/.test(String(url || ''));
}

function tableProjectionIdentity() {
  return `${currentSessionId()}|${state.seatId || ''}|${state.capabilityToken || ''}`;
}

function invalidateTableProjection() {
  state.live.view = null;
  state.live.sync = null;
  stopTurnStream();
  state.live.turnStreamSeq = 0;
  setHidden(els.playSection, true);
  els.liveMirrorSummary.textContent = 'Informations du siège en cours de chargement…';
  window.dispatchEvent(new CustomEvent('talevyr:context', { detail: {
    sessionId: currentSessionId(), actorId: '', pendingRollCount: 0, location: '', waiting: true,
  } }));
}

function absorbAuthority(payload) {
  if (!payload || typeof payload !== 'object') return;
  const sessionId = String(payload.sessionId || state.sessionId || '');
  const capability = payload.playerCapability || null;
  if (capability?.token) {
    if (String(capability.token) !== state.capabilityToken) invalidateTableProjection();
    state.capabilityToken = String(capability.token);
    if (sessionId) window.localStorage.setItem(tableCapabilityStorageKey(sessionId), state.capabilityToken);
  }
  const revision = Number(payload.authority?.revision ?? payload.authorityRevision ?? capability?.revision);
  if (Number.isFinite(revision)) {
    state.authorityRevision=state.authoritySessionId===sessionId?Math.max(Number(state.authorityRevision || 0),revision):revision;
    state.authoritySessionId=sessionId;
  }
}

// A browser tab has one command lane. Capture the expected revision when the
// command starts, after the preceding command's response has updated authority.
// Reads and typing heartbeats stay independent. Never retry an action blindly.
let tableCommandTail = Promise.resolve();
async function getJson(url, options = {}) {
  if (!isAuthoritativeMutation(url, options.method)) return requestJson(url, options);
  const queuedOptions={...options,headers:{...(options.headers || {})}};
  const run = tableCommandTail.then(async () => {
    queuedOptions.headers['X-Command-Id'] ||= commandId();
    const deadline=Date.now()+90000;
    for (;;) {
      try { return await requestJson(url, queuedOptions); }
      catch(error) {
        // These conflicts are issued before execution. The stable command ID
        // also recovers a completed command without executing it twice.
        if(error.status!==409 || !['busy','revision'].includes(error.conflictKind) || Date.now()>=deadline) throw error;
        setTableActionStatus('pending','Votre déclaration attend','La table termine une réponse. Votre texte est conservé.');
        await new Promise(resolve=>setTimeout(resolve,1000));
        await refreshLiveMirror({silent:true});
      }
    }
  });
  tableCommandTail = run.catch(() => {});
  return run;
}
async function requestJson(url, options = {}) {
  const { activityTarget = '', activityLabel = '', ...fetchOptions } = options || {};
  if (activityTarget === 'table') beginTableRuntimeActivity(tableRuntimeActivityMessage(url, activityLabel));
  try {
    const sid = sessionIdFromApiUrl(url) || state.sessionId || currentSessionId();
    if (!state.capabilityToken && sid) {
      state.capabilityToken = window.localStorage.getItem(tableCapabilityStorageKey(sid)) || '';
    }
    const headers = { 'Content-Type': 'application/json', ...(fetchOptions.headers || {}) };
    if (state.capabilityToken && sid) headers['X-Table-Capability'] = state.capabilityToken;
    if (isAuthoritativeMutation(url, fetchOptions.method)) {
      headers['X-Command-Id'] = headers['X-Command-Id'] || commandId();
      headers['X-Expected-Revision'] = String(state.authorityRevision || 0);
    }
    const response = await fetch(url, { ...fetchOptions, headers });
    if (!response.ok) {
      let detail = response.statusText;
      try {
        const payload = await response.json();
        detail = payload.detail || JSON.stringify(payload);
      } catch (_) {}
      const translations = {
        'Target is not legal for this action.':'Cette cible ne convient pas à cette action. Précisez votre intention dans le texte.',
        'This action is not currently available to the actor.':'Cette action ne figure pas parmi les capacités de votre personnage dans ces règles.',
        'This actor cannot act right now.':'Une action ou une réaction est en attente. Consultez le plateau de dés ou laissez la main.',
        'reaction window is open; resolve or skip the reaction before the next action':'Une réaction est attendue avant la prochaine action. Vous pouvez réagir ou passer cette réaction.'
      };
      const error = new Error(translations[detail] || detail);
      error.status = response.status;
      error.conflictKind=/executing command|already in progress/.test(String(detail))?'busy':/stale session revision/.test(String(detail))?'revision':'other';
      throw error;
    }
    const payload = await response.json();
    absorbAuthority(payload);
    return payload;
  } finally {
    if (activityTarget === 'table') endTableRuntimeActivity();
  }
}

function currentSessionId() {
  return (els.sessionId.value || state.sessionId || '').trim();
}


function readLaunchTransition() {
  try {
    const raw = window.localStorage.getItem('play_table_launch_transition') || '';
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || String(parsed.sessionId || '') !== String(currentSessionId() || parsed.sessionId || '')) return null;
    return parsed;
  } catch (_) {
    return null;
  }
}

function renderLaunchTransitionBanner() {
  if (!els.launchTransition) return;
  const row = state.launchTransition || readLaunchTransition();
  state.launchTransition = row;
  if (!row) {
    setHidden(els.launchTransition, true);
    els.launchTransition.innerHTML = '';
    return;
  }
  const events = Array.isArray(row.lastStreamEvents) ? row.lastStreamEvents : [];
  setHidden(els.launchTransition, false);
  els.launchTransition.innerHTML = `
    <header><h4>La table s’ouvre</h4><span class="chip">prête</span></header>
    <div>${escapeHtml(row.reason || 'La préparation est terminée. Vous pouvez entrer dans la première scène.')}</div>
    <div class="hint">Les choix de l’hôte, les personnages et le scénario ont été conservés. Les détails techniques restent disponibles dans le cockpit hôte.</div>
  `;
}

function currentPhase() {
  return String(state.lobby?.lobby?.phase || 'unknown');
}

function currentSeatClaim() {
  const claims = Array.isArray(state.lobby?.lobby?.seatClaims) ? state.lobby.lobby.seatClaims : [];
  return claims.find((row) => String(row?.seatId || '') === String(state.seatId || '')) || null;
}

function hasCurrentSeatClaim() {
  return Boolean(currentSeatClaim());
}

function currentActorId() {
  return String(currentSeatClaim()?.actorId || '').trim();
}

function isInPlayPortal() {
  // The live table must be visible after launch even for the host/spectator handoff.
  // Declarations still require a seat + actor, but reading the table does not.
  return currentPhase() === 'in_play';
}


function declarationActorRows() {
  const rows = [];
  const seen = new Set();
  const pushRow = (row, kind) => {
    const actorId = String(row?.id || '').trim();
    if (!actorId || seen.has(actorId)) return;
    seen.add(actorId);
    rows.push({ id: actorId, name: String(row?.name || actorId), role: String(row?.role || row?.type || kind || 'actor'), kind: String(kind || row?.type || 'actor') });
  };
  const liveState = state.live.view?.state || {};
  const actors = liveState.actors || {};
  for (const row of Array.isArray(actors.humans) ? actors.humans : []) pushRow(row, 'human');
  for (const row of Array.isArray(actors.aiPlayers) ? actors.aiPlayers : []) pushRow(row, 'ai_player');
  for (const row of Array.isArray(actors.npcs) ? actors.npcs : []) pushRow(row, 'npc');
  const available = Array.isArray(state.live.sync?.availableActors) ? state.live.sync.availableActors : [];
  for (const row of available) pushRow(row, 'actor');
  return rows;
}

function inferDeclarationExpressionClass(text, addressedToActorId = '', mechanicalTargetId = '') {
  const original = String(text || '').trim();
  const lower = original.toLowerCase();
  if (mechanicalTargetId) return 'declared_intent';
  if (lower.startsWith('/ooc') || lower.startsWith('/table') || lower.startsWith('/meta') || lower.startsWith('[ooc]') || (lower.startsWith('((') && lower.endsWith('))'))) return 'table_talk';
  const looksLikeSpeech = original.startsWith('"') || original.startsWith('«') || lower.startsWith('je dis') || lower.startsWith("j'dis") || lower.startsWith('i say') || /^(?:[a-zÀ-ſ][a-zÀ-ſ0-9 _'’-]{0,40}:\s)/i.test(original);
  const looksMechanical = /(j'essaie|j essaie|je tente|i try|i attempt|j'interroge|je questionne|j'attaque|j utilise|j'utilise|j'examine|je fouille|je crochette)/.test(lower);
  if ((looksLikeSpeech || original.includes('?') || /^[a-zÀ-ſ][a-zÀ-ſ0-9 _'’-]{0,40},\s/i.test(original)) && !looksMechanical) return 'roleplay_utterance';
  if (addressedToActorId && !looksMechanical) return 'roleplay_utterance';
  return 'declared_intent';
}

function populateDeclarationActorSelect(selectEl, options, placeholder) {
  if (!selectEl) return;
  const current = String(selectEl.value || '');
  selectEl.innerHTML = '';
  const placeholderOpt = document.createElement('option');
  placeholderOpt.value = '';
  placeholderOpt.textContent = placeholder;
  selectEl.appendChild(placeholderOpt);
  for (const row of options) {
    const opt = document.createElement('option');
    opt.value = row.id || '';
    opt.textContent = `${row.name || row.id} · ${row.role || row.kind || 'actor'}`;
    selectEl.appendChild(opt);
  }
  if (current && options.some((row) => String(row.id || '') === current)) {
    selectEl.value = current;
  }
}

function applyDeclarationAidState() {
  const enabled = Boolean(state.ui.assistedDeclaration);
  if (els.assistedDeclarationEnabled) els.assistedDeclarationEnabled.checked = enabled;
  setHidden(els.assistedDeclarationFields, !enabled);
  const text = String(els.declarationInput?.value || '').trim();
  const addressedToActorId = String(els.addressedActor?.value || '');
  const mechanicalTargetId = String(els.mechanicalTarget?.value || '');
  const selectedMode = String(els.expressionClass?.value || 'auto');
  const effectiveMode = selectedMode === 'auto' ? inferDeclarationExpressionClass(text, addressedToActorId, mechanicalTargetId) : selectedMode;
  const addressedLabel = addressedToActorId ? ` Destinataire : ${els.addressedActor?.selectedOptions?.[0]?.textContent || addressedToActorId}.` : '';
  const targetLabel = mechanicalTargetId ? ` Cible : ${els.mechanicalTarget?.selectedOptions?.[0]?.textContent || mechanicalTargetId}.` : '';
  if (els.assistedDeclarationHint) {
    els.assistedDeclarationHint.textContent = !enabled
      ? 'Mode simple : texte libre seulement. Le portail laisse le moteur inférer parole, réplique ou tentative.'
      : effectiveMode === 'table_talk'
        ? `Mode assisté actif : la ligne partira comme parole de table publique, sans effet mécanique direct.${addressedLabel}`
        : effectiveMode === 'roleplay_utterance'
          ? `Mode assisté actif : la ligne partira comme parole en jeu publique. Le moteur pourra encore arbitrer ensuite si la scène lui donne un enjeu social.${addressedLabel}`
          : `Mode assisté actif : la ligne partira comme tentative/action. Le MJ pourra demander un jet ou résoudre selon les règles.${addressedLabel}${targetLabel}`;
  }
  if (els.sendDeclaration) {
    const repeat = state.live.view?.view?.clarification?.pending?.viewerCanRepeat;
    els.sendDeclaration.textContent = repeat ? 'Répéter clairement' : 'Envoyer à la table';
  }
}

function renderDeclarationAidOptions() {
  const rows = declarationActorRows();
  populateDeclarationActorSelect(els.addressedActor, rows, 'MJ IA / table (par défaut)');
  populateDeclarationActorSelect(els.mechanicalTarget, rows, 'Aucune cible mécanique');
  applyDeclarationAidState();
}

function canonicalFormulaText(formula) {
  const compact = String(formula || '').toLowerCase().replace(/\s+/g, '');
  const match = compact.match(/^(\d*)d(\d+)([+-]\d+)?$/);
  if (!match) return compact;
  const count = Number(match[1] || '1');
  const sides = Number(match[2] || '0');
  const modifier = Number(match[3] || '0');
  return modifier ? `${count}d${sides}${modifier >= 0 ? '+' : ''}${modifier}` : `${count}d${sides}`;
}

function parseRollFormula(formula) {
  const compact = canonicalFormulaText(formula);
  const match = compact.match(/^(\d*)d(\d+)([+-]\d+)?$/);
  if (!match) return null;
  const count = Number(match[1] || '1');
  const sides = Number(match[2] || '0');
  const modifier = Number(match[3] || '0');
  if (!count || count < 1 || count > 5 || !sides || sides < 2 || sides > 100) return null;
  return { formula: compact, count, sides, modifier };
}

function rollFormulaLocally(formula, options = {}) {
  const parsed = parseRollFormula(formula);
  if (!parsed) return null;
  state.frontendDice.seq += 1;
  const rolls = Array.from({ length: parsed.count }, () => 1 + Math.floor(Math.random() * parsed.sides));
  const entry = {
    id: `frontend_roll_${Date.now()}_${state.frontendDice.seq}`,
    createdAt: Date.now(),
    actorId: String(options.actorId || currentActorId() || ''),
    label: String(options.label || ''),
    reason: String(options.reason || ''),
    formula: parsed.formula,
    count: parsed.count,
    sides: parsed.sides,
    modifier: parsed.modifier,
    rolls,
    total: rolls.reduce((sum, value) => sum + value, 0) + parsed.modifier,
    natural: parsed.count === 1 ? rolls[0] : null,
    status: String(options.status || 'free'),
    source: String(options.source || 'frontend_free_roll'),
    boundRequestId: '',
  };
  state.frontendDice.history.push(entry);
  state.frontendDice.history = state.frontendDice.history.slice(-12);
  return entry;
}

function latestFrontendRoll() {
  const rows = Array.isArray(state.frontendDice.history) ? state.frontendDice.history : [];
  return rows.length ? rows[rows.length - 1] : null;
}

function bindableFrontendRoll(requestRow) {
  const row = requestRow || {};
  const targetActorId = String(row.actorId || currentActorId() || '');
  const targetFormula = canonicalFormulaText(row.formula || '');
  const rows = Array.isArray(state.frontendDice.history) ? [...state.frontendDice.history].reverse() : [];
  return rows.find((entry) => !entry.boundRequestId && String(entry.actorId || '') === targetActorId && canonicalFormulaText(entry.formula || '') === targetFormula) || null;
}

function patchFrontendRoll(rollId, patch = {}) {
  const rows = Array.isArray(state.frontendDice.history) ? state.frontendDice.history : [];
  const row = rows.find((entry) => String(entry.id || '') === String(rollId || ''));
  if (!row) return null;
  Object.assign(row, patch || {});
  return row;
}

function renderFrontendFreeRollTray() {
  if (!els.freeRollTray || !els.freeRollStatus) return;
  const last = latestFrontendRoll();
  const requests = Array.isArray(state.live.view?.view?.pendingRollRequests) ? state.live.view.view.pendingRollRequests : [];
  const dicePolicy = state.live.view?.view?.tableDicePolicy || state.live.sync?.tableDicePolicy || {};
  const consequencePending = Boolean(dicePolicy.consequencePending || requests.length);
  const bindable = requests.map((row) => ({ row, candidate: bindableFrontendRoll(row) })).find((entry) => entry.candidate) || null;
  applyDiceControlState();
  if (!last) {
    els.freeRollStatus.innerHTML = consequencePending
      ? `<header><h4>Dés demandés par le MJ</h4><span class="chip consequence-chip">conséquence</span></header><div>Un jet public est demandé. Utilisez « Lancer le jet demandé ». ${dicePolicy.firstResponderWins ? 'Si plusieurs joueurs sont concernés, le premier à répondre fixe le jet.' : ''}</div>`
      : `<header><h4>Dés libres</h4><span class="chip">sans conséquence</span></header><div>Lancez des dés pour le plaisir. Ils ne compteront que si une déclaration déjà faite ou une demande du MJ vient ensuite les rattacher.</div>`;
    els.freeRollTray.innerHTML = '<div class="recent-item">Aucun jet libre récent pour ce siège.</div>';
    return;
  }
  const statusLabel = { free: 'Jet libre', candidate: 'Jet demandé', bound: 'Jet pris en compte' }[String(last.status || 'free')] || 'Jet libre';
  const helper = consequencePending
    ? (bindable ? `Votre dernier jet libre correspondant peut servir pour « ${escapeHtml(bindable.row.label || bindable.row.formula || 'jet demandé')} ».` : 'Un jet demandé est ouvert : utilisez le bouton de résolution plutôt que les dés libres décoratifs.')
    : last.status === 'bound' ? 'Ce résultat a été appliqué à la demande du MJ.' : 'Visible pour la table locale, mais sans effet mécanique tant qu’il n’est pas rattaché.';
  els.freeRollStatus.innerHTML = `
    <header><h4>${escapeHtml(statusLabel)}</h4><span class="chip ${consequencePending ? 'consequence-chip' : ''}">${escapeHtml(last.formula || '')}</span></header>
    <div>Total ${Number(last.total || 0)} · ${escapeHtml((last.rolls || []).join(', '))}</div>
    <div class="hint">${helper}</div>
  `;
  const rows = [...state.frontendDice.history].reverse().slice(0, 4);
  els.freeRollTray.innerHTML = rows.map((entry) => `
    <article class="recent-item tabletop-free-roll-card ${entry.boundRequestId ? 'bound' : ''} ${entry.status === 'candidate' ? 'candidate' : ''}">
      <header class="transcript-line-header">
        <span class="chip transcript-kind-chip ${entry.boundRequestId || entry.status === 'candidate' ? 'consequence-chip' : ''}">${escapeHtml(entry.boundRequestId ? 'Pris en compte' : entry.status === 'candidate' ? 'Jet demandé' : 'Jet libre')}</span>
        <strong>${escapeHtml(entry.label || entry.formula || 'jet')}</strong>
      </header>
      <div class="dice-board tabletop-roll-board">${rollDiceMarkup(entry)}</div>
      <div class="hint">${escapeHtml(entry.formula || '')} · total ${Number(entry.total || 0)}${entry.boundRequestId ? ' · appliqué à la demande du MJ' : ''}</div>
    </article>
  `).join('');
}


function renderSharedFreeRolls() {
  if (!els.sharedFreeRolls) return;
  const rows = Array.isArray(state.live.sync?.recentFreeRolls) ? [...state.live.sync.recentFreeRolls].reverse().slice(0, 6) : [];
  if (!rows.length) {
    els.sharedFreeRolls.innerHTML = '<div class="recent-item"><strong>Jets visibles de la table</strong><div class="hint">Les lancers libres des autres joueurs apparaîtront ici. Ils restent décoratifs tant qu’aucun binding ne les rattache à une vraie demande.</div></div>';
    return;
  }
  els.sharedFreeRolls.innerHTML = rows.map((entry) => {
    const mine = String(entry.seatId || '') && String(entry.seatId || '') === String(state.seatId || '');
    const actorName = entry.actorName ? ` · ${escapeHtml(entry.actorName)}` : '';
    return `
      <article class="recent-item tabletop-shared-free-roll-card ${mine ? 'own-seat' : ''}">
        <header class="transcript-line-header">
          <span class="chip transcript-kind-chip">Jet libre visible</span>
          <strong>${escapeHtml(entry.displayName || entry.seatId || 'Seat')}${actorName}</strong>
        </header>
        <div class="dice-board tabletop-roll-board">${rollDiceMarkup(entry)}</div>
        <div class="hint">${escapeHtml(entry.formula || '')} · total ${Number(entry.total || 0)} · visible pour la table, sans effet mécanique automatique.</div>
      </article>
    `;
  }).join('');
}

function applyDiceControlState() {
  const requests = Array.isArray(state.live.view?.view?.pendingRollRequests) ? state.live.view.view.pendingRollRequests : [];
  const dicePolicy = state.live.view?.view?.tableDicePolicy || state.live.sync?.tableDicePolicy || {};
  const consequencePending = Boolean(dicePolicy.consequencePending || requests.length);
  document.body?.classList.toggle('tabletop-consequence-dice-pending', consequencePending);
  for (const button of els.freeRollButtons?.querySelectorAll('[data-free-roll-formula]') || []) {
    button.disabled = consequencePending;
    button.title = consequencePending ? 'Jet MJ/IA en attente : utilisez le jet demandé pour éviter un lancer libre ambigu.' : '';
  }
  if (els.freeRollCustom) {
    els.freeRollCustom.disabled = consequencePending;
    els.freeRollCustom.title = consequencePending ? 'Jet MJ/IA en attente : utilisez le jet demandé pour éviter un lancer libre ambigu.' : '';
  }
  return consequencePending;
}


async function shareFrontendFreeRoll(entry) {
  const sid = currentSessionId();
  if (!sid || !state.seatId || !entry) return null;
  try {
    const payload = {
      seatId: String(state.seatId || ''),
      actorId: String(entry.actorId || currentActorId() || ''),
      formula: String(entry.formula || '1d20'),
      label: String(entry.label || entry.formula || 'free roll'),
      reason: String(entry.reason || 'free table toss'),
      rolls: Array.isArray(entry.rolls) ? entry.rolls : [],
      total: Number(entry.total || 0),
      count: Number(entry.count || (Array.isArray(entry.rolls) ? entry.rolls.length : 1) || 1),
      sides: Number(entry.sides || 6),
      modifier: Number(entry.modifier || 0),
      natural: entry.natural ?? null,
      source: String(entry.source || 'frontend_free_roll'),
    };
    const response = await getJson(`/api/play/sessions/${sid}/table/free-roll-share`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (response?.tableSync) {
      state.live.sync = response.tableSync;
      renderSharedFreeRolls();
    }
    return response;
  } catch (error) {
    console.error(error);
    return null;
  }
}

function throwFreeRoll(formula, options = {}) {
  const consequencePending = applyDiceControlState();
  if (consequencePending && String(options.source || 'frontend_free_roll') !== 'frontend_requested_roll') {
    if (els.freeRollStatus) {
      els.freeRollStatus.innerHTML = `<header><h4>Dés demandés par le MJ</h4><span class="chip consequence-chip">bloqué</span></header><div>Un jet à conséquence est en attente. Les dés libres décoratifs reprendront après la réponse ou le jet demandé.</div>`;
    }
    return null;
  }
  const entry = rollFormulaLocally(formula, { ...options, status: options.status || 'free', source: options.source || 'frontend_free_roll' });
  if (!entry) {
    if (els.freeRollStatus) {
      els.freeRollStatus.innerHTML = `<div class="recent-item" role="alert"><strong>Formule non reconnue</strong><div>Essayez une formule comme 1d20 ou 2d6+1.</div></div>`;
    }
    return null;
  }
  renderFrontendFreeRollTray();
  void shareFrontendFreeRoll(entry);
  return entry;
}

function wait(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}


function rollDiceMarkup(last) {
  const rolls = Array.isArray(last?.rolls) ? last.rolls : [];
  const sides = Number(last?.sides || 6);
  const status = String(last?.boundRequestId || last?.requestId ? 'bound' : last?.status || 'free');
  const consequence = status === 'candidate' || status === 'bound' || String(last?.source || '').includes('requested');
  if (!rolls.length) return '<div class="hint">Aucun dé n’est encore visible.</div>';
  return rolls.map((value, index) => `
    <div class="die die-d${sides} ${currentDiceSkinClass()} ${consequence ? 'die-consequence' : 'die-free'}" style="animation-delay:${index * 80}ms">
      <div class="die-face">${escapeHtml(value)}</div>
    </div>
  `).join('');
}

function phaseDescription(phase) {
  return {
    world_vote: 'La table choisit encore son univers. Rien d’autre ne doit encombrer la surface.',
    rules_vote: 'L’univers est posé. Le vote utile maintenant concerne uniquement les règles.',
    character_build: 'Préparez votre personnage pendant que l’univers et le scénario prennent forme.',
    ready_check: 'Relisez votre personnage puis confirmez votre fiche. L’hôte ouvrira la partie quand les conditions seront remplies.',
    in_play: 'La partie est en cours. Retrouvez ici les autres joueurs et discutez hors personnage.',
  }[phase] || 'Portail joueur prêt. Seules les commandes utiles à la phase courante doivent apparaître.';
}

const PARAMETER_LABELS = {
  tableStyleMode: 'Ambiance',
  simpleCharacterProfile: 'Profil d’équipe',
  partyKnowledgeMode: 'Liens du groupe',
  personalHistoryMode: 'Passés personnels',
  personalHistoryIntensity: 'Intensité des passés',
  adversityMode: 'Adversité',
  adversityIntensity: 'Intensité adversité',
  adversityScope: 'Portée adversité',
  characterAuthorshipMode: 'Création de personnage',
  characterProvisionMode: 'Origine des personnages',
  secretObjectiveMode: 'Objectifs secrets',
};

function parameterLabel(category) {
  return PARAMETER_LABELS[category] || String(category || '').replace(/([A-Z])/g, ' $1').replace(/_/g, ' ');
}

function voteOptionRows(data, category) {
  if (category === 'world') return data?.options?.worlds || [];
  if (category === 'ruleset') return data?.options?.rulesets || [];
  const params = data?.options?.parameters || {};
  return Array.isArray(params[category]) ? params[category] : [];
}

function renderLobbyChat(lobby = {}) {
  if (!els.lobbyChat) return;
  const chat = Array.isArray(lobby.chat) ? lobby.chat : [];
  els.lobbyChat.innerHTML = chat.length
    ? chat.slice(-20).map((row) => `<div class="recent-item"><strong>${escapeHtml(row.displayName || 'Table')}</strong><div>${escapeHtml(row.text || '')}</div></div>`).join('')
    : '<div class="recent-item">Le salon est ouvert. Aucun message pour l’instant.</div>';
}

function renderParameterVotes(data) {
  if (!els.parameterVotes) return;
  const lobby = data?.lobby || {};
  const governance = lobby.parameterGovernance || {};
  const categories = Array.isArray(governance.voteCategoriesAllowed) ? governance.voteCategoriesAllowed : [];
  if (!categories.length) {
    els.parameterVotes.innerHTML = '<div class="recent-item">Aucune grande catégorie supplémentaire n’a été déléguée au vote des joueurs.</div>';
    return;
  }
  els.parameterVotes.innerHTML = categories.map((category) => {
    const rows = voteOptionRows(data, category);
    const currentVote = (lobby.votes?.[category] || {})[state.seatId] || '';
    const options = rows.map((row) => `<option value="${escapeHtml(row.id || '')}" ${String(row.id || '') === String(currentVote) ? 'selected' : ''}>${escapeHtml(row.title || row.id || '')}</option>`).join('');
    return `<div class="recent-item parameter-vote-card" data-vote-category="${escapeHtml(category)}"><strong>${escapeHtml(parameterLabel(category))}</strong><label><span>Votre vote</span><select data-parameter-vote-select><option value="">— choisir —</option>${options}</select></label><button type="button" class="secondary small-button" data-parameter-vote-button>Voter</button></div>`;
  }).join('');
  els.parameterVotes.querySelectorAll('[data-parameter-vote-button]').forEach((button) => {
    button.addEventListener('click', () => {
      const card = button.closest('[data-vote-category]');
      const category = card?.dataset?.voteCategory || '';
      const optionId = card?.querySelector('[data-parameter-vote-select]')?.value || '';
      if (category && optionId) void vote(category, optionId);
    });
  });
}

function populateOptions(data) {
  const selectedActor = els.actorId.value;
  const taken = new Set((data?.lobby?.seatClaims || []).filter(row => row.seatId !== state.seatId).map(row => row.actorId));
  const available = (data?.lobby?.availableActors || []).filter(row => !taken.has(row.id));
  const selectedWorld = els.worldVote.value, selectedRules = els.rulesVote.value;
  els.actorId.innerHTML = '<option value="">M’attribuer une fiche disponible</option>';
  for (const row of available) {
    const opt = document.createElement('option');
    opt.value = row.id || '';
    opt.textContent = `${row.name || row.id} · ${[row.archetype || row.role, row.species, row.level ? `niveau ${row.level}` : ''].filter(Boolean).join(' · ')}`;
    els.actorId.appendChild(opt);
  }
  els.worldVote.innerHTML = '<option value="">Choisir un univers</option>';
  for (const row of data?.options?.worlds || []) {
    const opt = document.createElement('option');
    opt.value = row.id || '';
    opt.textContent = row.title || row.id;
    els.worldVote.appendChild(opt);
  }
  els.rulesVote.innerHTML = '<option value="">Choisir des règles</option>';
  for (const row of data?.options?.rulesets || []) {
    const opt = document.createElement('option');
    opt.value = row.id || '';
    opt.textContent = row.title || row.id;
    els.rulesVote.appendChild(opt);
  }
  if (available.some(row => row.id === selectedActor)) els.actorId.value = selectedActor;
  if ([...els.worldVote.options].some(row => row.value === selectedWorld)) els.worldVote.value = selectedWorld;
  if ([...els.rulesVote.options].some(row => row.value === selectedRules)) els.rulesVote.value = selectedRules;
}

function renderJoinedSummary(lobby) {
  const claims = lobby.seatClaims || [];
  const me = claims.find((row) => row.seatId === state.seatId) || null;
  if (!state.seatId || !me) {
    setHidden(els.joinedSummary, true);
    els.joinedSummary.innerHTML = '';
    return;
  }
  setHidden(els.joinedSummary, false);
  els.joinedSummary.innerHTML = `
    <header><h4>Connecté comme ${escapeHtml(me.displayName || me.seatId)}</h4><span class="chip">${escapeHtml(lobby.phase || 'unknown')}</span></header>
    <div>Personnage : ${escapeHtml((lobby.players || []).find(p => p.seatId === me.seatId)?.characterName || me.actorId || 'À attribuer')}</div>
    <div class="hint">Le portail reste volontairement léger. Une fois la partie lancée, la surface normale est /table ; le studio de préparation ne sert plus d’aire de jeu live pour cette session.</div>
  `;
}

function renderLobbyDetails(data) {
  const lobby = data.lobby || {};
  const selected = lobby.selected || {};
  const votes = lobby.votes || {};
  const claims = lobby.seatClaims || [];
  const bioNotes = lobby.bioNotes || {};
  els.lobbyStatus.innerHTML = `
    <div class="summary-card">
      <header><h4>${escapeHtml(data.projectName || 'Table')}</h4><span class="chip">${escapeHtml(lobby.phase || 'in_play')}</span></header>
      <div>Univers retenu: ${escapeHtml(selected.worldId || '—')}</div>
      <div>Système retenu: ${escapeHtml(selected.rulesetId || '—')}</div>
      <div>Joueurs connectés: ${claims.length} · prêts: ${Number(lobby.readySeats || 0)}</div>
    </div>
    ${(claims || []).map((row) => `<div class="recent-item"><strong>${escapeHtml(row.displayName || row.seatId)}</strong><div>${escapeHtml(row.actorId || 'personnage plus tard')}</div><div>${lobby.ready?.[row.seatId] ? 'Fiche confirmée · prêt' : row.actorId ? 'Fiche attribuée · à confirmer' : 'Aucune fiche attribuée'}</div></div>`).join('') || '<div class="recent-item">Personne n\'a encore rejoint la table.</div>'}
    <div class="recent-item">Votes univers: ${escapeHtml(JSON.stringify(votes.world || {}))}</div>
    <div class="recent-item">Votes règles: ${escapeHtml(JSON.stringify(votes.ruleset || {}))}</div>
  `;
}

function renderLiveState(data) {
  const lobby = data.lobby || {};
  const selected = lobby.selected || {};
  const claims = lobby.seatClaims || [];
  const seat = claims.find((row) => row.seatId === state.seatId) || null;
  const phase = String(lobby.phase || 'unknown');
  const nextStep = {
    world_vote: 'Votez pour un univers ou attendez le choix du gérant.',
    rules_vote: 'Votez pour les règles si besoin.',
    character_build: 'Ajoutez maintenant votre bio ou vos éléments de personnage.',
    ready_check: 'Validez votre bio puis cliquez sur prêt quand vous êtes bon.',
    in_play: 'Lisez le transcript, résolvez les jets demandés, puis écrivez votre déclaration libre.',
  }[phase] || 'Attendez la prochaine phase utile.';
  els.liveState.innerHTML = `
    <div class="summary-card">
      <header><h4>Phase courante</h4><span class="chip">${escapeHtml(phase.replace(/_/g, ' '))}</span></header>
      <div>Univers: ${escapeHtml(selected.worldId || '—')}</div>
      <div>Règles: ${escapeHtml(selected.rulesetId || '—')}</div>
      <div>Prochaine action utile: ${escapeHtml(nextStep)}</div>
    </div>
    ${seat ? `<div class="summary-card"><header><h4>Votre siège</h4><span class="chip">${escapeHtml(seat.actorId || 'no actor')}</span></header><div>Nom affiché: ${escapeHtml(seat.displayName || seat.seatId)}</div><div>${lobby.ready?.[state.seatId] ? 'Fiche confirmée · prêt' : 'Fiche à confirmer'}</div></div>` : ''}
  `;
}

function applyTablePortalState() {
  const phase = currentPhase();
  const joined = hasCurrentSeatClaim();
  const delegatedCategories = Array.isArray(state.lobby?.lobby?.parameterGovernance?.voteCategoriesAllowed) ? state.lobby.lobby.parameterGovernance.voteCategoriesAllowed : [];
  const showVotes = joined && (phase === 'world_vote' || phase === 'rules_vote' || (phase === 'character_build' && delegatedCategories.length > 0));
  const showWorldVote = showVotes && phase === 'world_vote';
  const showRulesVote = showVotes && phase === 'rules_vote';
  const showBio = joined && (phase === 'character_build' || phase === 'ready_check');
  const isLiveTable = phase === 'in_play';
  const showJoinPanel = !joined || state.ui.showJoinDetails;
  const showPlaySection = isLiveTable;

  document.body?.classList.toggle('tabletop-live', showPlaySection);
  document.body?.classList.toggle('tabletop-spectator', showPlaySection && !joined);
  if (document.body) {
    document.body.dataset.tablePhase = phase;
  }

  setHidden(els.primaryPanel, isLiveTable && joined && !state.ui.showJoinDetails);
  setHidden(els.statePanel, isLiveTable && !state.ui.showTableDetails);
  setHidden(els.joinPanel, !showJoinPanel);
  setHidden(els.voteSection, !showVotes);
  setHidden(els.bioSection, !showBio);
  setHidden(els.detailsPanel, !state.ui.showTableDetails);
  setHidden(els.worldVoteWrap, !showWorldVote);
  setHidden(els.rulesVoteWrap, !showRulesVote);
  setHidden(els.playSection, !showPlaySection);
  renderLaunchTransitionBanner();

  els.toggleJoinDetails.textContent = showJoinPanel ? 'Masquer l’accès' : (isLiveTable && !joined ? 'Rejoindre / prendre un siège' : 'Accès joueur');
  els.toggleTableDetails.textContent = state.ui.showTableDetails ? 'Masquer le salon' : 'Ouvrir le salon';
  // Une fois assis à une table en jeu, les panneaux d’accès/lobby ne doivent plus
  // concurrencer le récit. Ils restent disponibles avant la partie et pour un
  // spectateur qui doit encore prendre un siège.
  // The access and lobby controls live in the collapsed Table menu, including
  // during play so a player can recover an expired access without a dead end.
  els.toggleJoinDetails.setAttribute('aria-expanded', String(!els.primaryPanel.classList.contains('hidden')));
  els.toggleTableDetails.setAttribute('aria-expanded', String(!els.statePanel.classList.contains('hidden')));

  if (els.voteWorld) els.voteWorld.disabled = !showWorldVote;
  if (els.voteRules) els.voteRules.disabled = !showRulesVote;
  if (els.saveBio) els.saveBio.disabled = !showBio;
  if (els.markReady) els.markReady.disabled = !showBio;
  if (els.markNotReady) els.markNotReady.disabled = !showBio;
}

function renderLobby(data) {
  state.lobby = data;
  if (data.ownCharacter?.seatId) {
    state.seatId = data.ownCharacter.seatId;
    state.joined = true;
    window.localStorage.setItem('play_table_seat', state.seatId);
  }
  renderLaunchTransitionBanner();
  populateOptions(data);
  const lobby = data.lobby || {};
  const phase = String(lobby.phase || 'in_play');
  const claims = Array.isArray(lobby.seatClaims) ? lobby.seatClaims : [];
  if (state.seatId && !claims.some((row) => String(row?.seatId || '') === String(state.seatId || ''))) {
    state.seatId = '';
    state.joined = false;
    window.localStorage.removeItem('play_table_seat');
  }
  renderJoinedSummary(lobby);
  renderLiveState(data);
  renderLobbyDetails(data);
  renderLobbyChat(lobby);
  renderParameterVotes(data);
  els.phaseCallout.innerHTML = `<header><h4>${escapeHtml(phase.replace(/_/g, ' '))}</h4></header><div>${escapeHtml(phaseDescription(phase))}</div>`;
  applyTablePortalState();
  renderBiography(data);
  window.talevyrSheet?.render(data);
  scheduleLiveRefresh();
}


function isPlayerFacingTranscriptEntry(entry) {
  const source = String(entry?.source || '').trim();
  const speaker = String(entry?.speaker || '').trim();
  const type = String(entry?.type || '').trim();
  if (['Runtime', 'Rules', 'Inventory', 'Table', 'Initiative', 'Outcome'].includes(speaker)) return false;
  if (type === 'gm' && source.startsWith('npc_')) return false;
  return true;
}

function transcriptLineMeta(entry) {
  const details = entry?.details || {};
  const messageClass = String(details.messageClass || '').trim();
  const source = String(entry?.source || '').trim();
  const eventType = String(entry?.type || '').trim();
  const speaker = String(entry?.speaker || '').trim();
  const phase = String(details.phase || '').trim();
  if (source === 'opening_scene_frame' || String(details.kind || '') === 'opening_scene_frame') {
    return { kind: 'world', label: 'Ouverture MJ', css: 'world' };
  }
  if (source === 'physical_world_exposition' || source === 'social_world_exposition') {
    return { kind: 'world', label: 'Conséquence du monde', css: 'world' };
  }
  if (source === 'scene_transition_frame' || source === 'inter_scene_transition_frame') {
    return { kind: 'world', label: source === 'inter_scene_transition_frame' ? 'Passage du temps et du monde' : 'Transition de scène', css: 'world' };
  }
  if (source === 'proactive_world_beat') {
    return { kind: 'world', label: 'Initiative du monde', css: 'world' };
  }
  if (source === 'location_revisit_frame') {
    return { kind: 'world', label: 'Retour sur le lieu', css: 'world' };
  }
  if (source === 'table_broadcast' || String(details.kind || '') === 'action_broadcast') {
    return { kind: 'attempt', label: 'Tentative annoncée', css: 'attempt' };
  }
  if (source === 'intent_arbitration' || source === 'social_attempt_arbitration' || details.requestId) {
    return { kind: 'arbitration', label: 'Arbitrage MJ', css: 'arbitration' };
  }
  if (eventType === 'roll') {
    return { kind: 'roll', label: 'Jet visible', css: 'roll' };
  }
  if (speaker === 'Reaction') {
    return { kind: 'resolution', label: 'Fenêtre de réaction', css: 'resolution' };
  }
  if (speaker === 'Runtime' || speaker === 'Rules' || speaker === 'Inventory' || speaker === 'Table' || speaker === 'Initiative' || speaker === 'Outcome') {
    return { kind: 'resolution', label: 'Résolution', css: 'resolution' };
  }
  if (eventType === 'npc' || eventType === 'ai') {
    return { kind: 'world', label: 'Réponse du monde', css: 'world' };
  }
  if (phase === 'intent') {
    return { kind: 'declaration', label: 'Déclaration', css: 'declaration' };
  }
  if (messageClass === 'table_talk') {
    return { kind: 'speech', label: 'Parole de table', css: 'speech' };
  }
  if (messageClass === 'roleplay_utterance') {
    return { kind: 'speech', label: 'Parole en jeu', css: 'speech' };
  }
  if (messageClass === 'declared_intent' || eventType === 'player') {
    return { kind: 'declaration', label: 'Déclaration', css: 'declaration' };
  }
  if (eventType === 'gm') {
    return { kind: 'world', label: 'Voix MJ', css: 'world' };
  }
  return { kind: 'info', label: 'Table', css: 'info' };
}

function renderTranscript(history) {
  const rows = Array.isArray(history) ? history.filter(isPlayerFacingTranscriptEntry).slice(-100) : [];
  if (!rows.length) {
    els.transcript.innerHTML = '<div class="recent-item">Aucune ligne visible pour cette table pour le moment.</div>';
    return;
  }
  els.transcript.innerHTML = rows.map((entry) => {
    const meta = transcriptLineMeta(entry);
    const text = escapeHtml(entry?.text || '').replace(/\n/g, '<br/>');
    const speaker = escapeHtml(entry?.speaker || 'Table');
    return `
      <article class="recent-item transcript-line transcript-line-${escapeHtml(meta.css)}">
        <header class="transcript-line-header">
          <span class="chip transcript-kind-chip">${escapeHtml(meta.label)}</span>
          <strong>${speaker}</strong>

        </header>
        <div class="transcript-line-text">${text}</div>
      </article>
    `;
  }).join('');
}


function renderPendingRolls(rows) {
  const list = Array.isArray(rows) ? rows : [];
  const dicePolicy = state.live.view?.view?.tableDicePolicy || {};
  window.talevyrDice?.pending(list);
  if (!list.length) {
    els.pendingRolls.innerHTML = '<div class="recent-item">Aucun jet demandé pour le moment. Vous pouvez lancer les dés librement, sans modifier la partie.</div>';
    return;
  }
  els.pendingRolls.innerHTML = list.map((row) => {
    const buttonLabel = 'Lancer les dés';
    const candidateHint = '';
    return `
      <div class="recent-item tabletop-consequence-roll-card">
        <strong>${escapeHtml(row.label || 'roll')}</strong>
        <div>${escapeHtml(row.formula || '')}${row.reason ? ` · ${escapeHtml(row.reason)}` : ''}</div>
        <div class="hint">${row.difficulty ? `difficulté ${escapeHtml(row.difficulty)} · ` : ''}${row.stat ? `${escapeHtml(row.stat)}${row.skill ? `/${escapeHtml(row.skill)}` : ''}` : 'jet borné par le MJ/IA'}</div>
        ${dicePolicy.firstResponderWins ? '<div class="hint">Demande ouverte : si plusieurs joueurs la voient, le premier à répondre reprend les dés pour la table.</div>' : ''}
        ${candidateHint}
        <div class="button-row compact-buttons"><button type="button" class="secondary" data-roll-request-id="${escapeHtml(row.id || '')}">${buttonLabel}</button></div>
      </div>
    `;
  }).join('');
  for (const button of els.pendingRolls.querySelectorAll('[data-roll-request-id]')) {
    button.disabled = state.rollPending;
    button.addEventListener('click', () => void rollPendingRequest(button.dataset.rollRequestId || '').catch((error) => {
      setTableActionStatus('error', 'Jet non appliqué', error.message || 'Actualisez la table avant de réessayer.');
    }));
  }
}


function sceneIllustrationPromptForClipboard(hook) {
  return [
    hook?.prompt || '',
    hook?.negativePrompt ? `Negative prompt: ${hook.negativePrompt}` : '',
    hook?.stylePreset ? `Style preset: ${hook.stylePreset}` : '',
  ].filter(Boolean).join('\n\n');
}

function renderSceneIllustrationDraftHook(hook) {
  if (!els.sceneIllustrationDraft) return;
  const payload = hook || {};
  const status = String(payload.hookStatus || 'insufficient_scene_context');
  const ready = status === 'ready' && String(payload.prompt || '').trim();
  if (!ready) {
    els.sceneIllustrationDraft.innerHTML = `
      <header><h4>Brouillon visuel</h4><span class="chip">optionnel</span></header>
      <div class="tabletop-illustration-placeholder" aria-hidden="true"></div>
      <div class="hint">Aucun prompt de croquis n'est encore assez ancré. Le jeu continue sans image.</div>
    `;
    return;
  }
  const mode = String(payload.mode || 'optional_prompt_only');
  const style = String(payload.stylePreset || 'pencil_scene_draft');
  const title = String(payload.title || 'croquis de scène');
  const prompt = String(payload.prompt || '').trim();
  const providerNote = payload.providerRequired === false
    ? "Aucune API image n'est requise par cette passe : ce bloc prépare seulement le branchement."
    : 'Provider image externe requis si la génération est activée plus tard.';
  els.sceneIllustrationDraft.innerHTML = `
    <header><h4>${escapeHtml(title)}</h4><span class="chip">${escapeHtml(style.replace(/_/g, ' '))}</span></header>
    <div class="tabletop-illustration-placeholder" aria-label="Emplacement futur pour croquis généré"></div>
    <div class="hint">Mode : ${escapeHtml(mode)} · ${escapeHtml(providerNote)}</div>
    <details class="tabletop-illustration-prompt"><summary>Voir le prompt brouillon</summary><textarea readonly rows="5">${escapeHtml(sceneIllustrationPromptForClipboard(payload))}</textarea></details>
    <div class="button-row compact-buttons"><button type="button" class="secondary" id="copy-scene-illustration-prompt">Copier le prompt</button></div>
  `;
  const copyButton = document.getElementById('copy-scene-illustration-prompt');
  copyButton?.addEventListener('click', async () => {
    const text = sceneIllustrationPromptForClipboard(payload);
    try {
      await navigator.clipboard.writeText(text);
      copyButton.textContent = 'Prompt copié';
      window.setTimeout(() => { copyButton.textContent = 'Copier le prompt'; }, 1400);
    } catch (_) {
      copyButton.textContent = 'Copie indisponible';
      window.setTimeout(() => { copyButton.textContent = 'Copier le prompt'; }, 1400);
    }
  });
}

function renderSceneExposition(frame) {
  if (!els.sceneExposition) return;
  const p=frame || {}, clock=p.worldClock || {};
  const names=(p.worldPresentNpcs || []).map(r=>r.actorName || r.name || '').filter(Boolean);
  els.sceneExposition.innerHTML=`<h4>La scène</h4>
    <p><strong>${escapeHtml(p.location || 'Lieu actuel')}</strong></p>
    ${clock.dayIndex ? `<p class="hint">Jour ${Number(clock.dayIndex)} · ${String(clock.hour || 0).padStart(2,'0')}:${String(clock.minute || 0).padStart(2,'0')}</p>` : ''}
    ${names.length ? `<p>Présences : ${escapeHtml(names.join(', '))}</p>` : ''}
    ${p.recapText ? `<p>${escapeHtml(p.recapText).replace(/\n/g,'<br>')}</p>` : ''}`;
}


function renderTableResolutionTruth(viewData, syncData) {
  if (!els.resolutionTruth) return;
  const truth = viewData?.view?.tableResolutionTruth || syncData?.tableResolutionTruth || {};
  const status = String(truth.status || 'none');
  const consequence = Boolean(truth.consequenceBearing);
  const freeDice = Boolean(truth.freeDice);
  const roll = truth.roll || null;
  const label = String(truth.label || (consequence ? 'Résolution prise en compte' : 'Jet visible'));
  const summary = String(truth.summary || (status === 'none' ? "Aucune résolution n'est encore affichée." : 'Dernière vérité de table disponible.'));
  const requestId = String(truth.requestId || '');
  const actorName = String(truth.actorName || '');
  const kind = String(truth.kind || '');
  const updated = String(truth.updatedAt || syncData?.updatedAt || '');
  const total = roll && typeof roll === 'object' && roll.total !== undefined ? Number(roll.total || 0) : null;
  const formula = roll && typeof roll === 'object' ? String(roll.formula || '') : '';
  const chip = consequence ? 'conséquence' : freeDice ? 'sans conséquence' : status;
  els.resolutionTruth.classList.toggle('tabletop-resolution-consequence', consequence);
  els.resolutionTruth.classList.toggle('tabletop-resolution-free', !consequence);
  els.resolutionTruth.innerHTML = `
    <header>
      <h4>${escapeHtml(label)}</h4>
      <span class="chip ${consequence ? 'consequence-chip' : ''}">${escapeHtml(chip)}</span>
    </header>
    <div>${escapeHtml(summary)}</div>
    ${(formula || total !== null || requestId || actorName) ? `<div class="hint">${[
      actorName ? `acteur : ${actorName}` : '',
      formula ? `formule : ${formula}` : '',
      total !== null ? `total : ${total}` : '',
      requestId ? `demande : ${requestId}` : '',
      kind ? `type : ${kind}` : '',
    ].filter(Boolean).map(escapeHtml).join(' · ')}</div>` : ''}
    ${updated ? `<div class="hint">Dernière mise à jour table : ${escapeHtml(updated)}</div>` : ''}
  `;
}

function renderLastRoll(viewData) {
  const tray = viewData?.state?.diceTray || {};
  const last = tray.lastRoll || null;
  if (!last) {
    els.lastRoll.innerHTML = `
      <div class="recent-item tabletop-roll-card">
        <div class="dice-tray tabletop-dice-emphasis">
          <div class="dice-tray-head">
            <span>Plateau de dés</span>
            <span>En attente du prochain jet public</span>
          </div>
          <div class="dice-board"><div class="hint">Aucun jet public pour le moment.</div></div>
        </div>
      </div>
    `;
    return;
  }
  const diceMarkup = rollDiceMarkup(last);
  els.lastRoll.innerHTML = `
    <div class="recent-item tabletop-roll-card">
      <div class="dice-tray tabletop-dice-emphasis">
        <div class="dice-tray-head">
          <span>${escapeHtml(last.label || 'table roll')}</span>
          <span>${escapeHtml(last.formula || '')} · total ${Number(last.total || 0)}</span>
        </div>
        <div class="dice-board tabletop-roll-board">${diceMarkup}</div>
      </div>
      <div class="tabletop-roll-meta">
        <strong>Référence publique</strong>
        <div>${escapeHtml((last.rolls || []).join(', '))}${last.reason ? ` · ${escapeHtml(last.reason)}` : ''}</div>
        <div class="hint">Le jet public visible et son animation restent le repère de table pour cette résolution.</div>
      </div>
    </div>
  `;
}




function resetLiveTurnStreamForTask(taskId = '') {
  const active = state.live.turnStreamActive || {};
  if (String(active.taskId || '') !== String(taskId || '')) {
    state.live.turnStreamActive = {
      taskId: String(taskId || ''),
      speaker: '',
      role: '',
      text: '',
      status: 'idle',
      startedAt: Date.now(),
    };
  }
  return state.live.turnStreamActive;
}

function renderLiveTurnStream() {
  if (!els.liveTurnStream) return;
  const active = state.live.turnStreamActive || {};
  const text = String(active.text || '').trim();
  const status = String(active.status || 'idle');
  const shouldShow = status === 'streaming' || Boolean(text && status !== 'idle');
  setHidden(els.liveTurnStream, !shouldShow);
  if (!shouldShow) {
    els.liveTurnStream.innerHTML = '';
    return;
  }
  const speaker = String(active.speaker || (active.role === 'gm_presenter' ? 'MJ' : active.role === 'npc_director' ? 'PNJ' : active.role === 'companion_director' ? 'PJ IA' : 'Table'));
  const label = status === 'streaming' ? 'écrit maintenant' : status === 'done' ? 'réponse reçue' : 'flux interrompu';
  els.liveTurnStream.innerHTML = `
    <header>
      <h4><span class="streaming-dot"></span>${escapeHtml(speaker)} ${escapeHtml(label)}</h4>
      <span class="chip">live</span>
    </header>
    <div class="tabletop-live-turn-stream-body">${escapeHtml(text || '…').replace(/\n/g, '<br/>')}</div>
    <div class="hint">Texte provisoire reçu du provider pendant le tour. Une fois validé, il rejoint le Récit de table.</div>
  `;
}

function applyTurnStreamEvent(row = {}) {
  if (!row || typeof row !== 'object') return;
  const seq = Number(row.seq || 0);
  if (seq) state.live.turnStreamSeq = Math.max(Number(state.live.turnStreamSeq || 0), seq);
  const kind = String(row.kind || '');
  const taskId = String(row.taskId || 'turn');
  const active = resetLiveTurnStreamForTask(taskId);
  active.role = String(row.role || active.role || '');
  active.speaker = String(row.speaker || active.speaker || '');
  if (kind === 'turn_stream_start') {
    active.status = 'streaming';
    active.text = '';
    active.startedAt = Date.now();
  } else if (kind === 'turn_token') {
    active.status = 'streaming';
    active.text = `${String(active.text || '')}${String(row.text || '')}`;
  } else if (kind === 'turn_stream_done' || kind === 'turn_sync_done' || kind === 'turn_partial_committed') {
    active.status = 'done';
    if (kind !== 'turn_partial_committed') {
      window.setTimeout(() => {
        const current = state.live.turnStreamActive || {};
        if (String(current.taskId || '') === taskId && String(current.status || '') === 'done') {
          state.live.turnStreamActive = { taskId: '', speaker: '', role: '', text: '', status: 'idle' };
          renderLiveTurnStream();
        }
      }, 1800);
    }
  } else if (kind === 'turn_stream_error' || kind === 'turn_sync_error') {
    active.status = 'error';
    if (!active.text) active.text = String(row.detail || 'Le flux provider a échoué ; la table va afficher le résultat ou le dépannage disponible.');
  }
  state.live.turnStreamRows = [...(state.live.turnStreamRows || []), row].slice(-80);
  renderLiveTurnStream();
}

async function consumeTableAuthorizedStream(url, capability, signal, onEvent) {
  const response = await fetch(url, { headers: { Accept: 'text/event-stream', 'X-Table-Capability': capability }, cache: 'no-store', signal });
  if (!response.ok) throw new Error(`Flux indisponible (HTTP ${response.status}).`);
  if (!response.body) throw new Error('Flux indisponible dans ce navigateur.');
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let boundary;
    while ((boundary = buffer.search(/\r?\n\r?\n/)) >= 0) {
      const frame = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary).replace(/^\r?\n\r?\n/, '');
      let eventName = 'message';
      const data = [];
      for (const line of frame.split(/\r?\n/)) {
        if (line.startsWith('event:')) eventName = line.slice(6).trim();
        else if (line.startsWith('data:')) data.push(line.slice(5).replace(/^ /, ''));
      }
      if (data.length) onEvent(eventName, data.join('\n'));
    }
  }
}

function startTurnStream() {
  const sid = currentSessionId();
  if (!sid || state.live.turnStreamSource) return;
  if (!state.capabilityToken) state.capabilityToken = window.localStorage.getItem(tableCapabilityStorageKey(sid)) || '';
  if (!state.capabilityToken) return;
  const url = `/api/play/sessions/${encodeURIComponent(sid)}/turn/stream?since=${encodeURIComponent(Number(state.live.turnStreamSeq || 0))}`;
  const controller = new AbortController();
  state.live.turnStreamSource = { close: () => controller.abort() };
  void consumeTableAuthorizedStream(url, state.capabilityToken, controller.signal, (name, raw) => {
    if (name !== 'turn') return;
    try { applyTurnStreamEvent(JSON.parse(raw || '{}')); }
    catch (error) { console.warn('Cannot parse turn stream event', error); }
  }).catch((error) => {
    if (!controller.signal.aborted) console.warn('table turn stream unavailable', error);
    try { state.live.turnStreamSource?.close(); } catch (_) {}
    state.live.turnStreamSource = null;
    if (!controller.signal.aborted) window.setTimeout(() => startTurnStream(), 1800);
  });
}

function stopTurnStream() {
  if (state.live.turnStreamSource) {
    try { state.live.turnStreamSource.close(); } catch (_) {}
  }
  state.live.turnStreamSource = null;
}

function narrativeEntryLabel(entry) {
  const type = String(entry?.type || '').trim();
  const speaker = String(entry?.speaker || '').trim();
  const details = entry?.details || {};
  const messageClass = String(details.messageClass || '').trim();
  if (type === 'gm') return 'MJ';
  if (type === 'npc') return 'PNJ';
  if (type === 'ai') return 'PJ IA';
  if (type === 'player') return messageClass === 'roleplay_utterance' ? 'PJ' : 'Action';
  if (type === 'roll') return 'Dés';
  return speaker || 'Table';
}

function renderNarrativeFeed(viewData, syncData) {
  if (!els.narrativeFeed) return;
  const feed = viewData?.view?.tableNarrative?.feed || syncData?.tableNarrative?.feed || [];
  const rows = Array.isArray(feed) && feed.length
    ? feed
    : (Array.isArray(viewData?.state?.history) ? viewData.state.history : []).filter((entry) => ['gm', 'npc', 'ai', 'player'].includes(String(entry?.type || ''))).slice(-100);
  if (!rows.length) {
    els.narrativeFeed.innerHTML = '<div class="tabletop-narrative-empty">Le récit apparaîtra ici dès que le MJ pose la première scène.</div>';
    return;
  }
  let markup = rows.slice(-100).map((entry, index) => {
    const label = String(entry.label || narrativeEntryLabel(entry));
    const rawSpeaker = String(entry.speaker || entry.actorName || '');
    const speaker = ['MJ','GM',label].includes(rawSpeaker) ? '' : rawSpeaker;
    const text = escapeHtml(entry.text || '').replace(/\n/g, '<br/>');
    const kind = String(entry.kind || entry.type || '').replace(/_/g, '-');
    const latest = index === rows.slice(-100).length - 1 ? ' latest' : '';
    return `<article class="tabletop-narrative-line narrative-${escapeHtml(kind)}${latest}" style="--speaker-hue:${[...speaker].reduce((h,c)=>(h*31+c.charCodeAt(0))%360,0)}">
      <header><span>${escapeHtml(label)}</span><strong>${escapeHtml(speaker)}</strong></header>
      <div>${text}</div>
    </article>`;
  }).join('');
  const continuity = viewData?.view?.worldContinuity || {};
  const locations = tableLocationPresentation(viewData);
  const lastTransition = { publicText: locations.passageText };
  if (locations.passageRecorded) {
    const persistent = Array.isArray(continuity.currentLocation?.publicElements)
      ? continuity.currentLocation.publicElements.filter((row) => row?.persistence === 'persistent' && row?.summary)
      : [];
    const retained = persistent.length
      ? `<div><strong>Éléments persistants</strong><ul>${persistent.slice(0, 4).map((row) => `<li>${escapeHtml(row.summary)}</li>`).join('')}</ul></div>`
      : '';
    markup += `<aside class="tabletop-continuity-summary"><strong>Dernier passage inter-scène</strong><p class="tabletop-continuity-location">Lieu du dernier passage inter-scène : ${escapeHtml(locations.transitionLocation || 'Lieu inconnu')}</p><p>${escapeHtml(lastTransition.publicText)}</p>${retained}</aside>`;
  }
  if (!locations.passageRecorded) {
    markup += '<aside class="tabletop-continuity-summary"><strong>Dernier passage inter-scène</strong><p>Lieu du dernier passage inter-scène : Aucun passage enregistré</p></aside>';
  }
  if (els.narrativeFeed.dataset.rendered === markup) return;
  const scroll = document.getElementById('table-story-scroll');
  const firstRender = !els.narrativeFeed.dataset.rendered;
  const followLatest = firstRender || !scroll || scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 80;
  els.narrativeFeed.innerHTML = markup;
  els.narrativeFeed.dataset.rendered = markup;
  window.requestAnimationFrame(() => {
    if (firstRender && scroll) {
      const latest = els.narrativeFeed.lastElementChild;
      if (latest) scroll.scrollTop += latest.getBoundingClientRect().top - scroll.getBoundingClientRect().top - 24;
    } else if (followLatest && scroll) scroll.scrollTop = scroll.scrollHeight;
    const notice = document.getElementById('table-new-message');
    if (notice) notice.hidden = followLatest;
  });
}


function renderTurnLoop(viewData, syncData) {
  if (!els.turnLoop) return;
  const loop = viewData?.view?.turnLoop || syncData?.turnLoop || {};
  renderClarificationLoop(viewData, syncData, loop);
  const clarificationPending = viewData?.view?.clarification?.pending || loop?.clarification?.pending || syncData?.clarification?.pending || null;
  const order = Array.isArray(loop.turnOrder) ? loop.turnOrder : [];
  const freeScene = loop.sceneFlowMode === 'free';
  const activeName = freeScene ? 'Parole partagée' : loop.activeActorName || loop.activeDisplayName || loop.activeActorId || 'Table';
  const viewer = loop.viewerPendingRollCount ? 'Jet demandé' : freeScene ? 'Vous pouvez intervenir' : loop.viewerIsActive ? 'À vous' : loop.viewerCanReact ? 'Réaction possible' : 'En attente';
  els.turnLoop.innerHTML = `
    <header><div><span class="eyebrow">${freeScene ? 'Scène libre' : `Tour ${Number(loop.round || 1)}`}</span><h3>${escapeHtml(activeName)}</h3></div><span class="chip ${loop.viewerIsActive ? 'turn-now' : ''}">${escapeHtml(viewer)}</span></header>
    <div class="turn-order-strip" aria-label="Ordre de jeu">
      ${order.map((row) => `<span class="turn-order-pill ${row.isActive ? 'active' : ''} ${row.canReact ? 'react' : ''}">${escapeHtml(row.name || row.actorId || '?')}</span>`).join('') || '<span class="hint">Tour libre</span>'}
    </div>
  `;
  if (els.advanceAiTurn) {
    els.advanceAiTurn.disabled = !Boolean(loop.canAdvanceAiNow);
    els.advanceAiTurn.title = loop.canAdvanceAiNow ? 'Relance le prochain acteur automatisé.' : 'Disponible uniquement si un acteur automatisé tient la main.';
  }
  if (els.continueConversation) {
    const canContinue = Boolean(loop.sceneStatus === 'active' && !loop.pendingRollCount && !clarificationPending);
    els.continueConversation.disabled = !canContinue;
    els.continueConversation.textContent = 'Relancer la réponse du monde';
  }
  if (els.skipTurn) els.skipTurn.disabled = !Boolean(loop.canSkipViewerTurn);
  if (els.skipReaction) els.skipReaction.disabled = !Boolean(loop.canSkipViewerReaction);
}

function renderClarificationLoop(viewData, syncData, loop = {}) {
  if (!els.clarificationLoop) return;
  const clarification = viewData?.view?.clarification || loop?.clarification || syncData?.clarification || {};
  const pending = clarification?.pending || null;
  if (!pending) {
    els.clarificationLoop.classList.add('hidden');
    els.clarificationLoop.innerHTML = '';
    if (els.voteSkipClarification) els.voteSkipClarification.classList.add('hidden');
    return;
  }
  els.clarificationLoop.classList.remove('hidden');
  els.clarificationLoop.innerHTML = `
    <header><h4>Clarification demandée</h4><span class="chip">essai ${Number(pending.attemptCount || 0)}/${Number(pending.maxAttempts || 0)}</span></header>
    <div><strong>${escapeHtml(pending.recipientName || 'MJ/PJ IA')} :</strong> ${escapeHtml(pending.question || 'Peux-tu répéter plus clairement ?')}</div>
    <div class="hint">Aucune conséquence, aucun jet et aucune dépense d’action ne sont appliqués avant compréhension. ${Number(pending.attemptsRemaining || 0)} essai(s) restant(s).</div>
    <div class="hint">Vote pour passer : ${Number(pending.skipVotesCast || 0)}/${Number(pending.skipVotesRequired || 1)}.</div>
  `;
  if (els.voteSkipClarification) {
    const canVote = Boolean(pending.viewerCanVote && !pending.viewerHasVoted);
    els.voteSkipClarification.classList.toggle('hidden', !pending.viewerCanVote);
    els.voteSkipClarification.disabled = !canVote;
    els.voteSkipClarification.textContent = pending.viewerHasVoted ? 'Vote enregistré' : 'Voter pour passer ce tour';
  }
}

async function advanceAiTurn() {
  const sid = currentSessionId();
  if (!sid) return;
  startTurnStream();
  await getJson(`/api/play/sessions/${sid}/advance-ai`, {
    method: 'POST',
    body: JSON.stringify({ steps: 1 }),
    activityTarget: 'table',
    activityLabel: 'La boucle IA/PNJ avance…',
  });
  await refreshLiveMirror({ silent: true });
}

async function continueConversation() {
  const sid = currentSessionId();
  const actorId = currentActorId();
  if (!sid) return;
  startTurnStream();
  await getJson(`/api/play/sessions/${sid}/conversation/continue`, {
    method: 'POST',
    body: JSON.stringify({ actorId, reason: 'La table demande une réponse ou un rebond de scène.' }),
    activityTarget: 'table',
    activityLabel: 'Le MJ/PNJ répond…',
  });
  await refreshLiveMirror({ silent: true });
}

async function skipTurn() {
  const sid = currentSessionId();
  const actorId = currentActorId();
  if (!sid || !actorId) return;
  await getJson(`/api/play/sessions/${sid}/turn/skip`, {
    method: 'POST',
    body: JSON.stringify({ actorId, reason: 'passe son tour et garde sa position.' }),
    activityTarget: 'table',
    activityLabel: 'Tour passé…',
  });
  await refreshLiveMirror({ silent: true });
}

async function skipReaction() {
  const sid = currentSessionId();
  const actorId = currentActorId();
  if (!sid || !actorId) return;
  await getJson(`/api/play/sessions/${sid}/reaction`, {
    method: 'POST',
    body: JSON.stringify({ actorId, skip: true }),
    activityTarget: 'table',
    activityLabel: 'Réaction passée…',
  });
  await refreshLiveMirror({ silent: true });
}

async function voteSkipClarification() {
  const sid = currentSessionId();
  const voterActorId = currentActorId();
  if (!sid || !voterActorId) return;
  await getJson(`/api/play/sessions/${sid}/clarification/vote-skip`, {
    method: 'POST',
    body: JSON.stringify({ voterActorId, seatId: state.seatId }),
    activityTarget: 'table',
    activityLabel: 'Vote de clarification…',
  });
  await refreshLiveMirror({ silent: true });
}

function materialObjectiveStatus(viewData) {
  const scene = viewData?.state?.scene || {};
  return scene.status === 'resolved' && scene.completionReason === 'validated_material_effect' ? 'Objectif accompli : effet matériel vérifié' : '';
}

function renderLiveMirror(viewData, syncData) {
  state.live.view = viewData;
  state.live.sync = syncData;
  if (!isInPlayPortal()) {
    setHidden(els.playSection, true);
    return;
  }
  setHidden(els.playSection, false);
  const actorId = currentActorId();
  const sync = syncData || {};
  const view = viewData?.view || {};
  document.body.dataset.sceneMode = view.sceneFlowMode || sync.sceneFlowMode || 'free';
  const meta = viewData?.state?.meta || {};
  const campaignName = String(meta.campaignName || viewData?.projectName || 'La table').replace(/^JDR Demo\s*[—-]\s*/i, '');
  if (els.campaignTitle) els.campaignTitle.textContent = campaignName || 'La table';
  if (!state.ui.themeExplicit) applyTableTheme(suggestedTableTheme(viewData));

  const continuity = view.worldContinuity || {};
  const currentScene = continuity.currentScene || viewData?.state?.scene || {};
  const clock = continuity.clock || {};
  const loop = view.turnLoop || sync.turnLoop || {};
  const locations = tableLocationPresentation(viewData);
  const location = locations.playerLocation;
  const clockLabel = String(clock.label || (clock.dayIndex ? `Jour ${clock.dayIndex} · ${String(clock.hour || 0).padStart(2, '0')}:${String(clock.minute || 0).padStart(2, '0')}` : '') || 'Temps suspendu').replace(/^Day\b/, 'Jour');
  const strict = document.body.dataset.sceneMode === 'round_strict';
  const status = loop.viewerPendingRollCount ? 'Un jet vous attend' : loop.viewerCanReact ? 'Vous pouvez réagir' : !strict ? 'Parole ouverte' : loop.viewerIsActive ? 'À vous de jouer' : `Main à ${loop.activeDisplayName || loop.activeActorName || 'la table'}`;
  const objectiveStatus = materialObjectiveStatus(viewData);
  els.liveMirrorSummary.innerHTML = `<span class="tabletop-scene-location">Lieu de la scène : ${escapeHtml(locations.sceneLocation || 'Lieu inconnu')}</span><span>${escapeHtml(clockLabel)}</span><span>Scène ${Number(currentScene.sequence || 1)}${strict ? ` · round ${Number(loop.round || 1)}` : ''}</span><b>${escapeHtml(status)}</b>${objectiveStatus ? `<span>${escapeHtml(objectiveStatus)}</span>` : ''}`;

  const liveHint = actorId
    ? 'Décrivez librement ce que votre personnage dit, observe ou tente.'
    : 'Ce siège n’a pas encore de personnage lié : vous pouvez regarder, mais pas agir.';
  els.playerHint.textContent = liveHint;
  renderTableRuntimeActivity();
  renderNarrativeFeed(viewData, syncData);
  renderTurnLoop(viewData, syncData);
  renderPlayerDock(viewData);
  renderSceneExposition(view.tableExposition || sync.tableExposition || null);
  renderTranscript(viewData?.state?.history || []);
  renderPendingRolls(view.pendingRollRequests || []);
  renderLastRoll(viewData);
  renderTableResolutionTruth(viewData, syncData);
  applyDiceControlState();
  renderFrontendFreeRollTray();
  renderSharedFreeRolls();
  renderDeclarationAidOptions();

  const pendingCount = Array.isArray(view.pendingRollRequests) ? view.pendingRollRequests.length : 0;
  window.dispatchEvent(new CustomEvent('talevyr:context', { detail: {
    sessionId: currentSessionId(), actorId, pendingRollCount: pendingCount, location,
  } }));
  const clarificationPending = view.clarification?.pending || loop.clarification?.pending || null;
  const canDeclare = Boolean(actorId);
  els.declarationInput.disabled = !canDeclare;
  els.sendDeclaration.disabled = state.declarationPending || !canDeclare || !String(els.declarationInput.value || '').trim();
  els.sendDeclaration.textContent = clarificationPending?.viewerCanRepeat ? (String(clarificationPending.recipientType || '').includes('ai') ? 'Répéter au destinataire IA' : 'Répéter clairement') : 'Envoyer à la table';
  if (clarificationPending?.viewerCanRepeat) {
    els.playerHint.textContent = `${clarificationPending.recipientName || 'Le destinataire'} n’a pas compris : ${clarificationPending.question || 'précisez votre intention'}`;
    els.declarationInput.placeholder = 'Reformulez la même intention en nommant clairement ce que vous faites ou désignez.';
  } else if (clarificationPending) {
    els.playerHint.textContent = `${clarificationPending.sourceActorName || 'Le joueur courant'} doit reformuler avant que la scène continue.`;
  } else if (pendingCount && canDeclare) {
    els.playerHint.textContent = `${pendingCount} jet${pendingCount > 1 ? 's' : ''} demandé${pendingCount > 1 ? 's' : ''} pour votre personnage. Utilisez le plateau de dés.`;
  } else if (!canDeclare) {
    els.declarationInput.placeholder = 'Prenez d’abord un personnage pour participer.';
  } else {
    els.declarationInput.placeholder = 'Décrivez librement ce que votre personnage dit, observe ou tente.';
  }
}

async function refreshLiveMirror(options = {}) {
  const silent = Boolean(options.silent);
  if (!isInPlayPortal() || state.live.refreshing) return;
  const sid = currentSessionId();
  if (!sid) return;
  if (!state.capabilityToken) {
    if (state.live.view) invalidateTableProjection();
    window.dispatchEvent(new CustomEvent('talevyr:connection', { detail: { connected: false, joinRequired: true } }));
    return;
  }
  const identity = tableProjectionIdentity();
  if (state.live.projectionIdentity !== identity) {
    invalidateTableProjection();
    state.live.projectionIdentity = identity;
  }
  state.live.refreshing = true;
  const actorId = currentActorId();
  const query = new URLSearchParams();
  if (actorId) query.set('actorId', actorId);
  if (state.seatId) query.set('seatId', state.seatId);
  try {
    const [viewData, syncData] = await Promise.all([
      getJson(`/api/play/sessions/${sid}/view?${query.toString()}`, { activityTarget: silent ? '' : 'table', activityLabel: 'Actualisation de la table…' }),
      getJson(`/api/play/sessions/${sid}/sync`, { activityTarget: '' }),
    ]);
    if (tableProjectionIdentity() !== identity) return;
    const stream = viewData?.view?.turnStream || syncData?.turnStream || {};
    if (stream && Number(stream.seq || 0) > Number(state.live.turnStreamSeq || 0)) {
      for (const row of (Array.isArray(stream.events) ? stream.events : []).filter((ev) => Number(ev?.seq || 0) > Number(state.live.turnStreamSeq || 0))) applyTurnStreamEvent(row);
    }
    renderLiveMirror(viewData, syncData);
    window.dispatchEvent(new CustomEvent('talevyr:connection', { detail: { connected: true } }));
  } catch (error) {
    window.dispatchEvent(new CustomEvent('talevyr:connection', { detail: { connected: false } }));
    if (!silent) {
      els.joinStatus.innerHTML = `<div class="recent-item"><strong>Erreur live</strong><div>${escapeHtml(error.message || String(error))}</div></div>`;
    }
    console.error(error);
  } finally {
    state.live.refreshing = false;
    if (tableProjectionIdentity() !== identity) void refreshLiveMirror({ silent: true });
  }
}

function scheduleLiveRefresh() {
  if (state.live.pollHandle) {
    window.clearInterval(state.live.pollHandle);
    state.live.pollHandle = null;
  }
  if (!isInPlayPortal()) stopTurnStream();
  else startTurnStream();
  state.live.pollHandle = window.setInterval(() => {
    if (isInPlayPortal()) void refreshLiveMirror({ silent: true });
    else void refreshLobby().catch(console.error);
  }, 3000);
}

async function refreshLobby() {
  const sid = currentSessionId();
  if (!sid) return;
  const data = await getJson(`/api/play/sessions/${sid}/lobby`);
  window.dispatchEvent(new CustomEvent('talevyr:connection', { detail: { connected: true } }));
  state.sessionId = sid;
  renderLobby(data);
  if (isInPlayPortal()) {
    startTurnStream();
    await refreshLiveMirror({ silent: true });
  }
  const params = new URLSearchParams(window.location.search);
  params.set('session', sid);
  history.replaceState({}, '', `${window.location.pathname}?${params.toString()}`);
  window.localStorage.setItem('play_table_session', sid);
}

async function joinTable(event) {
  event?.preventDefault?.();
  const sid = currentSessionId();
  if (!sid) return;
  if (!String(els.seatName.value || '').trim()) {
    els.seatName.value = `Joueur ${Math.floor(100 + Math.random() * 900)}`;
  }
  const data = await getJson(`/api/play/sessions/${sid}/lobby/join`, {
    method: 'POST',
    body: JSON.stringify({
      seatName: els.seatName.value || 'Seat',
      password: els.joinCode.value || '',
      actorId: els.actorId.value || '',
      bio: els.bio.value || '',
    }),
  });
  state.sessionId = sid;
  state.seatId = data.joinedSeatId || state.seatId;
  state.joined = true;
  absorbAuthority(data);
  window.localStorage.setItem('play_table_session', sid);
  if (state.seatId) {
    window.localStorage.setItem('play_table_seat', state.seatId);
    const params = new URLSearchParams(window.location.search);
    params.set('session', sid);
    params.set('seatId', state.seatId);
    params.delete('joinCode');
    params.delete('code');
    history.replaceState({}, '', `${window.location.pathname}?${params.toString()}`);
  }
  state.ui.showJoinDetails = false;
  els.joinStatus.innerHTML = `<div class="recent-item"><strong>Connecté</strong><div>Seat: ${escapeHtml(state.seatId || 'unknown')}</div><div class="hint">Ce client joueur peut maintenant rester sur /table ; le cockpit n'est pas nécessaire pour jouer.</div></div>`;
  renderLobby(data);
  if (isInPlayPortal()) {
    await refreshLiveMirror({ silent: true });
  }
}

async function vote(category, optionOverride = '') {
  if (!state.sessionId || !state.seatId) return;
  const optionId = optionOverride || (category === 'world' ? els.worldVote.value : category === 'ruleset' ? els.rulesVote.value : '');
  if (!optionId) return;
  const data = await getJson(`/api/play/sessions/${state.sessionId}/lobby/vote`, {
    method: 'POST',
    body: JSON.stringify({ seatId: state.seatId, category, optionId }),
  });
  renderLobby(data);
}

async function sendLobbyChat() {
  if (!state.sessionId) return;
  const text = String(els.lobbyChatInput?.value || '').trim();
  if (!text) return;
  const displayName = String(els.seatName?.value || '').trim() || 'Joueur';
  const data = await getJson(`/api/play/sessions/${state.sessionId}/lobby/chat`, {
    method: 'POST',
    body: JSON.stringify({ seatId: state.seatId || '', displayName, text }),
  });
  if (els.lobbyChatInput) els.lobbyChatInput.value = '';
  renderLobby(data);
}

const biographyEditor = { key: '', saved: '', dirty: false, busy: false, character: null, proposals: [] };

function bioStatus(message, error = false) {
  const status = document.getElementById('table-bio-status');
  if (status) { status.textContent = message; status.classList.toggle('bio-error', error); }
}

function renderBiography(data) {
  const own = data.ownCharacter;
  if (data.characterIssue) {
    biographyEditor.character = null;
    bioStatus(data.characterIssue + ' Ouvrez « Accès joueur » pour rejoindre avec une fiche disponible.', true);
  }
  const key = `${currentSessionId()}:${state.seatId}`;
  if (own && own.seatId === state.seatId) {
    if (biographyEditor.key !== key) {
      Object.assign(biographyEditor, { key, saved: '', dirty: false, proposals: [] });
      document.getElementById('table-bio-proposals').replaceChildren();
    }
    biographyEditor.character = own;
    biographyEditor.saved = own.biography || '';
    if (!biographyEditor.dirty) els.bioEdit.value = biographyEditor.saved;
    els.bioEdit.maxLength = own.maxChars || 4000;
    els.bioEdit.readOnly = !own.editable;
    document.getElementById('table-character-name').textContent = own.name || 'Votre personnage';
    document.getElementById('table-character-kind').textContent = own.archetype || '';
    if (!biographyEditor.dirty && !biographyEditor.busy) bioStatus(own.ready ? 'Fiche confirmée. Vous êtes prêt ; l’hôte peut ouvrir quand la préparation est terminée.' : own.editable ? 'Relisez cette bio, personnalisez-la ou demandez des propositions à l’IA.' : 'Fiche imposée par l’hôte. Relisez-la puis confirmez que vous êtes prêt.');
  }
  updateBiographyControls();
}

function updateBiographyControls() {
  const character = biographyEditor.character;
  const available = hasCurrentSeatClaim() && ['character_build', 'ready_check'].includes(currentPhase());
  const busy = biographyEditor.busy;
  els.saveBio.disabled = !available || busy || !character?.editable;
  els.markReady.disabled = !available || busy || !character || Boolean(window.talevyrSheet?.pending()) || (character.ready && !biographyEditor.dirty);
  els.markNotReady.disabled = !available || busy || !character?.ready;
  document.getElementById('generate-bio').disabled = !available || busy || !character?.aiAvailable;
  document.getElementById('generate-bio').textContent = busy ? 'Patientez…' : 'Proposer des bios avec l’IA';
  document.getElementById('bio-ai-controls').hidden = character ? !character.editable : false;
}

function markBiographyDirty() {
  biographyEditor.dirty = els.bioEdit.value !== biographyEditor.saved;
  bioStatus(biographyEditor.dirty ? 'Modifications non enregistrées. « Enregistrer et confirmer » sauvegardera votre texte.' : 'Vous avez retrouvé la bio enregistrée.');
  const character = biographyEditor.character;
  if (character?.ready && biographyEditor.dirty) {
    character.ready = false;
    // The host must stop seeing a ready sheet while the player revises it.
    void getJson(`/api/play/sessions/${state.sessionId}/lobby/ready`, {
      method: 'POST', body: JSON.stringify({ seatId: state.seatId, ready: false }),
    }).then(data => renderLobby(data)).catch(error => bioStatus(`La confirmation n’a pas pu être retirée : ${error.message}`, true));
  }
  updateBiographyControls();
}

async function persistBiography() {
  const submitted = els.bioEdit.value;
  const data = await getJson(`/api/play/sessions/${state.sessionId}/lobby/bio`, {
    method: 'POST', body: JSON.stringify({ seatId: state.seatId, bio: submitted }),
  });
  biographyEditor.saved = submitted.trim();
  biographyEditor.dirty = els.bioEdit.value !== submitted;
  renderLobby(data);
  return !biographyEditor.dirty;
}

async function saveBio() {
  if (!state.sessionId || !state.seatId || biographyEditor.busy) return;
  biographyEditor.busy = true; updateBiographyControls();
  try {
    const saved = await persistBiography();
    bioStatus(saved ? 'Bio enregistrée. Confirmez maintenant votre fiche.' : 'Bio enregistrée ; vos dernières modifications restent à sauvegarder.');
  } catch (error) { bioStatus(`Enregistrement impossible : ${error.message}`, true); }
  finally { biographyEditor.busy = false; updateBiographyControls(); }
}

async function setReady(ready) {
  if(ready && window.talevyrSheet?.pending()){bioStatus('Appliquez les modifications de la fiche avant de confirmer.',true);return;}
  if (!state.sessionId || !state.seatId || biographyEditor.busy) return;
  biographyEditor.busy = true; updateBiographyControls();
  try {
    if (ready && biographyEditor.dirty && !(await persistBiography())) {
      bioStatus('Vous avez continué à écrire : enregistrez vos dernières modifications avant de confirmer.');
      return;
    }
    const data = await getJson(`/api/play/sessions/${state.sessionId}/lobby/ready`, {
      method: 'POST', body: JSON.stringify({ seatId: state.seatId, ready }),
    });
    renderLobby(data);
    bioStatus(ready ? 'Fiche enregistrée et confirmée. Vous êtes prêt ! L’hôte ouvre la table.' : 'Confirmation retirée. Vous pouvez modifier votre personnage.');
  } catch (error) { bioStatus(`Confirmation impossible : ${error.message}`, true); }
  finally { biographyEditor.busy = false; updateBiographyControls(); }
}

async function generateBiographies() {
  if (!state.sessionId || !state.seatId || biographyEditor.busy) return;
  biographyEditor.busy = true; updateBiographyControls();
  bioStatus('L’IA prépare vos propositions. Votre bio actuelle est conservée.');
  try {
    const result = await getJson(`/api/play/sessions/${state.sessionId}/lobby/bio/propose`, {
      method: 'POST', body: JSON.stringify({ seatId: state.seatId, inspiration: document.getElementById('bio-inspiration').value }),
    });
    biographyEditor.proposals = result.proposals || [];
    document.getElementById('table-bio-proposals').innerHTML = biographyEditor.proposals.map((proposal, i) => `<article class="bio-proposal"><h4>${escapeHtml(proposal.title)}</h4><p>${escapeHtml(proposal.bio)}</p><button type="button" class="secondary" data-bio-proposal="${i}">Utiliser cette bio</button></article>`).join('');
    bioStatus(`Propositions créées avec ${result.model}. Choisissez une bio, puis adaptez-la avant de confirmer.`);
  } catch (error) { bioStatus(`Propositions indisponibles : ${error.message}`, true); }
  finally { biographyEditor.busy = false; updateBiographyControls(); }
}

async function submitDeclaration() {
  const sid = currentSessionId();
  const actorId = currentActorId();
  const text = String(els.declarationInput.value || '').trim();
  if (!sid || !actorId || !text || state.declarationPending) return;
  state.declarationPending = true;
  els.sendDeclaration.setAttribute('aria-busy', 'true');
  const assisted = Boolean(state.ui.assistedDeclaration);
  const selectedMode = String(els.expressionClass?.value || 'auto');
  const addressedToActorId = assisted ? String(els.addressedActor?.value || '') : '';
  const mechanicalTargetId = assisted ? String(els.mechanicalTarget?.value || '') : '';
  const expressionClass = assisted && selectedMode !== 'auto' ? selectedMode : inferDeclarationExpressionClass(text, addressedToActorId, mechanicalTargetId);
  const payload = { actorId, text, expressionClass, addressedToActorId, targetActorId: expressionClass === 'declared_intent' ? mechanicalTargetId : '' };
  startTurnStream();
  els.sendDeclaration.disabled = true;
  setTableActionStatus('pending', 'Déclaration envoyée', 'Le monde répond. Votre texte reste ici tant que la table ne l’a pas accepté.');
  try {
    const submitted = await getJson(`/api/play/sessions/${sid}/action`, {
      method: 'POST',
      body: JSON.stringify(payload),
      activityTarget: 'table',
      activityLabel: 'Le monde répond…',
    });
    // Preserve a next declaration typed while this request was in flight.
    if (String(els.declarationInput.value || '').trim() === text) els.declarationInput.value = '';
    window.dispatchEvent(new CustomEvent('talevyr:declaration-accepted'));
    if (submitted.knowledge) {
      document.querySelector('[data-table-pane="knowledge"]')?.click();
      setTableActionStatus('success', 'Réponse privée', 'Consultez vos connaissances. Le tour reste inchangé.');
    } else setTableActionStatus('success', 'Déclaration reçue', 'La table a reçu votre message.');
    window.setTimeout(() => setTableActionStatus(), 2600);
    applyDeclarationAidState();
    await refreshLiveMirror({ silent: true });
  } catch (error) {
    const status = Number(error?.status || 0);
    let message = error?.message || 'La table n’a pas accepté la déclaration.';
    if (status === 409) message = error.conflictKind==='busy'?'Une autre réponse est en cours. Votre texte est conservé ; attendez sa fin puis renvoyez.':'La table a avancé pendant votre envoi. Votre texte est conservé : relisez la situation puis renvoyez si l’intention reste valable.';
    else if (status === 401 || status === 403) message = 'Votre accès joueur n’est plus valide. Rouvrez « Accès joueur » et rejoignez de nouveau votre siège.';
    else if (status >= 500 || !status) message = 'Le provider ou le serveur n’a pas répondu correctement. Votre texte est conservé : vous pouvez actualiser, changer de provider côté hôte ou utiliser les outils de reprise.';
    setTableActionStatus('error', 'Déclaration non appliquée', message);
    console.error(error);
    await refreshLiveMirror({ silent: true }).catch(() => {});
  } finally {
    state.declarationPending = false;
    els.sendDeclaration.setAttribute('aria-busy', 'false');
    const clarificationPending = state.live.view?.view?.clarification?.pending || null;
    const canDeclare = Boolean(currentActorId());
    els.sendDeclaration.disabled = !canDeclare || !String(els.declarationInput.value || '').trim();
  }
}

async function rollPendingRequest(requestId) {
  const sid=currentSessionId();
  const row=(state.live.view?.view?.pendingRollRequests || []).find(r=>String(r.id)===String(requestId));
  if (!sid || !row || state.rollPending) return;
  state.rollPending=true; renderPendingRolls(state.live.view?.view?.pendingRollRequests || []);
  const stage=document.getElementById('table-dice-stage'); stage?.classList.add('rolling');
  window.talevyrDice?.sound();
  try {
    const result=await getJson(`/api/play/sessions/${sid}/roll`, {method:'POST',body:JSON.stringify({
      requestId:row.id,formula:row.formula,actorId:row.actorId || currentActorId(),label:row.label,shareToHistory:true,visibility:'public'
    }),activityTarget:'table',activityLabel:'Vos dés roulent…'});
    await refreshLiveMirror({silent:true});
    window.talevyrDice?.result(result, row.id);
  } finally {
    state.rollPending=false;stage?.classList.remove('rolling');
    renderPendingRolls(state.live.view?.view?.pendingRollRequests || []);
  }
}

els.form.addEventListener('submit', (event) => void joinTable(event).catch((error) => {
  els.joinStatus.innerHTML = `<div class="recent-item"><strong>Impossible de rejoindre la table</strong><div>${escapeHtml(error.message || String(error))}</div></div>`;
}));
els.refresh.addEventListener('click', () => void refreshLobby());
els.voteWorld.addEventListener('click', () => void vote('world'));
els.voteRules.addEventListener('click', () => void vote('ruleset'));
els.lobbyChatSend?.addEventListener('click', () => void sendLobbyChat());
els.saveBio.addEventListener('click', () => void saveBio());
els.bioEdit.addEventListener('input', markBiographyDirty);
document.getElementById('generate-bio').addEventListener('click', () => void generateBiographies());
document.getElementById('table-bio-proposals').addEventListener('click', event => {
  const button = event.target.closest('[data-bio-proposal]');
  if (!button || biographyEditor.busy) return;
  const proposal = biographyEditor.proposals[Number(button.dataset.bioProposal)];
  if (!proposal) return;
  els.bioEdit.value = proposal.bio;
  markBiographyDirty();
  els.bioEdit.focus();
});
window.addEventListener('beforeunload', event => {
  if (biographyEditor.dirty) { event.preventDefault(); event.returnValue = ''; }
});
els.markReady.addEventListener('click', () => void setReady(true));
els.markNotReady.addEventListener('click', () => void setReady(false));
els.toggleJoinDetails.addEventListener('click', () => {
  state.ui.showJoinDetails = !state.ui.showJoinDetails;
  applyTablePortalState();
});
els.toggleTableDetails.addEventListener('click', () => {
  state.ui.showTableDetails = !state.ui.showTableDetails;
  applyTablePortalState();
});
els.themeSelect?.addEventListener('change', () => {
  state.ui.themeExplicit = true;
  applyTableTheme(String(els.themeSelect.value || 'obsidian'));
});
els.sendDeclaration?.addEventListener('click', () => void submitDeclaration());
els.advanceAiTurn?.addEventListener('click', () => void advanceAiTurn());
els.continueConversation?.addEventListener('click', () => void continueConversation());
els.skipTurn?.addEventListener('click', () => void skipTurn());
els.voteSkipClarification?.addEventListener('click', () => void voteSkipClarification());
els.skipReaction?.addEventListener('click', () => void skipReaction());
els.refreshLive?.addEventListener('click', () => void refreshLiveMirror());
els.declarationInput?.addEventListener('input', () => {
  const clarificationPending = state.live.view?.view?.clarification?.pending
    || state.live.view?.view?.turnLoop?.clarification?.pending
    || state.live.sync?.clarification?.pending
    || null;
  const canDeclare = Boolean(currentActorId());
  els.sendDeclaration.disabled = state.declarationPending || !canDeclare || !String(els.declarationInput.value || '').trim();
  applyDeclarationAidState();
});
els.assistedDeclarationEnabled?.addEventListener('change', () => {
  state.ui.assistedDeclaration = Boolean(els.assistedDeclarationEnabled.checked);
  window.localStorage.setItem('table_assisted_declaration', state.ui.assistedDeclaration ? '1' : '0');
  applyDeclarationAidState();
});
els.expressionClass?.addEventListener('change', applyDeclarationAidState);
els.addressedActor?.addEventListener('change', applyDeclarationAidState);
els.mechanicalTarget?.addEventListener('change', applyDeclarationAidState);
els.playerNotes?.addEventListener('input', () => {
  persistPlayerNotes();
});
els.freeRollButtons?.querySelectorAll('[data-free-roll-formula]').forEach((button) => {
  button.addEventListener('click', () => {
    const formula = String(button.dataset.freeRollFormula || '').trim();
    throwFreeRoll(formula, {
      actorId: currentActorId(),
      label: formula,
      reason: 'free table toss',
      status: 'free',
      source: 'frontend_free_roll',
    });
  });
});
els.freeRollCustom?.addEventListener('click', () => {
  throwFreeRoll(String(els.freeRollFormula?.value || '1d20').trim(), {
    actorId: currentActorId(),
    label: 'custom free roll',
    reason: 'free table toss',
    status: 'free',
    source: 'frontend_free_roll',
  });
});

(async function init() {
  applyTableTheme(requestedTableTheme());
  const params = new URLSearchParams(window.location.search);
  const sid = params.get('session') || window.localStorage.getItem('play_table_session') || '';
  const joinCode = params.get('joinCode') || params.get('code') || '';
  const urlSeatId = params.get('seatId') || '';
  const urlSeatName = params.get('seatName') || params.get('name') || '';
  const urlActorId = params.get('actorId') || '';
  const autoJoin = ['1', 'true', 'yes'].includes(String(params.get('autoJoin') || '').toLowerCase());
  if (joinCode && els.joinCode) {
    els.joinCode.value = joinCode;
  }
  if (urlSeatName && els.seatName) {
    els.seatName.value = urlSeatName;
  }
  if (urlActorId && els.actorId) {
    els.actorId.value = urlActorId;
  }
  if (urlSeatId) {
    state.seatId = urlSeatId;
    window.localStorage.setItem('play_table_seat', urlSeatId);
  }
  if (sid) {
    els.sessionId.value = sid;
    state.sessionId = sid;
    state.capabilityToken = window.localStorage.getItem(tableCapabilityStorageKey(sid)) || '';
    window.localStorage.setItem('play_table_session', sid);
    state.launchTransition = readLaunchTransition();
    renderLaunchTransitionBanner();
    try {
      await refreshLobby();
      if (urlActorId && els.actorId) {
        els.actorId.value = urlActorId;
      }
      if (autoJoin && !hasCurrentSeatClaim()) {
        await joinTable();
      }
    } catch (error) {
      window.dispatchEvent(new CustomEvent('talevyr:connection', { detail: { connected: false } }));
      console.error(error);
      if (els.joinStatus) {
        els.joinStatus.innerHTML = `<div class="recent-item"><strong>Erreur de connexion joueur</strong><div>${escapeHtml(error.message || String(error))}</div></div>`;
      }
    }
  } else {
    applyTablePortalState();
  }
})();
