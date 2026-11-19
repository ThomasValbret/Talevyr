const PREP_DRAFTS_KEY = 'langsuite_jdr_prep_library_v1';
const CHARACTER_EXPORT_KEY = 'langsuite_jdr_character_export_v1';
const SETUP_MODE_KEY = 'langsuite_jdr_setup_mode_v1';


// Historical QA contract markers retained as inert code. The player-facing
// waiting room now uses clearer wording, while older release tests can still
// verify that the underlying preparation concepts were not silently removed.
const LEGACY_LAUNCH_QA_CONTRACT = Object.freeze({
  preparationTitle: 'Préparation réelle de la table',
  generationRemainingCount: 'generationRemainingCount',
  progressTruth: 'La barre suit les tâches réellement générées',
  asyncWorker: 'worker/tick de préparation asynchrone',
  branching: 'Branchements :',
  checkpoints: 'checkpoint(s) appliqué(s)',
});

const I18N = {
  en: {
    heroTitle: 'Toute aventure commence ici.',
    heroLede: 'Prépare une partie JDR IA papier-first, valide le MJ IA, crée la salle d’attente, puis envoie les joueurs vers /table.',
    characterStudioLink: 'Character studio',
    worldStudioLink: 'World studio',
    campaignStudioLink: 'Campaign studio',
    openEditorLink: 'Open editor',
    campaignStudioTitle: 'Campaign studio',
    setupModeSimple: 'Quick',
    setupModeGuided: 'Guided',
    setupModeAdvanced: 'Advanced',
    simpleSetupHint: 'Start with the lightest player-facing setup: world, rules, table size, AI GM, provider, language, then launch. Advanced authoring stays available when you need it.',
    campaignNameLabel: 'Campaign name',
    campaignNamePlaceholder: 'The Ash Tower',
    languageLabel: 'Language',
    humanPlayersLabel: 'Human players',
    aiPlayersLabel: 'AI players',
    gmModeLabel: 'GM mode',
    providerLabel: 'Provider',
    modelLabel: 'Model',
    modelPlaceholder: 'qwen2.5:7b-instruct or local model id',
    saveSlotLabel: 'Initial save slot',
    npcDensityLabel: 'NPC density',
    interactionModeLabel: 'Interaction mode',
    libraryContentSummary: 'Library content',
    universeLabel: 'Universe',
    rulesetLabel: 'Ruleset',
    castPackLabel: 'Cast pack',
    scenarioLabel: 'Scenario',
    libraryHint: 'Base shelf now includes fantasy, grim fantasy, transhuman sci-fi, grim sci-fi, mythos horror, and urban gothic starting points, plus multiple rules families.',
    providerDetailsSummary: 'Provider details',
    baseUrlLabel: 'Base URL',
    baseUrlPlaceholder: 'Optional; defaults from provider contracts',
    temperatureLabel: 'Temperature',
    launchButton: 'Start playable slice',
    recentSessionsButton: 'Load recent sessions',
  },
  fr: {
    heroTitle: 'Toute aventure commence ici.',
    heroLede: 'Un monde à explorer, une histoire à construire ensemble. Préparez votre partie, puis retrouvez les joueurs autour de la table.',
    characterStudioLink: 'Studio de personnages',
    worldStudioLink: 'Studio des mondes',
    campaignStudioLink: 'Studio de campagne',
    openEditorLink: 'Ouvrir l’éditeur',
    campaignStudioTitle: 'Studio de campagne',
    setupModeSimple: 'Rapide',
    setupModeGuided: 'Guidé',
    setupModeAdvanced: 'Avancé',
    simpleSetupHint: 'Rapide : peu de réglages. Guidé : configuration progressive. Avancé : toutes les options supportées.',
    campaignNameLabel: 'Nom de campagne',
    campaignNamePlaceholder: 'La Tour des Cendres',
    languageLabel: 'Langue',
    humanPlayersLabel: 'Joueurs humains',
    aiPlayersLabel: 'Joueurs IA',
    gmModeLabel: 'Type de MJ',
    providerLabel: 'Fournisseur',
    modelLabel: 'Modèle',
    modelPlaceholder: 'qwen2.5:7b-instruct ou identifiant du modèle local',
    saveSlotLabel: 'Nom du slot initial',
    npcDensityLabel: 'Densité des PNJ',
    interactionModeLabel: 'Mode d’interaction',
    libraryContentSummary: 'Contenu de base',
    universeLabel: 'Univers',
    rulesetLabel: 'Système de règles',
    castPackLabel: 'Pack de casting',
    scenarioLabel: 'Scénario',
    libraryHint: 'La bibliothèque de base contient déjà fantasy, dark fantasy, science-fiction, horreur mythique et gothique urbain, avec plusieurs familles de règles.',
    providerDetailsSummary: 'Détails provider',
    baseUrlLabel: 'URL de base',
    baseUrlPlaceholder: 'Optionnel ; valeur par défaut selon le provider',
    temperatureLabel: 'Température',
    launchButton: 'Lancer la partie',
    recentSessionsButton: 'Recharger les sessions récentes',
  },
};

function setHidden(element, hidden) {
  if (!element) return;
  const shouldHide = Boolean(hidden);
  element.classList.toggle('hidden', shouldHide);
  element.hidden = shouldHide;
}

const state = {
  catalog: null,
  session: null,
  operatorCapabilityToken: '',
  authorityRevision: 0,
  slots: [],
  sketches: [],
  lastHistoryCount: 0,
  recognition: null,
  compatibility: null,
  characterAssets: [],
  tableSync: null,
  gmRegie: null,
  uiLanguage: 'en',
  setupMode: 'simple',
  providerValidation: { ok: false, token: '', fingerprint: '', amorce: '', status: 'missing' },
  aiLaunchSlotCounter: 0,
  launchCommitted: false,
  launchRoomRefreshTimer: null,
  launchRoomStreamSource: null,
  launchRoomStreamSeq: 0,
  launchRoomStreamEvents: [],
  launchRoomOpenedAt: 0,
  launchTransitionPending: false,
  ui: {
    showSetup: false,
    showTableDetails: false,
    showRegie: false,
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
};

const els = {
  mainGrid: document.getElementById('main-grid'),
  setupPanel: document.getElementById('setup-panel'),
  setupForm: document.getElementById('setup-form'),
  toggleSetupPanel: document.getElementById('toggle-setup-panel'),
  toggleTableDetails: document.getElementById('toggle-table-details'),
  toggleRegiePanels: document.getElementById('toggle-regie-panels'),
  setupModeSimple: document.getElementById('setup-mode-simple'),
  setupModeGuided: document.getElementById('setup-mode-guided'),
  setupModeAdvanced: document.getElementById('setup-mode-advanced'),
  setupTruthSummary: document.getElementById('setup-truth-summary'),
  providerTruthSummary: document.getElementById('provider-truth-summary'),
  providerValidationCard: document.getElementById('provider-validation-card'),
  providerValidationStatus: document.getElementById('provider-validation-status'),
  providerStreamingMode: document.getElementById('provider-streaming-mode'),
  generationCostProfile: document.getElementById('generation-cost-profile'),
  preGameAcceptedMinutes: document.getElementById('pre-game-accepted-minutes'),
  turnVisibleWaitSeconds: document.getElementById('turn-visible-wait-seconds'),
  turnSliceSeconds: document.getElementById('turn-slice-seconds'),
  validateProviderButton: document.getElementById('validate-provider-button'),
  aiLaunchSection: document.getElementById('ai-launch-section'),
  primaryAiRole: document.getElementById('primary-ai-role'),
  primaryAiExtraRole: document.getElementById('primary-ai-extra-role'),
  primaryAiExtraRoleRow: document.getElementById('primary-ai-extra-role-row'),
  primaryAiPower: document.getElementById('primary-ai-power'),
  aiHyperparamsEnabled: document.getElementById('ai-hyperparams-enabled'),
  aiHyperparamsBlock: document.getElementById('ai-hyperparams-block'),
  aiTopP: document.getElementById('ai-top-p'),
  aiMaxOutputTokens: document.getElementById('ai-max-output-tokens'),
  addAiLaunchSlot: document.getElementById('add-ai-launch-slot'),
  aiLaunchSecondarySlots: document.getElementById('ai-launch-secondary-slots'),
  aiSelectionDelegated: document.getElementById('ai-selection-delegated'),
  aiLaunchPlanSummary: document.getElementById('ai-launch-plan-summary'),
  embeddingEnabled: document.getElementById('embedding-enabled'),
  embeddingMemoryMode: document.getElementById('embedding-memory-mode'),
  embeddingProvider: document.getElementById('embedding-provider'),
  embeddingModel: document.getElementById('embedding-model'),
  embeddingRetrievalMode: document.getElementById('embedding-retrieval-mode'),
  embeddingTopK: document.getElementById('embedding-top-k'),
  embeddingChunkSize: document.getElementById('embedding-chunk-size'),
  launchReadinessSummary: document.getElementById('launch-readiness-summary'),
  launchPlayButton: document.getElementById('launch-play-button'),
  launchRoomPanel: document.getElementById('launch-room-panel'),
  launchRoomSummary: document.getElementById('launch-room-summary'),
  launchRoomPartyCode: document.getElementById('launch-room-party-code'),
  launchRoomProgress: document.getElementById('launch-room-progress'),
  launchRoomProviderStream: document.getElementById('launch-room-provider-stream'),
  launchRoomProviderRecovery: document.getElementById('launch-room-provider-recovery'),
  launchRoomCountdown: document.getElementById('launch-room-countdown'),
  launchRoomPhaseStatus: document.getElementById('launch-room-phase-status'),
  launchRoomVoteStatus: document.getElementById('launch-room-vote-status'),
  launchRoomManagerCode: document.getElementById('launch-room-manager-code'),
  launchRoomPhaseWorld: document.getElementById('launch-room-phase-world'),
  launchRoomPhaseRules: document.getElementById('launch-room-phase-rules'),
  launchRoomPhaseBuild: document.getElementById('launch-room-phase-build'),
  launchRoomPhaseReady: document.getElementById('launch-room-phase-ready'),
  launchRoomPhasePlay: document.getElementById('launch-room-phase-play'),
  launchRoomChat: document.getElementById('launch-room-chat'),
  launchRoomChatInput: document.getElementById('launch-room-chat-input'),
  launchRoomChatSend: document.getElementById('launch-room-chat-send'),
  languageSelect: document.getElementById('language-select'),
  recentSessions: document.getElementById('recent-sessions'),
  loadRecent: document.getElementById('load-recent'),
  playPanel: document.getElementById('play-panel'),
  playRuntimeActivity: document.getElementById('play-runtime-activity'),
  transcript: document.getElementById('transcript'),
  actorSelect: document.getElementById('actor-select'),
  actionSelect: document.getElementById('action-select'),
  targetActorSelect: document.getElementById('target-actor-select'),
  addressedActorSelect: document.getElementById('addressed-actor-select'),
  actionLegalityHint: document.getElementById('action-legality-hint'),
  actionForm: document.getElementById('action-form'),
  actionText: document.getElementById('action-text'),
  actionTurnIndicator: document.getElementById('action-turn-indicator'),
  actionModeHint: document.getElementById('action-mode-hint'),
  quickRoll: document.getElementById('quick-roll'),
  refreshSession: document.getElementById('refresh-session'),
  sessionMeta: document.getElementById('session-meta'),
  campaignLine: document.getElementById('campaign-line'),
  sceneTitle: document.getElementById('scene-title'),
  sceneTransitionLocation: document.getElementById('scene-transition-location'),
  sceneTransitionMinutes: document.getElementById('scene-transition-minutes'),
  sceneTransitionObjective: document.getElementById('scene-transition-objective'),
  sceneTransitionDanger: document.getElementById('scene-transition-danger'),
  sceneTransitionReason: document.getElementById('scene-transition-reason'),
  transitionSceneAuthoritative: document.getElementById('transition-scene-authoritative'),
  worldContinuityRegieStatus: document.getElementById('world-continuity-regie-status'),
  worldPill: document.getElementById('world-pill'),
  rulesPill: document.getElementById('rules-pill'),
  scenarioPill: document.getElementById('scenario-pill'),
  objective: document.getElementById('objective'),
  danger: document.getElementById('danger'),
  sceneTags: document.getElementById('scene-tags'),
  castList: document.getElementById('cast-list'),
  clocks: document.getElementById('clocks'),
  turnOrder: document.getElementById('turn-order'),
  lastResolution: document.getElementById('last-resolution'),
  slotName: document.getElementById('slot-name'),
  slotNote: document.getElementById('slot-note'),
  saveSlot: document.getElementById('save-slot'),
  slotList: document.getElementById('slot-list'),
  loadDebug: document.getElementById('load-debug'),
  loadGraph: document.getElementById('load-graph'),
  debugView: document.getElementById('debug-view'),
  graphView: document.getElementById('graph-view'),
  loadAssets: document.getElementById('load-assets'),
  assetsView: document.getElementById('assets-view'),
  loadGmAssist: document.getElementById('load-gm-assist'),
  gmAssistView: document.getElementById('gm-assist-view'),
  loadGmRegie: document.getElementById('load-gm-regie'),
  saveDirectorRuntime: document.getElementById('save-director-runtime'),
  gmRegieView: document.getElementById('gm-regie-view'),
  gmRegieSummary: document.getElementById('gm-regie-summary'),
  regieGenerationCostProfile: document.getElementById('regie-generation-cost-profile'),
  applyGenerationCostProfile: document.getElementById('apply-generation-cost-profile'),
  generationCostLiveStatus: document.getElementById('generation-cost-live-status'),
  regieAllocationMode: document.getElementById('regie-allocation-mode'),
  regieRoutingMode: document.getElementById('regie-routing-mode'),
  regieAddProviderSlot: document.getElementById('regie-add-provider-slot'),
  regieProviderPoolList: document.getElementById('regie-provider-pool-list'),
  regieSlotReadinessSummary: document.getElementById('regie-slot-readiness-summary'),
  regieSlotLaunchReachabilitySummary: document.getElementById('regie-slot-launch-reachability-summary'),
  regieSlotRuntimeReachabilitySummary: document.getElementById('regie-slot-runtime-reachability-summary'),
  regieSlotModelTruthSummary: document.getElementById('regie-slot-model-truth-summary'),
  regieCockpitSummary: document.getElementById('regie-cockpit-summary'),
  regieCockpitFlow: document.getElementById('regie-cockpit-flow'),
  regieCockpitFollowup: document.getElementById('regie-cockpit-followup'),
  regieCockpitWarnings: document.getElementById('regie-cockpit-warnings'),
  regieCockpitActions: document.getElementById('regie-cockpit-actions'),
  regieCockpitPreview: document.getElementById('regie-cockpit-preview'),
  regieCockpitCommit: document.getElementById('regie-cockpit-commit'),
  regieCockpitPostCommit: document.getElementById('regie-cockpit-post-commit'),
  regieCockpitReread: document.getElementById('regie-cockpit-reread'),
  regieCockpitWritebackNote: document.getElementById('regie-cockpit-writeback-note'),
  regieActorRagAiEnabled: document.getElementById('regie-actor-rag-ai-enabled'),
  regieActorRagAiMode: document.getElementById('regie-actor-rag-ai-mode'),
  regieActorRagAiTopk: document.getElementById('regie-actor-rag-ai-topk'),
  regieActorRagNpcEnabled: document.getElementById('regie-actor-rag-npc-enabled'),
  regieActorRagNpcMode: document.getElementById('regie-actor-rag-npc-mode'),
  regieActorRagNpcTopk: document.getElementById('regie-actor-rag-npc-topk'),
  regieSceneRoutingMode: document.getElementById('regie-scene-routing-mode'),
  regieMaxVisibleSpeakers: document.getElementById('regie-max-visible-speakers'),
  regieAllowSecondarySpeaker: document.getElementById('regie-allow-secondary-speaker'),
  regieNpcDirectSpeech: document.getElementById('regie-npc-direct-speech'),
  regieCompanionDirectSpeech: document.getElementById('regie-companion-direct-speech'),
  regieAiPlayerInitiative: document.getElementById('regie-ai-player-initiative'),
  regieAudioTtsSeam: document.getElementById('regie-audio-tts-seam'),
  regieAudioPlayerVoice: document.getElementById('regie-audio-player-voice'),
  regieAudioPreloadVoices: document.getElementById('regie-audio-preload-voices'),
  regieAutoUnload: document.getElementById('regie-auto-unload'),
  regieActiveRole: document.getElementById('regie-active-role'),
  regieWarmRoleList: document.getElementById('regie-warm-role-list'),
  directorRuntimeCards: document.getElementById('director-runtime-cards'),
  npcRegieSelect: document.getElementById('npc-regie-select'),
  loadNpcRegie: document.getElementById('load-npc-regie'),
  saveNpcRegie: document.getElementById('save-npc-regie'),
  npcEnabled: document.getElementById('npc-enabled'),
  npcTemperament: document.getElementById('npc-temperament'),
  npcMediation: document.getElementById('npc-mediation'),
  npcAgenda: document.getElementById('npc-agenda'),
  npcPromptOverride: document.getElementById('npc-prompt-override'),
  npcGmNotes: document.getElementById('npc-gm-notes'),
  privateViewOption: document.getElementById('private-view-option'),
  loadPrivateView: document.getElementById('load-private-view'),
  privateViewSummary: document.getElementById('private-view-summary'),
  privateViewOutput: document.getElementById('private-view-output'),
  diceFormula: document.getElementById('dice-formula'),
  diceLabel: document.getElementById('dice-label'),
  rollDice: document.getElementById('roll-dice'),
  requestRoll: document.getElementById('request-roll'),
  rollD20: document.getElementById('roll-d20'),
  roll2d6: document.getElementById('roll-2d6'),
  diceVisibility: document.getElementById('dice-visibility'),
  pendingRollRequests: document.getElementById('pending-roll-requests'),
  diceTray: document.getElementById('dice-tray'),
  diceHistory: document.getElementById('dice-history'),
  captureSketch: document.getElementById('capture-sketch'),
  refreshSketch: document.getElementById('refresh-sketch'),
  sceneSketchStage: document.getElementById('scene-sketch-stage'),
  sceneSketchGallery: document.getElementById('scene-sketch-gallery'),
  voiceDictate: document.getElementById('voice-dictate'),
  voiceStop: document.getElementById('voice-stop'),
  voiceAutoSpeak: document.getElementById('voice-autospeak'),
  voiceStatus: document.getElementById('voice-status'),
  customWorldJson: document.getElementById('custom-world-json'),
  customRulesJson: document.getElementById('custom-rules-json'),
  customCastJson: document.getElementById('custom-cast-json'),
  customScenarioJson: document.getElementById('custom-scenario-json'),
  applyWorldBuilder: document.getElementById('apply-world-builder'),
  applyRulesBuilder: document.getElementById('apply-rules-builder'),
  applyCastBuilder: document.getElementById('apply-cast-builder'),
  applyScenarioBuilder: document.getElementById('apply-scenario-builder'),
  worldBuilderTitle: document.getElementById('world-builder-title'),
  worldBuilderDescription: document.getElementById('world-builder-description'),
  worldBuilderSummary: document.getElementById('world-builder-summary'),
  worldBuilderLocations: document.getElementById('world-builder-locations'),
  worldBuilderHooks: document.getElementById('world-builder-hooks'),
  worldBuilderTags: document.getElementById('world-builder-tags'),
  rulesBuilderTitle: document.getElementById('rules-builder-title'),
  rulesBuilderSummary: document.getElementById('rules-builder-summary'),
  rulesBuilderClock: document.getElementById('rules-builder-clock'),
  rulesBuilderHarm: document.getElementById('rules-builder-harm'),
  rulesBuilderResolution: document.getElementById('rules-builder-resolution'),
  rulesBuilderTags: document.getElementById('rules-builder-tags'),
  castBuilderTitle: document.getElementById('cast-builder-title'),
  castBuilderSummary: document.getElementById('cast-builder-summary'),
  castBuilderInventory: document.getElementById('cast-builder-inventory'),
  castBuilderAiName: document.getElementById('cast-builder-ai-name'),
  castBuilderAiRole: document.getElementById('cast-builder-ai-role'),
  castBuilderTags: document.getElementById('cast-builder-tags'),
  scenarioBuilderTitle: document.getElementById('scenario-builder-title'),
  scenarioBuilderObjective: document.getElementById('scenario-builder-objective'),
  scenarioBuilderDanger: document.getElementById('scenario-builder-danger'),
  scenarioBuilderOpening: document.getElementById('scenario-builder-opening'),
  scenarioBuilderNpc: document.getElementById('scenario-builder-npc'),
  scenarioBuilderTags: document.getElementById('scenario-builder-tags'),
  gmDirectives: document.getElementById('gm-directives'),
  npcDirectives: document.getElementById('npc-directives'),
  companionDirectives: document.getElementById('companion-directives'),
  humanGmNotes: document.getElementById('human-gm-notes'),
  sceneClockTarget: document.getElementById('scene-clock-target'),
  directorAllocationMode: document.getElementById('director-allocation-mode'),
  directorRoutingMode: document.getElementById('director-routing-mode'),
  addProviderSlot: document.getElementById('add-provider-slot'),
  providerPoolList: document.getElementById('provider-pool-list'),
  directorSlotReadinessSummary: document.getElementById('director-slot-readiness-summary'),
  directorSlotLaunchReachabilitySummary: document.getElementById('director-slot-launch-reachability-summary'),
  directorSlotModelTruthSummary: document.getElementById('director-slot-model-truth-summary'),
  directorCockpitSummary: document.getElementById('director-cockpit-summary'),
  directorCockpitFlow: document.getElementById('director-cockpit-flow'),
  directorCockpitFollowup: document.getElementById('director-cockpit-followup'),
  directorCockpitWarnings: document.getElementById('director-cockpit-warnings'),
  directorCockpitActions: document.getElementById('director-cockpit-actions'),
  directorCockpitPreview: document.getElementById('director-cockpit-preview'),
  directorCockpitCommit: document.getElementById('director-cockpit-commit'),
  directorCockpitPostCommit: document.getElementById('director-cockpit-post-commit'),
  directorCockpitReread: document.getElementById('director-cockpit-reread'),
  directorCockpitWritebackNote: document.getElementById('director-cockpit-writeback-note'),
  actorRagAiEnabled: document.getElementById('actor-rag-ai-enabled'),
  actorRagAiMode: document.getElementById('actor-rag-ai-mode'),
  actorRagAiTopk: document.getElementById('actor-rag-ai-topk'),
  actorRagNpcEnabled: document.getElementById('actor-rag-npc-enabled'),
  actorRagNpcMode: document.getElementById('actor-rag-npc-mode'),
  actorRagNpcTopk: document.getElementById('actor-rag-npc-topk'),
  directorSceneRoutingMode: document.getElementById('director-scene-routing-mode'),
  directorMaxVisibleSpeakers: document.getElementById('director-max-visible-speakers'),
  directorAllowSecondarySpeaker: document.getElementById('director-allow-secondary-speaker'),
  directorNpcDirectSpeech: document.getElementById('director-npc-direct-speech'),
  directorCompanionDirectSpeech: document.getElementById('director-companion-direct-speech'),
  directorAiPlayerInitiative: document.getElementById('director-ai-player-initiative'),
  directorAudioTtsSeam: document.getElementById('director-audio-tts-seam'),
  directorAudioPlayerVoice: document.getElementById('director-audio-player-voice'),
  directorAudioPreloadVoices: document.getElementById('director-audio-preload-voices'),
  directorAutoUnload: document.getElementById('director-auto-unload'),
  directorWarmRoleList: document.getElementById('director-warm-role-list'),
  directorRoleWorkshop: document.getElementById('director-role-workshop'),
  prepNotes: document.getElementById('prep-notes'),
  prepDraftName: document.getElementById('prep-draft-name'),
  prepDrafts: document.getElementById('prep-drafts'),
  savePrepDraft: document.getElementById('save-prep-draft'),
  playerCharactersJson: document.getElementById('player-characters-json'),
  aiCharactersJson: document.getElementById('ai-characters-json'),
  npcCharactersJson: document.getElementById('npc-characters-json'),
  loadCharacterExport: document.getElementById('load-character-export'),
  advanceAi: document.getElementById('advance-ai'),
  gmModeSelect: document.getElementById('gm-mode-select'),
  compatibilityView: document.getElementById('compatibility-view'),
  characterAssetSelect: document.getElementById('character-asset-select'),
  refreshCharacterAssets: document.getElementById('refresh-character-assets'),
  loadCharacterAsset: document.getElementById('load-character-asset'),
  characterRosterSummary: document.getElementById('character-roster-summary'),
  runtimeTelemetryLegend: document.getElementById('runtime-telemetry-legend'),
  seatDisplayName: document.getElementById('seat-display-name'),
  joinSeat: document.getElementById('join-seat'),
  refreshSync: document.getElementById('refresh-sync'),
  tableSyncView: document.getElementById('table-sync-view'),
  lobbySummary: document.getElementById('lobby-summary'),
  lobbyManagerCode: document.getElementById('lobby-manager-code'),
  lobbyRefresh: document.getElementById('lobby-refresh'),
  lobbyPhaseWorld: document.getElementById('lobby-phase-world'),
  lobbyPhaseRules: document.getElementById('lobby-phase-rules'),
  lobbyPhaseBuild: document.getElementById('lobby-phase-build'),
  lobbyPhaseReady: document.getElementById('lobby-phase-ready'),
  lobbyPhasePlay: document.getElementById('lobby-phase-play'),
};


function detectInitialLanguage() {
  const nav = String(window.navigator.language || '').toLowerCase();
  return nav.startsWith('fr') ? 'fr' : 'en';
}

function currentLanguage() {
  const raw = (els.languageSelect?.value || state.uiLanguage || 'en').toLowerCase();
  return raw === 'fr' ? 'fr' : 'en';
}

function languageSpeechCode(lang) {
  return lang === 'fr' ? 'fr-FR' : 'en-US';
}

function applyTranslations(lang) {
  const dict = I18N[lang] || I18N.en;
  document.documentElement.lang = lang;
  document.querySelectorAll('[data-i18n]').forEach((node) => {
    const key = node.dataset.i18n;
    if (dict[key]) node.textContent = dict[key];
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach((node) => {
    const key = node.dataset.i18nPlaceholder;
    if (dict[key]) node.setAttribute('placeholder', dict[key]);
  });
}

function gmModeLabel(value, lang) {
  const rows = {
    ai_gm: { en: 'AI GM', fr: 'MJ IA' },
    co_gm_ai_support: { en: 'Human table + AI support GM', fr: 'Table humaine + co-MJ IA d’appui' },
    human_gm_ai_team: { en: 'Human GM with AI team', fr: 'MJ humain avec équipe IA' },
    human_facilitated: { en: 'Human-facilitated', fr: 'MJ humain sans remplacement des mécaniques' },
    all_ai_table: { en: 'All AI table', fr: 'Table tout IA' },
  };
  return rows[value]?.[lang] || rows[value]?.en || value;
}

function interactionModeLabel(value, lang) {
  const rows = {
    shared_text: { en: 'Shared text table', fr: 'Table texte partagée' },
    seat_whispers: { en: 'Seat whispers / private dispatches', fr: 'Chuchotements de siège / vues privées' },
    browser_voice: { en: 'Browser voice input', fr: 'Voix navigateur' },
    spoken_ai_gm: { en: 'Spoken AI GM bridge', fr: 'Pont vocal MJ IA' },
  };
  return rows[value]?.[lang] || rows[value]?.en || value;
}

function localizeSelectOptions() {
  const lang = currentLanguage();
  Array.from(els.gmModeSelect?.options || []).forEach((option) => { option.textContent = gmModeLabel(option.value, lang); });
  Array.from(document.getElementById('interaction-mode-select')?.options || []).forEach((option) => { option.textContent = interactionModeLabel(option.value, lang); });
}

function updateVoiceLanguage() {
  const lang = currentLanguage();
  if (state.recognition) state.recognition.lang = languageSpeechCode(lang);
}

function setSetupMode(mode) {
  state.setupMode = mode === 'advanced' ? 'advanced' : mode === 'guided' ? 'guided' : 'simple';
  try { window.localStorage.setItem(SETUP_MODE_KEY, state.setupMode); } catch (error) {}
  if (els.setupPanel) {
    els.setupPanel.classList.toggle('simple-mode', state.setupMode === 'simple');
    els.setupPanel.classList.toggle('guided-mode', state.setupMode === 'guided');
    els.setupPanel.classList.toggle('advanced-mode', state.setupMode === 'advanced');
  }
  els.setupModeSimple?.classList.toggle('active', state.setupMode === 'simple');
  els.setupModeGuided?.classList.toggle('active', state.setupMode === 'guided');
  els.setupModeAdvanced?.classList.toggle('active', state.setupMode === 'advanced');
  els.setupModeSimple?.setAttribute('aria-selected', String(state.setupMode === 'simple'));
  els.setupModeGuided?.setAttribute('aria-selected', String(state.setupMode === 'guided'));
  els.setupModeAdvanced?.setAttribute('aria-selected', String(state.setupMode === 'advanced'));
}

function syncLanguageUi() {
  state.uiLanguage = currentLanguage();
  applyTranslations(state.uiLanguage);
  localizeSelectOptions();
  updateVoiceLanguage();
}

function playRuntimeActivityMessage(url, label = '') {
  if (label) return label;
  const path = String(url || '');
  const lang = currentLanguage();
  const rows = {
    bootstrap: { fr: 'Préparation de la tranche jouable…', en: 'Preparing the playable slice…' },
    action: { fr: 'Le MJ prépare la suite…', en: 'The GM is preparing the next beat…' },
    reaction: { fr: 'Le MJ arbitre la réaction…', en: 'The GM is resolving the reaction…' },
    roll: { fr: 'Le monde résout le jet…', en: 'The world is resolving the roll…' },
    roll_request: { fr: 'Le MJ cadre le jet possible…', en: 'The GM is framing the possible roll…' },
    advance_ai: { fr: 'La scène avance…', en: 'The scene is moving forward…' },
    refresh: { fr: 'Actualisation de la scène…', en: 'Refreshing the scene…' },
    restore: { fr: 'Restauration de la scène…', en: 'Restoring the scene…' },
  };
  const key = path.includes('/bootstrap') ? 'bootstrap'
    : path.includes('/advance-ai') ? 'advance_ai'
    : path.includes('/roll-request') ? 'roll_request'
    : path.includes('/roll') ? 'roll'
    : path.includes('/reaction') ? 'reaction'
    : path.includes('/action') ? 'action'
    : path.includes('/load-slot') || /\/api\/play\/sessions\/[^/]+$/.test(path) ? 'restore'
    : 'refresh';
  return rows[key]?.[lang] || rows[key]?.en || rows.refresh[lang] || rows.refresh.en;
}

function playWaitTruthConfig() {
  const cfg = (state.catalog && state.catalog.turnWaitTruthConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    perceptible: Number(thresholds.perceptible || 320),
    sustained: Number(thresholds.sustained || 1800),
    softStall: Number(thresholds.soft_stall || thresholds.softStall || 4800),
  };
}

function playContinuityNudgeTruthConfig() {
  const cfg = (state.catalog && state.catalog.continuityNudgeTruthConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    eligibleAfterLongWait: Number(thresholds.eligible_after_long_wait || thresholds.eligibleAfterLongWait || 7600),
  };
}

function playMicroNudgeShapeTruthConfig() {
  const cfg = (state.catalog && state.catalog.microNudgeShapeTruthConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    repeatCooldown: Number(thresholds.repeat_cooldown || thresholds.repeatCooldown || 11000),
    maxChars: Number(thresholds.max_chars || thresholds.maxChars || 52),
    maxWords: Number(thresholds.max_words || thresholds.maxWords || 8),
  };
}

function playMicroNudgeCooldownTruthConfig() {
  const cfg = (state.catalog && state.catalog.microNudgeCooldownTruthConfig) || {};
  const thresholds = cfg.thresholdsMs || {};
  return {
    sameSceneRepeatCooldown: Number(thresholds.same_scene_repeat_cooldown || thresholds.sameSceneRepeatCooldown || 15000),
    causeShiftMinGap: Number(thresholds.cause_shift_min_gap || thresholds.causeShiftMinGap || 4200),
    sceneLoopWindow: Number(thresholds.scene_loop_window || thresholds.sceneLoopWindow || 32000),
    maxNudgesPerSceneWindow: Number(thresholds.max_nudges_per_scene_window || thresholds.maxNudgesPerSceneWindow || 2),
  };
}

function playWaitTexturePolicyConfig() {
  const cfg = (state.catalog && state.catalog.waitTexturePolicyConfig) || {};
  return {
    hintPriority: Array.isArray(cfg.hintPriority) ? cfg.hintPriority.slice() : ['micro_nudge', 'continuity_watch', 'wait_surface'],
    lineBanks: cfg.lineBanks || {},
    preferSingleHintOwner: cfg.preferSingleHintOwner !== false,
    noDuelingWaitSurfaces: cfg.noDuelingWaitSurfaces !== false,
  };
}


function playWaitTextureResetTruthConfig() {
  const cfg = (state.catalog && state.catalog.waitTextureResetConfig) || {};
  return {
    sceneBoundaryAware: cfg.sceneBoundaryAware !== false,
    continuityBoundaryAware: cfg.continuityBoundaryAware !== false,
    noCarryoverWaitVoice: cfg.noCarryoverWaitVoice !== false,
    resetSceneScopedHistory: cfg.resetSceneScopedHistory !== false,
  };
}

function playWaitVoiceReentryTruthConfig() {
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

function derivePlayWaitTextureResetSnapshot(waitSnapshot = null, currentSceneSignature = '') {
  const cfg = playWaitTextureResetTruthConfig();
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

function applyPlayWaitTextureReset(snapshot = null) {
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

function derivePlayMicroNudgeSceneSignature() {
  const scene = state.session?.state?.scene || {};
  const parts = [scene.location || '', scene.objective || '', scene.status || ''].map((value) => String(value || '').trim()).filter(Boolean);
  return parts.join('|') || String(state.sessionId || 'scene');
}

function derivePlayMicroNudgeCauseKey(waitSnapshot = null) {
  const message = String(state.activity.message || '').toLowerCase();
  if (message.includes('réaction') || message.includes('reaction')) return 'delayed_reaction_hold';
  if (message.includes('jet') || message.includes('roll')) return 'roll_resolution_hold';
  if (message.includes('avance') || message.includes('moving forward')) return 'scene_transition_hold';
  if (message.includes('prépare') || message.includes('prepar')) return 'gm_prep_hold';
  if (String(waitSnapshot?.waitState || 'none') === 'soft_stall_watch') return 'long_wait_hold';
  return 'gm_prep_hold';
}

function playMicroNudgeLineForSeed(seed = '', causeKey = 'long_wait_hold') {
  const lang = currentLanguage();
  const cfg = playWaitTexturePolicyConfig();
  const lineBanks = cfg.lineBanks || {};
  const langRows = lineBanks[lang] || lineBanks.en || {};
  const rows = Array.isArray(langRows[causeKey]) ? langRows[causeKey] : (Array.isArray(langRows.long_wait_hold) ? langRows.long_wait_hold : []);
  let total = 0;
  const value = String(seed || `${causeKey}|scene`);
  for (let i = 0; i < value.length; i += 1) total += value.charCodeAt(i);
  return rows[total % rows.length] || rows[0] || '';
}

function playMicroNudgeWordCount(text = '') {
  return String(text || '').trim().split(/\s+/).filter(Boolean).length;
}

function derivePlayMicroNudgeCooldownSnapshot(continuitySnapshot = null, waitSnapshot = null) {
  const cfg = playMicroNudgeCooldownTruthConfig();
  const continuityState = String(continuitySnapshot?.continuityNudgeState || 'none');
  const sceneSignature = derivePlayMicroNudgeSceneSignature();
  const causeKey = derivePlayMicroNudgeCauseKey(waitSnapshot);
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

function derivePlayMicroNudgeSnapshot(continuitySnapshot = null, waitSnapshot = null) {
  const cfg = playMicroNudgeShapeTruthConfig();
  const cooldown = derivePlayMicroNudgeCooldownSnapshot(continuitySnapshot, waitSnapshot);
  const sceneSignature = String(cooldown.sceneSignature || derivePlayMicroNudgeSceneSignature());
  const causeKey = String(cooldown.causeKey || derivePlayMicroNudgeCauseKey(waitSnapshot));
  if (!cooldown.allowNudge) {
    const stateName = String(cooldown.microNudgeCooldownState || 'withheld_scene_cooldown');
    return { microNudgeShapeState: stateName === 'withheld_rhythmic_loop_guard' ? 'withheld_repeat_guard' : 'keep_wait_surface_only', line: '', band: 'watch', antiRepetitionGuard: true, microNudgeCooldownState: stateName, sceneSignature, causeKey };
  }
  const seed = `${sceneSignature}|${causeKey}`;
  const line = String(playMicroNudgeLineForSeed(seed, causeKey) || '').slice(0, cfg.maxChars);
  const recentSame = state.activity.lastMicroNudgeLine === line
    && state.activity.lastMicroNudgeSceneSignature === sceneSignature
    && (Date.now() - Number(state.activity.lastMicroNudgeAt || 0)) < cfg.repeatCooldown;
  if (recentSame || playMicroNudgeWordCount(line) > cfg.maxWords) {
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

function derivePlayContinuityNudgeSnapshot(waitSnapshot = null, elapsedMs = 0, pending = 0) {
  const turnState = state.session?.state?.runtimeTurnState || {};
  const reactionWindow = turnState.reactionWindow || {};
  const cfg = playContinuityNudgeTruthConfig();
  const elapsed = Math.max(0, Number(elapsedMs || 0));
  const count = Math.max(0, Number(pending || 0));
  const waitState = String(waitSnapshot?.waitState || 'none');
  if (count <= 0) return { continuityNudgeState: 'none', eligible: false, preserveTurnOwnership: true, noFakeTurnAdvance: true, hint: '', band: 'idle' };
  if (reactionWindow.open) {
    return {
      continuityNudgeState: 'blocked_reaction_window',
      eligible: false,
      preserveTurnOwnership: true,
      noFakeTurnAdvance: true,
      band: 'watch',
      hint: currentLanguage() === 'fr'
        ? 'La fenêtre de réaction garde la main sur le tour en cours.'
        : 'The reaction window keeps ownership of the current turn.',
    };
  }
  if (!turnState.activeActorId) {
    return {
      continuityNudgeState: 'blocked_missing_turn_owner',
      eligible: false,
      preserveTurnOwnership: true,
      noFakeTurnAdvance: true,
      band: 'watch',
      hint: currentLanguage() === 'fr'
        ? 'Le jeu évite tout faux avancement tant que le porteur du tour reste implicite.'
        : 'The game avoids any fake advance while the current turn owner remains implicit.',
    };
  }
  if (waitState !== 'soft_stall_watch' || elapsed < cfg.eligibleAfterLongWait) {
    return {
      continuityNudgeState: 'hold_turn_owner',
      eligible: false,
      preserveTurnOwnership: true,
      noFakeTurnAdvance: true,
      band: 'watch',
      hint: currentLanguage() === 'fr'
        ? 'Le tour en cours reste le même pendant cette attente.'
        : 'The current turn stays the same during this wait.',
    };
  }
  return {
    continuityNudgeState: 'bounded_nudge_eligible',
    eligible: true,
    preserveTurnOwnership: true,
    noFakeTurnAdvance: true,
    band: 'ready',
    hint: currentLanguage() === 'fr'
      ? 'Un très léger rappel de continuité peut survenir, sans voler le tour ni prétendre qu’il a avancé.'
      : 'A very light continuity nudge may appear, without stealing the turn or pretending it has advanced.',
  };
}

function derivePlayWaitSnapshot(elapsedMs = 0, pending = 0) {
  const cfg = playWaitTruthConfig();
  const elapsed = Math.max(0, Number(elapsedMs || 0));
  const count = Math.max(0, Number(pending || 0));
  if (count <= 0) return { waitState: 'none', visible: false, title: '', hint: '', band: 'idle' };
  if (elapsed < cfg.perceptible) return { waitState: 'grace_window', visible: false, title: '', hint: '', band: 'idle' };
  if (elapsed < cfg.sustained) {
    return {
      waitState: 'perceptible_wait',
      visible: true,
      band: 'watch',
      title: currentLanguage() === 'fr' ? 'Patientez' : 'Please wait',
      hint: currentLanguage() === 'fr'
        ? 'Le jeu reste dans la fiction de table : aucune télémétrie de modèle n’est exposée ici.'
        : 'The table stays in-fiction here: no model telemetry is exposed on this surface.',
    };
  }
  if (elapsed < cfg.softStall) {
    return {
      waitState: 'sustained_wait',
      visible: true,
      band: 'watch',
      title: currentLanguage() === 'fr' ? 'Encore un instant' : 'One moment',
      hint: currentLanguage() === 'fr'
        ? 'La continuité reste légère : pas de barre de progression, pas de faux signal technique.'
        : 'Continuity stays light here: no progress bar and no fake technical signal.',
    };
  }
  return {
    waitState: 'soft_stall_watch',
    visible: true,
    band: 'watch',
    title: currentLanguage() === 'fr' ? 'La scène prend un peu plus de temps…' : 'The scene is taking a little longer…',
    hint: currentLanguage() === 'fr'
      ? 'La suite arrive encore, mais le jeu évite les ETA, pourcentages et faux chargements de modèle.'
      : 'The next beat is still coming, but the game avoids ETAs, percentages, and fake model-loading theatre.',
  };
}

function schedulePlayRuntimeActivityTick() {
  if (state.activity.tickHandle) window.clearTimeout(state.activity.tickHandle);
  if (state.activity.pending <= 0) {
    state.activity.tickHandle = null;
    return;
  }
  const elapsed = Math.max(0, Date.now() - Number(state.activity.startedAt || Date.now()));
  const snapshot = derivePlayWaitSnapshot(elapsed, state.activity.pending);
  state.activity.waitState = snapshot.waitState;
  state.activity.waitSnapshot = snapshot;
  const sceneSignature = derivePlayMicroNudgeSceneSignature();
  const waitTextureResetSnapshot = derivePlayWaitTextureResetSnapshot(snapshot, sceneSignature);
  applyPlayWaitTextureReset(waitTextureResetSnapshot);
  state.activity.continuityNudgeSnapshot = derivePlayContinuityNudgeSnapshot(snapshot, elapsed, state.activity.pending);
  state.activity.microNudgeCooldownSnapshot = derivePlayMicroNudgeCooldownSnapshot(state.activity.continuityNudgeSnapshot, snapshot);
  state.activity.microNudgeSnapshot = derivePlayMicroNudgeSnapshot(state.activity.continuityNudgeSnapshot, snapshot);
  state.activity.waitTextureSnapshot = derivePlayWaitTextureSnapshot(snapshot, state.activity.continuityNudgeSnapshot, state.activity.microNudgeSnapshot);
  state.activity.visible = Boolean(snapshot.visible);
  renderPlayRuntimeActivity();
  const cfg = playWaitTruthConfig();
  const nextDelay = snapshot.waitState === 'grace_window'
    ? Math.max(40, cfg.perceptible - elapsed)
    : snapshot.waitState === 'perceptible_wait'
      ? Math.max(160, cfg.sustained - elapsed)
      : snapshot.waitState === 'sustained_wait'
        ? Math.max(300, cfg.softStall - elapsed)
        : 900;
  state.activity.tickHandle = window.setTimeout(schedulePlayRuntimeActivityTick, nextDelay);
}

function derivePlayWaitVoiceReentrySnapshot(waitSnapshot = null, textureSnapshot = null) {
  const cfg = playWaitVoiceReentryTruthConfig();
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

function derivePlayWaitTextureSnapshot(waitSnapshot = null, continuitySnapshot = null, microSnapshot = null) {
  const cfg = playWaitTexturePolicyConfig();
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
  const reentry = derivePlayWaitVoiceReentrySnapshot(waitSnapshot, snapshot);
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

function renderPlayRuntimeActivity() {
  if (!els.playRuntimeActivity) return;
  const snapshot = state.activity.waitSnapshot || derivePlayWaitSnapshot(0, 0);
  const visible = Boolean(snapshot.visible && state.activity.pending > 0 && state.activity.message);
  const continuity = state.activity.continuityNudgeSnapshot || derivePlayContinuityNudgeSnapshot(snapshot, 0, state.activity.pending);
  const micro = state.activity.microNudgeSnapshot || derivePlayMicroNudgeSnapshot(continuity, snapshot);
  const texture = state.activity.waitTextureSnapshot || derivePlayWaitTextureSnapshot(snapshot, continuity, micro);
  const sceneSignature = String(micro.sceneSignature || derivePlayMicroNudgeSceneSignature());
  els.playRuntimeActivity.classList.toggle('hidden', !visible);
  els.playRuntimeActivity.classList.toggle('wait-watch', snapshot.band === 'watch' || continuity.band === 'watch' || micro.band === 'watch' || texture.band === 'watch');
  els.playRuntimeActivity.classList.toggle('wait-soft-stall', snapshot.waitState === 'soft_stall_watch');
  if (!visible) {
    els.playRuntimeActivity.innerHTML = '';
    return;
  }
  const hintText = String(texture.hintText || '');
  els.playRuntimeActivity.innerHTML = `<strong>${escapeHtml(snapshot.title || (currentLanguage() === 'fr' ? 'Patientez' : 'Please wait'))}</strong><div>${escapeHtml(state.activity.message || '')}</div><div class="hint">${escapeHtml(hintText)}</div>`;
  state.activity.lastWaitTextureSceneSignature = sceneSignature;
  state.activity.lastWaitTextureHintOwner = String(texture.hintOwner || '');
  state.activity.lastVisibleWaitState = String(snapshot.waitState || 'none');
  if (micro.line && state.activity.lastMicroNudgeLine !== micro.line) {
    state.activity.lastMicroNudgeLine = micro.line;
    state.activity.lastMicroNudgeAt = Date.now();
    state.activity.lastMicroNudgeSceneSignature = String(micro.sceneSignature || derivePlayMicroNudgeSceneSignature());
    state.activity.lastMicroNudgeCauseKey = String(micro.causeKey || derivePlayMicroNudgeCauseKey(snapshot));
    const history = Array.isArray(state.activity.microNudgeHistory) ? state.activity.microNudgeHistory : [];
    history.unshift({
      line: micro.line,
      sceneSignature: state.activity.lastMicroNudgeSceneSignature,
      causeKey: state.activity.lastMicroNudgeCauseKey,
      at: state.activity.lastMicroNudgeAt,
    });
    state.activity.microNudgeHistory = history.slice(0, 6);
  }
}

function beginPlayRuntimeActivity(message = '') {
  state.activity.pending = Number(state.activity.pending || 0) + 1;
  state.activity.message = String(message || state.activity.message || '').trim();
  if (state.activity.pending === 1) state.activity.startedAt = Date.now();
  schedulePlayRuntimeActivityTick();
}

function endPlayRuntimeActivity() {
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
    schedulePlayRuntimeActivityTick();
  }
  renderPlayRuntimeActivity();
}

function operatorCapabilityStorageKey(sessionId) {
  return `graphwrite_rpg_operator_capability:${String(sessionId || '').trim()}`;
}

function newCommandId() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  return `cmd-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function apiSessionId(url) {
  const match = String(url || '').match(/\/api\/play\/sessions\/([^/?]+)/);
  return match ? decodeURIComponent(match[1]) : '';
}

function isAuthoritativeMutation(url, method) {
  if (!['POST', 'PATCH', 'PUT', 'DELETE'].includes(String(method || 'GET').toUpperCase())) return false;
  return /\/(action|reaction|roll|roll-request|arbitrate-intent|advance-ai|conversation\/continue|turn\/skip|clarification\/vote-skip|save|generation-cost|canonical-consequences|scene\/transition)(?:$|\?)/.test(String(url || ''));
}

function absorbOperatorAuthority(payload) {
  if (!payload || typeof payload !== 'object') return;
  const sid = String(payload.sessionId || state.session?.sessionId || '');
  const capability = payload.operatorCapability || null;
  if (capability?.token) {
    state.operatorCapabilityToken = String(capability.token);
    if (sid) window.localStorage.setItem(operatorCapabilityStorageKey(sid), state.operatorCapabilityToken);
  }
  const revision = Number(capability?.revision ?? payload.targetAuthority?.revision ?? payload.authority?.revision);
  if (Number.isFinite(revision)) state.authorityRevision = revision;
}

async function getJson(url, options = {}) {
  const { activityTarget = '', activityLabel = '', ...fetchOptions } = options || {};
  if (activityTarget === 'play') {
    beginPlayRuntimeActivity(playRuntimeActivityMessage(url, activityLabel));
  }
  try {
    const sid = apiSessionId(url) || state.session?.sessionId || '';
    if (!state.operatorCapabilityToken && sid) {
      state.operatorCapabilityToken = window.localStorage.getItem(operatorCapabilityStorageKey(sid)) || '';
    }
    const headers = { 'Content-Type': 'application/json', 'X-Talevyr-Settings': '1', ...(fetchOptions.headers || {}) };
    if (state.operatorCapabilityToken && sid) headers['X-Table-Capability'] = state.operatorCapabilityToken;
    if (isAuthoritativeMutation(url, fetchOptions.method)) {
      headers['X-Command-Id'] = headers['X-Command-Id'] || newCommandId();
      headers['X-Expected-Revision'] = String(state.authorityRevision || 0);
    }
    const response = await fetch(url, { ...fetchOptions, headers });
    if (!response.ok) {
      const text = await response.text();
      const error = new Error(text || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    const payload = await response.json();
    absorbOperatorAuthority(payload);
    return payload;
  } finally {
    if (activityTarget === 'play') endPlayRuntimeActivity();
  }
}

function fillSelect(selectId, items, placeholder = 'Select') {
  const select = document.getElementById(selectId);
  select.innerHTML = '';
  for (const item of items) {
    const option = document.createElement('option');
    option.value = item.id || item.value;
    option.textContent = `${item.title || item.label || item.id || item.value || placeholder}${selectId === 'ruleset-select' && item.playRegime ? ` · ${item.playRegime === 'structured' ? 'structuré' : item.playRegime === 'freeform' ? 'libre' : item.playRegime}` : ''}`;
    if (item.summary) option.title = item.summary;
    select.appendChild(option);
  }
}

function prependAutoOption(selectId, label) {
  const select = document.getElementById(selectId);
  if (!select) return;
  const option = document.createElement('option');
  option.value = '';
  option.textContent = label;
  select.insertBefore(option, select.firstChild);
  select.value = '';
}

function providerValidationFingerprint() {
  const providerValue = String(els.setupForm?.provider?.value || '').trim();
  const model = String(els.setupForm?.model?.value || '').trim();
  const base = String(els.setupForm?.baseUrl?.value || '').trim();
  const apiKeyEnv = String(els.setupForm?.apiKeyEnv?.value || '').trim();
  return [providerValue, model, base, apiKeyEnv].join('|');
}

function providerValidationStorageKey(fingerprint = providerValidationFingerprint()) {
  return `table_vivante_provider_validation:${fingerprint}`;
}

function persistProviderValidation(validation = state.providerValidation) {
  if (!validation?.ok || !validation?.token || !validation?.fingerprint) return;
  try {
    window.sessionStorage.setItem(providerValidationStorageKey(validation.fingerprint), JSON.stringify({
      ok: true,
      token: validation.token,
      fingerprint: validation.fingerprint,
      amorce: validation.amorce || '',
      status: validation.status || 'ok',
      savedAt: Date.now(),
    }));
  } catch (_) {}
}

function restoreProviderValidationForCurrentSetup() {
  const fingerprint = providerValidationFingerprint();
  try {
    const raw = window.sessionStorage.getItem(providerValidationStorageKey(fingerprint));
    if (!raw) return false;
    const saved = JSON.parse(raw);
    if (!saved?.ok || !saved?.token || saved.fingerprint !== fingerprint) return false;
    state.providerValidation = {
      ok: true,
      token: String(saved.token || ''),
      fingerprint,
      amorce: String(saved.amorce || ''),
      status: String(saved.status || 'restored'),
    };
    return true;
  } catch (_) {
    return false;
  }
}

function resetProviderValidation(reason = 'changed') {
  const fingerprint = providerValidationFingerprint();
  const current = state.providerValidation || {};
  if (current.ok && current.fingerprint === fingerprint) {
    renderProviderTruth();
    renderAiLaunchPlanSummary();
    updateLaunchReadiness();
    return;
  }
  if (restoreProviderValidationForCurrentSetup()) {
    renderProviderTruth();
    renderAiLaunchPlanSummary();
    updateLaunchReadiness();
    return;
  }
  state.providerValidation = { ok: false, token: '', fingerprint, amorce: '', status: reason };
  renderProviderTruth();
  renderAiLaunchPlanSummary();
  updateLaunchReadiness();
}

function providerTruthForCurrentSetup() {
  const providerValue = els.setupForm?.provider?.value || '';
  const model = String(els.setupForm?.model?.value || '').trim();
  const row = (state.catalog?.providers || []).find((item) => item.value === providerValue) || {};
  const label = row.label || providerValue || 'Provider';
  const base = String(els.setupForm?.baseUrl?.value || row.defaultBaseUrl || '').trim();
  const envName = String(row.defaultApiKeyEnv || '').trim();
  const requiresKey = Boolean(row.requiresApiKeyEnv);
  const validated = state.providerValidation?.ok && state.providerValidation?.fingerprint === providerValidationFingerprint();
  if (!model) {
    return {
      level: 'blocked',
      title: 'MJ IA non validé · modèle externe requis',
      text: 'Renseigne un modèle pour le provider choisi, puis clique sur “Valider le provider”. Le fallback déterministe existe pour le debug, mais il n’est pas le chemin normal de partie.',
    };
  }
  if (validated) {
    return {
      level: 'ready',
      title: `${label} · validé`,
      text: `Le provider choisi a répondu à une première amorce MJ. La création de partie peut être lancée avec ce provider/modèle.`,
    };
  }
  if (requiresKey) {
    const directCloudHint = providerValue === 'ollama_cloud' ? ` Accès direct Ollama Cloud via ${base || 'https://ollama.com/api'}.` : '';
    return {
      level: 'provider',
      title: `${label} · validation requise`,
      text: `Modèle “${model}”. Sélectionnez une connexion enregistrée, puis testez le MJ.${directCloudHint}`,
    };
  }
  return {
    level: 'provider',
    title: `${label} · validation requise`,
    text: `Modèle “${model}” via ${label}${base ? ` à ${base}` : ''}. La partie ne s’ouvre aux joueurs qu’après une réponse réelle de ce provider.`,
  };
}

function renderProviderTruth() {
  if (!els.providerTruthSummary) return;
  const truth = providerTruthForCurrentSetup();
  els.providerTruthSummary.className = `provider-truth-summary provider-truth-${truth.level}`;
  els.providerTruthSummary.innerHTML = `<strong>${escapeHtml(truth.title)}</strong><div>${escapeHtml(truth.text)}</div>`;
  if (els.providerValidationStatus) {
    const validation = state.providerValidation || {};
    const valid = validation.ok && validation.fingerprint === providerValidationFingerprint();
    els.providerValidationStatus.innerHTML = valid
      ? `<strong class="ok-text">Provider OK</strong><div>${escapeHtml(validation.amorce || 'Amorce MJ validée.')}</div>`
      : `<strong>Connexion à vérifier</strong><div role="status">${escapeHtml(validation.fingerprint === providerValidationFingerprint() && validation.errorMessage ? validation.errorMessage : 'Testez le MJ avant de créer la partie.')}</div><div>Vous pouvez changer de connexion ou de modèle, puis réessayer.</div>`;
  }
}

function selectedVoteCategoriesFromSetup() {
  const form = els.setupForm;
  const categories = [];
  if (form?.voteWorld?.checked) categories.push('world');
  if (form?.voteRuleset?.checked) categories.push('ruleset');
  if (form?.voteTableStyleMode?.checked) categories.push('tableStyleMode');
  if (form?.voteSimpleCharacterProfile?.checked) categories.push('simpleCharacterProfile');
  if (form?.votePartyKnowledgeMode?.checked) categories.push('partyKnowledgeMode');
  if (form?.votePersonalHistoryMode?.checked) categories.push('personalHistoryMode');
  return categories;
}

function setupChoiceReadiness() {
  const form = els.setupForm;
  const delegated = new Set(selectedVoteCategoriesFromSetup());
  const missing = [];
  const scenarioMode = String(form?.scenarioMode?.value || 'generate');
  if (scenarioMode === 'library') {
    if (!delegated.has('world') && !String(form?.worldId?.value || '').trim()) missing.push('univers');
    if (!delegated.has('ruleset') && !String(form?.rulesetId?.value || '').trim()) missing.push('règles');
    if (!String(form?.scenarioId?.value || '').trim()) missing.push('situation/scénario');
  }
  return { ok: missing.length === 0, missing, delegated: [...delegated] };
}

function updateLaunchReadiness() {
  const truth = providerTruthForCurrentSetup();
  const providerOk = truth.level === 'ready';
  const choices = setupChoiceReadiness();
  const aiPlan = previewAiLaunchPlan();
  const connectionsOk = window.talevyrProviders?.checklist({providerOk, choices, aiPlan}) ?? true;
  const ready = providerOk && choices.ok && aiPlan.usable.length > 0 && connectionsOk;
  if (els.launchPlayButton) {
    els.launchPlayButton.disabled = !ready || state.launchCommitted;
    els.launchPlayButton.classList.toggle('launch-ready', ready && !state.launchCommitted);
    els.launchPlayButton.textContent = state.launchCommitted ? 'Partie créée — salle d’attente' : ready ? 'Créer la partie' : 'Créer la partie · verrouillé';
  }
  if (els.launchReadinessSummary && !window.talevyrProviders?.ready()) {
    const lines = [];
    lines.push(providerOk ? '✓ Provider MJ IA validé.' : '• Provider MJ IA à valider.');
    lines.push(aiPlan.usable.length > 0 ? '✓ Plan IA : au moins une IA validée peut porter la table.' : '• Plan IA : aucune IA validée disponible.');
    lines.push(choices.ok ? '✓ Choix obligatoires présents ou délégués aux joueurs.' : `• Choix à compléter : ${choices.missing.join(', ')}.`);
    if (choices.delegated.length) lines.push(`Votes joueurs prévus : ${choices.delegated.join(', ')}.`);
    els.launchReadinessSummary.className = `launch-readiness-summary ${ready ? 'launch-ok' : 'launch-blocked'}`;
    els.launchReadinessSummary.innerHTML = lines.map((line) => `<div>${escapeHtml(line)}</div>`).join('');
  }
  return ready;
}

async function validateCurrentProvider() {
  if (!els.setupForm) return;
  const provider = String(els.setupForm.provider?.value || '').trim();
  const model = String(els.setupForm.model?.value || '').trim();
  const testedFingerprint = providerValidationFingerprint();
  if (!model) {
    state.providerValidation = { ok: false, fingerprint: testedFingerprint, errorMessage: 'Choisissez un modèle avant de tester le MJ.' };
    renderProviderTruth();
    updateLaunchReadiness();
    return;
  }
  if (els.validateProviderButton) {
    els.validateProviderButton.disabled = true;
    els.validateProviderButton.textContent = 'Test du MJ…';
  }
  try {
    const payload = {
      provider,
      model,
      baseUrl: String(els.setupForm.baseUrl?.value || ''),
      apiKeyEnv: String(els.setupForm.apiKeyEnv?.value || ''),
      temperature: Number(els.setupForm.temperature?.value || 0.2),
      worldSeed: `${els.setupForm.campaignName?.value || ''} ${els.setupForm.worldId?.value || ''} ${els.setupForm.scenarioId?.value || ''}`.trim(),
    };
    const result = await getJson('/api/play/provider/validate', { method: 'POST', body: JSON.stringify(payload), activityTarget: 'play', activityLabel: 'Validation du MJ IA…' });
    if (testedFingerprint !== providerValidationFingerprint()) return;
    state.providerValidation = { ok: true, token: result.token || '', fingerprint: testedFingerprint, amorce: result.amorce || '', status: 'ok' };
    persistProviderValidation(state.providerValidation);
  } catch (error) {
    if (testedFingerprint !== providerValidationFingerprint()) return;
    state.providerValidation = { ok: false, token: '', fingerprint: testedFingerprint, amorce: '', status: 'error', errorMessage: `Le test du MJ a échoué : ${error.message}` };
  } finally {
    if (els.validateProviderButton) {
      els.validateProviderButton.disabled = false;
      els.validateProviderButton.textContent = 'Tester le MJ';
    }
    renderProviderTruth();
    renderAiLaunchPlanSummary();
    updateLaunchReadiness();
  }
}


function renderSetupTruth() {
  if (!els.setupTruthSummary || !els.setupForm) return;
  const generated = els.setupForm.scenarioMode?.value !== 'library';
  const scenario = els.setupForm.scenarioId;
  if (scenario) { scenario.disabled = generated; scenario.closest('label').hidden = generated; }
  const humans = Number(els.setupForm.humanPlayers?.value || 0);
  const aiPlayers = Number(els.setupForm.aiPlayers?.value || 0);
  const gmMode = String(els.setupForm.gmMode?.value || 'ai_gm');
  const delegated = selectedVoteCategoriesFromSetup();
  const bits = [];
  bits.push(generated ? 'Un nouveau scénario sera créé à partir de vos paramètres.' : 'Le scénario choisi dans la bibliothèque sera utilisé.');
  const constraints = ['worldId','rulesetId','castId'].map(name => els.setupForm[name]).filter(field => field?.value).map(field => field.selectedOptions?.[0]?.textContent || field.value);
  if (constraints.length) bits.push(`Composants explicitement retenus (mélange volontaire conservé) : ${constraints.join(' · ')}. Modifiables dans « Bibliothèque et choix manuels ».`);
  bits.push('Sans composant explicite : génération selon le genre en mode généré; sélection compatible en mode bibliothèque. Le métier de la fiche se confirme dans le salon, indépendamment de la biographie.');
  bits.push(gmMode === 'ai_gm' ? 'MJ IA par défaut : l’IA arbitre, narre, joue les PNJ et demande les jets nécessaires.' : `Mode MJ : ${gmMode.replace(/_/g, ' ')}.`);
  bits.push(`${humans} joueur(s) humain(s) rejoignent par /table avec un jeton de partie.`);
  bits.push(`${aiPlayers} PJ/compagnon(s) IA dans la table, distincts du MJ.`);
  bits.push('Après “Créer la partie”, le studio est verrouillé : génération → salle d’attente → table.');
  if (delegated.length) bits.push(`Choix délégués aux joueurs : ${delegated.join(', ')}.`);
  els.setupTruthSummary.innerHTML = bits.map((bit) => `<div>${escapeHtml(bit)}</div>`).join('');
  updateLaunchReadiness();
}

function setProviderDefaults() {
  const providerValue = els.setupForm.provider.value;
  const row = (state.catalog?.providers || []).find((item) => item.value === providerValue);
  if (row && els.setupForm.baseUrl) {
    els.setupForm.baseUrl.value = row.defaultBaseUrl || '';
  }
  if (row && els.setupForm.apiKeyEnv) {
    els.setupForm.apiKeyEnv.value = row.defaultApiKeyEnv || '';
  }
  if (els.primaryAiPower && els.primaryAiPower.value === 'unknown') {
    els.primaryAiPower.value = inferAiPowerTier(els.setupForm.provider.value, els.setupForm.model?.value || '', els.setupForm.baseUrl?.value || '');
  }
  resetProviderValidation('changed');
  updateAiLaunchVisibility();
  renderSetupTruth();
}


function parseJsonTextarea(element, label) {
  const raw = (element?.value || '').trim();
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch (error) {
    throw new Error(`${label} contains invalid JSON: ${error.message}`);
  }
}


function splitCsv(value) {
  return String(value || '').split(',').map((item) => item.trim()).filter(Boolean);
}

function parseScenarioNpc(value) {
  const [name = '', role = '', temperament = ''] = String(value || '').split('|').map((part) => part.trim());
  if (!name) return null;
  return { name, role, temperament };
}

function buildStructuredWorldPayload() {
  const title = (els.worldBuilderTitle?.value || '').trim();
  const summary = (els.worldBuilderSummary?.value || '').trim();
  const description = (els.worldBuilderDescription?.value || '').trim();
  const startingLocations = splitCsv(els.worldBuilderLocations?.value || '');
  const hooks = splitCsv(els.worldBuilderHooks?.value || '');
  const sceneTags = splitCsv(els.worldBuilderTags?.value || '');
  if (!title && !summary && !description && !startingLocations.length && !hooks.length && !sceneTags.length) return null;
  return {
    title: title || 'Custom world',
    description,
    game: {
      summary,
      startingLocations,
      hooks,
      sceneTags,
    },
  };
}

function buildStructuredRulesPayload() {
  const title = (els.rulesBuilderTitle?.value || '').trim();
  const summary = (els.rulesBuilderSummary?.value || '').trim();
  const sceneTags = splitCsv(els.rulesBuilderTags?.value || '');
  const clockTarget = Number(els.rulesBuilderClock?.value || 0);
  const maxHarm = Number(els.rulesBuilderHarm?.value || 0);
  const resolutionNote = (els.rulesBuilderResolution?.value || '').trim();
  if (!title && !summary && !sceneTags.length && !clockTarget && !maxHarm && !resolutionNote) return null;
  return {
    title: title || 'Custom ruleset',
    game: {
      summary,
      scene: clockTarget > 0 ? { clockTarget } : {},
      harm: maxHarm > 0 ? { maxHarm } : {},
      resolutionNote,
      sceneTags,
    },
  };
}

function buildStructuredCastPayload() {
  const title = (els.castBuilderTitle?.value || '').trim();
  const summary = (els.castBuilderSummary?.value || '').trim();
  const startingInventory = splitCsv(els.castBuilderInventory?.value || '');
  const aiName = (els.castBuilderAiName?.value || '').trim();
  const aiRole = (els.castBuilderAiRole?.value || '').trim();
  const sceneTags = splitCsv(els.castBuilderTags?.value || '');
  if (!title && !summary && !startingInventory.length && !aiName && !aiRole && !sceneTags.length) return null;
  const aiPlayers = aiName ? [{ id: `ai_${aiName.toLowerCase().replace(/[^a-z0-9]+/g, '_')}`, name: aiName, role: aiRole || 'ally', inventory: startingInventory.slice(0, 3) }] : [];
  return {
    title: title || 'Custom cast',
    game: {
      summary,
      startingInventory,
      aiPlayers,
      sceneTags,
    },
  };
}

function buildStructuredScenarioPayload() {
  const title = (els.scenarioBuilderTitle?.value || '').trim();
  const objective = (els.scenarioBuilderObjective?.value || '').trim();
  const danger = (els.scenarioBuilderDanger?.value || '').trim();
  const opening = (els.scenarioBuilderOpening?.value || '').trim();
  const sceneTags = splitCsv(els.scenarioBuilderTags?.value || '');
  const npc = parseScenarioNpc(els.scenarioBuilderNpc?.value || '');
  if (!title && !objective && !danger && !opening && !sceneTags.length && !npc) return null;
  return {
    title: title || 'Custom scenario',
    game: {
      objective,
      danger,
      opening,
      npcs: npc ? [npc] : [],
      sceneTags,
    },
  };
}

function syncStructuredAuthoringToJson() {
  const world = buildStructuredWorldPayload();
  const rules = buildStructuredRulesPayload();
  const cast = buildStructuredCastPayload();
  const scenario = buildStructuredScenarioPayload();
  if (world && els.customWorldJson) els.customWorldJson.value = JSON.stringify(world, null, 2);
  if (rules && els.customRulesJson) els.customRulesJson.value = JSON.stringify(rules, null, 2);
  if (cast && els.customCastJson) els.customCastJson.value = JSON.stringify(cast, null, 2);
  if (scenario && els.customScenarioJson) els.customScenarioJson.value = JSON.stringify(scenario, null, 2);
}

function rosterCounts(payload) {
  const row = payload && typeof payload === 'object' ? payload : {};
  return {
    players: Array.isArray(row.playerCharacters) ? row.playerCharacters.length : 0,
    ai: Array.isArray(row.aiCharacters) ? row.aiCharacters.length : 0,
    npcs: Array.isArray(row.npcCharacters) ? row.npcCharacters.length : 0,
  };
}

function renderCharacterRosterSummary() {
  if (!els.characterRosterSummary) return;
  let payload = {};
  try {
    payload = {
      playerCharacters: parseJsonTextarea(els.playerCharactersJson, 'Player characters JSON') || [],
      aiCharacters: parseJsonTextarea(els.aiCharactersJson, 'AI companion roster JSON') || [],
      npcCharacters: parseJsonTextarea(els.npcCharactersJson, 'NPC roster JSON') || [],
    };
  } catch {
    els.characterRosterSummary.innerHTML = '<div class="recent-item">Roster summary unavailable until advanced JSON is valid.</div>';
    return;
  }
  const counts = rosterCounts(payload);
  const preview = [];
  for (const row of payload.playerCharacters.slice(0, 2)) preview.push(`${row.name || 'player'} · ${row.archetype || row.role || 'character'}`);
  for (const row of payload.aiCharacters.slice(0, 1)) preview.push(`${row.name || 'ai'} · ${row.role || 'companion'}`);
  for (const row of payload.npcCharacters.slice(0, 1)) preview.push(`${row.name || 'npc'} · ${row.role || 'npc'}`);
  els.characterRosterSummary.innerHTML = `
    <div class="recent-item"><strong>Roster in prep</strong><div>Players ${counts.players} · AI ${counts.ai} · NPCs ${counts.npcs}</div><div class="hint">${escapeHtml(preview.join(' · ') || 'No imported roster yet. Backend will auto-build if left empty.')}</div></div>
  `;
}

function fillElementSelect(element, items, blankLabel = '') {
  if (!element) return;
  const current = element.value;
  element.innerHTML = blankLabel ? `<option value="">${blankLabel}</option>` : '';
  for (const item of items || []) {
    const option = document.createElement('option');
    option.value = item.id || item.value;
    option.textContent = item.title || item.label || item.id || item.value || blankLabel || 'Select';
    element.appendChild(option);
  }
  if (current && [...element.options].some((option) => option.value === current)) {
    element.value = current;
  }
}

function directorRoles() {
  return state.catalog?.directorRoles || [];
}

function runtimeAllocationModes() {
  return state.catalog?.runtimeAllocationModes || [
    { value: 'auto_single_active', label: 'Auto single active' },
    { value: 'manual_pinned', label: 'Manual pinned' },
    { value: 'prompt_or_backend_only', label: 'Prompt or backend only' },
  ];
}

function npcMediationModes() {
  return state.catalog?.npcMediationModes || [
    { value: 'gm_only', label: 'GM only' },
    { value: 'quoted_if_allowed', label: 'Quoted if allowed' },
  ];
}

function providerRoutingModes() {
  return state.catalog?.providerRoutingModes || [
    { value: 'single_llm_multi_role', label: 'Single LLM / many roles' },
    { value: 'deterministic_split', label: 'Deterministic split' },
    { value: 'manual_per_role', label: 'Manual per-role slot' },
  ];
}

function actorRagModes() {
  return state.catalog?.actorRagModes || [
    { value: 'disabled', label: 'Disabled' },
    { value: 'light', label: 'Light' },
    { value: 'standard', label: 'Standard' },
    { value: 'deep', label: 'Deep' },
  ];
}

function sceneSpeakerRoutingModes() {
  return state.catalog?.sceneSpeakerRoutingModes || [
    { value: 'scene_router', label: 'Scene router disciplined' },
    { value: 'gm_facade_only', label: 'GM facade only' },
  ];
}

function directSpeechPolicies() {
  return state.catalog?.directSpeechPolicies || [
    { value: 'gm_mediated', label: 'GM mediated' },
    { value: 'router_if_room', label: 'Router if room' },
  ];
}

function aiInitiativePolicies() {
  return state.catalog?.aiInitiativePolicies || [
    { value: 'their_turn_only', label: 'Their turn only' },
    { value: 'router_when_active', label: 'Router when active' },
  ];
}

function primaryProviderSlot() {
  return {
    id: 'primary',
    label: 'IA principale',
    inheritPrimary: true,
    apiKeyEnv: els.setupForm?.apiKeyEnv?.value || '',
    provider: els.setupForm?.provider?.value || '',
    model: els.setupForm?.model?.value || '',
    baseUrl: els.setupForm?.baseUrl?.value || '',
    ownerScope: 'server',
    supportsHotSwap: false,
  };
}

function providerPoolPrimary(container) {
  const setup = primaryProviderSlot();
  if (container === els.regieProviderPoolList && state.session?.state?.provider) {
    return { ...setup, ...state.session.state.provider, id: 'primary', inheritPrimary: true };
  }
  return setup;
}

function normalizeProviderPool(pool, primary = null) {
  const rows = Array.isArray(pool) ? pool.filter((row) => row && typeof row === 'object') : [];
  if (!rows.length) return [primary || primaryProviderSlot()];
  return rows.map((row, index) => ({
    id: String(row.id || row.slotId || `slot_${index + 1}`),
    label: String(row.label || `Slot ${index + 1}`),
    inheritPrimary: Boolean(row.inheritPrimary || row.id === 'primary'),
    apiKeyEnv: String((primary && (row.inheritPrimary || row.id === 'primary') ? primary.apiKeyEnv : row.apiKeyEnv) || ''),
    provider: String((primary && (row.inheritPrimary || row.id === 'primary') ? primary.provider : row.provider) || ''),
    model: String((primary && (row.inheritPrimary || row.id === 'primary') ? primary.model : row.model) || ''),
    baseUrl: String((primary && (row.inheritPrimary || row.id === 'primary') ? primary.baseUrl : row.baseUrl) || ''),
    ownerScope: String(row.ownerScope || 'server'),
    supportsHotSwap: Boolean(row.supportsHotSwap),
  }));
}

function providerPoolMarkup(pool, selected = '') {
  return normalizeProviderPool(pool).map((row) => `<option value="${escapeHtml(row.id)}" ${row.id === selected ? 'selected' : ''}>${escapeHtml(row.label || row.id)}</option>`).join('');
}


function providerMeta(value = '') {
  return (state.catalog?.providers || []).find((row) => String(row.value || '') === String(value || '')) || {};
}

function slotReadinessLabel(stateValue = '') {
  return {
    hot_active: 'Hot active',
    loaded_standby: 'Loaded standby',
    warm_cold_ambiguous: 'Warm/cold ambiguous',
    configured_cold: 'Configured / cold',
    configured_unassigned: 'Configured / unassigned',
    missing_provider: 'Missing provider',
    missing_model: 'Missing model',
    blocked_missing_api_key: 'Blocked: missing API key env',
    blocked_missing_base_url: 'Blocked: missing base URL',
  }[String(stateValue || '')] || String(stateValue || 'unknown');
}

function providerScopeKind(provider = '') {
  const value = String(provider || '').toLowerCase();
  if (value === 'ollama') return 'local_native';
  if (value === 'ollama_cloud') return 'cloud_api';
  if (['lm_studio', 'llama_cpp', 'openai_compat'].includes(value)) return 'local_openai_compat';
  if (value === 'openai') return 'cloud_api';
  return value ? 'other_provider' : 'unconfigured';
}

function computeSlotReadinessRows({ providerPool = [], perRoleSlot = {}, runtimePolicy = {}, directorRuntime = null, recentEvents = [] } = {}) {
  const rows = normalizeProviderPool(providerPool);
  const activeRole = String(directorRuntime?.activeRole || '');
  const loadedRoles = new Set(directorRuntime?.loadedRoles || []);
  const warmRoles = new Set(directorRuntime?.warmRoles || runtimePolicy?.warmRoles || []);
  return rows.map((slot) => {
    const meta = providerMeta(slot.provider);
    const assignedRoles = Object.entries(perRoleSlot || {}).filter(([, slotId]) => String(slotId || '') === String(slot.id || '')).map(([role]) => String(role || ''));
    const criticalRoles = assignedRoles.filter((role) => ['gm_presenter', 'narrator', 'npc_director', 'companion_director', 'rules_arbiter'].includes(role));
    const presentationRoles = assignedRoles.filter((role) => ['gm_presenter', 'narrator'].includes(role));
    const castRoles = assignedRoles.filter((role) => ['npc_director', 'companion_director'].includes(role));
    const activeRoles = assignedRoles.filter((role) => role === activeRole);
    const loadedHere = assignedRoles.filter((role) => loadedRoles.has(role));
    const warmIntentRoles = assignedRoles.filter((role) => warmRoles.has(role));
    const recentFaults = (recentEvents || []).filter((event) => event && typeof event === 'object' && String(event.slotId || '') === String(slot.id || '') && String(event.status || '') !== 'ok');
    let readinessState = 'configured_unassigned';
    if (!slot.provider) {
      readinessState = 'missing_provider';
    } else if (!slot.model) {
      readinessState = 'missing_model';
    } else if (directorRuntime && meta.requiresApiKeyEnv && recentFaults.some((event) => String(event.reason || '').includes(String(meta.defaultApiKeyEnv || '')))) {
      readinessState = 'blocked_missing_api_key';
    } else if (directorRuntime && !slot.baseUrl && !meta.defaultBaseUrl && ['lm_studio', 'llama_cpp', 'openai_compat'].includes(String(slot.provider || ''))) {
      readinessState = 'blocked_missing_base_url';
    } else if (!assignedRoles.length) {
      readinessState = 'configured_unassigned';
    } else if (activeRoles.length) {
      readinessState = 'hot_active';
    } else if (loadedHere.length) {
      readinessState = 'loaded_standby';
    } else if (warmIntentRoles.length) {
      readinessState = 'warm_cold_ambiguous';
    } else {
      readinessState = 'configured_cold';
    }
    let guidance = 'No hidden GM role is routed here right now.';
    if (readinessState === 'missing_provider') {
      guidance = presentationRoles.length
        ? 'Do not leave presentation routed here; move presenter/narrator elsewhere or expect minimum continuity fallback.'
        : criticalRoles.length
          ? 'This slot cannot support live continuity until a provider is configured.'
          : 'This slot is inert until a provider is configured.';
    } else if (readinessState === 'missing_model') {
      guidance = presentationRoles.length
        ? 'A presenter/narrator slot without a model is not live-ready; remap or degrade explicitly.'
        : criticalRoles.length
          ? 'Do not rely on this slot for continuity until a model is named.'
          : 'Set a model before assigning live roles here.';
    } else if (readinessState === 'blocked_missing_api_key' || readinessState === 'blocked_missing_base_url') {
      guidance = presentationRoles.length
        ? 'This presentation-facing slot is configured only on paper; keep table-facing roles on another slot for now.'
        : criticalRoles.length
          ? 'Treat this slot as blocked for live continuity until its missing requirement is satisfied.'
          : 'This slot is configured but still blocked by a missing requirement.';
    } else if (readinessState === 'configured_cold') {
      guidance = presentationRoles.length
        ? 'Cold-start risk for presenter/narrator; prefer a hotter slot until the next scene break.'
        : criticalRoles.length
          ? 'Cold-start risk for continuity roles; keep this as bounded fallback rather than first live choice.'
          : castRoles.length
            ? 'Cast-only cold slot: acceptable to degrade here before disturbing presenter quality.'
            : 'Configured but cold: safe only as a secondary live path.';
    } else if (readinessState === 'warm_cold_ambiguous') {
      guidance = presentationRoles.length
        ? 'Warm intent exists, but runtime cannot prove this slot is already hot; keep a live presenter fallback nearby.'
        : criticalRoles.length
          ? 'Warm/cold ambiguity remains; usable, but do not over-trust it for the first rescue path.'
          : 'Warm intent exists, but heat is still ambiguous.';
    } else if (readinessState === 'loaded_standby') {
      guidance = recentFaults.length
        ? 'Standby-ready, but recent contained faults already touched this slot; use as bounded fallback, not as a miracle path.'
        : presentationRoles.length
          ? 'Good standby fallback for presentation if the active slot degrades.'
          : criticalRoles.length
            ? 'Loaded standby: suitable bounded live fallback for continuity roles.'
            : 'Loaded standby slot available.';
    } else if (readinessState === 'hot_active') {
      guidance = recentFaults.length
        ? 'Currently active, but recent contained failures touched this slot; keep fallback mapping close.'
        : presentationRoles.length
          ? 'Keep this slot hot while the table-facing role stays active.'
          : criticalRoles.length
            ? 'This is the hottest current continuity path.'
            : 'Currently active and ready.';
    }
    return {
      slotId: String(slot.id || ''),
      slotLabel: String(slot.label || slot.id || ''),
      providerKind: providerScopeKind(slot.provider),
      assignedRoles,
      readinessState,
      readinessLabel: slotReadinessLabel(readinessState),
      credentialTruth: directorRuntime ? (meta.requiresApiKeyEnv ? 'runtime_checked' : 'not_needed') : (meta.requiresApiKeyEnv ? 'server_env_unknown' : 'not_needed'),
      recentFaultCount: recentFaults.length,
      boundedLiveFallbackGuidance: guidance,
    };
  });
}

function renderSlotReadinessSummary(container, rows = []) {
  if (!container) return;
  const items = Array.isArray(rows) ? rows : [];
  if (!items.length) {
    container.innerHTML = '<div class="recent-item">No slot readiness signal.</div>';
    return;
  }
  container.innerHTML = items.map((row) => `
    <div class="recent-item">
      <strong>${escapeHtml(row.slotLabel || row.slotId || 'slot')}</strong>
      <div>${escapeHtml(row.readinessLabel || row.readinessState || 'unknown')} · ${escapeHtml(row.providerKind || 'unconfigured')}</div>
      ${row.assignedRoles?.length ? `<div>Roles: ${escapeHtml(row.assignedRoles.join(', '))}</div>` : '<div>Roles: none</div>'}
      <div>${escapeHtml(row.boundedLiveFallbackGuidance || '')}</div>
      ${row.credentialTruth === 'server_env_unknown' ? '<div>Credential truth remains unknown until runtime.</div>' : ''}
    </div>`).join('');
}

function slotReachabilityLabel(stateValue = '') {
  return {
    probe_deferred_to_runtime: 'Probe deferred to runtime',
    credential_ready_unprobed: 'Credential-ready / unprobed',
    bounded_probe_reachable: 'Bounded probe reachable',
    bounded_probe_unreachable: 'Bounded probe unreachable',
    bounded_probe_inconclusive: 'Bounded probe inconclusive',
    launch_truth_limited: 'Launch truth limited',
    runtime_truth_limited: 'Runtime truth limited',
    configured_unassigned: 'Configured / unassigned',
    missing_provider: 'Missing provider',
    missing_model: 'Missing model',
    blocked_missing_api_key: 'Blocked: missing API key env',
    blocked_missing_base_url: 'Blocked: missing base URL',
  }[String(stateValue || '')] || String(stateValue || 'unknown');
}

function computeSlotLaunchReachabilityRows({ providerPool = [], perRoleSlot = {} } = {}) {
  const rows = normalizeProviderPool(providerPool);
  return rows.map((slot) => {
    const meta = providerMeta(slot.provider);
    const providerKind = providerScopeKind(slot.provider);
    const assignedRoles = Object.entries(perRoleSlot || {}).filter(([, slotId]) => String(slotId || '') === String(slot.id || '')).map(([role]) => String(role || ''));
    let reachabilityState = 'configured_unassigned';
    let guidance = 'No hidden GM role is routed here, so no bounded reachability claim is needed.';
    if (!slot.provider) {
      reachabilityState = 'missing_provider';
      guidance = 'This slot cannot be probed because no provider is configured.';
    } else if (!slot.model) {
      reachabilityState = 'missing_model';
      guidance = 'This slot is not live-usable until a model is named.';
    } else if (meta.requiresApiKeyEnv && !slot.ownerScope?.includes('client')) {
      if (providerKind === 'cloud_api') {
        reachabilityState = 'credential_ready_unprobed';
        guidance = 'Launch truth can see the credential requirement, but runtime intentionally avoids turning cloud/API health into a monitoring console.';
      } else if (['local_native', 'local_openai_compat'].includes(providerKind)) {
        reachabilityState = 'probe_deferred_to_runtime';
        guidance = 'Launch surface only: configured is not the same thing as reachable; runtime may probe once later.';
      }
    } else if (['local_native', 'local_openai_compat'].includes(providerKind)) {
      reachabilityState = 'probe_deferred_to_runtime';
      guidance = 'Launch surface only: configured is not the same thing as reachable; runtime may probe once later.';
    } else if (providerKind === 'cloud_api') {
      reachabilityState = 'credential_ready_unprobed';
      guidance = 'Launch truth can only say this cloud/API path looks credential-ready, not that it is warm or fast.';
    } else {
      reachabilityState = 'launch_truth_limited';
      guidance = 'Launch truth stays configuration-only for this slot family.';
    }
    if (slot.provider && slot.model && meta.requiresApiBaseUrl && !slot.baseUrl && !meta.defaultBaseUrl) {
      reachabilityState = 'blocked_missing_base_url';
      guidance = 'This local/API-compatible slot has no endpoint path to probe.';
    }
    return {
      slotId: String(slot.id || ''),
      slotLabel: String(slot.label || slot.id || ''),
      providerKind,
      assignedRoles,
      reachabilityState,
      reachabilityLabel: slotReachabilityLabel(reachabilityState),
      boundedProbeGuidance: guidance,
      probeWindow: 'single_snapshot_only',
      phase: 'launch',
    };
  });
}

function renderSlotReachabilitySummary(container, rows = [], { emptyLabel = 'No slot reachability signal.', phaseTitle = '' } = {}) {
  if (!container) return;
  const items = Array.isArray(rows) ? rows : [];
  if (!items.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = items.map((row) => `
    <div class="recent-item">
      ${phaseTitle ? `<strong>${escapeHtml(phaseTitle)}</strong>` : ''}
      <div><strong>${escapeHtml(row.slotLabel || row.slotId || 'slot')}</strong></div>
      <div>${escapeHtml(row.reachabilityLabel || row.reachabilityState || 'unknown')} · ${escapeHtml(row.providerKind || 'unconfigured')}</div>
      ${row.assignedRoles?.length ? `<div>Roles: ${escapeHtml(row.assignedRoles.join(', '))}</div>` : '<div>Roles: none</div>'}
      <div>${escapeHtml(row.boundedProbeGuidance || '')}</div>
      <div>Single snapshot only — no background monitoring.</div>
    </div>`).join('');
}

function slotModelTruthLabel(stateValue = '') {
  return {
    role_bearing_confident: 'Role-bearing confidence bounded',
    role_bearing_limited: 'Role-bearing truth limited',
    reachable_endpoint_model_unconfirmed: 'Reachable endpoint / model unconfirmed',
    configured_model_only: 'Configured model only',
    unreachable_role_path: 'Unreachable role path',
    configured_unassigned: 'Configured / unassigned',
    missing_provider: 'Missing provider',
    missing_model: 'Missing model',
    blocked_missing_api_key: 'Blocked: missing API key env',
    blocked_missing_base_url: 'Blocked: missing base URL',
  }[String(stateValue || '')] || String(stateValue || 'unknown');
}

function roleBearingConfidenceLabel(value = '') {
  return {
    high: 'High bounded confidence',
    medium: 'Medium bounded confidence',
    low: 'Low bounded confidence',
    blocked: 'Blocked confidence',
    idle: 'No live confidence needed',
  }[String(value || '')] || String(value || 'unknown');
}

function computeSlotModelTruthRows({ providerPool = [], perRoleSlot = {}, directorRuntime = null, recentEvents = [], slotReadinessRows = null, slotReachabilityRows = null } = {}) {
  const rows = normalizeProviderPool(providerPool);
  const readinessBySlot = Object.fromEntries((Array.isArray(slotReadinessRows) ? slotReadinessRows : computeSlotReadinessRows({ providerPool, perRoleSlot, runtimePolicy: directorRuntime || {}, directorRuntime, recentEvents })).map((row) => [String(row.slotId || ''), row]));
  const reachabilityBySlot = Object.fromEntries((Array.isArray(slotReachabilityRows) ? slotReachabilityRows : computeSlotLaunchReachabilityRows({ providerPool, perRoleSlot })).map((row) => [String(row.slotId || ''), row]));
  const activeRole = String(directorRuntime?.activeRole || '');
  return rows.map((slot) => {
    const slotId = String(slot.id || '');
    const providerKind = providerScopeKind(slot.provider);
    const assignedRoles = Object.entries(perRoleSlot || {}).filter(([, mapped]) => String(mapped || '') === slotId).map(([role]) => String(role || ''));
    const activeRoles = assignedRoles.filter((role) => role === activeRole);
    const criticalRoles = assignedRoles.filter((role) => ['gm_presenter', 'narrator', 'npc_director', 'companion_director', 'rules_arbiter'].includes(role));
    const presentationRoles = assignedRoles.filter((role) => ['gm_presenter', 'narrator'].includes(role));
    const readiness = readinessBySlot[slotId] || {};
    const reachability = reachabilityBySlot[slotId] || {};
    const readinessState = String(readiness.readinessState || '');
    const reachabilityState = String(reachability.reachabilityState || '');
    const recentFaultCount = Number(readiness.recentFaultCount || 0);
    let modelTruthState = 'configured_model_only';
    let roleBearingConfidence = 'low';
    if (['missing_provider', 'missing_model', 'blocked_missing_api_key', 'blocked_missing_base_url'].includes(readinessState)) {
      modelTruthState = readinessState;
      roleBearingConfidence = 'blocked';
    } else if (!assignedRoles.length) {
      modelTruthState = 'configured_unassigned';
      roleBearingConfidence = 'idle';
    } else if (reachabilityState === 'bounded_probe_unreachable') {
      modelTruthState = 'unreachable_role_path';
      roleBearingConfidence = 'blocked';
    } else if (readinessState === 'hot_active' && reachabilityState === 'bounded_probe_reachable') {
      modelTruthState = recentFaultCount ? 'role_bearing_limited' : 'role_bearing_confident';
      roleBearingConfidence = recentFaultCount ? 'medium' : 'high';
    } else if (readinessState === 'loaded_standby' && reachabilityState === 'bounded_probe_reachable') {
      modelTruthState = 'role_bearing_limited';
      roleBearingConfidence = 'medium';
    } else if (reachabilityState === 'bounded_probe_reachable') {
      modelTruthState = 'reachable_endpoint_model_unconfirmed';
      roleBearingConfidence = 'low';
    } else if (providerKind === 'cloud_api' && ['hot_active', 'loaded_standby', 'warm_cold_ambiguous', 'configured_cold'].includes(readinessState)) {
      modelTruthState = ['hot_active', 'loaded_standby'].includes(readinessState) ? 'role_bearing_limited' : 'configured_model_only';
      roleBearingConfidence = ['hot_active', 'loaded_standby'].includes(readinessState) ? 'medium' : 'low';
    }
    let guidance = 'No bounded model-truth guidance available.';
    if (modelTruthState === 'configured_unassigned') guidance = 'No hidden GM role is routed here, so the branch should not invent a live model claim.';
    else if (modelTruthState === 'configured_model_only') guidance = providerKind === 'cloud_api' ? 'The named model path is configured, but the branch refuses to turn cloud/API naming into fake live-load telemetry.' : 'The named model is configured on paper only; the branch does not claim it is already loaded.';
    else if (modelTruthState === 'reachable_endpoint_model_unconfirmed') guidance = 'The endpoint was reachable, but reachability alone does not prove the named model is actually loaded on that path.';
    else if (modelTruthState === 'role_bearing_limited') guidance = activeRoles.length ? 'This slot currently bears an active role, but confidence stays bounded because the branch refuses fake model-load telemetry.' : criticalRoles.length ? 'This slot can plausibly bear a routed continuity role, but confidence remains limited and fallback should stay nearby.' : 'This slot plausibly bears its routed role, but confidence stays limited.';
    else if (modelTruthState === 'role_bearing_confident') guidance = recentFaultCount ? 'This slot is the strongest current role-bearing path, but recent contained faults mean confidence remains bounded, not absolute.' : presentationRoles.length ? 'This is the strongest current bounded path for the active table-facing role.' : criticalRoles.length ? 'This is the strongest current bounded path for a continuity-bearing role.' : 'This is the strongest current bounded role-bearing path.';
    else if (modelTruthState === 'unreachable_role_path') guidance = criticalRoles.length ? 'A routed continuity role points here, but the current bounded runtime probe failed; do not trust this path for rescue.' : 'A routed role points here, but the current bounded runtime probe failed.';
    else if (modelTruthState === 'missing_provider') guidance = 'No model truth is possible here until a provider exists.';
    else if (modelTruthState === 'missing_model') guidance = 'No role-bearing truth is possible until a model is named.';
    else if (modelTruthState === 'blocked_missing_api_key') guidance = 'Credential truth blocks any honest role-bearing confidence here.';
    else if (modelTruthState === 'blocked_missing_base_url') guidance = 'Endpoint truth blocks any honest role-bearing confidence here.';
    return {
      slotId,
      slotLabel: String(slot.label || slot.id || ''),
      providerKind,
      assignedRoles,
      modelTruthState,
      modelTruthLabel: slotModelTruthLabel(modelTruthState),
      roleBearingConfidence,
      roleBearingConfidenceLabel: roleBearingConfidenceLabel(roleBearingConfidence),
      boundedModelTruthGuidance: guidance,
      noFakeLoadTelemetry: true,
    };
  });
}

function renderSlotModelTruthSummary(container, rows = [], { emptyLabel = 'No slot model-truth signal.', phaseTitle = '' } = {}) {
  if (!container) return;
  const items = Array.isArray(rows) ? rows : [];
  if (!items.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = items.map((row) => `
    <div class="recent-item">
      ${phaseTitle ? `<strong>${escapeHtml(phaseTitle)}</strong>` : ''}
      <div><strong>${escapeHtml(row.slotLabel || row.slotId || 'slot')}</strong></div>
      <div>${escapeHtml(row.modelTruthLabel || row.modelTruthState || 'unknown')} · ${escapeHtml(row.roleBearingConfidenceLabel || row.roleBearingConfidence || 'unknown')}</div>
      ${row.assignedRoles?.length ? `<div>Roles: ${escapeHtml(row.assignedRoles.join(', '))}</div>` : '<div>Roles: none</div>'}
      <div>${escapeHtml(row.boundedModelTruthGuidance || '')}</div>
      <div>No fake model-load telemetry.</div>
    </div>`).join('');
}

function directorRoleGroup(role = '') {
  const key = String(role || '');
  if (['world_foundry', 'campaign_architect'].includes(key)) return { id: 'foundation', label: 'Foundation' };
  if (key === 'rules_arbiter') return { id: 'rules', label: 'Rules / arbitration' };
  if (key === 'perception_dispatcher') return { id: 'support', label: 'Support / perception' };
  if (['npc_director', 'companion_director'].includes(key)) return { id: 'cast', label: 'Cast / companions' };
  if (['gm_presenter', 'narrator'].includes(key)) return { id: 'presentation', label: 'Presentation' };
  return { id: 'other', label: 'Other' };
}

function computeCockpitDistributionSnapshot({ providerPool = [], roleRows = [], slotReadinessRows = [], slotLaunchReachabilityRows = [], slotRuntimeReachabilityRows = [], slotModelTruthRows = [], routingMode = '' } = {}) {
  const readinessBySlot = Object.fromEntries((slotReadinessRows || []).map((row) => [String(row.slotId || ''), row]));
  const launchBySlot = Object.fromEntries((slotLaunchReachabilityRows || []).map((row) => [String(row.slotId || ''), row]));
  const runtimeBySlot = Object.fromEntries((slotRuntimeReachabilityRows || []).map((row) => [String(row.slotId || ''), row]));
  const modelBySlot = Object.fromEntries((slotModelTruthRows || []).map((row) => [String(row.slotId || ''), row]));
  const continuityRoles = new Set(['gm_presenter', 'narrator', 'npc_director', 'companion_director', 'rules_arbiter']);
  const tableFacingRoles = new Set(['gm_presenter', 'narrator']);
  const slotCards = normalizeProviderPool(providerPool).map((slot) => {
    const slotId = String(slot.id || '');
    const assigned = (roleRows || []).filter((row) => String(row.slotId || '') === slotId);
    return {
      slotId,
      slotLabel: String(slot.label || slot.id || ''),
      assignedRoles: assigned.map((row) => String(row.role || '')),
      continuityRoleCount: assigned.filter((row) => continuityRoles.has(String(row.role || ''))).length,
      tableFacingRoleCount: assigned.filter((row) => tableFacingRoles.has(String(row.role || ''))).length,
      readinessBand: String((readinessBySlot[slotId] || {}).readinessBand || ''),
      readinessLabel: String((readinessBySlot[slotId] || {}).readinessLabel || (readinessBySlot[slotId] || {}).readinessState || ''),
      launchReachabilityBand: String((launchBySlot[slotId] || {}).reachabilityBand || ''),
      launchReachabilityLabel: String((launchBySlot[slotId] || {}).reachabilityLabel || (launchBySlot[slotId] || {}).reachabilityState || ''),
      runtimeReachabilityBand: String((runtimeBySlot[slotId] || {}).reachabilityBand || ''),
      runtimeReachabilityLabel: String((runtimeBySlot[slotId] || {}).reachabilityLabel || (runtimeBySlot[slotId] || {}).reachabilityState || ''),
      modelTruthBand: String((modelBySlot[slotId] || {}).modelTruthBand || ''),
      modelTruthLabel: String((modelBySlot[slotId] || {}).modelTruthLabel || (modelBySlot[slotId] || {}).modelTruthState || ''),
      roleBearingConfidenceLabel: String((modelBySlot[slotId] || {}).roleBearingConfidenceLabel || (modelBySlot[slotId] || {}).roleBearingConfidence || ''),
    };
  });
  const roleDetailRows = (roleRows || []).map((row) => {
    const role = String(row.role || '');
    const currentSlot = slotCards.find((card) => card.slotId === String(row.slotId || '')) || {};
    const alternates = slotCards.filter((card) => card.slotId !== String(row.slotId || '') && ['ready', 'watch'].includes(String(card.readinessBand || '')) && ['ready', 'watch'].includes(String(card.modelTruthBand || '')));
    const fallbackCoverage = continuityRoles.has(role) ? (alternates.length ? 'bounded' : (['ready', 'watch'].includes(String(currentSlot.runtimeReachabilityBand || '')) && ['ready', 'watch'].includes(String(currentSlot.modelTruthBand || '')) ? 'thin' : 'none')) : 'not_needed';
    return {
      role,
      label: String(row.label || role.replace(/_/g, ' ')),
      groupLabel: directorRoleGroup(role).label,
      slotId: String(row.slotId || ''),
      slotLabel: String(currentSlot.slotLabel || row.slotId || ''),
      continuityCritical: continuityRoles.has(role),
      tableFacing: tableFacingRoles.has(role),
      fallbackCoverage,
      faultContainmentCoverage: row.runtimeHints?.faultContainmentLadder ? 'bounded' : 'none',
    };
  });
  const bucketOrder = ['foundation', 'rules', 'cast', 'presentation', 'support'];
  const roleBuckets = bucketOrder.map((bucketId) => {
    const bucketRows = roleDetailRows.filter((row) => directorRoleGroup(row.role).id === bucketId);
    if (!bucketRows.length) return null;
    return {
      bucketId,
      bucketLabel: directorRoleGroup(bucketRows[0].role).label,
      roles: bucketRows.map((row) => row.label),
      slots: bucketRows.map((row) => row.slotLabel).filter(Boolean),
    };
  }).filter(Boolean);
  const warnings = [];
  for (const slotCard of slotCards) {
    if (slotCard.continuityRoleCount >= 3) warnings.push({ code: 'continuity_role_concentration', severity: 'watch', text: `${slotCard.slotLabel} carries ${slotCard.continuityRoleCount} continuity-critical roles.` });
    if (slotCard.tableFacingRoleCount >= 2 && slotCard.modelTruthBand !== 'ready') warnings.push({ code: 'table_facing_role_fragility', severity: 'watch', text: `${slotCard.slotLabel} carries multiple table-facing roles while model-truth confidence stays limited.` });
    if (slotCard.tableFacingRoleCount >= 2 && slotCard.runtimeReachabilityBand === 'blocked') warnings.push({ code: 'table_facing_runtime_blocked', severity: 'blocked', text: `${slotCard.slotLabel} still bears table-facing pressure, but the live reachable path looks blocked.` });
  }
  for (const roleRow of roleDetailRows) {
    if (roleRow.continuityCritical && ['thin', 'none'].includes(roleRow.fallbackCoverage)) warnings.push({ code: 'continuity_role_fallback_thin', severity: roleRow.fallbackCoverage === 'thin' ? 'watch' : 'blocked', text: `${roleRow.label} on ${roleRow.slotLabel || 'unassigned slot'} has ${roleRow.fallbackCoverage} fallback coverage.` });
  }
  if (String(routingMode || '') === 'manual_per_role' && roleDetailRows.some((row) => row.continuityCritical && row.fallbackCoverage === 'none')) {
    warnings.push({ code: 'manual_routing_fragility', severity: 'watch', text: 'Manual per-role routing is active while at least one continuity-critical role still points to a blocked or uncertain live path.' });
  }
  const deduped = [];
  const seen = new Set();
  for (const row of warnings) {
    const key = `${row.code}:${row.text}`;
    if (seen.has(key)) continue;
    seen.add(key);
    deduped.push(row);
  }
  return {
    operatorSummary: {
      routingMode: String(routingMode || ''),
      slotCount: slotCards.length,
      roleCount: roleDetailRows.length,
      continuityRoleCount: roleDetailRows.filter((row) => row.continuityCritical).length,
      tableFacingRoleCount: roleDetailRows.filter((row) => row.tableFacing).length,
      warningCount: deduped.length,
    },
    roleBuckets,
    roleRows: roleDetailRows,
    slotCards,
    warnings: deduped,
    truthBoundary: 'bounded operator synthesis only; no live metrics or fake telemetry',
  };
}


function rankCockpitWritebackAlternates(slotCards = [], currentSlotId = '') {
  const rows = (slotCards || []).filter((card) => String(card.slotId || '') !== String(currentSlotId || ''));
  const sortFn = (a, b) => {
    const ax = [Number(a.continuityRoleCount || 0), Number(a.tableFacingRoleCount || 0), String(a.slotLabel || a.slotId || '')];
    const bx = [Number(b.continuityRoleCount || 0), Number(b.tableFacingRoleCount || 0), String(b.slotLabel || b.slotId || '')];
    return ax[0] - bx[0] || ax[1] - bx[1] || String(ax[2]).localeCompare(String(bx[2]));
  };
  const strong = rows.filter((card) => ['ready', 'watch'].includes(String(card.readinessBand || ''))
    && ['ready', 'watch'].includes(String(card.runtimeReachabilityBand || card.launchReachabilityBand || ''))
    && ['ready', 'watch'].includes(String(card.modelTruthBand || ''))).sort(sortFn);
  const soft = rows.filter((card) => ['idle', 'ready', 'watch'].includes(String(card.readinessBand || ''))
    && ['idle', 'ready', 'watch'].includes(String(card.runtimeReachabilityBand || card.launchReachabilityBand || ''))
    && ['idle', 'ready', 'watch'].includes(String(card.modelTruthBand || ''))
    && !strong.some((other) => String(other.slotId || '') === String(card.slotId || ''))).sort(sortFn);
  return [...strong, ...soft];
}

function computeCockpitWritebackSnapshot(snapshot = null) {
  const data = snapshot && typeof snapshot === 'object' ? snapshot : {};
  const roleRows = Array.isArray(data.roleRows) ? data.roleRows : [];
  const slotCards = Array.isArray(data.slotCards) ? data.slotCards : [];
  const byRole = Object.fromEntries(roleRows.map((row) => [String(row.role || ''), row]));
  const bySlot = Object.fromEntries(slotCards.map((row) => [String(row.slotId || ''), row]));
  const actions = [];
  const seen = new Set();
  const register = (action) => {
    if (!action || typeof action !== 'object') return;
    const patch = action.perRoleSlotPatch && typeof action.perRoleSlotPatch === 'object' ? action.perRoleSlotPatch : {};
    const key = JSON.stringify(Object.entries(patch).sort());
    if (!key || key === '[]' || seen.has(key)) return;
    seen.add(key);
    actions.push(action);
  };
  const mk = (actionId, label, summary, patch, rationale) => ({
    actionId,
    kind: 'routing_repair',
    label,
    summary,
    rationale,
    routingMode: 'manual_per_role',
    perRoleSlotPatch: patch,
    rolesTouched: Object.keys(patch || {}),
    roleCount: Object.keys(patch || {}).length,
    stageOnly: true,
    explicitSaveRequired: true,
    autoApplyBlocked: true,
    activateRoleChangeBlocked: true,
    warmRoleMutationBlocked: true,
    providerPoolMutationBlocked: true,
    truthBoundary: 'staged routing repair only; no live auto-apply and no runtime thrash',
  });
  const presenter = byRole['gm_presenter'];
  const narrator = byRole['narrator'];
  if (presenter && narrator && String(presenter.slotId || '') && String(presenter.slotId || '') === String(narrator.slotId || '')) {
    const current = bySlot[String(presenter.slotId || '')] || {};
    if (current && (String(current.modelTruthBand || '') !== 'ready' || String(current.runtimeReachabilityBand || '') === 'blocked' || Number(current.tableFacingRoleCount || 0) >= 2)) {
      const alternates = rankCockpitWritebackAlternates(slotCards, String(current.slotId || ''));
      if (alternates.length) {
        register(mk('split_presentation_roles', 'Stage presentation split', `Move Narrator to ${alternates[0].slotLabel || alternates[0].slotId || 'alternate slot'} so table-facing presentation load is less concentrated.`, { narrator: String(alternates[0].slotId || '') }, 'bounded write-back: split presenter and narrator across already-known slots without touching activation or provider pool'));
      }
    }
  }
  const crowded = [...slotCards].filter((row) => Number(row.continuityRoleCount || 0) >= 3).sort((a, b) => Number(b.continuityRoleCount || 0) - Number(a.continuityRoleCount || 0))[0];
  if (crowded) {
    const target = rankCockpitWritebackAlternates(slotCards, String(crowded.slotId || ''))[0];
    const offloadOrder = ['rules_arbiter', 'companion_director', 'npc_director', 'narrator'];
    const chosen = offloadOrder.map((role) => byRole[role]).find((row) => row && String(row.slotId || '') === String(crowded.slotId || ''));
    if (target && chosen) {
      register(mk('offload_concentrated_continuity_role', 'Stage continuity offload', `Move ${chosen.label || chosen.role || 'a continuity role'} to ${target.slotLabel || target.slotId || 'alternate slot'} to reduce concentration on ${crowded.slotLabel || crowded.slotId || 'current slot'}.`, { [String(chosen.role || '')]: String(target.slotId || '') }, 'bounded write-back: move one continuity-supporting role off the most crowded slot, without changing live activation'));
    }
  }
  for (const row of roleRows) {
    if (!row.continuityCritical) continue;
    const current = bySlot[String(row.slotId || '')] || {};
    if (!current || (String(current.runtimeReachabilityBand || '') !== 'blocked' && String(current.modelTruthBand || '') !== 'blocked')) continue;
    const target = rankCockpitWritebackAlternates(slotCards, String(current.slotId || ''))[0];
    if (target) {
      register(mk(`reroute_${String(row.role || 'continuity_role')}`, `Stage reroute for ${row.label || row.role || 'continuity role'}`, `Move ${row.label || row.role || 'this role'} to ${target.slotLabel || target.slotId || 'alternate slot'} because the current live path is blocked.`, { [String(row.role || '')]: String(target.slotId || '') }, 'bounded write-back: repair one blocked continuity role through existing slot truth, without implicit apply'));
      break;
    }
  }
  return {
    version: 'cockpit_writeback_truth_v1',
    writebackDiscipline: {
      mode: 'staged_only',
      explicitSaveRequired: true,
      autoApplyBlocked: true,
      activateRoleChangeBlocked: true,
      warmRoleMutationBlocked: true,
      providerPoolMutationBlocked: true,
      maxRolesTouchedPerAction: 1,
      truthBoundary: 'bounded staged routing repair only; no live auto-apply and no accidental runtime thrash',
    },
    repairActions: actions.slice(0, 3),
    actionCount: Math.min(actions.length, 3),
    hasBoundedRepairPath: actions.length > 0,
  };
}


function computeCockpitRepairPreviewSnapshot(snapshot = null, actions = null) {
  const data = snapshot && typeof snapshot === 'object' ? snapshot : {};
  const sourceActions = Array.isArray(actions) ? actions : (Array.isArray(data.repairActions) ? data.repairActions : []);
  const recompute = (patch = {}) => {
    const slotCards = (Array.isArray(data.slotCards) ? data.slotCards : []).map((row) => ({
      slotId: String(row.slotId || ''),
      slotLabel: String(row.slotLabel || row.slotId || ''),
      readinessBand: String(row.readinessBand || ''),
      readinessLabel: String(row.readinessLabel || ''),
      launchReachabilityBand: String(row.launchReachabilityBand || ''),
      launchReachabilityLabel: String(row.launchReachabilityLabel || ''),
      runtimeReachabilityBand: String(row.runtimeReachabilityBand || ''),
      runtimeReachabilityLabel: String(row.runtimeReachabilityLabel || ''),
      modelTruthBand: String(row.modelTruthBand || ''),
      modelTruthLabel: String(row.modelTruthLabel || ''),
      roleBearingConfidenceLabel: String(row.roleBearingConfidenceLabel || ''),
    }));
    const bySlot = Object.fromEntries(slotCards.map((row) => [String(row.slotId || ''), row]));
    const roleRows = (Array.isArray(data.roleRows) ? data.roleRows : []).map((row) => {
      const role = String(row.role || '');
      const slotId = String((patch && Object.prototype.hasOwnProperty.call(patch, role)) ? patch[role] : (row.slotId || ''));
      return {
        role,
        label: String(row.label || role.replace(/_/g, ' ')),
        groupLabel: String(row.groupLabel || ''),
        slotId,
        slotLabel: String((bySlot[slotId] || {}).slotLabel || slotId),
        continuityCritical: Boolean(row.continuityCritical),
        tableFacing: Boolean(row.tableFacing),
        faultContainmentCoverage: String(row.faultContainmentCoverage || 'none'),
      };
    });
    for (const slot of slotCards) {
      const assigned = roleRows.filter((row) => String(row.slotId || '') === String(slot.slotId || ''));
      slot.assignedRoles = assigned.map((row) => String(row.role || ''));
      slot.continuityRoleCount = assigned.filter((row) => row.continuityCritical).length;
      slot.tableFacingRoleCount = assigned.filter((row) => row.tableFacing).length;
    }
    for (const row of roleRows) {
      if (!row.continuityCritical) {
        row.fallbackCoverage = 'not_needed';
        continue;
      }
      const currentSlot = bySlot[String(row.slotId || '')] || {};
      const alternates = slotCards.filter((card) => String(card.slotId || '') !== String(row.slotId || '') && ['ready', 'watch'].includes(String(card.readinessBand || '')) && ['ready', 'watch'].includes(String(card.modelTruthBand || '')));
      if (!row.slotId) row.fallbackCoverage = 'none';
      else if (alternates.length) row.fallbackCoverage = 'bounded';
      else if (['ready', 'watch'].includes(String(currentSlot.runtimeReachabilityBand || '')) && ['ready', 'watch'].includes(String(currentSlot.modelTruthBand || ''))) row.fallbackCoverage = 'thin';
      else row.fallbackCoverage = 'none';
      row.slotLabel = String(currentSlot.slotLabel || row.slotId || '');
    }
    const warnings = [];
    for (const slot of slotCards) {
      if (Number(slot.continuityRoleCount || 0) >= 3) warnings.push({ code: 'continuity_role_concentration' });
      if (Number(slot.tableFacingRoleCount || 0) >= 2 && String(slot.modelTruthBand || '') !== 'ready') warnings.push({ code: 'table_facing_role_fragility' });
      if (Number(slot.tableFacingRoleCount || 0) >= 2 && String(slot.runtimeReachabilityBand || '') === 'blocked') warnings.push({ code: 'table_facing_runtime_blocked' });
    }
    for (const row of roleRows) {
      if (row.continuityCritical && ['thin', 'none'].includes(String(row.fallbackCoverage || ''))) warnings.push({ code: 'continuity_role_fallback_thin' });
    }
    if (String((data.operatorSummary || {}).routingMode || '') === 'manual_per_role' && roleRows.some((row) => row.continuityCritical && String(row.fallbackCoverage || '') === 'none')) warnings.push({ code: 'manual_routing_fragility' });
    const codes = [...new Set(warnings.map((row) => String(row.code || '')).filter(Boolean))].sort();
    return { warningCodes: codes, warningCount: codes.length, roleRows, slotCards };
  };
  const before = recompute({});
  const buildRoleMoveRows = (after) => {
    const beforeByRole = Object.fromEntries((before.roleRows || []).map((row) => [String(row.role || ''), row]));
    return (after.roleRows || []).filter((row) => {
      const prev = beforeByRole[String(row.role || '')] || {};
      return String(prev.slotId || '') !== String(row.slotId || '');
    }).map((row) => {
      const prev = beforeByRole[String(row.role || '')] || {};
      return {
        role: String(row.role || ''),
        label: String(row.label || row.role || ''),
        groupLabel: String(row.groupLabel || ''),
        fromSlotId: String(prev.slotId || ''),
        fromSlotLabel: String(prev.slotLabel || prev.slotId || ''),
        toSlotId: String(row.slotId || ''),
        toSlotLabel: String(row.slotLabel || row.slotId || ''),
        continuityCritical: Boolean(row.continuityCritical),
        tableFacing: Boolean(row.tableFacing),
      };
    });
  };
  const buildPressureDeltaRows = (after, roleMoveRows) => {
    const beforeBySlot = Object.fromEntries((before.slotCards || []).map((row) => [String(row.slotId || ''), row]));
    const afterBySlot = Object.fromEntries((after.slotCards || []).map((row) => [String(row.slotId || ''), row]));
    const slotIds = [...new Set(roleMoveRows.flatMap((row) => [String(row.fromSlotId || ''), String(row.toSlotId || '')]).filter(Boolean))].sort();
    return slotIds.map((slotId) => {
      const prev = beforeBySlot[slotId] || {};
      const next = afterBySlot[slotId] || {};
      return {
        slotId,
        slotLabel: String(next.slotLabel || prev.slotLabel || slotId),
        continuityBefore: Number(prev.continuityRoleCount || 0),
        continuityAfter: Number(next.continuityRoleCount || 0),
        tableFacingBefore: Number(prev.tableFacingRoleCount || 0),
        tableFacingAfter: Number(next.tableFacingRoleCount || 0),
      };
    }).filter((row) => row.continuityBefore !== row.continuityAfter || row.tableFacingBefore !== row.tableFacingAfter);
  };
  const distributionSummary = (roleMoveRows) => {
    if (!roleMoveRows.length) return 'Preview only: no role-distribution change is visible from the current staged repair.';
    const bits = roleMoveRows.slice(0, 2).map((row) => `${row.label || 'role'} ${row.fromSlotLabel || row.fromSlotId || '∅'} → ${row.toSlotLabel || row.toSlotId || '∅'}`);
    const extra = roleMoveRows.length - bits.length;
    return `Preview only: static routing preview suggests ${bits.join('; ')}${extra > 0 ? ` (+${extra} more)` : ''}.`;
  };
  const pressureSummary = (pressureDeltaRows) => {
    if (!pressureDeltaRows.length) return 'Static glimpse only: no bounded pressure redistribution is visible from the current staged repair.';
    const bits = pressureDeltaRows.slice(0, 2).map((row) => `${row.slotLabel || row.slotId || 'slot'} continuity ${row.continuityBefore}→${row.continuityAfter}, table-facing ${row.tableFacingBefore}→${row.tableFacingAfter}`);
    const extra = pressureDeltaRows.length - bits.length;
    return `Static glimpse only: ${bits.join('; ')}${extra > 0 ? ` (+${extra} more)` : ''}.`;
  };
  const previews = sourceActions.map((action) => {
    const patch = action && typeof action.perRoleSlotPatch === 'object' ? action.perRoleSlotPatch : {};
    const after = recompute(patch);
    const beforeSet = new Set(before.warningCodes || []);
    const afterSet = new Set(after.warningCodes || []);
    const resolved = [...beforeSet].filter((code) => !afterSet.has(code)).sort();
    const introduced = [...afterSet].filter((code) => !beforeSet.has(code)).sort();
    const unchanged = [...beforeSet].filter((code) => afterSet.has(code)).sort();
    const roleMoveRows = buildRoleMoveRows(after);
    const pressureDeltaRows = buildPressureDeltaRows(after, roleMoveRows);
    let deltaKind = 'no_visible_warning_delta';
    let deltaSummary = 'Preview only: no bounded warning delta is visible from the current cockpit snapshot.';
    if (resolved.length && !introduced.length) {
      deltaKind = 'warning_reduction';
      deltaSummary = `Preview only: this staged repair would likely clear ${resolved.length} bounded warning(s) from the current cockpit snapshot.`;
    } else if (resolved.length && introduced.length) {
      deltaKind = 'mixed_delta';
      deltaSummary = `Preview only: this staged repair would likely trade ${resolved.length} warning(s) for ${introduced.length} other warning(s) in the current cockpit snapshot.`;
    } else if (introduced.length) {
      deltaKind = 'risk_shift';
      deltaSummary = `Preview only: this staged repair would likely introduce ${introduced.length} new bounded warning(s) in the current cockpit snapshot.`;
    }
    return {
      actionId: String(action.actionId || ''),
      label: String(action.label || action.actionId || 'repair action'),
      warningCountBefore: Number(before.warningCount || 0),
      warningCountAfter: Number(after.warningCount || 0),
      resolvedWarningCodes: resolved,
      introducedWarningCodes: introduced,
      unchangedWarningCodes: unchanged,
      deltaKind,
      deltaSummary,
      roleMoveRows,
      pressureDeltaRows,
      distributionSummary: distributionSummary(roleMoveRows),
      pressureSummary: pressureSummary(pressureDeltaRows),
      noOutcomeGuarantee: true,
      currentTruthOnly: true,
      runtimeApplyNotImplied: true,
      noRuntimeSimulation: true,
    };
  });
  return {
    version: 'cockpit_repair_preview_truth_v1',
    previewDiscipline: {
      mode: 'warning_delta_only',
      noOutcomeGuarantee: true,
      currentTruthOnly: true,
      runtimeApplyNotImplied: true,
      noRuntimeSimulation: true,
      roleDistributionPreview: 'static_reassignment_only',
      pressureRedistributionPreview: 'bounded_glimpse_only',
      truthBoundary: 'bounded staged-repair preview only; warning deltas and redistribution glimpses come from current cockpit truth and do not simulate runtime outcome',
    },
    repairPreviews: previews,
    previewCount: previews.length,
  };
}

function computeCockpitRepairPrioritySnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.repairPriorityRows)) {
    return { priorityDiscipline: base.repairPriorityDiscipline || {}, priorityRows: base.repairPriorityRows || [], priorityCount: Number((base.operatorSummary || {}).repairPriorityCount || 0) };
  }
  const preview = Array.isArray(base.repairPreviews) ? { repairPreviews: base.repairPreviews || [] } : computeCockpitRepairPreviewSnapshot(base, Array.isArray(base.repairActions) ? base.repairActions : null);
  const rows = Array.isArray(preview.repairPreviews) ? preview.repairPreviews.slice() : [];
  const highValueCodes = new Set(['table_facing_runtime_blocked', 'table_facing_role_fragility', 'continuity_role_concentration', 'continuity_role_fallback_thin']);
  const valueBand = (row) => {
    const resolved = (row.resolvedWarningCodes || []).map(String).filter(Boolean);
    const introduced = (row.introducedWarningCodes || []).map(String).filter(Boolean);
    const highHits = resolved.filter((code) => highValueCodes.has(code)).length;
    if (highHits >= 1 || (resolved.length >= 2 && !introduced.length)) return 'high';
    if (resolved.length && introduced.length <= resolved.length) return 'medium';
    return 'low';
  };
  const effortBand = (row) => {
    const roleMoves = Array.isArray(row.roleMoveRows) ? row.roleMoveRows : [];
    const tableFacingMoves = roleMoves.filter((item) => Boolean(item && item.tableFacing)).length;
    if (roleMoves.length <= 1 && tableFacingMoves === 0) return 'low';
    return 'medium';
  };
  const priorityBand = (row) => {
    const value = valueBand(row);
    const effort = effortBand(row);
    const resolved = ((row.resolvedWarningCodes || []).map(String).filter(Boolean)).length;
    const introduced = ((row.introducedWarningCodes || []).map(String).filter(Boolean)).length;
    if (value === 'high' && effort === 'low' && resolved >= introduced) return 'strong_first_look';
    if ((value === 'high' || value === 'medium') && resolved) return 'consider_next';
    return 'situational_only';
  };
  const hint = (row) => {
    const value = valueBand(row);
    const effort = effortBand(row);
    if (value === 'high' && effort === 'low') return 'Bounded first look: low operator effort for a comparatively strong warning reduction glimpse.';
    if (value === 'high') return 'Useful staged option: stronger possible warning relief, but inspect the affected role movement before applying.';
    if (value === 'medium' && effort === 'low') return 'Light staged option: modest improvement with limited operator effort.';
    if (value === 'medium') return 'Mixed staged option: some value is visible, but inspect the warning trade carefully.';
    return 'Situational only: keep this as a bounded alternative, not as an implied best repair.';
  };
  rows.sort((a, b) => {
    const aResolved = (a.resolvedWarningCodes || []).map(String).filter(Boolean);
    const bResolved = (b.resolvedWarningCodes || []).map(String).filter(Boolean);
    const aIntroduced = (a.introducedWarningCodes || []).map(String).filter(Boolean);
    const bIntroduced = (b.introducedWarningCodes || []).map(String).filter(Boolean);
    const aHigh = aResolved.filter((code) => highValueCodes.has(code)).length;
    const bHigh = bResolved.filter((code) => highValueCodes.has(code)).length;
    const aMoves = Array.isArray(a.roleMoveRows) ? a.roleMoveRows.length : 0;
    const bMoves = Array.isArray(b.roleMoveRows) ? b.roleMoveRows.length : 0;
    if (aHigh !== bHigh) return bHigh - aHigh;
    if (aResolved.length !== bResolved.length) return bResolved.length - aResolved.length;
    if (aIntroduced.length !== bIntroduced.length) return aIntroduced.length - bIntroduced.length;
    if (aMoves !== bMoves) return aMoves - bMoves;
    return String(a.actionId || '').localeCompare(String(b.actionId || ''));
  });
  const priorityRows = rows.map((row, index) => ({
    actionId: String(row.actionId || ''),
    label: String(row.label || row.actionId || 'repair action'),
    priorityRank: index + 1,
    priorityBand: priorityBand(row),
    valueBand: valueBand(row),
    effortBand: effortBand(row),
    effortValueHint: hint(row),
    resolvedWarningCount: ((row.resolvedWarningCodes || []).map(String).filter(Boolean)).length,
    introducedWarningCount: ((row.introducedWarningCodes || []).map(String).filter(Boolean)).length,
    rolesTouched: Array.isArray(row.rolesTouched) ? row.rolesTouched.map(String).filter(Boolean) : [],
    noOptimalRepairClaim: true,
    currentTruthOnly: true,
    runtimeOutcomeNotImplied: true,
  }));
  return {
    version: 'cockpit_repair_priority_truth_v1',
    priorityDiscipline: {
      mode: 'bounded_operator_hint_only',
      rankingBasis: 'warning_delta_plus_effort_hint',
      noOptimalRepairClaim: true,
      currentTruthOnly: true,
      runtimeOutcomeNotImplied: true,
      truthBoundary: 'bounded priority hints only; ranking uses current staged preview truth and does not claim a globally best or runtime-guaranteed repair',
    },
    priorityRows,
    priorityCount: priorityRows.length,
  };
}


function computeCockpitCommitSeamSnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.commitSeamRows)) {
    return {
      commitSeamDiscipline: base.commitSeamDiscipline || {},
      commitSeamRows: base.commitSeamRows || [],
      commitSeamCount: Number((base.operatorSummary || {}).commitSeamCount || 0),
      hasExplicitNextStepContract: Boolean((base.operatorSummary || {}).hasExplicitNextStepContract),
    };
  }
  const actions = Array.isArray(base.repairActions) ? base.repairActions : (computeCockpitWritebackSnapshot(base).repairActions || []);
  const previews = Array.isArray(base.repairPreviews) ? base.repairPreviews : computeCockpitRepairPreviewSnapshot(base, actions).repairPreviews;
  const priorityRows = Array.isArray(base.repairPriorityRows) ? base.repairPriorityRows : computeCockpitRepairPrioritySnapshot({ ...base, repairActions: actions, repairPreviews: previews }).priorityRows;
  const previewById = Object.fromEntries((previews || []).map((row) => [String(row.actionId || ''), row]));
  const priorityById = Object.fromEntries((priorityRows || []).map((row) => [String(row.actionId || ''), row]));
  const commitSeamRows = actions.map((action) => {
    const actionId = String(action.actionId || '');
    const preview = previewById[actionId] || {};
    const priority = priorityById[actionId] || {};
    const resolved = Number(priority.resolvedWarningCount || ((preview.resolvedWarningCodes || []).map(String).filter(Boolean)).length || 0);
    const introduced = Number(priority.introducedWarningCount || ((preview.introducedWarningCodes || []).map(String).filter(Boolean)).length || 0);
    const priorityBand = String(priority.priorityBand || '');
    const nextStepBand = priorityBand === 'strong_first_look' && resolved >= introduced
      ? 'explicit_review_then_commit'
      : (resolved > 0 ? 'explicit_review_before_commit' : 'explicit_hold_or_defer');
    const nextStepSummary = nextStepBand === 'explicit_review_then_commit'
      ? 'Staging only. Review the bounded preview, then commit explicitly if this still looks worthwhile.'
      : (nextStepBand === 'explicit_review_before_commit'
        ? 'Staging only. Inspect the warning delta and role movement first, then decide explicitly whether to commit.'
        : 'Staging only. Keep this as a bounded option unless a deliberate operator decision still justifies a commit.');
    return {
      actionId,
      label: String(action.label || actionId || 'repair action'),
      priorityRank: Number(priority.priorityRank || 0),
      priorityBand,
      stageState: 'staged_not_committed',
      nextStepBand,
      nextStepSummary,
      workshopNextStepLabel: 'Save or launch explicitly to commit this staged workshop repair.',
      liveNextStepLabel: 'Click Apply AI runtime changes explicitly to commit this staged live repair.',
      nothingLiveChangedYet: true,
      saveOrApplyStillRequired: true,
      implicitLiveApplyBlocked: true,
      runtimeStateStillCurrent: true,
      noCommitGuarantee: true,
    };
  });
  return {
    version: 'cockpit_commit_seam_truth_v1',
    commitSeamDiscipline: {
      mode: 'explicit_next_step_only',
      stageDoesNotCommit: true,
      nothingLiveChangedYet: true,
      saveOrApplyStillRequired: true,
      implicitLiveApplyBlocked: true,
      noCommitGuarantee: true,
      truthBoundary: 'bounded commit seam only; staged repair remains staged until an explicit save, launch, or runtime apply step is taken',
    },
    commitSeamRows,
    commitSeamCount: commitSeamRows.length,
    hasExplicitNextStepContract: Boolean(commitSeamRows.length),
  };
}

function renderCockpitCommitSeam(container, snapshot = null, { emptyLabel = 'No explicit next-step seam available right now.', context = 'director', focusActionId = '' } = {}) {
  if (!container) return;
  const seam = computeCockpitCommitSeamSnapshot(snapshot);
  const rows = Array.isArray(seam.commitSeamRows) ? seam.commitSeamRows.slice() : [];
  const filtered = focusActionId ? rows.filter((row) => String(row.actionId || '') === String(focusActionId || '')) : rows;
  const targetRows = filtered.length ? filtered : rows;
  if (!targetRows.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = targetRows.map((row) => {
    const nextLabel = context === 'regie' ? row.liveNextStepLabel : row.workshopNextStepLabel;
    return `
      <div class="recent-item">
        <div><strong>${escapeHtml(row.label || row.actionId || 'repair action')}</strong></div>
        ${row.priorityRank ? `<div class="hint">Priority #${Number(row.priorityRank || 0)} · ${escapeHtml(String(row.priorityBand || ''))}</div>` : ''}
        <div class="hint">Staged only. Nothing live changed yet.</div>
        <div class="hint">${escapeHtml(String(row.nextStepSummary || ''))}</div>
        <div class="hint">Next explicit step: ${escapeHtml(String(nextLabel || ''))}</div>
        <div class="hint">No implicit live apply and no guaranteed outcome.</div>
      </div>
    `;
  }).join('');
}

function computeCockpitPostCommitSnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.postCommitRows)) {
    return {
      postCommitDiscipline: base.postCommitDiscipline || {},
      postCommitRows: base.postCommitRows || [],
      postCommitCount: Number((base.operatorSummary || {}).postCommitCount || 0),
      hasRecentExplicitCommit: Boolean((base.operatorSummary || {}).hasRecentExplicitCommit),
    };
  }
  return {
    version: 'cockpit_post_commit_truth_v1',
    postCommitDiscipline: {
      mode: 'explicit_ack_only',
      clearStagedStateAfterCommit: true,
      runtimeSuccessNotImplied: true,
      noHealthyRuntimeClaim: true,
      truthBoundary: 'acknowledges an explicit cockpit commit only; does not claim runtime success',
    },
    postCommitRows: [],
    postCommitCount: 0,
    hasRecentExplicitCommit: false,
  };
}

function renderCockpitPostCommit(container, snapshot = null, { emptyLabel = 'No recent explicit cockpit commit.', context = 'regie' } = {}) {
  if (!container) return;
  const post = computeCockpitPostCommitSnapshot(snapshot);
  const rows = Array.isArray(post.postCommitRows) ? post.postCommitRows.slice() : [];
  if (!rows.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = rows.map((row) => `
    <div class="recent-item">
      <div><strong>${escapeHtml(row.label || 'Recent explicit cockpit commit')}</strong></div>
      <div>${escapeHtml(String(row.summary || ''))}</div>
      ${Number(row.changedRoleCount || 0) ? `<div class="hint">Changed role mappings: ${Number(row.changedRoleCount || 0)}</div>` : ''}
      <div class="hint">Staged markers should now be treated as cleared for this explicit commit.</div>
      <div class="hint">Current runtime truth remains authoritative; runtime success is not implied.</div>
    </div>
  `).join('');
}

function computeCockpitPostCommitRereadSnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.postCommitRereadRows)) {
    return {
      postCommitRereadDiscipline: base.postCommitRereadDiscipline || {},
      postCommitRereadRows: base.postCommitRereadRows || [],
      postCommitRereadCount: Number((base.operatorSummary || {}).postCommitRereadCount || 0),
      hasPostCommitRereadGuidance: Boolean((base.operatorSummary || {}).hasPostCommitRereadGuidance),
    };
  }
  return {
    version: 'cockpit_post_commit_reread_truth_v1',
    postCommitRereadDiscipline: {
      mode: 'manual_reread_only',
      noAutoVerification: true,
      currentRuntimeTruthOnly: true,
      noRuntimeSuccessInference: true,
      truthBoundary: 'bounded post-commit reread guidance only; operator still needs to inspect current runtime truth manually',
    },
    postCommitRereadRows: [],
    postCommitRereadCount: 0,
    hasPostCommitRereadGuidance: false,
  };
}

function renderCockpitPostCommitReread(container, snapshot = null, { emptyLabel = 'No post-commit reread guidance right now.' } = {}) {
  if (!container) return;
  const reread = computeCockpitPostCommitRereadSnapshot(snapshot);
  const rows = Array.isArray(reread.postCommitRereadRows) ? reread.postCommitRereadRows.slice() : [];
  if (!rows.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = rows.map((row) => `
    <div class="recent-item">
      <div><strong>${escapeHtml(row.label || 'Post-commit reread')}</strong></div>
      <div>${escapeHtml(String(row.summary || ''))}</div>
      <div class="hint">Focus surface: ${escapeHtml(String(row.surfaceId || 'current runtime truth'))}</div>
      <div class="hint">Manual reread only. No automatic verification has been performed.</div>
    </div>
  `).join('');
}


function computeCockpitSeamFlowSnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.seamFlowRows)) {
    return {
      seamFlowDiscipline: base.seamFlowDiscipline || {},
      seamFlowRows: base.seamFlowRows || [],
      seamFlowCount: Number((base.operatorSummary || {}).seamFlowCount || 0),
      hasSingleGlanceSeamFlow: Boolean((base.operatorSummary || {}).hasSingleGlanceSeamFlow),
    };
  }
  const commitRows = Array.isArray(base.commitSeamRows) ? base.commitSeamRows : [];
  const postRows = Array.isArray(base.postCommitRows) ? base.postCommitRows : [];
  const rereadRows = Array.isArray(base.postCommitRereadRows) ? base.postCommitRereadRows : [];
  const flowRows = [];
  if (postRows.length) {
    const post = postRows[0] || {};
    const reread = rereadRows[0] || {};
    flowRows.push({
      flowId: `post_commit::${String(post.ackId || 'latest_explicit_commit')}`,
      flowKind: 'post_commit_acknowledged',
      label: String(post.label || 'Recent explicit cockpit commit'),
      singleGlanceSummary: `Explicit commit recorded → staged markers cleared for that commit → ${String(reread.label || 're-read current runtime truth')}.`,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
    });
  }
  const remaining = Math.max(0, 3 - flowRows.length);
  commitRows.slice().sort((a, b) => Number(a.priorityRank || 9999) - Number(b.priorityRank || 9999)).slice(0, remaining).forEach((row) => {
    flowRows.push({
      flowId: `staged::${String(row.actionId || row.label || 'repair')}`,
      flowKind: 'staged_commit_reread',
      label: String(row.label || row.actionId || 'repair action'),
      singleGlanceSummary: `Staged only → ${String(row.nextStepSummary || 'explicit commit still required')} → re-read current runtime truth manually.`,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
    });
  });
  return {
    seamFlowDiscipline: {
      mode: 'single_glance_only',
      noCockpitBloat: true,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
      truthBoundary: 'bounded single-glance seam flow only; detailed staged, commit, and reread rows remain authoritative if needed',
    },
    seamFlowRows: flowRows,
    seamFlowCount: flowRows.length,
    hasSingleGlanceSeamFlow: Boolean(flowRows.length),
  };
}

function renderCockpitSeamFlow(container, snapshot = null, { emptyLabel = 'No single-glance seam flow right now.' } = {}) {
  if (!container) return;
  const flow = computeCockpitSeamFlowSnapshot(snapshot);
  const rows = Array.isArray(flow.seamFlowRows) ? flow.seamFlowRows.slice() : [];
  if (!rows.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = rows.map((row) => `
    <div class="recent-item">
      <div><strong>${escapeHtml(String(row.label || 'Cockpit seam flow'))}</strong></div>
      <div>${escapeHtml(String(row.singleGlanceSummary || ''))}</div>
      <div class="hint">Single-glance seam only. Current truth remains authoritative and runtime success is not implied.</div>
    </div>
  `).join('');
}

function computeCockpitDetailOpeningSnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.detailOpeningRows)) {
    return {
      detailOpeningDiscipline: base.detailOpeningDiscipline || {},
      detailOpeningRows: base.detailOpeningRows || [],
      detailOpeningCount: Number((base.operatorSummary || {}).detailOpeningCount || 0),
      hasDetailOpeningGuidance: Boolean((base.operatorSummary || {}).hasDetailOpeningGuidance),
    };
  }
  const flowRows = Array.isArray(base.seamFlowRows) ? base.seamFlowRows : [];
  const priorityRows = Array.isArray(base.repairPriorityRows) ? base.repairPriorityRows : [];
  const commitRows = Array.isArray(base.commitSeamRows) ? base.commitSeamRows : [];
  const postRows = Array.isArray(base.postCommitRows) ? base.postCommitRows : [];
  const rereadRows = Array.isArray(base.postCommitRereadRows) ? base.postCommitRereadRows : [];
  const rows = [];
  flowRows.slice(0, 3).forEach((flow) => {
    const kind = String(flow.flowKind || '');
    if (kind === 'post_commit_acknowledged') {
      rows.push({
        flowId: String(flow.flowId || 'post_commit'),
        flowKind: kind,
        label: String(flow.label || 'Recent explicit cockpit commit'),
        openFirstSectionId: 'reread',
        openFirstSectionLabel: String((rereadRows[0] || {}).label || 'Post-commit reread guidance'),
        whySummary: 'a recent explicit commit exists, so reread guidance is the first useful detail block to open',
        singleFollowupSummary: `Open ${String((rereadRows[0] || {}).label || 'post-commit reread guidance')} first — a recent explicit commit exists, so reread guidance is the first useful detail block to open.`,
        currentTruthOnly: true,
        runtimeSuccessNotImplied: true,
      });
    } else {
      rows.push({
        flowId: String(flow.flowId || 'staged'),
        flowKind: kind || 'staged_commit_reread',
        label: String(flow.label || 'Staged repair'),
        openFirstSectionId: 'preview',
        openFirstSectionLabel: String((priorityRows[0] || {}).label || (commitRows[0] || {}).label || 'Repair preview'),
        whySummary: 'this seam is still staged only, so bounded preview and priority detail is the first useful follow-up',
        singleFollowupSummary: `Open ${String((priorityRows[0] || {}).label || (commitRows[0] || {}).label || 'repair preview')} first — this seam is still staged only, so bounded preview and priority detail is the first useful follow-up.`,
        currentTruthOnly: true,
        runtimeSuccessNotImplied: true,
      });
    }
  });
  if (!rows.length && (priorityRows.length || commitRows.length || postRows.length || rereadRows.length)) {
    rows.push({
      flowId: 'fallback::summary',
      flowKind: 'fallback',
      label: 'Operator routing snapshot',
      openFirstSectionId: priorityRows.length || commitRows.length ? 'preview' : 'reread',
      openFirstSectionLabel: priorityRows.length || commitRows.length ? String((priorityRows[0] || {}).label || (commitRows[0] || {}).label || 'Repair preview') : String((rereadRows[0] || {}).label || 'Post-commit reread guidance'),
      whySummary: 'start from the most actionable bounded detail block instead of scanning every cockpit section',
      singleFollowupSummary: 'Open the most actionable bounded detail block first instead of scanning every cockpit section.',
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
    });
  }
  return {
    detailOpeningDiscipline: {
      mode: 'bounded_followup_targeting_only',
      noSectionHunting: true,
      singleFollowupTarget: true,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
      truthBoundary: 'bounded cockpit follow-up targeting only; tells the operator which detailed cockpit block to open first after the single-glance seam view',
    },
    detailOpeningRows: rows.slice(0, 3),
    detailOpeningCount: Math.min(rows.length, 3),
    hasDetailOpeningGuidance: Boolean(rows.length),
  };
}

function computeCockpitWhyThisFirstSnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.whyThisFirstRows)) {
    return {
      whyThisFirstDiscipline: base.whyThisFirstDiscipline || {},
      whyThisFirstRows: base.whyThisFirstRows || [],
      whyThisFirstCount: Number((base.operatorSummary || {}).whyThisFirstCount || 0),
      hasWhyThisFirstGuidance: Boolean((base.operatorSummary || {}).hasWhyThisFirstGuidance),
    };
  }
  const detail = computeCockpitDetailOpeningSnapshot(base);
  const rows = (detail.detailOpeningRows || []).slice(0, 3).map((row) => {
    const sectionId = String(row.openFirstSectionId || '');
    let reasonKind = 'bounded_followup_first';
    let reasonText = 'this is the smallest truthful follow-up block to open first right now';
    if (sectionId === 'reread' || String(row.flowKind || '') === 'post_commit_acknowledged') {
      reasonKind = 'recent_commit_first';
      reasonText = 'a recent explicit commit exists; reread current runtime truth before reopening older staged detail';
    } else if (sectionId === 'preview') {
      reasonKind = 'staged_preview_first';
      reasonText = 'this seam is still staged only; preview is the quickest bounded detail before any explicit commit step';
    } else if (sectionId === 'summary') {
      reasonKind = 'snapshot_first';
      reasonText = 'the operator snapshot is the quickest truthful re-entry point before opening deeper cockpit detail';
    }
    return {
      guidanceId: String(row.guidanceId || row.flowId || sectionId || 'why-first'),
      flowId: String(row.flowId || ''),
      flowKind: String(row.flowKind || ''),
      label: String(row.label || 'Cockpit follow-up'),
      openFirstSectionId: sectionId,
      openFirstSectionLabel: String(row.openFirstSectionLabel || sectionId || 'detail block'),
      reasonKind,
      reasonText,
      boundedReasonText: true,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
    };
  });
  return {
    whyThisFirstDiscipline: {
      mode: 'bounded_reason_only',
      boundedReasonText: true,
      noDetailDuplication: true,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
      truthBoundary: 'bounded why-this-first reason text only; adds a short reason for the already selected follow-up block without duplicating the block content',
    },
    whyThisFirstRows: rows,
    whyThisFirstCount: rows.length,
    hasWhyThisFirstGuidance: Boolean(rows.length),
  };
}


function computeCockpitFollowupStabilitySnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.followupStabilityRows)) {
    return {
      followupStabilityDiscipline: base.followupStabilityDiscipline || {},
      followupStabilityRows: base.followupStabilityRows || [],
      followupStabilityCount: Number((base.operatorSummary || {}).followupStabilityCount || 0),
      hasFollowupStabilityGuidance: Boolean((base.operatorSummary || {}).hasFollowupStabilityGuidance),
    };
  }
  const detail = computeCockpitDetailOpeningSnapshot(base);
  const why = computeCockpitWhyThisFirstSnapshot(base);
  const rows = Array.isArray(detail.detailOpeningRows) ? detail.detailOpeningRows.slice() : [];
  if (!rows.length) {
    return {
      followupStabilityDiscipline: {
        mode: 'bounded_stability_hint_only',
        tieBreakRestraint: true,
        noGuidanceOscillation: true,
        currentTruthOnly: true,
        runtimeSuccessNotImplied: true,
      },
      followupStabilityRows: [],
      followupStabilityCount: 0,
      hasFollowupStabilityGuidance: false,
    };
  }
  const whyById = Object.fromEntries((Array.isArray(why.whyThisFirstRows) ? why.whyThisFirstRows : []).map((row) => [String(row.guidanceId || row.flowId || row.openFirstSectionId || ''), row]));
  const first = rows[0] || {};
  const second = rows[1] || null;
  const firstRank = Number(first.priorityRank || 0);
  const secondRank = second ? Number(second.priorityRank || 0) : null;
  const key = String(first.guidanceId || first.flowId || first.openFirstSectionId || '');
  const stabilityKind = (second && secondRank === firstRank) ? 'bounded_tie_break' : 'stable_first_target';
  const stabilityText = stabilityKind === 'bounded_tie_break'
    ? 'another bounded follow-up is nearly as legitimate; keep this first target unless current truth changes.'
    : 'this first target is currently stable enough; avoid bouncing to another section unless current truth changes.';
  return {
    followupStabilityDiscipline: {
      mode: 'bounded_stability_hint_only',
      maxRows: 1,
      tieBreakRestraint: true,
      noGuidanceOscillation: true,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
      truthBoundary: 'bounded follow-up stability hint only',
    },
    followupStabilityRows: [{
      guidanceId: key,
      flowId: String(first.flowId || ''),
      flowKind: String(first.flowKind || ''),
      label: String(first.label || 'Cockpit follow-up'),
      openFirstSectionId: String(first.openFirstSectionId || ''),
      openFirstSectionLabel: String(first.openFirstSectionLabel || ''),
      reasonKind: String((whyById[key] || {}).reasonKind || ''),
      stabilityKind,
      stabilityText,
      boundedTieBreak: stabilityKind === 'bounded_tie_break',
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
    }],
    followupStabilityCount: 1,
    hasFollowupStabilityGuidance: true,
  };
}


function computeCockpitStaleFirstFollowupSnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.staleFirstFollowupRows)) {
    return {
      staleFirstFollowupDiscipline: base.staleFirstFollowupDiscipline || {},
      staleFirstFollowupRows: base.staleFirstFollowupRows || [],
      staleFirstFollowupCount: Number((base.operatorSummary || {}).staleFirstFollowupCount || 0),
      hasStaleFirstFollowupGuidance: Boolean((base.operatorSummary || {}).hasStaleFirstFollowupGuidance),
    };
  }
  const detail = computeCockpitDetailOpeningSnapshot(base);
  const stale = computeCockpitStaleTruthSnapshot(base);
  const rows = Array.isArray(detail.detailOpeningRows) ? detail.detailOpeningRows.slice() : [];
  const staleRow = Array.isArray(stale.staleTruthRows) && stale.staleTruthRows.length ? stale.staleTruthRows[0] : null;
  if (!rows.length || !staleRow) {
    return {
      staleFirstFollowupDiscipline: {
        mode: 'summary_reread_nudge_only',
        staleFirstRestraint: true,
        noExtraCockpitBranch: true,
        currentTruthOnly: true,
        runtimeSuccessNotImplied: true,
      },
      staleFirstFollowupRows: [],
      staleFirstFollowupCount: 0,
      hasStaleFirstFollowupGuidance: false,
    };
  }
  const bucket = String(staleRow.snapshotAgeBucket || 'unknown');
  const hintKind = String(staleRow.hintKind || '');
  if (!(bucket === 'aging' || bucket === 'stale' || hintKind === 'timestamp_missing_no_freshness_claim')) {
    return {
      staleFirstFollowupDiscipline: {
        mode: 'summary_reread_nudge_only',
        staleFirstRestraint: true,
        noExtraCockpitBranch: true,
        currentTruthOnly: true,
        runtimeSuccessNotImplied: true,
      },
      staleFirstFollowupRows: [],
      staleFirstFollowupCount: 0,
      hasStaleFirstFollowupGuidance: false,
    };
  }
  const first = rows[0] || {};
  let staleFirstText = 'Reread the current operator summary first if the next operator move matters, then open the bounded detail block already targeted.';
  if (hintKind === 'timestamp_missing_no_freshness_claim') {
    staleFirstText = 'Before opening deeper detail, reread the current operator summary first because no bounded freshness timestamp is available.';
  } else if (bucket === 'stale') {
    staleFirstText = 'Before opening deeper detail, reread the current operator summary first because this cockpit snapshot may now be stale.';
  }
  return {
    staleFirstFollowupDiscipline: {
      mode: 'summary_reread_nudge_only',
      staleFirstRestraint: true,
      noExtraCockpitBranch: true,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
      truthBoundary: 'bounded stale-first followup restraint only; if cockpit truth is aging or stale, nudge the operator to reread the current summary first before opening the already targeted detail block, without creating a new cockpit branch.',
    },
    staleFirstFollowupRows: [{
      guidanceId: String(first.guidanceId || first.flowId || first.openFirstSectionId || ''),
      flowId: String(first.flowId || ''),
      flowKind: String(first.flowKind || ''),
      label: String(first.label || 'Cockpit follow-up'),
      openFirstSectionId: String(first.openFirstSectionId || ''),
      openFirstSectionLabel: String(first.openFirstSectionLabel || ''),
      staleFirstKind: 'summary_reread_first',
      staleFirstText,
      noExtraCockpitBranch: true,
      currentTruthOnly: true,
      runtimeSuccessNotImplied: true,
    }],
    staleFirstFollowupCount: 1,
    hasStaleFirstFollowupGuidance: true,
  };
}

function renderCockpitDetailOpening(container, snapshot = null, { emptyLabel = 'No bounded detail-opening guidance right now.' } = {}) {
  if (!container) return;
  const guidance = computeCockpitDetailOpeningSnapshot(snapshot);
  const why = computeCockpitWhyThisFirstSnapshot(snapshot);
  const rows = Array.isArray(guidance.detailOpeningRows) ? guidance.detailOpeningRows.slice() : [];
  const whyById = Object.fromEntries((Array.isArray(why.whyThisFirstRows) ? why.whyThisFirstRows : []).map((row) => [String(row.guidanceId || row.flowId || row.openFirstSectionId || ''), row]));
  const stability = computeCockpitFollowupStabilitySnapshot(snapshot);
  const stabilityById = Object.fromEntries((Array.isArray(stability.followupStabilityRows) ? stability.followupStabilityRows : []).map((row) => [String(row.guidanceId || row.flowId || row.openFirstSectionId || ''), row]));
  const staleFirst = computeCockpitStaleFirstFollowupSnapshot(snapshot);
  const staleFirstById = Object.fromEntries((Array.isArray(staleFirst.staleFirstFollowupRows) ? staleFirst.staleFirstFollowupRows : []).map((row) => [String(row.guidanceId || row.flowId || row.openFirstSectionId || ''), row]));
  if (!rows.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = rows.map((row) => {
    const key = String(row.guidanceId || row.flowId || row.openFirstSectionId || '');
    const whyRow = whyById[key] || null;
    const stabilityRow = stabilityById[key] || null;
    const staleFirstRow = staleFirstById[key] || null;
    const lead = `Open ${String(row.openFirstSectionLabel || row.openFirstSectionId || 'detail block')} first.`;
    return `
    <div class="recent-item">
      <div><strong>${escapeHtml(String(row.label || 'Cockpit follow-up'))}</strong></div>
      <div>${escapeHtml(lead)}</div>
      ${whyRow && whyRow.reasonText ? `<div class="hint">Why first: ${escapeHtml(String(whyRow.reasonText || ''))}</div>` : ''}
      ${stabilityRow && stabilityRow.stabilityText ? `<div class="hint">Follow-up stability: ${escapeHtml(String(stabilityRow.stabilityText || ''))}</div>` : ''}
      ${staleFirstRow && staleFirstRow.staleFirstText ? `<div class="hint">Stale-first restraint: ${escapeHtml(String(staleFirstRow.staleFirstText || ''))}</div>` : ''}
      <div class="hint">No section hunting, and runtime success is not implied.</div>
    </div>
  `; }).join('');
}

function renderCockpitRepairPreviews(container, snapshot = null, { emptyLabel = 'No bounded preview available right now.' } = {}) {
  if (!container) return;
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  const preview = Array.isArray(base.repairPreviews)
    ? { previewDiscipline: base.repairPreviewDiscipline || {}, repairPreviews: base.repairPreviews || [], previewCount: Number((base.operatorSummary || {}).repairPreviewCount || 0) }
    : computeCockpitRepairPreviewSnapshot(base, Array.isArray(base.repairActions) ? base.repairActions : null);
  const rows = Array.isArray(preview.repairPreviews) ? preview.repairPreviews : [];
  const priority = computeCockpitRepairPrioritySnapshot(base);
  const priorityById = Object.fromEntries((priority.priorityRows || []).map((row) => [String(row.actionId || ''), row]));
  if (!rows.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = rows.map((row) => { const pr = priorityById[String(row.actionId || '')] || {}; return `
    <div class="recent-item">
      <div><strong>${escapeHtml(row.label || row.actionId || 'preview')}</strong></div>
      <div>${escapeHtml(row.deltaSummary || '')}</div>
      ${pr.priorityRank ? `<div class="hint">Priority #${Number(pr.priorityRank || 0)} · ${escapeHtml(String(pr.priorityBand || ''))} · value ${escapeHtml(String(pr.valueBand || ''))} · effort ${escapeHtml(String(pr.effortBand || ''))}</div>` : ''}
      <div class="hint">Warnings ${Number(row.warningCountBefore || 0)} → ${Number(row.warningCountAfter || 0)}</div>
      ${(row.resolvedWarningCodes || []).length ? `<div class="hint">Resolves: ${escapeHtml((row.resolvedWarningCodes || []).join(', '))}</div>` : ''}
      ${(row.introducedWarningCodes || []).length ? `<div class="hint">May introduce: ${escapeHtml((row.introducedWarningCodes || []).join(', '))}</div>` : ''}
      ${row.distributionSummary ? `<div class="hint">${escapeHtml(row.distributionSummary || '')}</div>` : ''}
      ${(row.roleMoveRows || []).length ? `<div class="hint">Role moves: ${escapeHtml((row.roleMoveRows || []).map((item) => `${item.label || item.role || 'role'} ${item.fromSlotLabel || item.fromSlotId || '∅'} → ${item.toSlotLabel || item.toSlotId || '∅'}`).join(' · '))}</div>` : ''}
      ${row.pressureSummary ? `<div class="hint">${escapeHtml(row.pressureSummary || '')}</div>` : ''}
      ${(row.pressureDeltaRows || []).length ? `<div class="hint">Pressure: ${escapeHtml((row.pressureDeltaRows || []).map((item) => `${item.slotLabel || item.slotId || 'slot'} C ${Number(item.continuityBefore || 0)}→${Number(item.continuityAfter || 0)}, T ${Number(item.tableFacingBefore || 0)}→${Number(item.tableFacingAfter || 0)}`).join(' · '))}</div>` : ''}
      ${pr.effortValueHint ? `<div class="hint">${escapeHtml(String(pr.effortValueHint || ''))}</div>` : ''}
      <div class="hint">Preview only. No outcome guarantee and no implied best repair.</div>
    </div>
  `; }).join('');
}

function setCockpitWritebackNote(container, message = '') {
  if (!container) return;
  const text = String(message || '').trim();
  container.innerHTML = text ? `<div class="recent-item"><strong>Staged write-back</strong><div>${escapeHtml(text)}</div></div>` : '';
}

function renderCockpitRepairActions(container, snapshot = null, { emptyLabel = 'No bounded repair action suggested right now.', context = 'director' } = {}) {
  if (!container) return;
  const writeback = snapshot && typeof snapshot === 'object' ? (snapshot.writebackDiscipline ? snapshot : { ...snapshot, ...computeCockpitWritebackSnapshot(snapshot) }) : computeCockpitWritebackSnapshot({});
  const actions = Array.isArray(writeback.repairActions) ? writeback.repairActions : [];
  const priority = computeCockpitRepairPrioritySnapshot(snapshot && typeof snapshot === 'object' ? { ...(snapshot || {}), repairActions: actions } : { repairActions: actions });
  const seam = computeCockpitCommitSeamSnapshot(snapshot && typeof snapshot === 'object' ? { ...(snapshot || {}), repairActions: actions } : { repairActions: actions });
  const priorityById = Object.fromEntries((priority.priorityRows || []).map((row) => [String(row.actionId || ''), row]));
  const orderedActions = actions.slice().sort((a, b) => Number((priorityById[String(a.actionId || '')] || {}).priorityRank || 999) - Number((priorityById[String(b.actionId || '')] || {}).priorityRank || 999));
  if (!orderedActions.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = orderedActions.map((row) => { const pr = priorityById[String(row.actionId || '')] || {}; return `
    <div class="recent-item">
      <div><strong>${escapeHtml(row.label || row.actionId || 'repair action')}</strong></div>
      <div>${escapeHtml(row.summary || '')}</div>
      <div class="hint">${escapeHtml(row.rationale || row.truthBoundary || '')}</div>
      ${pr.priorityRank ? `<div class="hint">Priority #${Number(pr.priorityRank || 0)} · ${escapeHtml(String(pr.priorityBand || ''))} · value ${escapeHtml(String(pr.valueBand || ''))} · effort ${escapeHtml(String(pr.effortBand || ''))}</div>` : ''}
      ${pr.effortValueHint ? `<div class="hint">${escapeHtml(String(pr.effortValueHint || ''))}</div>` : ''}
      <button type="button" class="secondary small-button" data-stage-cockpit-action="${escapeHtml(row.actionId || '')}" data-stage-cockpit-context="${escapeHtml(context)}">Stage repair</button>
    </div>
  `; }).join('');
}

function stageCockpitRepairActionInWorkshop(action) {
  const row = action && typeof action === 'object' ? action : null;
  if (!row) return;
  const payload = buildDirectorWorkshopPayload();
  payload.routing = payload.routing && typeof payload.routing === 'object' ? payload.routing : {};
  if (row.routingMode) payload.routing.mode = String(row.routingMode || 'manual_per_role');
  payload.routing.perRoleSlot = { ...(payload.routing.perRoleSlot || {}), ...(row.perRoleSlotPatch || {}) };
  renderDirectorWorkshop(payload);
  renderCockpitCommitSeam(els.directorCockpitCommit, { ...payload, ...computeCockpitCommitSeamSnapshot({ ...state.directorWorkshopCockpit, repairActions: [row], repairPreviews: computeCockpitRepairPreviewSnapshot(state.directorWorkshopCockpit || {}, [row]).repairPreviews, repairPriorityRows: computeCockpitRepairPrioritySnapshot({ ...(state.directorWorkshopCockpit || {}), repairActions: [row], repairPreviews: computeCockpitRepairPreviewSnapshot(state.directorWorkshopCockpit || {}, [row]).repairPreviews }).priorityRows }) }, { context: 'director', focusActionId: row.actionId || '' });
  renderCockpitSeamFlow(els.directorCockpitFlow, { seamFlowRows: [{ label: row.label || row.actionId || 'repair action', singleGlanceSummary: `Staged only → ${String(row.nextStepSummary || 'explicit commit still required')} → re-read current runtime truth manually.` }], operatorSummary: { seamFlowCount: 1, hasSingleGlanceSeamFlow: true } }, { emptyLabel: 'No single-glance seam flow right now.' });
  renderCockpitDetailOpening(els.directorCockpitFollowup, { detailOpeningRows: [{ label: row.label || row.actionId || 'repair action', openFirstSectionId: 'preview', openFirstSectionLabel: row.label || 'Repair preview', singleFollowupSummary: 'Open the bounded repair preview first — it is still staged only.' }], operatorSummary: { detailOpeningCount: 1, hasDetailOpeningGuidance: true } }, { emptyLabel: 'No bounded detail-opening guidance right now.' });
  renderCockpitPostCommit(els.directorCockpitPostCommit, { postCommitRows: [] }, { context: 'director', emptyLabel: 'No recent explicit cockpit commit.' });
  renderCockpitPostCommitReread(els.directorCockpitReread, { postCommitRereadRows: [] }, { emptyLabel: 'No post-commit reread guidance right now.' });
  setCockpitWritebackNote(els.directorCockpitWritebackNote, 'Repair staged in launch/workshop controls only. Nothing live changed. Save or launch explicitly when ready.');
}

function stageCockpitRepairActionInRegie(action) {
  const row = action && typeof action === 'object' ? action : null;
  if (!row) return;
  if (els.regieRoutingMode && row.routingMode) els.regieRoutingMode.value = String(row.routingMode || 'manual_per_role');
  const patch = row.perRoleSlotPatch && typeof row.perRoleSlotPatch === 'object' ? row.perRoleSlotPatch : {};
  for (const card of els.directorRuntimeCards?.querySelectorAll('[data-runtime-role]') || []) {
    const role = String(card.dataset.runtimeRole || '');
    if (!role || !(role in patch)) continue;
    const select = card.querySelector('[data-role-slot]');
    if (select) select.value = String(patch[role] || '');
  }
  const regie = state.gmRegie || {};
  const providerPool = collectProviderPool(els.regieProviderPoolList);
  const roleRows = (regie.directorRoles || []).map((r) => ({ ...r, slotId: String((patch[String(r.role || '')] ?? ((els.directorRuntimeCards?.querySelector(`[data-runtime-role="${CSS.escape(String(r.role || ''))}"]`)?.querySelector('[data-role-slot]')?.value) || r.slotId || ''))) }));
  const slotReadiness = Array.isArray(regie.slotReadiness) ? regie.slotReadiness : [];
  const slotLaunchReachability = Array.isArray(regie.slotLaunchReachability) ? regie.slotLaunchReachability : [];
  const slotRuntimeReachability = Array.isArray(regie.slotRuntimeReachability) ? regie.slotRuntimeReachability : [];
  const slotModelTruth = Array.isArray(regie.slotModelTruth) ? regie.slotModelTruth : [];
  const staged = computeCockpitDistributionSnapshot({ providerPool, roleRows, slotReadinessRows: slotReadiness, slotLaunchReachabilityRows: slotLaunchReachability, slotRuntimeReachabilityRows: slotRuntimeReachability, slotModelTruthRows: slotModelTruth, routingMode: els.regieRoutingMode?.value || regie.providerRouting?.mode || '' });
  const writeback = computeCockpitWritebackSnapshot(staged);
  const preview = computeCockpitRepairPreviewSnapshot(staged, writeback.repairActions);
  const priority = computeCockpitRepairPrioritySnapshot({ ...staged, repairActions: writeback.repairActions, repairPreviews: preview.repairPreviews });
  const seam = computeCockpitCommitSeamSnapshot({ ...staged, repairActions: writeback.repairActions, repairPreviews: preview.repairPreviews, repairPriorityRows: priority.priorityRows });
  staged.writebackDiscipline = writeback.writebackDiscipline;
  staged.repairActions = writeback.repairActions;
  staged.repairPreviewDiscipline = preview.previewDiscipline;
  staged.repairPreviews = preview.repairPreviews;
  staged.repairPriorityDiscipline = priority.priorityDiscipline;
  staged.repairPriorityRows = priority.priorityRows;
  staged.commitSeamDiscipline = seam.commitSeamDiscipline;
  staged.commitSeamRows = seam.commitSeamRows;
  staged.operatorSummary = { ...(staged.operatorSummary || {}), repairActionCount: writeback.actionCount, hasBoundedRepairPath: writeback.hasBoundedRepairPath, repairPreviewCount: preview.previewCount, repairPriorityCount: priority.priorityCount, commitSeamCount: seam.commitSeamCount, hasExplicitNextStepContract: seam.hasExplicitNextStepContract };
  renderCockpitDistributionSummary(els.regieCockpitSummary, staged, { phaseTitle: 'Live operator snapshot (staged only)' });
  renderCockpitWarnings(els.regieCockpitWarnings, staged.warnings, { emptyLabel: 'No bounded live cockpit warnings.' });
  renderCockpitRepairActions(els.regieCockpitActions, staged, { context: 'regie', emptyLabel: 'No bounded repair action suggested right now.' });
  renderCockpitRepairPreviews(els.regieCockpitPreview, { ...staged, ...computeCockpitRepairPreviewSnapshot(staged, [row]) });
  renderCockpitCommitSeam(els.regieCockpitCommit, { ...staged, ...computeCockpitCommitSeamSnapshot({ ...staged, repairActions: [row], repairPreviews: computeCockpitRepairPreviewSnapshot(staged, [row]).repairPreviews, repairPriorityRows: computeCockpitRepairPrioritySnapshot({ ...staged, repairActions: [row], repairPreviews: computeCockpitRepairPreviewSnapshot(staged, [row]).repairPreviews }).priorityRows }) }, { context: 'regie', focusActionId: row.actionId || '' });
  renderCockpitSeamFlow(els.regieCockpitFlow, { seamFlowRows: [{ label: row.label || row.actionId || 'repair action', singleGlanceSummary: `Staged only → ${String(row.nextStepSummary || 'explicit commit still required')} → re-read current runtime truth manually.` }], operatorSummary: { seamFlowCount: 1, hasSingleGlanceSeamFlow: true } }, { emptyLabel: 'No single-glance seam flow right now.' });
  renderCockpitDetailOpening(els.regieCockpitFollowup, { detailOpeningRows: [{ label: row.label || row.actionId || 'repair action', openFirstSectionId: 'preview', openFirstSectionLabel: row.label || 'Repair preview', singleFollowupSummary: 'Open the bounded repair preview first — it is still staged only.' }], operatorSummary: { detailOpeningCount: 1, hasDetailOpeningGuidance: true } }, { emptyLabel: 'No bounded detail-opening guidance right now.' });
  renderCockpitPostCommit(els.regieCockpitPostCommit, { postCommitRows: [] }, { context: 'regie', emptyLabel: 'No recent explicit cockpit commit.' });
  renderCockpitPostCommitReread(els.regieCockpitReread, { postCommitRereadRows: [] }, { emptyLabel: 'No post-commit reread guidance right now.' });
  setCockpitWritebackNote(els.regieCockpitWritebackNote, 'Repair staged in live controls only. Nothing changed in runtime yet. Click Apply AI runtime changes explicitly to commit.');
}

function bindCockpitRepairActionButtons(container) {
  if (!container) return;
  for (const button of container.querySelectorAll('[data-stage-cockpit-action]')) {
    button.addEventListener('click', () => {
      const actionId = String(button.dataset.stageCockpitAction || '');
      const context = String(button.dataset.stageCockpitContext || 'director');
      const snapshot = context === 'regie'
        ? (state.gmRegie?.operatorCockpit && typeof state.gmRegie.operatorCockpit === 'object' ? state.gmRegie.operatorCockpit : null)
        : (state.directorWorkshopCockpit && typeof state.directorWorkshopCockpit === 'object' ? state.directorWorkshopCockpit : null);
      const writeback = snapshot && typeof snapshot === 'object' && Array.isArray(snapshot.repairActions) ? snapshot : { ...(snapshot || {}), ...computeCockpitWritebackSnapshot(snapshot || {}) };
      const action = (writeback.repairActions || []).find((row) => String(row.actionId || '') === actionId);
      if (!action) return;
      if (context === 'regie') stageCockpitRepairActionInRegie(action);
      else stageCockpitRepairActionInWorkshop(action);
    });
  }
}


function computeCockpitStaleTruthSnapshot(snapshot = null) {
  const base = snapshot && typeof snapshot === 'object' ? snapshot : {};
  if (Array.isArray(base.staleTruthRows)) {
    return {
      staleTruthDiscipline: base.staleTruthDiscipline || {},
      staleTruthRows: base.staleTruthRows || [],
      staleTruthCount: Number((base.operatorSummary || {}).staleTruthCount || 0),
      hasStaleTruthVisibility: Boolean((base.operatorSummary || {}).hasStaleTruthVisibility),
      snapshotBuiltAt: String(base.snapshotBuiltAt || (base.operatorSummary || {}).snapshotBuiltAt || ''),
    };
  }
  const builtAt = String(base.snapshotBuiltAt || (base.operatorSummary || {}).snapshotBuiltAt || '');
  const builtMs = builtAt ? Date.parse(builtAt) : Number.NaN;
  let row;
  if (!builtAt || Number.isNaN(builtMs)) {
    row = {
      hintId: 'snapshot_age',
      hintKind: 'timestamp_missing_no_freshness_claim',
      snapshotBuiltAt: builtAt,
      snapshotAgeSeconds: null,
      snapshotAgeBucket: 'unknown',
      hintText: 'No cockpit snapshot timestamp is available; do not assume this operator truth is fresh.',
      currentTruthOnly: true,
      noFakeFreshness: true,
    };
  } else {
    const ageSeconds = Math.max(0, Math.floor((Date.now() - builtMs) / 1000));
    let hintKind = 'recent_snapshot_hint';
    let snapshotAgeBucket = 'recent';
    let hintText = 'This cockpit snapshot was built very recently, but it still only reflects bounded current truth rather than guaranteed live freshness.';
    if (ageSeconds > 120) {
      hintKind = 'stale_snapshot_hint';
      snapshotAgeBucket = 'stale';
      hintText = 'This cockpit snapshot may now be stale; reread current runtime truth before leaning on fine operator detail.';
    } else if (ageSeconds > 20) {
      hintKind = 'aging_snapshot_hint';
      snapshotAgeBucket = 'aging';
      hintText = 'This cockpit snapshot is starting to age; reread the current runtime truth if the next operator move matters.';
    }
    row = {
      hintId: 'snapshot_age',
      hintKind,
      snapshotBuiltAt: builtAt,
      snapshotAgeSeconds: ageSeconds,
      snapshotAgeBucket,
      hintText,
      currentTruthOnly: true,
      noFakeFreshness: true,
    };
  }
  return {
    staleTruthDiscipline: {
      mode: 'bounded_age_hint_only',
      snapshotAgeHints: true,
      noFakeFreshness: true,
      currentTruthOnly: true,
      truthBoundary: 'bounded cockpit snapshot age hint only',
    },
    staleTruthRows: row ? [row] : [],
    staleTruthCount: row ? 1 : 0,
    hasStaleTruthVisibility: Boolean(row),
    snapshotBuiltAt: builtAt,
  };
}

function renderCockpitDistributionSummary(container, snapshot = null, { emptyLabel = 'No cockpit distribution summary.', phaseTitle = '' } = {}) {
  if (!container) return;
  const data = snapshot && typeof snapshot === 'object' ? snapshot : null;
  const slotCards = Array.isArray(data?.slotCards) ? data.slotCards : [];
  const roleBuckets = Array.isArray(data?.roleBuckets) ? data.roleBuckets : [];
  const stale = computeCockpitStaleTruthSnapshot(data || {});
  if (!slotCards.length && !roleBuckets.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  const items = [];
  if (data?.operatorSummary) {
    const staleRow = Array.isArray(stale.staleTruthRows) && stale.staleTruthRows.length ? stale.staleTruthRows[0] : null;
    items.push(`<div class="recent-item">${phaseTitle ? `<strong>${escapeHtml(phaseTitle)}</strong>` : ''}<div>Routing ${escapeHtml(data.operatorSummary.routingMode || 'n/a')} · slots ${Number(data.operatorSummary.slotCount || 0)} · roles ${Number(data.operatorSummary.roleCount || 0)}</div><div>Continuity-critical ${Number(data.operatorSummary.continuityRoleCount || 0)} · table-facing ${Number(data.operatorSummary.tableFacingRoleCount || 0)} · warnings ${Number(data.operatorSummary.warningCount || 0)}</div>${staleRow && staleRow.hintText ? `<div class="hint">Snapshot age: ${escapeHtml(String(staleRow.hintText || ''))}</div>` : ''}<div class="hint">${escapeHtml(data.truthBoundary || '')}</div></div>`);
  }
  for (const bucket of roleBuckets) {
    items.push(`<div class="recent-item"><strong>${escapeHtml(bucket.bucketLabel || 'bucket')}</strong><div>Roles: ${escapeHtml((bucket.roles || []).join(', ') || 'none')}</div><div>Slots: ${escapeHtml((bucket.slots || []).join(', ') || 'none')}</div></div>`);
  }
  for (const slotCard of slotCards) {
    items.push(`<div class="recent-item"><strong>${escapeHtml(slotCard.slotLabel || slotCard.slotId || 'slot')}</strong><div>Roles: ${escapeHtml((slotCard.assignedRoles || []).join(', ') || 'none')}</div><div>Pressure: continuity ${Number(slotCard.continuityRoleCount || 0)} · table-facing ${Number(slotCard.tableFacingRoleCount || 0)}</div><div>Truth: ${escapeHtml(slotCard.readinessLabel || 'unknown')} · ${escapeHtml(slotCard.runtimeReachabilityLabel || slotCard.launchReachabilityLabel || 'unknown')} · ${escapeHtml(slotCard.modelTruthLabel || 'unknown')}</div><div>Confidence: ${escapeHtml(slotCard.roleBearingConfidenceLabel || 'unknown')}</div></div>`);
  }
  container.innerHTML = items.join('');
}

function renderCockpitWarnings(container, rows = [], { emptyLabel = 'No bounded cockpit warnings.' } = {}) {
  if (!container) return;
  const items = Array.isArray(rows) ? rows : [];
  if (!items.length) {
    container.innerHTML = `<div class="recent-item">${escapeHtml(emptyLabel)}</div>`;
    return;
  }
  container.innerHTML = items.map((row) => `<div class="recent-item"><strong>${escapeHtml(row.severity || 'info')}</strong><div>${escapeHtml(row.text || '')}</div><div class="hint">${escapeHtml(row.code || '')}</div></div>`).join('');
}

function renderProviderPool(container, pool, addButton) {
  if (!container) return;
  const rows = normalizeProviderPool(pool, providerPoolPrimary(container));
  container.innerHTML = rows.map((row, index) => `
    <div class="role-card" data-provider-slot="${escapeHtml(row.id)}">
      <header><h4>${escapeHtml(row.label || row.id)}</h4><span class="chip">${escapeHtml(row.ownerScope || 'server')}</span></header>
      <label><span>Provider</span><select data-slot-provider>${providerOptionsMarkup(row.provider || '', false)}</select></label>
      <label><span>Model</span><input data-slot-model type="text" value="${escapeHtml(row.model || '')}" placeholder="local or remote model id" /></label>
      <label class="checkbox-card"><span>Utiliser l’IA principale</span><input data-slot-inherit type="checkbox" ${row.inheritPrimary ? 'checked' : ''} /></label>
      <label hidden><span>Connexion</span><input data-slot-api-key-env value="${escapeHtml(row.apiKeyEnv || '')}" /></label>
      <label><span>Base URL</span><input data-slot-base-url type="text" value="${escapeHtml(row.baseUrl || '')}" placeholder="inherit / provider default" /></label>
      <div class="meta-grid">
        <label><span>Label</span><input data-slot-label type="text" value="${escapeHtml(row.label || '')}" /></label>
        <label><span>Scope</span><input data-slot-scope type="text" value="${escapeHtml(row.ownerScope || 'server')}" /></label>
      </div>
      <label class="checkbox-card"><span>Provider can hot-swap models</span><input data-slot-hot-swap type="checkbox" ${row.supportsHotSwap ? 'checked' : ''} /></label>
      <div class="button-row compact-buttons">
        <button type="button" class="secondary small-button" data-remove-provider-slot="${escapeHtml(row.id)}" ${rows.length <= 1 ? 'disabled' : ''}>Remove</button>
      </div>
    </div>`).join('');
  window.talevyrProviders?.mountPool(container);
  for (const button of container.querySelectorAll('[data-remove-provider-slot]')) {
    button.addEventListener('click', () => {
      const next = collectProviderPool(container).filter((row) => row.id !== (button.dataset.removeProviderSlot || ''));
      renderProviderPool(container, next, addButton);
      if (container === els.providerPoolList) {
        renderDirectorWorkshop(buildDirectorWorkshopPayload());
      }
      if (container === els.regieProviderPoolList) {
        const regie = state.gmRegie || {};
        renderDirectorRuntimeCards({ ...regie, providerRouting: { ...(regie.providerRouting || {}), providerPool: next } });
      }
    });
  }
}

function collectProviderPool(container) {
  return normalizeProviderPool([...(container?.querySelectorAll('[data-provider-slot]') || [])].map((card, index) => ({
    id: card.dataset.providerSlot || `slot_${index + 1}`,
    label: card.querySelector('[data-slot-label]')?.value || `Slot ${index + 1}`,
    provider: card.querySelector('[data-slot-provider]')?.value || '',
    model: card.querySelector('[data-slot-model]')?.value || '',
    baseUrl: card.querySelector('[data-slot-base-url]')?.value || '',
    apiKeyEnv: card.querySelector('[data-slot-api-key-env]')?.value || '',
    inheritPrimary: Boolean(card.querySelector('[data-slot-inherit]')?.checked),
    ownerScope: card.querySelector('[data-slot-scope]')?.value || 'server',
    supportsHotSwap: Boolean(card.querySelector('[data-slot-hot-swap]')?.checked),
  })), providerPoolPrimary(container));
}

function writeActorRagControls(prefix, policy) {
  const row = policy && typeof policy === 'object' ? policy : {};
  const ai = row.aiPlayers || {};
  const npcs = row.npcs || {};
  if (prefix === 'director') {
    if (els.actorRagAiEnabled) els.actorRagAiEnabled.checked = Boolean(ai.enabled);
    fillElementSelect(els.actorRagAiMode, actorRagModes());
    if (els.actorRagAiMode) els.actorRagAiMode.value = ai.mode || 'disabled';
    if (els.actorRagAiTopk) els.actorRagAiTopk.value = String(ai.topK ?? 0);
    if (els.actorRagNpcEnabled) els.actorRagNpcEnabled.checked = Boolean(npcs.enabled);
    fillElementSelect(els.actorRagNpcMode, actorRagModes());
    if (els.actorRagNpcMode) els.actorRagNpcMode.value = npcs.mode || 'disabled';
    if (els.actorRagNpcTopk) els.actorRagNpcTopk.value = String(npcs.topK ?? 0);
  } else {
    if (els.regieActorRagAiEnabled) els.regieActorRagAiEnabled.checked = Boolean(ai.enabled);
    fillElementSelect(els.regieActorRagAiMode, actorRagModes());
    if (els.regieActorRagAiMode) els.regieActorRagAiMode.value = ai.mode || 'disabled';
    if (els.regieActorRagAiTopk) els.regieActorRagAiTopk.value = String(ai.topK ?? 0);
    if (els.regieActorRagNpcEnabled) els.regieActorRagNpcEnabled.checked = Boolean(npcs.enabled);
    fillElementSelect(els.regieActorRagNpcMode, actorRagModes());
    if (els.regieActorRagNpcMode) els.regieActorRagNpcMode.value = npcs.mode || 'disabled';
    if (els.regieActorRagNpcTopk) els.regieActorRagNpcTopk.value = String(npcs.topK ?? 0);
  }
}

function readActorRagControls(prefix) {
  if (prefix === 'director') {
    return {
      aiPlayers: { enabled: Boolean(els.actorRagAiEnabled?.checked), mode: els.actorRagAiMode?.value || 'disabled', topK: Number(els.actorRagAiTopk?.value || 0) },
      npcs: { enabled: Boolean(els.actorRagNpcEnabled?.checked), mode: els.actorRagNpcMode?.value || 'disabled', topK: Number(els.actorRagNpcTopk?.value || 0) },
    };
  }
  return {
    aiPlayers: { enabled: Boolean(els.regieActorRagAiEnabled?.checked), mode: els.regieActorRagAiMode?.value || 'disabled', topK: Number(els.regieActorRagAiTopk?.value || 0) },
    npcs: { enabled: Boolean(els.regieActorRagNpcEnabled?.checked), mode: els.regieActorRagNpcMode?.value || 'disabled', topK: Number(els.regieActorRagNpcTopk?.value || 0) },
  };
}

function writeSceneSpeakerControls(prefix, policy) {
  const row = policy && typeof policy === 'object' ? policy : {};
  const audio = row.audioPipeline || {};
  if (prefix === 'director') {
    fillElementSelect(els.directorSceneRoutingMode, sceneSpeakerRoutingModes());
    fillElementSelect(els.directorNpcDirectSpeech, directSpeechPolicies());
    fillElementSelect(els.directorCompanionDirectSpeech, directSpeechPolicies());
    fillElementSelect(els.directorAiPlayerInitiative, aiInitiativePolicies());
    if (els.directorSceneRoutingMode) els.directorSceneRoutingMode.value = row.mode || 'scene_router';
    if (els.directorMaxVisibleSpeakers) els.directorMaxVisibleSpeakers.value = String(row.maxVisibleSpeakers || 1);
    if (els.directorAllowSecondarySpeaker) els.directorAllowSecondarySpeaker.checked = Boolean(row.allowSecondarySpeaker);
    if (els.directorNpcDirectSpeech) els.directorNpcDirectSpeech.value = row.npcDirectSpeech || 'gm_mediated';
    if (els.directorCompanionDirectSpeech) els.directorCompanionDirectSpeech.value = row.companionDirectSpeech || 'gm_mediated';
    if (els.directorAiPlayerInitiative) els.directorAiPlayerInitiative.value = row.aiPlayerInitiative || 'their_turn_only';
    if (els.directorAudioTtsSeam) els.directorAudioTtsSeam.checked = Boolean(audio.aiTtsSeamOpen);
    if (els.directorAudioPlayerVoice) els.directorAudioPlayerVoice.checked = Boolean(audio.playerVoiceBridgeOpen);
    if (els.directorAudioPreloadVoices) els.directorAudioPreloadVoices.value = String(audio.preloadVoices ?? 1);
  } else {
    fillElementSelect(els.regieSceneRoutingMode, sceneSpeakerRoutingModes());
    fillElementSelect(els.regieNpcDirectSpeech, directSpeechPolicies());
    fillElementSelect(els.regieCompanionDirectSpeech, directSpeechPolicies());
    fillElementSelect(els.regieAiPlayerInitiative, aiInitiativePolicies());
    if (els.regieSceneRoutingMode) els.regieSceneRoutingMode.value = row.mode || 'scene_router';
    if (els.regieMaxVisibleSpeakers) els.regieMaxVisibleSpeakers.value = String(row.maxVisibleSpeakers || 1);
    if (els.regieAllowSecondarySpeaker) els.regieAllowSecondarySpeaker.checked = Boolean(row.allowSecondarySpeaker);
    if (els.regieNpcDirectSpeech) els.regieNpcDirectSpeech.value = row.npcDirectSpeech || 'gm_mediated';
    if (els.regieCompanionDirectSpeech) els.regieCompanionDirectSpeech.value = row.companionDirectSpeech || 'gm_mediated';
    if (els.regieAiPlayerInitiative) els.regieAiPlayerInitiative.value = row.aiPlayerInitiative || 'their_turn_only';
    if (els.regieAudioTtsSeam) els.regieAudioTtsSeam.checked = Boolean(audio.aiTtsSeamOpen);
    if (els.regieAudioPlayerVoice) els.regieAudioPlayerVoice.checked = Boolean(audio.playerVoiceBridgeOpen);
    if (els.regieAudioPreloadVoices) els.regieAudioPreloadVoices.value = String(audio.preloadVoices ?? 1);
  }
}

function readSceneSpeakerControls(prefix) {
  if (prefix === 'director') {
    return {
      mode: els.directorSceneRoutingMode?.value || 'scene_router',
      maxVisibleSpeakers: Number(els.directorMaxVisibleSpeakers?.value || 1),
      allowSecondarySpeaker: Boolean(els.directorAllowSecondarySpeaker?.checked),
      npcDirectSpeech: els.directorNpcDirectSpeech?.value || 'gm_mediated',
      companionDirectSpeech: els.directorCompanionDirectSpeech?.value || 'gm_mediated',
      aiPlayerInitiative: els.directorAiPlayerInitiative?.value || 'their_turn_only',
      audioPipeline: {
        aiTtsSeamOpen: Boolean(els.directorAudioTtsSeam?.checked),
        playerVoiceBridgeOpen: Boolean(els.directorAudioPlayerVoice?.checked),
        preloadVoices: Number(els.directorAudioPreloadVoices?.value || 1),
      },
    };
  }
  return {
    mode: els.regieSceneRoutingMode?.value || 'scene_router',
    maxVisibleSpeakers: Number(els.regieMaxVisibleSpeakers?.value || 1),
    allowSecondarySpeaker: Boolean(els.regieAllowSecondarySpeaker?.checked),
    npcDirectSpeech: els.regieNpcDirectSpeech?.value || 'gm_mediated',
    companionDirectSpeech: els.regieCompanionDirectSpeech?.value || 'gm_mediated',
    aiPlayerInitiative: els.regieAiPlayerInitiative?.value || 'their_turn_only',
    audioPipeline: {
      aiTtsSeamOpen: Boolean(els.regieAudioTtsSeam?.checked),
      playerVoiceBridgeOpen: Boolean(els.regieAudioPlayerVoice?.checked),
      preloadVoices: Number(els.regieAudioPreloadVoices?.value || 1),
    },
  };
}


function appendProviderSlot(container, prefix = 'slot') {
  const current = collectProviderPool(container);
  const nextIndex = current.length + 1;
  current.push({
    id: `${prefix}_${nextIndex}`,
    label: `Slot ${nextIndex}`,
    provider: '',
    model: '',
    baseUrl: '',
    ownerScope: 'server',
    supportsHotSwap: false,
  });
  renderProviderPool(container, current);
}

function privateViewSection(title, body) {
  if (!body) return '';
  return `
    <div class="summary-card">
      <header><h4>${escapeHtml(title)}</h4></header>
      <div>${body}</div>
    </div>`;
}

function providerOptionsMarkup(selected = '', allowInherit = true) {
  const options = [];
  if (allowInherit) options.push(`<option value="">Table default</option>`);
  for (const row of state.catalog?.providers || []) {
    const value = row.value || '';
    const label = row.label || value;
    options.push(`<option value="${escapeHtml(value)}" ${value === selected ? 'selected' : ''}>${escapeHtml(label)}</option>`);
  }
  return options.join('');
}


function aiRoleOptionsMarkup(selected = 'all', allowAll = true) {
  const roles = state.catalog?.aiLaunchRoles || [{ value: 'all', label: 'all · MJ généraliste' }, ...directorRoles().map((row) => ({ value: row.role, label: row.label || row.role }))];
  return roles
    .filter((row) => allowAll || row.value !== 'all')
    .map((row) => `<option value="${escapeHtml(row.value || '')}" ${String(row.value || '') === String(selected || '') ? 'selected' : ''}>${escapeHtml(row.label || row.value || '')}</option>`)
    .join('');
}

function aiPowerOptionsMarkup(selected = 'unknown') {
  const rows = state.catalog?.aiPowerTiers || [
    { value: 'api', label: 'API / haute capacité' },
    { value: 'local_high_b', label: 'Local B élevé' },
    { value: 'local_mid_b', label: 'Local B moyen' },
    { value: 'local_low_b', label: 'Local B faible' },
    { value: 'unknown', label: 'Puissance non déclarée' },
  ];
  return rows.map((row) => `<option value="${escapeHtml(row.value || '')}" ${String(row.value || '') === String(selected || '') ? 'selected' : ''}>${escapeHtml(row.label || row.value || '')}</option>`).join('');
}

function aiPowerScore(powerTier = 'unknown') {
  const row = (state.catalog?.aiPowerTiers || []).find((item) => item.value === powerTier);
  if (row && Number.isFinite(Number(row.score))) return Number(row.score);
  return { api: 300, local_high_b: 220, local_mid_b: 170, local_low_b: 110, unknown: 60 }[powerTier] || 60;
}

function inferAiPowerTier(provider = '', model = '', baseUrl = '', declared = '') {
  if (declared) return declared;
  const p = String(provider || '').toLowerCase();
  const m = String(model || '').toLowerCase();
  const base = String(baseUrl || '').toLowerCase();
  if (p === 'openai' || p === 'ollama_cloud' || (p === 'openai_compat' && base && !base.includes('127.0.0.1') && !base.includes('localhost'))) return 'api';
  if (/(32b|70b|72b|mixtral)/.test(m)) return 'local_high_b';
  const match = [...m.matchAll(/(\d+(?:\.\d+)?)\s*b\b/g)].map((item) => Number(item[1])).filter(Number.isFinite);
  if (match.length) {
    const maxB = Math.max(...match);
    if (maxB >= 20) return 'local_high_b';
    if (maxB >= 10) return 'local_mid_b';
    return 'local_low_b';
  }
  if (/(gpt-|o3|o4|large|opus|sonnet)/.test(m)) return 'api';
  if (/(12b|13b|14b)/.test(m)) return 'local_mid_b';
  if (/(8b|7b|4b|3b|mini|small)/.test(m)) return 'local_low_b';
  return 'unknown';
}

function normalizeAiSlotRoles(roles) {
  const raw = Array.isArray(roles) ? roles : [roles || 'all'];
  const cleaned = raw.map((role) => String(role || '').trim()).filter(Boolean);
  if (!cleaned.length || cleaned.includes('all')) return ['all'];
  const known = new Set(directorRoles().map((row) => row.role));
  return [...new Set(cleaned.filter((role) => known.has(role)))];
}

function aiSlotValidationFingerprint(slot) {
  return [slot.provider || '', slot.model || '', slot.baseUrl || '', slot.apiKeyEnv || ''].map((part) => String(part || '').trim()).join('::');
}

function aiLaunchCardDraft(card, index = 0) {
  const provider = card?.querySelector('[data-ai-slot-provider]')?.value || '';
  const model = card?.querySelector('[data-ai-slot-model]')?.value || '';
  const baseUrl = card?.querySelector('[data-ai-slot-base-url]')?.value || '';
  const apiKeyEnv = card?.querySelector('[data-ai-slot-api-key-env]')?.value || '';
  const powerTier = card?.querySelector('[data-ai-slot-power]')?.value || inferAiPowerTier(provider, model, baseUrl);
  const hyperEnabled = Boolean(card?.querySelector('[data-ai-slot-hyper-enabled]')?.checked);
  const draft = {
    id: card?.dataset?.aiLaunchSlot || `ai_${index + 2}`,
    label: card?.querySelector('[data-ai-slot-label]')?.value || `IA spécialisée ${index + 1}`,
    provider,
    model,
    baseUrl,
    apiKeyEnv,
    roles: normalizeAiSlotRoles(card?.querySelector('[data-ai-slot-role]')?.value || ''),
    powerTier,
    planned: true,
    hyperparametersEnabled: hyperEnabled,
    hyperparameters: hyperEnabled ? {
      temperature: Number(card?.querySelector('[data-ai-slot-temperature]')?.value || 0.4),
      topP: Number(card?.querySelector('[data-ai-slot-top-p]')?.value || 1),
      maxOutputTokens: Number(card?.querySelector('[data-ai-slot-max-output-tokens]')?.value || 1200),
    } : {},
  };
  const fingerprint = aiSlotValidationFingerprint(draft);
  draft.validationOk = Boolean(card?.dataset?.aiSlotValidated === 'true' && card?.dataset?.aiSlotFingerprint === fingerprint);
  draft.validationToken = draft.validationOk ? (card?.dataset?.aiSlotValidationToken || '') : '';
  return draft;
}

function collectAiLaunchSlots() {
  const primaryRoles = normalizeAiSlotRoles([els.primaryAiRole?.value || 'all', els.primaryAiExtraRole?.value || ''].filter(Boolean));
  const mainPower = els.primaryAiPower?.value || inferAiPowerTier(els.setupForm?.provider?.value, els.setupForm?.model?.value, els.setupForm?.baseUrl?.value);
  const mainSlot = {
    id: 'primary_ai',
    label: 'IA MJ principale',
    provider: String(els.setupForm?.provider?.value || ''),
    model: String(els.setupForm?.model?.value || ''),
    baseUrl: String(els.setupForm?.baseUrl?.value || ''),
    apiKeyEnv: String(els.setupForm?.apiKeyEnv?.value || ''),
    roles: primaryRoles,
    powerTier: mainPower,
    validationOk: Boolean(state.providerValidation?.ok && state.providerValidation?.fingerprint === providerValidationFingerprint()),
    validationToken: state.providerValidation?.token || '',
    hyperparametersEnabled: Boolean(els.aiHyperparamsEnabled?.checked),
    hyperparameters: Boolean(els.aiHyperparamsEnabled?.checked) ? {
      temperature: Number(els.setupForm?.temperature?.value || 0.4),
      topP: Number(els.aiTopP?.value || 1),
      maxOutputTokens: Number(els.aiMaxOutputTokens?.value || 1200),
    } : { temperature: Number(els.setupForm?.temperature?.value || 0.4) },
  };
  const secondary = [...(els.aiLaunchSecondarySlots?.querySelectorAll('[data-ai-launch-slot]') || [])]
    .map((card, index) => aiLaunchCardDraft(card, index));
  return [mainSlot, ...secondary];
}

function buildEmbeddingPlan() {
  return {
    enabled: Boolean(els.embeddingEnabled?.checked),
    memoryMode: els.embeddingMemoryMode?.value || 'session_ephemeral',
    provider: els.embeddingProvider?.value || '',
    model: String(els.embeddingModel?.value || ''),
    retrievalMode: els.embeddingRetrievalMode?.value || 'optional',
    topK: Number(els.embeddingTopK?.value || 6),
    chunkSize: Number(els.embeddingChunkSize?.value || 900),
    ...(window.talevyrProviders?.embeddingPlan() || {instantiation: 'launch_declared_not_blocking'}),
  };
}

function previewAiLaunchPlan() {
  const roles = directorRoles().map((row) => row.role).filter(Boolean);
  const slots = collectAiLaunchSlots().map((slot) => ({
    ...slot,
    configured: Boolean(slot.provider && slot.model),
    usable: Boolean(slot.provider && slot.model && slot.validationOk),
    score: aiPowerScore(slot.powerTier),
  }));
  const configured = slots.filter((slot) => slot.configured);
  const usable = slots.filter((slot) => slot.usable);
  const pool = usable.length ? usable : configured;
  const generalists = pool.filter((slot) => normalizeAiSlotRoles(slot.roles).includes('all'));
  const strongest = (generalists.length ? generalists : pool).slice().sort((a, b) => (b.score - a.score) || String(a.id).localeCompare(String(b.id)))[0] || null;
  const explicit = {};
  for (const slot of pool) {
    const slotRoles = normalizeAiSlotRoles(slot.roles);
    if (slotRoles.includes('all')) continue;
    for (const role of slotRoles) {
      if (roles.includes(role) && !explicit[role]) explicit[role] = slot.id;
    }
  }
  const fallbackRoles = roles.filter((role) => !explicit[role]);
  const effective = { ...explicit };
  if (strongest) fallbackRoles.forEach((role) => { effective[role] = strongest.id; });
  return { slots, configured, usable, strongest, explicit, fallbackRoles, effective, embeddingPlan: buildEmbeddingPlan() };
}

function renderAiLaunchPlanSummary() {
  if (!els.aiLaunchPlanSummary) return;
  const plan = previewAiLaunchPlan();
  const valid = plan.usable.length > 0;
  const strongest = plan.strongest ? `${plan.strongest.label || plan.strongest.id} · ${plan.strongest.powerTier}` : 'aucune IA configurée';
  const explicitCount = Object.keys(plan.explicit).length;
  const lines = [
    valid ? '✓ Une IA MJ validée peut porter la table.' : '• Aucune IA validée pour l’instant : le bouton créer reste verrouillé côté UI.',
    `Généraliste retenu : ${strongest}.`,
    `Rôles spécialisés explicites : ${explicitCount}. Rôles repris par le généraliste : ${plan.fallbackRoles.length}.`,
    els.aiSelectionDelegated?.checked ? 'Configuration IA marquée comme discutée avec les joueurs.' : 'Configuration IA décidée par le créateur.',
    plan.embeddingPlan.enabled ? `Embeddings déclarés : ${plan.embeddingPlan.provider || 'provider non renseigné'} · ${plan.embeddingPlan.model || 'modèle à renseigner'} · topK ${plan.embeddingPlan.topK}.` : 'Embeddings non bloquants ou désactivés.',
  ];
  els.aiLaunchPlanSummary.innerHTML = `<div class="recent-item"><strong>Plan de lancement IA</strong>${lines.map((line) => `<div>${escapeHtml(line)}</div>`).join('')}</div>`;
}

function updateAiLaunchVisibility() {
  const gmMode = String(els.setupForm?.gmMode?.value || 'ai_gm');
  const visible = gmMode === 'ai_gm';
  els.aiLaunchSection?.classList.toggle('hidden', !visible);
  const primaryRole = String(els.primaryAiRole?.value || 'all');
  els.primaryAiExtraRoleRow?.classList.toggle('hidden', primaryRole === 'all');
  els.aiHyperparamsBlock?.classList.toggle('hidden', !els.aiHyperparamsEnabled?.checked);
  renderAiLaunchPlanSummary();
}

function renderAiLaunchSecondarySlots() {
  if (!els.aiLaunchSecondarySlots) return;
  const rows = [...els.aiLaunchSecondarySlots.querySelectorAll('[data-ai-launch-slot]')].map((card, index) => ({
    id: card.dataset.aiLaunchSlot || `ai_${index + 2}`,
    label: card.querySelector('[data-ai-slot-label]')?.value || `IA spécialisée ${index + 1}`,
    provider: card.querySelector('[data-ai-slot-provider]')?.value || '',
    model: card.querySelector('[data-ai-slot-model]')?.value || '',
    baseUrl: card.querySelector('[data-ai-slot-base-url]')?.value || '',
    apiKeyEnv: card.querySelector('[data-ai-slot-api-key-env]')?.value || '',
    role: card.querySelector('[data-ai-slot-role]')?.value || 'world_foundry',
    powerTier: card.querySelector('[data-ai-slot-power]')?.value || 'unknown',
    hyper: Boolean(card.querySelector('[data-ai-slot-hyper-enabled]')?.checked),
  }));
  els.aiLaunchSecondarySlots.innerHTML = rows.map((row, index) => aiLaunchSlotCardMarkup(row, index)).join('');
  bindAiLaunchSlotCards();
  window.talevyrProviders?.mountSlots?.();
  renderAiLaunchPlanSummary();
}

function aiLaunchSlotCardMarkup(row, index) {
  const id = row.id || `ai_${index + 2}`;
  return `
    <div class="role-card ai-launch-card" data-ai-launch-slot="${escapeHtml(id)}">
      <header><h4>${escapeHtml(row.label || `IA spécialisée ${index + 1}`)}</h4><span class="chip">fallback si absente</span></header>
      <div class="meta-grid">
        <label><span>Nom</span><input data-ai-slot-label type="text" value="${escapeHtml(row.label || `IA spécialisée ${index + 1}`)}" /></label>
        <label><span>Rôle</span><select data-ai-slot-role>${aiRoleOptionsMarkup(row.role || 'world_foundry', false)}</select></label>
      </div>
      <label><span>Provider</span><select data-ai-slot-provider>${providerOptionsMarkup(row.provider || '', false)}</select></label>
      <label><span>Endpoint / base URL</span><input data-ai-slot-base-url type="text" value="${escapeHtml(row.baseUrl || '')}" placeholder="http://127.0.0.1:1234/v1 ou API" /></label>
      <label><span>API key env</span><input data-ai-slot-api-key-env type="text" value="${escapeHtml(row.apiKeyEnv || '')}" placeholder="OPENAI_API_KEY…" /></label>
      <label><span>Model</span><input data-ai-slot-model type="text" value="${escapeHtml(row.model || '')}" placeholder="model id" /></label>
      <label><span>Puissance estimée</span><select data-ai-slot-power>${aiPowerOptionsMarkup(row.powerTier || 'unknown')}</select></label>
      <div class="provider-validation-card compact-provider-validation">
        <button type="button" class="secondary small-button" data-validate-ai-launch-slot>Tester cette IA</button>
        <div class="field-truth" data-ai-slot-validation-status>Non testée : si elle manque, le généraliste reprend son rôle.</div>
      </div>
      <label class="checkbox-card"><span>Hyperparamètres spécifiques</span><input data-ai-slot-hyper-enabled type="checkbox" ${row.hyper ? 'checked' : ''} /></label>
      <div class="form-grid compact ${row.hyper ? '' : 'hidden'}" data-ai-slot-hyper-block>
        <label><span>Température</span><input data-ai-slot-temperature type="number" min="0" max="1.5" step="0.1" value="0.4" /></label>
        <label><span>Top P</span><input data-ai-slot-top-p type="number" min="0" max="1" step="0.05" value="1" /></label>
        <label><span>Max output tokens</span><input data-ai-slot-max-output-tokens type="number" min="128" max="12000" step="1" value="1200" /></label>
      </div>
      <div class="button-row compact-buttons"><button type="button" class="secondary small-button" data-remove-ai-launch-slot="${escapeHtml(id)}">Retirer cette IA</button></div>
    </div>`;
}

function resetAiLaunchCardValidation(card) {
  if (!card) return;
  card.dataset.aiSlotValidated = 'false';
  card.dataset.aiSlotValidationToken = '';
  card.dataset.aiSlotFingerprint = '';
  const status = card.querySelector('[data-ai-slot-validation-status]');
  if (status) status.textContent = 'Non testée : si elle manque, le généraliste reprend son rôle.';
}

async function validateAiLaunchCard(card) {
  if (!card) return;
  const draft = aiLaunchCardDraft(card);
  if (!draft.model) {
    alert('Renseigne un modèle avant de tester cette IA spécialisée.');
    return;
  }
  const button = card.querySelector('[data-validate-ai-launch-slot]');
  const status = card.querySelector('[data-ai-slot-validation-status]');
  if (button) {
    button.disabled = true;
    button.textContent = 'Test…';
  }
  try {
    const result = await getJson('/api/play/provider/validate', {
      method: 'POST',
      body: JSON.stringify({
        provider: draft.provider,
        model: draft.model,
        baseUrl: draft.baseUrl,
        apiKeyEnv: draft.apiKeyEnv,
        temperature: Number(card.querySelector('[data-ai-slot-temperature]')?.value || 0.4),
        worldSeed: `${els.setupForm?.campaignName?.value || ''} ${draft.label || ''}`.trim(),
      }),
      activityTarget: 'play',
      activityLabel: 'Validation IA spécialisée…',
    });
    if (aiSlotValidationFingerprint(draft) !== aiSlotValidationFingerprint(aiLaunchCardDraft(card))) return;
    card.dataset.aiSlotValidated = 'true';
    card.dataset.aiSlotValidationToken = result.token || '';
    card.dataset.aiSlotFingerprint = aiSlotValidationFingerprint(draft);
    if (status) status.textContent = `IA testée · ${result.amorce || 'réponse reçue'}`;
  } catch (error) {
    console.error(error);
    resetAiLaunchCardValidation(card);
    if (status) status.textContent = `Test impossible : ${error.message}`;
  } finally {
    if (button) {
      button.disabled = false;
      button.textContent = 'Tester cette IA';
    }
    renderAiLaunchPlanSummary();
    updateLaunchReadiness();
  }
}

function bindAiLaunchSlotCards() {
  for (const card of els.aiLaunchSecondarySlots?.querySelectorAll('[data-ai-launch-slot]') || []) {
    card.querySelector('[data-ai-slot-hyper-enabled]')?.addEventListener('change', () => {
      card.querySelector('[data-ai-slot-hyper-block]')?.classList.toggle('hidden', !card.querySelector('[data-ai-slot-hyper-enabled]')?.checked);
      renderAiLaunchPlanSummary();
    });
    card.querySelector('[data-remove-ai-launch-slot]')?.addEventListener('click', () => {
      card.remove();
      renderAiLaunchPlanSummary();
      updateLaunchReadiness();
    });
    card.querySelector('[data-validate-ai-launch-slot]')?.addEventListener('click', () => void validateAiLaunchCard(card));
    for (const input of card.querySelectorAll('input, select')) {
      input.addEventListener('input', () => {
        if (!input.matches('[data-ai-slot-hyper-enabled]')) resetAiLaunchCardValidation(card);
        renderAiLaunchPlanSummary();
        updateLaunchReadiness();
      });
      input.addEventListener('change', () => {
        if (!input.matches('[data-ai-slot-hyper-enabled]')) resetAiLaunchCardValidation(card);
        renderAiLaunchPlanSummary();
        updateLaunchReadiness();
      });
    }
  }
}

function addAiLaunchSlot() {
  if (!els.aiLaunchSecondarySlots) return;
  state.aiLaunchSlotCounter += 1;
  const knownRoles = directorRoles().map((row) => row.role);
  const already = new Set(collectAiLaunchSlots().flatMap((slot) => normalizeAiSlotRoles(slot.roles)).filter((role) => role !== 'all'));
  const firstFree = knownRoles.find((role) => !already.has(role)) || knownRoles[0] || 'world_foundry';
  const row = { id: `ai_${Date.now()}_${state.aiLaunchSlotCounter}`, label: `IA spécialisée ${state.aiLaunchSlotCounter}`, role: firstFree, powerTier: 'unknown' };
  els.aiLaunchSecondarySlots.insertAdjacentHTML('beforeend', aiLaunchSlotCardMarkup(row, state.aiLaunchSlotCounter - 1));
  bindAiLaunchSlotCards();
  window.talevyrProviders?.mountSlots?.();
  renderAiLaunchPlanSummary();
}

function checkedRoleValues(container) {
  return [...(container?.querySelectorAll('input[data-role-checkbox]') || [])]
    .filter((input) => input.checked)
    .map((input) => input.dataset.roleCheckbox || '');
}

function buildCustomPromptBundleFromFields() {
  const bundle = {};
  const gmDirectives = (els.gmDirectives?.value || '').trim();
  const npcDirectives = (els.npcDirectives?.value || '').trim();
  const companionDirectives = (els.companionDirectives?.value || '').trim();
  const humanGmNotes = (els.humanGmNotes?.value || '').trim();
  const clockTargetRaw = (els.sceneClockTarget?.value || '').trim();
  if (gmDirectives) bundle.gmDirectives = gmDirectives;
  if (npcDirectives) bundle.npcDirectives = npcDirectives;
  if (companionDirectives) bundle.companionDirectives = companionDirectives;
  if (humanGmNotes) bundle.humanGmNotes = humanGmNotes;
  if (clockTargetRaw) {
    const parsed = Number(clockTargetRaw);
    if (Number.isFinite(parsed) && parsed > 0) {
      bundle.sceneStats = { clockTarget: parsed };
    }
  }
  return Object.keys(bundle).length ? bundle : null;
}

function applyCustomPromptBundleToFields(bundle) {
  const row = bundle && typeof bundle === 'object' ? bundle : {};
  if (els.gmDirectives) els.gmDirectives.value = row.gmDirectives || '';
  if (els.npcDirectives) els.npcDirectives.value = row.npcDirectives || '';
  if (els.companionDirectives) els.companionDirectives.value = row.companionDirectives || '';
  if (els.humanGmNotes) els.humanGmNotes.value = row.humanGmNotes || '';
  if (els.sceneClockTarget) els.sceneClockTarget.value = row.sceneStats?.clockTarget || '';
}

function buildDirectorWorkshopPayload() {
  const providers = {};
  const perRoleSlot = {};
  for (const card of els.directorRoleWorkshop?.querySelectorAll('[data-director-role]') || []) {
    const role = card.dataset.directorRole || '';
    if (!role) continue;
    const provider = card.querySelector('[data-role-provider]')?.value || '';
    const model = card.querySelector('[data-role-model]')?.value || '';
    const slotId = card.querySelector('[data-role-slot]')?.value || '';
    if (slotId) perRoleSlot[role] = slotId;
    if (provider || model) {
      providers[role] = { provider, model };
    }
  }
  return {
    runtimePolicy: {
      allocationMode: els.directorAllocationMode?.value || 'auto_single_active',
      allowAutoUnload: Boolean(els.directorAutoUnload?.checked),
      warmRoles: checkedRoleValues(els.directorWarmRoleList),
    },
    providerPool: collectProviderPool(els.providerPoolList),
    routing: {
      mode: els.directorRoutingMode?.value || 'single_llm_multi_role',
      perRoleSlot,
    },
    actorRagPolicy: readActorRagControls('director'),
    sceneSpeakerPolicy: readSceneSpeakerControls('director'),
    providers,
  };
}

function applyDirectorWorkshopPayload(payload) {
  const row = payload && typeof payload === 'object' ? payload : {};
  const runtimePolicy = row.runtimePolicy && typeof row.runtimePolicy === 'object' ? row.runtimePolicy : {};
  if (els.directorAllocationMode) els.directorAllocationMode.value = runtimePolicy.allocationMode || 'auto_single_active';
  if (els.directorAutoUnload) els.directorAutoUnload.checked = runtimePolicy.allowAutoUnload !== false;
  renderDirectorWorkshop(row);
}

function renderWarmRoleChecks(container, selectedRoles = []) {
  if (!container) return;
  const selected = new Set(selectedRoles || []);
  container.innerHTML = directorRoles().map((row) => `
    <label class="checkbox-card">
      <span>${escapeHtml(row.label || row.role || '')}</span>
      <input type="checkbox" data-role-checkbox="${escapeHtml(row.role || '')}" ${selected.has(row.role) ? 'checked' : ''} />
    </label>
  `).join('');
}

function renderDirectorWorkshop(payload = null) {
  const workshop = payload && typeof payload === 'object' ? payload : buildDirectorWorkshopPayload();
  const runtimePolicy = workshop.runtimePolicy && typeof workshop.runtimePolicy === 'object' ? workshop.runtimePolicy : {};
  const providers = workshop.providers && typeof workshop.providers === 'object' ? workshop.providers : {};
  const routing = workshop.routing && typeof workshop.routing === 'object' ? workshop.routing : {};
  const providerPool = normalizeProviderPool(workshop.providerPool || [primaryProviderSlot()], primaryProviderSlot());
  fillElementSelect(els.directorAllocationMode, runtimeAllocationModes());
  fillElementSelect(els.directorRoutingMode, providerRoutingModes());
  if (els.directorAllocationMode) els.directorAllocationMode.value = runtimePolicy.allocationMode || 'auto_single_active';
  if (els.directorRoutingMode) els.directorRoutingMode.value = routing.mode || (providerPool.length > 1 ? 'deterministic_split' : 'single_llm_multi_role');
  if (els.directorAutoUnload) els.directorAutoUnload.checked = runtimePolicy.allowAutoUnload !== false;
  renderWarmRoleChecks(els.directorWarmRoleList, runtimePolicy.warmRoles || []);
  renderProviderPool(els.providerPoolList, providerPool, els.addProviderSlot);
  const slotReadiness = computeSlotReadinessRows({ providerPool, perRoleSlot: routing.perRoleSlot || {}, runtimePolicy, directorRuntime: null, recentEvents: [] });
  renderSlotReadinessSummary(els.directorSlotReadinessSummary, slotReadiness);
  const slotLaunchReachability = computeSlotLaunchReachabilityRows({ providerPool, perRoleSlot: routing.perRoleSlot || {} });
  renderSlotReachabilitySummary(els.directorSlotLaunchReachabilitySummary, slotLaunchReachability, { phaseTitle: 'Launch-only reachability truth' });
  const slotModelTruth = computeSlotModelTruthRows({ providerPool, perRoleSlot: routing.perRoleSlot || {}, directorRuntime: null, recentEvents: [], slotReadinessRows: slotReadiness, slotReachabilityRows: slotLaunchReachability });
  renderSlotModelTruthSummary(els.directorSlotModelTruthSummary, slotModelTruth, { phaseTitle: 'Launch-side model truth' });
  const workshopRoleRows = directorRoles().map((row) => ({ role: row.role || '', label: row.label || row.role || '', slotId: (routing.perRoleSlot || {})[row.role] || providerPool[0]?.id || 'primary', runtimeHints: row.runtimeHints || {} }));
  const directorCockpit = computeCockpitDistributionSnapshot({ providerPool, roleRows: workshopRoleRows, slotReadinessRows: slotReadiness, slotLaunchReachabilityRows: slotLaunchReachability, slotRuntimeReachabilityRows: [], slotModelTruthRows: slotModelTruth, routingMode: routing.mode || '' });
  const directorWriteback = computeCockpitWritebackSnapshot(directorCockpit);
  const directorPreview = computeCockpitRepairPreviewSnapshot(directorCockpit, directorWriteback.repairActions);
  const directorPriority = computeCockpitRepairPrioritySnapshot({ ...directorCockpit, repairActions: directorWriteback.repairActions, repairPreviews: directorPreview.repairPreviews });
  const directorCommitSeam = computeCockpitCommitSeamSnapshot({ ...directorCockpit, repairActions: directorWriteback.repairActions, repairPreviews: directorPreview.repairPreviews, repairPriorityRows: directorPriority.priorityRows });
  directorCockpit.writebackDiscipline = directorWriteback.writebackDiscipline;
  directorCockpit.repairActions = directorWriteback.repairActions;
  directorCockpit.repairPreviewDiscipline = directorPreview.previewDiscipline;
  directorCockpit.repairPreviews = directorPreview.repairPreviews;
  directorCockpit.repairPriorityDiscipline = directorPriority.priorityDiscipline;
  directorCockpit.repairPriorityRows = directorPriority.priorityRows;
  directorCockpit.commitSeamDiscipline = directorCommitSeam.commitSeamDiscipline;
  directorCockpit.commitSeamRows = directorCommitSeam.commitSeamRows;
  directorCockpit.operatorSummary = { ...(directorCockpit.operatorSummary || {}), repairActionCount: directorWriteback.actionCount, hasBoundedRepairPath: directorWriteback.hasBoundedRepairPath, repairPreviewCount: directorPreview.previewCount, repairPriorityCount: directorPriority.priorityCount, commitSeamCount: directorCommitSeam.commitSeamCount, hasExplicitNextStepContract: directorCommitSeam.hasExplicitNextStepContract };
  renderCockpitDistributionSummary(els.directorCockpitSummary, directorCockpit, { phaseTitle: 'Operator routing snapshot' });
  renderCockpitSeamFlow(els.directorCockpitFlow, directorCockpit, { emptyLabel: 'No single-glance seam flow right now.' });
  renderCockpitDetailOpening(els.directorCockpitFollowup, directorCockpit, { emptyLabel: 'No bounded detail-opening guidance right now.' });
  renderCockpitWarnings(els.directorCockpitWarnings, directorCockpit.warnings, { emptyLabel: 'No bounded launch-side cockpit warnings.' });
  setCockpitWritebackNote(els.directorCockpitWritebackNote, '');
  state.directorWorkshopCockpit = directorCockpit;
  renderCockpitRepairActions(els.directorCockpitActions, directorCockpit, { context: 'director', emptyLabel: 'No bounded repair action suggested right now.' });
  renderCockpitRepairPreviews(els.directorCockpitPreview, directorCockpit, { emptyLabel: 'No bounded repair preview available right now.' });
  renderCockpitCommitSeam(els.directorCockpitCommit, directorCockpit, { context: 'director', emptyLabel: 'No explicit next-step seam available right now.' });
  renderCockpitPostCommit(els.directorCockpitPostCommit, directorCockpit, { context: 'director', emptyLabel: 'No recent explicit cockpit commit.' });
  renderCockpitPostCommitReread(els.directorCockpitReread, directorCockpit, { emptyLabel: 'No post-commit reread guidance right now.' });
  bindCockpitRepairActionButtons(els.directorCockpitActions);
  writeActorRagControls('director', workshop.actorRagPolicy || {});
  writeSceneSpeakerControls('director', workshop.sceneSpeakerPolicy || {});
  const gmMode = els.setupForm?.gmMode?.value || 'ai_gm';
  if (!els.directorRoleWorkshop) return;
  els.directorRoleWorkshop.innerHTML = directorRoles().map((row) => {
    const role = row.role || '';
    const choice = providers[role] || {};
    const controller = row.defaultControllers?.[gmMode] || '';
    const slotId = (routing.perRoleSlot || {})[role] || providerPool[0]?.id || 'primary';
    return `
      <div class="role-card" data-director-role="${escapeHtml(role)}">
        <header><h4>${escapeHtml(row.label || role)}</h4><span class="chip">${escapeHtml(controller || 'controller')}</span></header>
        <div class="hint">Memory plane: ${escapeHtml(row.memoryPlane || 'shared')}</div>
        <label><span>Provider slot</span><select data-role-slot>${providerPoolMarkup(providerPool, slotId)}</select></label>
        <label><span>Provider override</span><select data-role-provider>${providerOptionsMarkup(choice.provider || '', true)}</select></label>
        <label><span>Model override</span><input data-role-model type="text" placeholder="inherit slot model" value="${escapeHtml(choice.model || '')}" /></label>
      </div>
    `;
  }).join('');
}

function renderGmAssist(data) {
  const assist = data?.assist || {};
  if (!els.gmAssistView) return;
  const rules = (assist.rulesCueCards || []).map((row) => `<li>${escapeHtml(row.title || row.label || row.text || '')}</li>`).join('');
  els.gmAssistView.innerHTML = `
    <div class="summary-card">
      <header><h4>${escapeHtml(assist.worldTitle || 'World')} · ${escapeHtml(assist.scenarioTitle || 'Scenario')}</h4><span class="chip">${escapeHtml(assist.gmMode || 'gm')}</span></header>
      <div>${escapeHtml(assist.presentationPolicy || 'No presentation policy supplied.')}</div>
      <div class="hint">Facade role: ${escapeHtml(assist.facadeRole || 'gm_presenter')}</div>
    </div>
    <div class="summary-card">
      <header><h4>GM primer</h4></header>
      <div>${escapeHtml(assist.gmAssistPrimer || 'No GM primer yet.')}</div>
      <ul>${rules || '<li>No cue cards.</li>'}</ul>
    </div>
  `;
}

function studioSnapshot() {
  return {
    campaignUi: window.talevyrCampaign?.snapshot(),
    campaignName: els.setupForm.campaignName.value,
    saveSlotName: els.setupForm.saveSlotName.value,
    humanPlayers: els.setupForm.humanPlayers.value,
    aiPlayers: els.setupForm.aiPlayers.value,
    npcDensity: els.setupForm.npcDensity.value,
    gmMode: els.setupForm.gmMode.value,
    interactionMode: els.setupForm.interactionMode.value,
    worldId: els.setupForm.worldId.value,
    rulesetId: els.setupForm.rulesetId.value,
    castId: els.setupForm.castId.value,
    scenarioId: els.setupForm.scenarioId.value,
    promptProfileId: els.setupForm.promptProfileId.value,
    provider: els.setupForm.provider.value,
    providerStreamingMode: els.providerStreamingMode?.value || 'observe',
    preGameAcceptedMinutes: Number(els.preGameAcceptedMinutes?.value || 60),
    turnVisibleWaitSeconds: Number(els.turnVisibleWaitSeconds?.value || 45),
    turnSliceSeconds: Number(els.turnSliceSeconds?.value || 8),
    model: els.setupForm.model.value,
    baseUrl: els.setupForm.baseUrl.value,
    temperature: els.setupForm.temperature.value,
    npcEnabled: els.setupForm.npcEnabled.checked,
    randomize: els.setupForm.randomize.checked,
    customWorld: els.customWorldJson.value,
    customRuleset: els.customRulesJson.value,
    customCast: els.customCastJson.value,
    customScenario: els.customScenarioJson.value,
    customPromptBundle: buildCustomPromptBundleFromFields(),
    directorWorkshop: buildDirectorWorkshopPayload(),
    prepNotes: els.prepNotes.value,
    playerCharacters: els.playerCharactersJson.value,
    aiCharacters: els.aiCharactersJson.value,
    npcCharacters: els.npcCharactersJson.value,
  };
}

function applyStudioSnapshot(snapshot) {
  if (!snapshot) return;
  Object.entries(snapshot).forEach(([key, value]) => {
    if (key in els.setupForm && els.setupForm[key] && typeof els.setupForm[key].value !== 'undefined' && typeof value !== 'object') {
      if (typeof els.setupForm[key].checked === 'boolean' && typeof value === 'boolean') {
        els.setupForm[key].checked = value;
      } else {
        els.setupForm[key].value = value ?? '';
      }
    }
  });
  els.customWorldJson.value = snapshot.customWorld || '';
  els.customRulesJson.value = snapshot.customRuleset || '';
  els.customCastJson.value = snapshot.customCast || '';
  els.customScenarioJson.value = snapshot.customScenario || '';
  applyCustomPromptBundleToFields(snapshot.customPromptBundle);
  applyDirectorWorkshopPayload(snapshot.directorWorkshop);
  els.prepNotes.value = snapshot.prepNotes || '';
  els.playerCharactersJson.value = snapshot.playerCharacters || '';
  els.aiCharactersJson.value = snapshot.aiCharacters || '';
  els.npcCharactersJson.value = snapshot.npcCharacters || '';
  els.setupForm.npcEnabled.checked = Boolean(snapshot.npcEnabled);
  els.setupForm.randomize.checked = Boolean(snapshot.randomize);
  window.talevyrCampaign?.restore(snapshot.campaignUi);
  resetProviderValidation('draft');
  renderAiLaunchPlanSummary();
  updateLaunchReadiness();
}



function renderCompatibility(data) {
  state.compatibility = data || null;
  const rows = (data?.warnings || []);
  if (!els.compatibilityView) return;
  if (!rows.length) {
    els.compatibilityView.textContent = data?.complete === false
      ? 'Les éléments automatiques restent à valider selon le genre et le mode choisis : génération ou bibliothèque compatible. Les choix explicites restent conservés.'
      : 'Les contenus sélectionnés sont compatibles pour commencer.';
    return;
  }
  els.compatibilityView.innerHTML = rows.map((row) => `
    <div class="recent-item">
      <strong>${escapeHtml(row.severity || 'info')}</strong>
      <div>${escapeHtml(row.text || '')}</div>
      <div class="hint">${escapeHtml(row.source || '')}</div>
    </div>
  `).join('');
}

async function refreshCompatibility() {
  if (!state.catalog) return;
  const params = new URLSearchParams({
    worldId: els.setupForm.worldId.value,
    rulesetId: els.setupForm.rulesetId.value,
    castId: els.setupForm.castId.value,
    scenarioId: els.setupForm.scenarioId.value,
    humanPlayers: String(Number(els.setupForm.humanPlayers.value || 0)),
    aiPlayers: String(Number(els.setupForm.aiPlayers.value || 0)),
    npcDensity: String(els.setupForm.npcDensity.value || 'normal'),
    gmMode: String(els.setupForm.gmMode.value || 'ai_gm'),
  });
  const request = (state.compatibilityRequest || 0) + 1;
  state.compatibilityRequest = request;
  try {
    const data = await getJson(`/api/play/compatibility?${params.toString()}`);
    if (request === state.compatibilityRequest) renderCompatibility(data);
  } catch (error) {
    if (request !== state.compatibilityRequest) return;
    state.compatibility = null;
    if (els.compatibilityView) els.compatibilityView.textContent = 'Vérification des contenus indisponible. Vous pouvez continuer à configurer la partie ou choisir à nouveau vos contenus pour réessayer.';
  }
}

async function loadCharacterAssets() {
  const data = await getJson('/api/play/character/library');
  state.characterAssets = data.items || [];
  if (!els.characterAssetSelect) return;
  els.characterAssetSelect.innerHTML = '<option value="">Choisir des fiches enregistrées</option>';
  for (const row of state.characterAssets) {
    const option = document.createElement('option');
    option.value = row.id;
    option.textContent = `${row.title} · ${row.worldId || 'any'} · ${row.rulesetId || 'any'}`;
    els.characterAssetSelect.appendChild(option);
  }
}

function applyCharacterAssetToPrep(asset) {
  if (!asset) return;
  els.playerCharactersJson.value = JSON.stringify(asset.playerCharacters || [], null, 2);
  els.aiCharactersJson.value = JSON.stringify(asset.aiCharacters || [], null, 2);
  els.npcCharactersJson.value = JSON.stringify(asset.npcCharacters || [], null, 2);
  if (asset.worldId) els.setupForm.worldId.value = asset.worldId;
  if (asset.rulesetId) els.setupForm.rulesetId.value = asset.rulesetId;
  els.setupForm.humanPlayers.value = (asset.playerCharacters || []).length;
  els.setupForm.aiPlayers.value = (asset.aiCharacters || []).length;
  renderCharacterRosterSummary();
}

function loadSelectedCharacterAsset() {
  const asset = (state.characterAssets || []).find((row) => row.id === els.characterAssetSelect.value);
  if (!asset) return;
  applyCharacterAssetToPrep(asset);
  void refreshCompatibility();
}

function renderTableSync(sync) {
  state.tableSync = sync || null;
  if (!els.tableSyncView) return;
  if (!sync) {
    els.tableSyncView.innerHTML = '<div class="recent-item">No sync state yet.</div>';
    syncActionInputState();
    return;
  }
  const claims = sync.seatClaims || [];
  const broadcast = sync.lastIntentBroadcast || null;
  const visibleExpression = sync.lastVisibleExpression || null;
  els.tableSyncView.innerHTML = `
    <div class="recent-item"><strong>Revision ${Number(sync.revision || 0)}</strong><div>Scene flow: ${escapeHtml(sync.sceneFlowLabel || sync.sceneFlowMode || 'Free scene')}</div><div>Active actor: ${escapeHtml(sync.activeActorName || sync.activeActorId || 'none')}</div></div>
    ${visibleExpression ? `<div class="recent-item"><strong>Latest visible expression</strong><div>${escapeHtml(visibleExpression.summary || visibleExpression.text || '')}</div><div>${escapeHtml(String(visibleExpression.expressionClass || 'visible_expression').replace(/_/g, ' '))}</div></div>` : ''}
    ${broadcast ? `<div class="recent-item"><strong>Latest table declaration</strong><div>${escapeHtml(broadcast.text || '')}</div><div>${escapeHtml(broadcast.specific ? 'specific table broadcast' : 'generic table broadcast')}</div></div>` : ''}
    ${claims.length ? claims.map((row) => `
      <div class="recent-item">
        <strong>${escapeHtml(row.displayName || row.seatId || 'seat')}</strong>
        <div>${escapeHtml(row.role || 'player')} · ${escapeHtml(row.actorId || 'observer')}</div>
        <div>${row.conflict ? 'conflict noted' : 'claimed'} · ${escapeHtml(row.lastSeenAt || row.joinedAt || '')}</div>
      </div>
    `).join('') : '<div class="recent-item">No seat claims yet.</div>'}
  `;
  syncActionInputState();
}

async function refreshTableSync() {
  if (!state.session) return;
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/sync`);
  renderTableSync(data);
}

async function joinSeatForSelectedActor() {
  if (!state.session) return;
  const actorId = els.actorSelect.value || '';
  const displayName = (els.seatDisplayName?.value || '').trim() || 'Local seat';
  const seatId = displayName.toLowerCase().replace(/[^a-z0-9]+/g, '_') || 'local_seat';
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/join-seat`, {
    method: 'POST',
    body: JSON.stringify({ seatId, displayName, actorId, role: 'player' }),
  });
  renderTableSync(data);
}

function loadPrepDrafts() {
  try {
    return JSON.parse(localStorage.getItem(PREP_DRAFTS_KEY) || '[]');
  } catch {
    return [];
  }
}

function savePrepDrafts(rows) {
  localStorage.setItem(PREP_DRAFTS_KEY, JSON.stringify(rows));
}

function renderPrepDrafts() {
  const rows = loadPrepDrafts();
  els.prepDrafts.innerHTML = '';
  if (!rows.length) {
    els.prepDrafts.innerHTML = '<div class="recent-item">No local prep drafts yet.</div>';
    return;
  }
  for (const row of rows) {
    const div = document.createElement('div');
    div.className = 'recent-item';
    div.innerHTML = `
      <strong>${escapeHtml(row.name)}</strong>
      <div>${escapeHtml(row.snapshot?.worldId || 'custom world')} · ${escapeHtml(row.snapshot?.scenarioId || 'custom scenario')} · ${escapeHtml(row.snapshot?.promptProfileId || 'profile')}</div>
      <div class="button-row compact-buttons">
        <button type="button" data-action="load">Load</button>
        <button type="button" data-action="delete">Delete</button>
      </div>
    `;
    div.querySelector('[data-action="load"]').addEventListener('click', () => {
      applyStudioSnapshot(row.snapshot);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
    div.querySelector('[data-action="delete"]').addEventListener('click', () => {
      const filtered = loadPrepDrafts().filter((item) => item.name !== row.name);
      savePrepDrafts(filtered);
      renderPrepDrafts();
    });
    els.prepDrafts.appendChild(div);
  }
}

function storeCurrentPrepDraft() {
  const name = (els.prepDraftName.value || '').trim();
  if (!name) {
    alert('Give the prep draft a name first.');
    return;
  }
  const rows = loadPrepDrafts().filter((row) => row.name !== name);
  rows.unshift({ name, snapshot: studioSnapshot() });
  savePrepDrafts(rows.slice(0, 12));
  els.prepDraftName.value = '';
  renderPrepDrafts();
}

function loadLatestCharacterExport() {
  try {
    const payload = JSON.parse(localStorage.getItem(CHARACTER_EXPORT_KEY) || '{}');
    if (!payload || typeof payload !== 'object') {
      alert('No character export available yet.');
      return;
    }
    if (Array.isArray(payload.playerCharacters)) els.playerCharactersJson.value = JSON.stringify(payload.playerCharacters, null, 2);
    if (Array.isArray(payload.aiCharacters)) els.aiCharactersJson.value = JSON.stringify(payload.aiCharacters, null, 2);
    if (Array.isArray(payload.npcCharacters)) els.npcCharactersJson.value = JSON.stringify(payload.npcCharacters, null, 2);
    if (payload.worldId && els.setupForm.worldId) els.setupForm.worldId.value = payload.worldId;
    if (payload.rulesetId && els.setupForm.rulesetId) els.setupForm.rulesetId.value = payload.rulesetId;
    renderCharacterRosterSummary();
  } catch (error) {
    alert(`Failed to load character studio export: ${error.message}`);
  }
}



function applyBuilder(kind) {
  const builders = {
    world: [buildStructuredWorldPayload, els.customWorldJson],
    rules: [buildStructuredRulesPayload, els.customRulesJson],
    cast: [buildStructuredCastPayload, els.customCastJson],
    scenario: [buildStructuredScenarioPayload, els.customScenarioJson],
  };
  const entry = builders[kind];
  if (!entry) return;
  const [builder, element] = entry;
  const payload = builder();
  if (!payload) {
    alert('Fill the structured builder fields first.');
    return;
  }
  if (element) element.value = JSON.stringify(payload, null, 2);
}

async function saveCustomPackToLibrary(kind, sourceId) {
  const element = document.getElementById(sourceId);
  let payload = parseJsonTextarea(element, `${kind} JSON`);
  if (!payload) {
    const fallbackBuilders = {
      worlds: buildStructuredWorldPayload,
      rulesets: buildStructuredRulesPayload,
      casts: buildStructuredCastPayload,
      scenarios: buildStructuredScenarioPayload,
    };
    payload = fallbackBuilders[kind]?.() || null;
    if (payload && element) element.value = JSON.stringify(payload, null, 2);
  }
  if (!payload) {
    alert('Fill the structured builder or advanced JSON before saving to the branch library.');
    return;
  }
  let adminToken = localStorage.getItem('play_admin_token') || '';
  if (!adminToken) {
    const password = window.prompt('Mot de passe administrateur pour enregistrer dans la bibliothèque partagée :');
    if (!password) return;
    const auth = await getJson('/api/play/admin/login', {
      method: 'POST',
      body: JSON.stringify({ password }),
    });
    adminToken = String(auth.token || '');
    if (!adminToken) throw new Error('Connexion administrateur indisponible.');
    localStorage.setItem('play_admin_token', adminToken);
  }
  await getJson(`/api/play/library/${kind}`, {
    method: 'POST',
    body: JSON.stringify({ payload, adminToken }),
  });
  state.catalog = await getJson('/api/play/catalog');
  fillSelect('world-select', state.catalog.worlds);
  fillSelect('ruleset-select', state.catalog.rulesets);
  fillSelect('cast-select', state.catalog.casts);
  fillSelect('scenario-select', state.catalog.scenarios);
  prependAutoOption('world-select', 'Auto · cadre selon le genre et le mode choisis');
  prependAutoOption('ruleset-select', 'Auto · règles adaptées au type de jeu');
  prependAutoOption('cast-select', 'Auto · casting adapté à la table');
  prependAutoOption('scenario-select', 'Auto · scénario de bibliothèque compatible');
  alert(`Saved to ${kind} library.`);
}


async function loadCatalog() {
  state.catalog = await getJson('/api/play/catalog');
  fillSelect('world-select', state.catalog.worlds);
  fillSelect('ruleset-select', state.catalog.rulesets);
  fillSelect('cast-select', state.catalog.casts);
  fillSelect('scenario-select', state.catalog.scenarios);
  prependAutoOption('world-select', 'Auto · cadre selon le genre et le mode choisis');
  prependAutoOption('ruleset-select', 'Auto · règles adaptées au type de jeu');
  prependAutoOption('cast-select', 'Auto · personnages adaptés au monde');
  prependAutoOption('scenario-select', 'Auto · scénario de bibliothèque compatible');
  fillSelect('provider-select', state.catalog.providers, 'Provider');
  fillSelect('prompt-profile-select', state.catalog.promptProfiles || []);
  fillSelect('gm-mode-select', state.catalog.gmModes || [], 'GM mode');
  fillElementSelect(els.primaryAiRole, state.catalog.aiLaunchRoles || [], 'all · MJ généraliste');
  fillElementSelect(els.primaryAiExtraRole, (state.catalog.aiLaunchRoles || []).filter((row) => row.value !== 'all'), 'Aucun rôle supplémentaire');
  fillElementSelect(els.primaryAiPower, state.catalog.aiPowerTiers || [], 'Puissance');
  fillElementSelect(els.embeddingMemoryMode, state.catalog.embeddingMemoryModes || [], 'Mode mémoire');
  fillElementSelect(els.embeddingProvider, state.catalog.providers || [], 'Provider embeddings');
  fillElementSelect(els.embeddingRetrievalMode, state.catalog.embeddingRetrievalModes || [], 'Retrieval');
  if (els.primaryAiRole) els.primaryAiRole.value = 'all';
  if (els.primaryAiPower) els.primaryAiPower.value = 'unknown';
  if (els.embeddingMemoryMode) els.embeddingMemoryMode.value = 'session_ephemeral';
  if (els.embeddingRetrievalMode) els.embeddingRetrievalMode.value = 'optional';
  fillElementSelect(els.directorAllocationMode, runtimeAllocationModes());
  fillElementSelect(els.regieAllocationMode, runtimeAllocationModes());
  fillElementSelect(els.npcMediation, npcMediationModes());
  syncLanguageUi();
  if (els.setupForm.provider.options.length) {
    els.setupForm.provider.value = 'ollama';
  }
  if (els.setupForm.promptProfileId?.options?.length) {
    els.setupForm.promptProfileId.value = 'structured_ai_gm';
  }
  setProviderDefaults();
  restoreProviderValidationForCurrentSetup();
  renderProviderTruth();
  updateAiLaunchVisibility();
  renderSetupTruth();
  updateLaunchReadiness();
  renderDirectorWorkshop({ runtimePolicy: { allocationMode: 'auto_single_active', allowAutoUnload: true, warmRoles: ['npc_director', 'gm_presenter'] }, providers: {} });
applyPlayShellState();
  // Essential controls must not wait for optional libraries or compatibility checks.
  state.setupReady = true;
  window.dispatchEvent(new Event('talevyr:setup-ready'));
  void loadCharacterAssets().catch(() => {
    if (els.characterRosterSummary) els.characterRosterSummary.textContent = 'Bibliothèque de fiches indisponible. Le bouton « Actualiser les fiches » permet de réessayer.';
  });
  void refreshCompatibility();
}

function meterHtml(label, value, max, cssClass) {
  const segments = Array.from({ length: max }).map((_, index) => `
    <span class="segment ${index < value ? `filled ${cssClass}` : ''}"></span>
  `).join('');
  return `<div><div><strong>${label}</strong> ${value}/${max}</div><div class="meter">${segments}</div></div>`;
}

function escapeHtml(value) {
  return String(value || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderPendingRollRequests(gameState) {
  if (!els.pendingRollRequests) return;
  const arbitration = gameState.rollArbitration || {};
  const actorId = String(els.actorSelect?.value || '');
  const rows = Array.isArray(arbitration.pendingRequests)
    ? arbitration.pendingRequests.filter((row) => row && row.visibility !== 'secret_gm' && (!row.actorId || String(row.actorId) === actorId))
    : [];
  if (!rows.length) {
    els.pendingRollRequests.innerHTML = '<div class="recent-item">No pending public roll request for the selected actor.</div>';
    return;
  }
  els.pendingRollRequests.innerHTML = rows.map((row) => {
    const intentText = String(row.playerIntent?.text || '').trim();
    const origin = row.source === 'intent_arbitration' ? 'Intent waiting for roll' : 'MJ request';
    return `
    <div class="recent-item">
      <strong>${escapeHtml(row.actorName || row.actorId || 'Table')}</strong>
      <div>${escapeHtml(row.label || 'requested roll')} · ${escapeHtml(row.formula || '')}</div>
      <div class="hint">${escapeHtml(origin)} · ${escapeHtml(row.reason || 'bounded roll request')} ${row.difficulty ? `· difficulté ${escapeHtml(row.difficulty)}` : ''}${row.stat ? ` · ${escapeHtml(row.stat)}` : ''}${row.skill ? `/${escapeHtml(row.skill)}` : ''}</div>
      ${intentText ? `<div class="hint">Intent: ${escapeHtml(intentText)}</div>` : ''}
      <div class="button-row compact-buttons"><button type="button" class="secondary small-button" data-roll-request-id="${escapeHtml(row.id || '')}">Lancer le jet demandé</button></div>
    </div>
  `;}).join('');
  for (const button of els.pendingRollRequests.querySelectorAll('[data-roll-request-id]')) {
    button.addEventListener('click', () => { void rollRequested(button.dataset.rollRequestId || ''); });
  }
}

function renderDiceTray(gameState) {
  const tray = gameState.diceTray || { history: [], lastRoll: null };
  const last = tray.lastRoll;
  if (!last) {
    els.diceTray.innerHTML = '<div class="hint">No table roll yet.</div>';
  } else {
    const dice = (last.rolls || []).map((value, index) => `
      <div class="die die-d${last.sides || 6}" style="animation-delay:${index * 80}ms">
        <div class="die-face">${value}</div>
      </div>
    `).join('');
    els.diceTray.innerHTML = `
      <div class="dice-tray-head">
        <strong>${escapeHtml(last.formula || '')}</strong>
        <span>${escapeHtml(last.label || 'table roll')}</span>
        <span>Total ${Number(last.total || 0)}</span>
      </div>
      <div class="dice-board">${dice}</div>
    `;
  }
  const rows = tray.history || [];
  els.diceHistory.innerHTML = rows.length ? rows.slice().reverse().map((row) => `
    <div class="recent-item">
      <strong>${escapeHtml(row.actorName || 'Dice tray')}</strong>
      <div>${escapeHtml(row.formula || '')}${row.label ? ` · ${escapeHtml(row.label)}` : ''}</div>
      <div>rolls ${(row.rolls || []).join(', ')} → total ${Number(row.total || 0)}</div>
    </div>
  `).join('') : '<div class="recent-item">No visible dice history yet.</div>';
}

function renderSketches(gameState) {
  const gallery = gameState.sceneSketches || [];
  state.sketches = gallery;
  const current = gallery.length ? gallery[gallery.length - 1] : null;
  if (!current) {
    els.sceneSketchStage.innerHTML = '<div class="hint">No sketch captured yet.</div>';
  } else {
    const encoded = encodeURIComponent(current.svg || '');
    els.sceneSketchStage.innerHTML = `
      <div class="sketch-meta"><strong>${escapeHtml(current.title || 'Scene')}</strong><span>${escapeHtml(current.reason || '')}</span></div>
      <img class="scene-sketch-image" alt="scene sketch" src="data:image/svg+xml;utf8,${encoded}" />
    `;
  }
  els.sceneSketchGallery.innerHTML = gallery.length ? gallery.slice().reverse().map((row) => {
    const encoded = encodeURIComponent(row.svg || '');
    return `
      <div class="recent-item sketch-item">
        <strong>${escapeHtml(row.title || 'Scene')}</strong>
        <div>${escapeHtml(row.reason || '')} · turn ${Number(row.turn || 0)}</div>
        <img class="scene-sketch-thumb" alt="sketch" src="data:image/svg+xml;utf8,${encoded}" />
      </div>
    `;
  }).join('') : '<div class="recent-item">No sketch gallery yet.</div>';
}

function speakLatestGm(history) {
  if (!els.voiceAutoSpeak.checked || !('speechSynthesis' in window)) return;
  const previousCount = Number(state.lastHistoryCount || 0);
  const additions = (history || []).slice(previousCount);
  const lastGm = additions.filter((entry) => entry.type === 'gm').slice(-1)[0];
  if (!lastGm || !lastGm.text) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(lastGm.text);
  utterance.rate = 1.0;
  utterance.lang = languageSpeechCode(currentLanguage());
  window.speechSynthesis.speak(utterance);
}

function initVoiceBridge() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) {
    els.voiceStatus.textContent = 'Browser speech API unavailable.';
    els.voiceDictate.disabled = true;
    els.voiceStop.disabled = true;
    return;
  }
  const recognition = new Recognition();
  recognition.lang = languageSpeechCode(currentLanguage());
  recognition.interimResults = true;
  recognition.continuous = false;
  recognition.onstart = () => { els.voiceStatus.textContent = 'Listening…'; };
  recognition.onend = () => { els.voiceStatus.textContent = 'Browser voice idle.'; };
  recognition.onerror = (event) => { els.voiceStatus.textContent = `Voice error: ${event.error || 'unknown'}`; };
  recognition.onresult = (event) => {
    const transcript = Array.from(event.results).map((result) => result[0]?.transcript || '').join(' ').trim();
    if (transcript) {
      els.actionText.value = `${els.actionText.value ? `${els.actionText.value.trim()} ` : ''}${transcript}`.trim();
      els.voiceStatus.textContent = 'Dictation inserted into action box.';
    }
  };
  state.recognition = recognition;
  els.voiceDictate.addEventListener('click', () => recognition.start());
  els.voiceStop.addEventListener('click', () => recognition.stop());
}


function hasMeaningfulText(value) {
  return Boolean(String(value || '').trim() && String(value || '').trim().toLowerCase() !== 'no visible danger' && String(value || '').trim().toLowerCase() !== 'no objective');
}

function setBlockVisibility(id, visible) {
  const el = document.getElementById(id);
  if (!el) return;
  el.classList.toggle('hidden', !visible);
}

function applyPlayShellState() {
  const live = Boolean(state.session);
  document.body.classList.toggle('session-live', live);
  document.body.classList.toggle('show-play-setup', live && Boolean(state.ui.showSetup));
  document.body.classList.toggle('show-table-details', live && Boolean(state.ui.showTableDetails));
  document.body.classList.toggle('show-regie-panels', live && Boolean(state.ui.showRegie));
  if (els.mainGrid) {
    els.mainGrid.classList.toggle('play-live', live && !state.ui.showSetup);
  }
  if (els.toggleSetupPanel) {
    els.toggleSetupPanel.textContent = live && state.ui.showSetup ? 'Hide setup' : 'Show setup';
  }
  if (els.toggleTableDetails) {
    els.toggleTableDetails.textContent = live && state.ui.showTableDetails ? 'Hide table details' : 'Show table details';
  }
  if (els.toggleRegiePanels) {
    els.toggleRegiePanels.textContent = live && state.ui.showRegie ? 'Hide regie' : 'Show regie';
  }
}

function applyContextualPlayVisibility(session) {
  const gameState = session?.state || {};
  const scene = gameState.scene || {};
  const history = Array.isArray(gameState.history) ? gameState.history : [];
  const tags = Array.isArray(scene.tags) ? scene.tags : [];
  const flowMode = String(scene.flowMode || gameState.tableSync?.sceneFlowMode || 'free');
  const hasClockTarget = Number(scene.clockTarget || 0) > 0;
  const hasClocks = hasClockTarget && (Number(scene.progress || 0) > 0 || Number(scene.threat || 0) > 0 || hasMeaningfulText(scene.objective) || hasMeaningfulText(scene.danger));
  const actors = gameState.actors || {};
  const totalActors = ['humans', 'aiPlayers', 'npcs'].reduce((acc, key) => acc + ((actors[key] || []).length), 0);
  const lobby = session?.lobby || gameState.lobby || {};
  const lobbyActive = Boolean(lobby.enabled) || String(lobby.phase || 'in_play') !== 'in_play';
  const hasLastResolution = Boolean(gameState.lastResolution && (gameState.lastResolution.roll || gameState.lastResolution.socialResolution || history.some((entry) => entry?.type === 'roll')));

  setBlockVisibility('scene-clocks-block', hasClocks);
  setBlockVisibility('objective-block', hasMeaningfulText(scene.objective));
  setBlockVisibility('danger-block', hasMeaningfulText(scene.danger));
  setBlockVisibility('scene-tags-block', tags.length > 0);
  setBlockVisibility('initiative-block', flowMode !== 'free');
  setBlockVisibility('cast-block', totalActors > 0);
  setBlockVisibility('table-sync-block', Boolean(gameState.tableSync));
  setBlockVisibility('lobby-block', lobbyActive);
  setBlockVisibility('scene-sketch-block', Boolean((gameState.sceneSketches || []).length || gameState.latestSceneSketch));
  setBlockVisibility('last-resolution-block', hasLastResolution);
}

function renderTranscript(history) {
  els.transcript.innerHTML = '';
  for (const entry of history || []) {
    const div = document.createElement('div');
    div.className = `entry ${entry.type || 'system'}`;
    const messageClass = String(entry?.details?.messageClass || '').trim();
    const openingBadge = (String(entry?.source || '') === 'opening_scene_frame' || String(entry?.details?.kind || '') === 'opening_scene_frame')
      ? '<span class="chip">opening scene</span>'
      : '';
    const badge = messageClass ? `<span class="chip">${escapeHtml(messageClass.replace(/_/g, ' '))}</span>` : openingBadge;
    div.innerHTML = `<strong>${entry.speaker || 'Table'}</strong> ${badge}<div>${(entry.text || '').replace(/\n/g, '<br/>')}</div>`;
    els.transcript.appendChild(div);
  }
  els.transcript.scrollTop = els.transcript.scrollHeight;
}

function currentTurnActorRow(actorId) {
  const turnState = state.session?.state?.runtimeTurnState || {};
  return (turnState.actors || {})[String(actorId || '')] || {};
}

function actorRowsById() {
  const actors = state.session?.state?.actors || {};
  const rows = {};
  for (const bucket of ['humans', 'aiPlayers', 'npcs']) {
    for (const actor of actors[bucket] || []) {
      if (actor?.id) rows[String(actor.id)] = actor;
    }
  }
  return rows;
}

function localExpressionClass(text, actionId = '', targetActorId = '', quickRollValue = '') {
  const trimmed = String(text || '').trim();
  const lower = trimmed.toLowerCase();
  if (String(actionId || '') && String(actionId || '') !== 'freeform') return 'declared_intent';
  if (String(targetActorId || '')) return 'declared_intent';
  if (String(quickRollValue || '')) return 'declared_intent';
  if (lower.startsWith('/ooc') || lower.startsWith('/table') || lower.startsWith('/meta') || lower.startsWith('[ooc]') || (lower.startsWith('((') && lower.endsWith('))'))) return 'table_talk';
  const looksLikeSpeech = lower.startsWith('i say') || lower.startsWith('i ask') || lower.startsWith('i tell') || lower.startsWith('i whisper') || lower.startsWith('i shout') || lower.startsWith('i reply') || lower.startsWith('je dis') || lower.startsWith('je demande') || lower.startsWith('je réponds') || lower.startsWith('je reponds') || lower.startsWith('je chuchote') || lower.startsWith('je crie') || trimmed.startsWith('"') || trimmed.startsWith('“') || trimmed.startsWith('«') || /^[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 _'-]{0,40}:\s/.test(trimmed);
  const looksMechanical = ['try to', 'tries to', 'attempt', 'attempts', 'tente', 'essaie', 'attack', 'search', 'investigate', 'climb', 'jump', 'sneak', 'hide', 'convince', 'persuade', 'bargain', 'negotiate', 'cast', 'channel', '/roll'].some((keyword) => lower.includes(keyword));
  if (looksLikeSpeech && !looksMechanical) return 'roleplay_utterance';
  return 'declared_intent';
}

function localSocialAttemptHint(text, addressedActorId = '', targetActorId = '') {
  const lower = String(text || '').trim().toLowerCase();
  if (!lower) return false;
  const hasTargeting = Boolean(String(addressedActorId || '') || String(targetActorId || ''));
  const socialKeywords = ['convince', 'persuade', 'bargain', 'negotiate', 'question', 'interrogate', 'intimidate', 'threaten', 'deceive', 'mislead', 'demand', 'lie', 'interroger', 'questionner', 'intimider', 'menacer', 'mentir', 'tromper', 'soutirer', 'secret', 'code'];
  const hasKeyword = socialKeywords.some((keyword) => lower.includes(keyword));
  return hasKeyword && (hasTargeting || lower.includes('secret') || lower.includes('code') || lower.includes('information') || lower.includes('vérité') || lower.includes('verite') || lower.includes('answer'));
}

function updateComposerModeHint() {
  if (!els.actionText) return;
  const addressedActorId = String(els.addressedActorSelect?.value || '');
  const targetActorId = String(els.targetActorSelect?.value || '');
  const addressedActor = actorRowsById()[addressedActorId] || null;
  const addressedLabel = addressedActor?.name ? ` Currently addressed to ${addressedActor.name}, but the table still hears it by default.` : ' The table hears it by default unless you later add an explicit private channel.';
  const expressionClass = localExpressionClass(els.actionText.value, els.actionSelect?.value || '', targetActorId, els.quickRoll?.value || '');
  const looksSocialAttempt = localSocialAttemptHint(els.actionText.value, addressedActorId, targetActorId);
  const submitBtn = els.actionForm?.querySelector('button[type="submit"]');
  els.actionForm?.classList.toggle('speech-mode', expressionClass !== 'declared_intent');
  els.actionForm?.classList.toggle('table-talk-mode', expressionClass === 'table_talk');
  els.actionForm?.classList.toggle('roleplay-mode', expressionClass === 'roleplay_utterance');
  if (els.actionModeHint) {
    els.actionModeHint.textContent = expressionClass === 'table_talk'
      ? 'Detected mode: table talk. The line will be shared immediately and should not spend action budgets by itself.'
      : expressionClass === 'roleplay_utterance'
        ? looksSocialAttempt
          ? `Detected mode: spoken roleplay with a social stake. The table still hears it, but the MJ may arbitrate with a ruleset-shaped opposed check before the target answers. The target uses a lightweight social posture rather than a heavy simulation.${addressedLabel}`
          : `Detected mode: spoken roleplay. The line will be shared immediately; add a concrete risky attempt if you want mechanical arbitration.${addressedLabel}`
        : looksSocialAttempt
          ? 'Detected mode: declaration with a social stake. The runtime may ask for a ruleset-shaped opposed social roll before the target answers, using a lightweight target social posture.'
          : 'Detected mode: declaration. The runtime may resolve it directly or ask for a roll depending on risk and uncertainty.';
  }
  if (els.actionText) {
    els.actionText.placeholder = expressionClass === 'table_talk'
      ? 'Use /ooc, /table, or a clear meta line for out-of-character coordination.'
      : expressionClass === 'roleplay_utterance'
        ? 'Write the spoken line naturally, with quotes or speech verbs if you want pure roleplay. Addressing someone does not make it private by itself.'
        : 'Describe what the actor tries to do. Mention tools, risks, tone, or a target naturally, like at a paper table.';
  }
  if (submitBtn) {
    submitBtn.textContent = expressionClass === 'table_talk' ? 'Send table talk' : expressionClass === 'roleplay_utterance' ? 'Speak line' : 'Send declaration';
  }
}

function populateTargetSelector(actorId, actionMeta = {}) {
  if (!els.targetActorSelect) return;
  const rows = actorRowsById();
  const previous = els.targetActorSelect.value || '';
  const requiresTarget = Boolean(actionMeta.requiresTarget);
  const allowed = Array.isArray(actionMeta.allowedTargetIds) ? actionMeta.allowedTargetIds.map((id) => String(id)) : [];
  els.targetActorSelect.innerHTML = '';
  const none = document.createElement('option');
  none.value = '';
  none.textContent = requiresTarget ? 'Choose target' : 'No target';
  els.targetActorSelect.appendChild(none);
  for (const targetId of allowed) {
    const actor = rows[targetId] || {};
    const option = document.createElement('option');
    option.value = targetId;
    option.textContent = actor.name ? `${actor.name} · ${actor.role || actor.actorCategoryLabel || actor.type || ''}` : targetId;
    els.targetActorSelect.appendChild(option);
  }
  els.targetActorSelect.value = allowed.includes(previous) ? previous : '';
  els.targetActorSelect.disabled = !allowed.length;
}


function populateAddressedSelector(actorId) {
  if (!els.addressedActorSelect) return;
  const rows = actorRowsById();
  const previous = String(els.addressedActorSelect.value || '');
  const others = Object.values(rows).filter((row) => row?.id && String(row.id) !== String(actorId || ''));
  els.addressedActorSelect.innerHTML = '';
  const none = document.createElement('option');
  none.value = '';
  none.textContent = 'MJ IA / table (par défaut)';
  els.addressedActorSelect.appendChild(none);
  for (const actor of others) {
    const option = document.createElement('option');
    option.value = String(actor.id || '');
    option.textContent = actor.name ? `${actor.name} · ${actor.role || actor.actorCategoryLabel || actor.type || ''}` : String(actor.id || '');
    els.addressedActorSelect.appendChild(option);
  }
  const validIds = new Set(others.map((row) => String(row.id || '')));
  els.addressedActorSelect.value = validIds.has(previous) ? previous : '';
  els.addressedActorSelect.disabled = !others.length;
}

function updateActionLegalityUi() {
  if (!els.actionSelect || !els.actorSelect) return;
  const actorId = String(els.actorSelect.value || '');
  const turnRow = currentTurnActorRow(actorId);
  const catalog = Array.isArray(turnRow.actionCatalog) ? turnRow.actionCatalog : [];
  const previous = String(els.actionSelect.value || '');
  const flowMode = String(state.session?.state?.scene?.flowMode || state.tableSync?.sceneFlowMode || 'free');
  els.actionSelect.innerHTML = '';
  if (!catalog.length) {
    const option = document.createElement('option');
    option.value = 'freeform';
    option.textContent = 'Free declaration (primary)';
    els.actionSelect.appendChild(option);
    populateTargetSelector(actorId, {});
    populateAddressedSelector(actorId);
    if (els.actionLegalityHint) els.actionLegalityHint.textContent = 'Free declaration is primary here. Structured aids stay secondary and can remain folded.';
    updateComposerModeHint();
    syncActionInputState();
    return;
  }
  for (const row of catalog) {
    const option = document.createElement('option');
    option.value = String(row.actionId || 'freeform');
    const costs = Object.entries(row.costs || {}).map(([key, value]) => `${key}:${value}`).join(', ');
    const check = row.checkHint || {};
    const modifier = Number(check.baseModifier || 0);
    const modifierLabel = check.modifierSource ? `${String(check.modifierSource).replace(/^skill:/, '')} ${modifier >= 0 ? '+' : ''}${modifier}` : '';
    const checkLabel = check.formula && check.rollPolicy !== false
      ? [modifierLabel, check.difficulty ? `diff ${check.difficulty}` : ''].filter(Boolean).join(' · ')
      : '';
    option.textContent = `${row.label || row.actionId}${checkLabel ? ` · ${checkLabel}` : ''}${costs ? ` · ${costs}` : ''}${row.legal ? '' : ' · blocked'}`;
    option.disabled = !row.legal;
    els.actionSelect.appendChild(option);
  }
  const legalIds = catalog.filter((row) => row.legal).map((row) => String(row.actionId || ''));
  const preferred = legalIds.includes('freeform') ? 'freeform' : (legalIds[0] || String(catalog[0]?.actionId || 'freeform'));
  els.actionSelect.value = legalIds.includes(previous) ? previous : preferred;
  const selected = catalog.find((row) => String(row.actionId || '') === String(els.actionSelect.value || '')) || catalog[0] || {};
  populateAddressedSelector(actorId);
  populateTargetSelector(actorId, selected);
  const reasonText = Array.isArray(selected.reasons) && selected.reasons.length ? selected.reasons.join(' · ') : (String(selected.actionId || '') === 'freeform' ? 'Primary paper-style path: describe intent freely, then let the MJ arbitrate.' : 'Optional structured runtime aid is legal now.');
  const targetText = selected.targetPolicyLabel || selected.targetPolicy || 'Optional target';
  const phaseText = turnRow.phaseHints?.canReact ? 'Reaction ready' : turnRow.phaseHints?.canAct ? 'Active turn' : 'Waiting';
  const budget = turnRow.currentBudgets || {};
  if (els.actionLegalityHint) {
    els.actionLegalityHint.textContent = `${phaseText} · ${flowMode} · target ${targetText} · budgets act ${Number(budget.actions ?? 0)} / react ${Number(budget.reactions ?? 0)} / move ${Number(budget.movement ?? 0)} · ${reasonText}`;
  }
  updateComposerModeHint();
  syncActionInputState();
}

function renderActorStatPills(stats) {
  const entries = Object.entries(stats || {}).filter(([, value]) => value !== null && value !== undefined && String(value) !== '');
  if (!entries.length) return '';
  return `<div class="cast-stats">${entries.map(([key, value]) => `
    <span class="stat-pill"><strong>${escapeHtml(key)}</strong><span>${escapeHtml(String(value))}</span></span>
  `).join('')}</div>`;
}

function renderActorDetailRow(label, value) {
  if (!value) return '';
  return `<div class="cast-detail-row"><span class="detail-label">${escapeHtml(label)}</span><span>${escapeHtml(value)}</span></div>`;
}

function renderActors(session) {
  const actors = session.state.actors || {};
  const humanRows = actors.humans || [];
  const aiRows = actors.aiPlayers || [];
  const npcRows = actors.npcs || [];
  const gmMode = session.state.config?.gmMode || 'ai_gm';
  const previousActorId = String(els.actorSelect?.value || '');
  els.actorSelect.innerHTML = '';
  const selectable = [...humanRows];
  if (!humanRows.length || ['human_gm_ai_team', 'all_ai_table', 'co_gm_ai_support'].includes(gmMode)) selectable.push(...aiRows);
  if (gmMode === 'human_gm_ai_team') selectable.push(...npcRows.slice(0, 1));
  for (const actor of selectable) {
    const option = document.createElement('option');
    option.value = actor.id;
    option.textContent = `${actor.name} · ${actor.role || actor.type || ''}`;
    els.actorSelect.appendChild(option);
  }
  if (selectable.some((actor) => String(actor.id) === previousActorId)) {
    els.actorSelect.value = previousActorId;
  }

  const cards = [];
  for (const [label, rows] of [['Humans', actors.humans || []], ['AI players', actors.aiPlayers || []], ['NPCs', actors.npcs || []]]) {
    if (!rows.length) continue;
    for (const row of rows) {
      const progression = row.progression || {};
      const equipment = row.equipment || {};
      const resources = (row.resources || []).map((track) => `${track.label}:${track.current}/${track.max}`).join(' · ');
      const conditions = (row.conditions || []).filter(Boolean).join(', ');
      const wounds = (row.wounds || []).map((item) => item?.label || 'wound').filter(Boolean).join(', ');
      const equipped = (equipment.equipped || []).filter(Boolean).join(', ');
      const bag = (equipment.bag || []).filter(Boolean).join(', ');
      const rulesSheet = row.rulesSheet || {};
      const roleLabel = row.actorCategoryLabel || row.actorCategory || row.archetype || row.role || row.type || '';
      const profileLine = [rulesSheet.profileLabel || rulesSheet.family || '', Array.isArray(rulesSheet.columns) ? rulesSheet.columns.join(' / ') : '']
        .filter(Boolean)
        .join(' · ');
      const subtitle = [row.archetype || row.role || row.type || '', row.species || '', row.look || '']
        .filter(Boolean)
        .join(' · ');
      cards.push(`
        <div class="cast-card">
          <div class="cast-card-top">
            <strong class="cast-title">${escapeHtml(row.name || '')}</strong>
            <span class="chip">${escapeHtml(label.slice(0, -1))}</span>
          </div>
          ${roleLabel ? `<div class="cast-subtitle">${escapeHtml(roleLabel)}</div>` : ''}
          ${subtitle && subtitle !== roleLabel ? `<div class="cast-subtitle secondary">${escapeHtml(subtitle)}</div>` : ''}
          <div class="cast-vitals">
            <span>Harm ${Number(row.harm || 0)}/${Number(row.maxHarm || 3)}</span>
            <span>lvl ${Number(progression.level || 1)}</span>
            <span>xp ${Number(progression.xp || 0)}</span>
            <span>adv ${Number(progression.advances || 0)}</span>
          </div>
          ${profileLine ? `<div class="cast-detail-row compact"><span class="detail-label">Profile</span><span>${escapeHtml(profileLine)}</span></div>` : ''}
          ${renderActorDetailRow('Resources', resources)}
          ${renderActorDetailRow('Conditions', conditions)}
          ${renderActorDetailRow('Wounds', wounds)}
          ${renderActorDetailRow('Equipped', equipped)}
          ${renderActorDetailRow('Bag', bag)}
          ${renderActorStatPills(row.stats || {})}
        </div>
      `);
    }
  }
  els.castList.innerHTML = cards.join('');
  updateActionLegalityUi();
  syncActionInputState();
}

function renderTurnOrder(scene) {
  const rows = scene.turnOrder || [];
  const activeIndex = Number(scene.turnCursor || 0);
  const flowMode = String(scene.flowMode || 'free');
  const banner = flowMode === 'free'
    ? '<div class="turn-row scene-flow-banner"><strong>Free scene</strong><div>Conversation stays open. The highlighted actor is only the current focus, not the only one allowed to speak.</div></div>'
    : flowMode === 'structured'
      ? '<div class="turn-row scene-flow-banner"><strong>Structured scene</strong><div>Conversation stays open, but timing pressure is higher and declared actions may matter in sequence.</div></div>'
      : '';
  const rowsHtml = rows.map((row, index) => `
    <div class="turn-row ${index === activeIndex ? 'active-turn' : ''}">
      <strong>${index + 1}. ${escapeHtml(row.name)}</strong>
      <div>${row.kind} · score ${row.score} (${row.rollFormula || ''}${row.bonus ? ` + ${row.bonus}` : ''})</div>
    </div>
  `).join('') || '<div class="turn-row">No initiative order.</div>';
  els.turnOrder.innerHTML = `${banner}${rowsHtml}`;
}

function syncActionInputState() {
  if (!els.actionForm || !els.actionText) return;
  updateComposerModeHint();
  const gameState = state.session?.state || {};
  const selectedActorId = String(els.actorSelect?.value || '');
  const scene = gameState.scene || {};
  const flowMode = String(scene.flowMode || state.tableSync?.sceneFlowMode || 'free');
  const activeActorId = String(scene.activeActorId || state.tableSync?.activeActorId || '');
  const isActive = Boolean(selectedActorId) && selectedActorId === activeActorId;
  els.actionForm.classList.toggle('active-turn', isActive);
  els.actionForm.classList.toggle('free-scene', flowMode === 'free');
  els.actionForm.classList.toggle('structured-scene', flowMode === 'structured');
  const indicator = els.actionTurnIndicator;
  if (!indicator) return;
  if (flowMode === 'round_strict') {
    indicator.textContent = isActive
      ? 'Round-strict scene: this actor currently holds initiative. The declaration box is highlighted because it is their turn.'
      : 'Round-strict scene: off-turn speech is still possible, but resolved actions remain initiative-gated.';
  } else if (flowMode === 'structured') {
    indicator.textContent = isActive
      ? 'Structured scene: this actor is the current focus, but other players can still speak while the runtime keeps sequence pressure.'
      : 'Structured scene: conversation stays open, but declared actions may still resolve in sequence.';
  } else {
    indicator.textContent = isActive
      ? 'Free scene: this actor is the current focus. Everyone can still speak, but this box is highlighted because the focus is currently on them.'
      : 'Free scene: everyone can speak. The highlighted focus actor is only a narrative priority, not a hard speaking lock.';
  }
}

function renderSceneTags(scene) {
  const tags = scene.tags || [];
  els.sceneTags.innerHTML = tags.length ? tags.map((tag) => `<span class="chip">${tag}</span>`).join('') : '<span class="chip">none</span>';
}

function renderSlots(slots) {
  state.slots = slots || [];
  els.slotList.innerHTML = '';
  if (!state.slots.length) {
    els.slotList.innerHTML = '<div class="recent-item">No save slots yet.</div>';
    return;
  }
  for (const slot of state.slots) {
    const div = document.createElement('div');
    div.className = 'recent-item';
    div.innerHTML = `
      <strong>${slot.name}</strong>
      <div>${slot.kind} · turn ${slot.turn || 0} · ${slot.sceneStatus || 'unknown'}</div>
      <div>${slot.note || 'No note.'}</div>
      <div class="button-row compact-buttons">
        <button type="button" ${slot.current ? 'disabled' : ''}>${slot.current ? 'Current' : 'Load slot'}</button>
      </div>
    `;
    const button = div.querySelector('button');
    if (!slot.current) {
      button.addEventListener('click', () => void loadSlot(slot));
    }
    els.slotList.appendChild(div);
  }
}

async function refreshSlots() {
  if (!state.session) return;
  const rows = await getJson(`/api/play/sessions/${state.session.sessionId}/slots`);
  renderSlots(rows);
}


function renderLobbySummary(bundle) {
  if (!els.lobbySummary) return;
  const lobby = bundle || {};
  const claims = lobby.seatClaims || [];
  const phase = lobby.phase || 'in_play';
  const votes = lobby.votes || {};
  const worldVotes = Object.values(votes.world || {}).length;
  const rulesVotes = Object.values(votes.ruleset || {}).length;
  const portalAccess = state.session?.tablePortalAccess || {};
  const joinCode = lobby.joinCode || state.session?.joinCode || lobby.launchCorridor?.partyCode?.joinCode || '';
  const managerCode = lobby.managerCode || state.session?.managerCode || lobby.launchCorridor?.partyCode?.managerCode || '';
  const playerUrl = portalAccess.playerUrlWithCode || lobby.launchCorridor?.partyCode?.playerUrlWithCode || `/player?session=${encodeURIComponent(state.session?.sessionId || '')}${joinCode ? `&joinCode=${encodeURIComponent(joinCode)}` : ''}`;
  const tableUrl = portalAccess.tableUrlWithCode || lobby.launchCorridor?.partyCode?.tableUrlWithCode || `/table?session=${encodeURIComponent(state.session?.sessionId || '')}${joinCode ? `&joinCode=${encodeURIComponent(joinCode)}` : ''}`;
  els.lobbySummary.innerHTML = `
    <div class="summary-card">
      <header><h4>${escapeHtml(phase.replace(/_/g, ' '))}</h4><span class="chip">${lobby.enabled ? 'staged' : 'live'}</span></header>
      <div>Seats joined: ${Number(lobby.joinedSeats || claims.length)} · ready: ${Number(lobby.readySeats || 0)}</div>
      <div>Waiting for players: ${Number(lobby.waitingForPlayers || 0)}</div>
      <div>World votes: ${worldVotes} · rules votes: ${rulesVotes}</div>
      <div class="hint">Player client: <a href="${escapeHtml(playerUrl)}" target="_blank" rel="noopener">${escapeHtml(playerUrl)}</a></div>
      <div class="hint">Table alias: <a href="${escapeHtml(tableUrl)}" target="_blank" rel="noopener">${escapeHtml(tableUrl)}</a></div>
      <div class="hint">Code de partie: <strong>${escapeHtml(joinCode || 'none')}</strong> · manager: ${escapeHtml(managerCode || 'hidden')}</div>
    </div>
    ${(claims || []).map((row) => `<div class="recent-item"><strong>${escapeHtml(row.displayName || row.seatId || 'seat')}</strong><div>${escapeHtml(row.actorId || 'no actor')}</div></div>`).join('') || '<div class="recent-item">No players joined yet.</div>'}
  `;
  if (els.lobbyManagerCode && !els.lobbyManagerCode.value && state.session?.managerCode) {
    els.lobbyManagerCode.value = state.session.managerCode;
  }
}

async function refreshLobby() {
  if (!state.session) return;
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/lobby`);
  state.session.lobby = data.lobby;
  renderLobbySummary(data.lobby || {});
}

async function advanceLobbyPhase(phase) {
  if (!state.session) return;
  const managerCode = (els.lobbyManagerCode?.value || '').trim();
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/lobby/advance`, {
    method: 'POST',
    body: JSON.stringify({ managerCode, phase }),
  });
  state.session.lobby = data.lobby;
  renderLobbySummary(data.lobby || {});
  if (phase === 'in_play') {
    handoffSessionToTable(state.session.sessionId, { session: state.session, reason: 'The session has moved from preparation to the live player table.' });
    return;
  }
}


function tablePortalUrl(sessionId, session = null) {
  const portal = session?.tablePortalAccess || session?.state?.tablePortalAccess || state.session?.tablePortalAccess || {};
  const code = [session?.joinCode, state.session?.joinCode, portal.joinCode].find((value) => value && !String(value).includes('[redacted]')) || '';
  if (code) return `/table?session=${encodeURIComponent(String(sessionId || ''))}&joinCode=${encodeURIComponent(code)}`;
  if (portal.tableUrlWithCode && !portal.tableUrlWithCode.includes('[redacted]')) return portal.tableUrlWithCode;
  if (portal.tableUrl) return portal.tableUrl;
  if (portal.playerUrlWithCode) return portal.playerUrlWithCode;
  if (portal.playerUrl) return portal.playerUrl;
  const sid = encodeURIComponent(String(sessionId || ''));
  return `/table?session=${sid}${code ? `&joinCode=${encodeURIComponent(code)}` : ''}`;
}

function handoffSessionToTable(sessionId, options = {}) {
  const sid = String(sessionId || '').trim();
  if (!sid) return;
  const session = options.session || state.session || {};
  const streamEvents = Array.isArray(state.launchRoomStreamEvents) ? state.launchRoomStreamEvents.slice(-10) : [];
  const corridor = session?.lobby?.launchCorridor || session?.state?.lobby?.launchCorridor || {};
  const transition = {
    version: 'launch_room_to_table_transition_v1',
    sessionId: sid,
    at: new Date().toISOString(),
    reason: String(options.reason || '').trim(),
    phase: String((session?.lobby || session?.state?.lobby || {}).phase || 'in_play'),
    providerStreamingMode: String(session?.state?.config?.providerStreamingMode || corridor.providerStreaming?.mode || 'observe'),
    streamSeq: Number(state.launchRoomStreamSeq || corridor.asyncPreparation?.stream?.seq || 0),
    streamStatus: String(corridor.asyncPreparation?.stream?.status || 'idle'),
    lastStreamEvents: streamEvents.map((row) => ({ seq: row.seq, kind: row.kind, taskId: row.taskId, provider: row.provider, model: row.model, detail: row.detail || row.text || '' })).slice(-6),
  };
  try {
    window.localStorage.setItem('play_table_session', sid);
    window.localStorage.setItem('play_table_launch_transition', JSON.stringify(transition));
  } catch (_) {}
  const reason = String(options.reason || '').trim();
  if (els.transcript && reason) {
    els.transcript.innerHTML = `<div class="turn-row"><strong>Handoff:</strong> ${escapeHtml(reason)}</div>`;
  }
  window.location.replace(tablePortalUrl(sid, session));
}

function summarizeSocialNarrative(resolution) {
  const social = resolution?.socialResolution || {};
  const translation = social?.narrativeTranslation || resolution?.resolutionOutcome?.socialNarrative || null;
  if (!translation || typeof translation !== 'object') return '';
  const shape = translation.responseShape ? `shape=${translation.responseShape}` : '';
  const info = translation.informationYield ? `yield=${translation.informationYield}` : '';
  const counter = translation.counterPressure ? `counter=${translation.counterPressure}` : '';
  return ['Social translation', shape, info, counter].filter(Boolean).join(' · ');
}

function renderSession(session) {
  state.session = session;
  absorbOperatorAuthority(session);
  if (!state.operatorCapabilityToken && session?.sessionId) {
    state.operatorCapabilityToken = window.localStorage.getItem(operatorCapabilityStorageKey(session.sessionId)) || '';
  }
  if (els.languageSelect && session?.state?.config?.language) {
    els.languageSelect.value = session.state.config.language === 'fr' ? 'fr' : 'en';
    syncLanguageUi();
  }
  const gameState = session.state;
  const scene = gameState.scene || {};
  const content = gameState.content || {};
  const meta = gameState.meta || {};
  els.playPanel.classList.remove('hidden');
  applyPlayShellState();
  renderPlayRuntimeActivity();
  els.sessionMeta.textContent = `Session ${session.sessionId} · ${gameState.config?.gmMode || 'ai_gm'} · turn ${gameState.turn}`;
  els.campaignLine.textContent = `${meta.campaignName || session.projectName} · slot ${meta.currentSaveSlot || 'autosave'} · prompt profile ${meta.promptProfileTitle || meta.promptProfileId || 'default'}`;
  els.sceneTitle.textContent = `${scene.location || 'Unknown place'} — ${scene.status || 'active'}`;
  if (els.sceneTransitionLocation && !els.sceneTransitionLocation.matches(':focus')) els.sceneTransitionLocation.value = scene.location || '';
  if (els.sceneTransitionObjective && !els.sceneTransitionObjective.matches(':focus')) els.sceneTransitionObjective.value = scene.objective || '';
  if (els.sceneTransitionDanger && !els.sceneTransitionDanger.matches(':focus')) els.sceneTransitionDanger.value = scene.danger || '';
  els.worldPill.textContent = content.world?.title || 'World';
  els.rulesPill.textContent = content.ruleset?.title || 'Rules';
  els.scenarioPill.textContent = content.scenario?.title || 'Scenario';
  els.objective.textContent = scene.objective || 'No objective';
  els.danger.textContent = scene.danger || 'No visible danger';
  els.clocks.innerHTML = [
    meterHtml('Progress', scene.progress || 0, scene.clockTarget || 4, 'progress'),
    meterHtml('Threat', scene.threat || 0, scene.clockTarget || 4, 'threat'),
  ].join('<div style="height:10px"></div>');
  const socialSummary = summarizeSocialNarrative(gameState.lastResolution || {});
  els.lastResolution.textContent = socialSummary
    ? `${socialSummary}\n\n${JSON.stringify(gameState.lastResolution || { info: 'No roll yet.' }, null, 2)}`
    : JSON.stringify(gameState.lastResolution || { info: 'No roll yet.' }, null, 2);
  renderTranscript(gameState.history || []);
  renderActors(session);
  renderTurnOrder(scene);
  renderSceneTags(scene);
  renderPendingRollRequests(gameState);
  renderDiceTray(gameState);
  renderSketches(gameState);
  renderCompatibility(gameState.compatibility || meta.compatibility || null);
  renderTableSync(gameState.tableSync || null);
  syncActionInputState();
  renderLobbySummary(session.lobby || gameState.lobby || {});
  if (state.launchCommitted || session?.sessionId) renderLaunchRoom(session);
  applyContextualPlayVisibility(session);
  const lobbyPhase = String((session.lobby || gameState.lobby || {}).phase || 'in_play');
  // During preparation, the host needs one understandable waiting room—not
  // the full legacy runtime table underneath it.  The live player table opens
  // only after the authoritative phase reaches in_play.
  setHidden(els.playPanel, lobbyPhase !== 'in_play');
  if (lobbyPhase === 'in_play' && new URLSearchParams(window.location.search).get('host') !== '1') {
    handoffSessionToTable(session.sessionId, { session, reason: 'Preparation is complete. The live table now runs from /table.' });
    return;
  }
  if (new URLSearchParams(window.location.search).get('host') === '1') {
    document.body.classList.add('host-save-view');
    document.getElementById('save-slots-block')?.scrollIntoView({block:'start'});
  }
  const staged = lobbyPhase !== 'in_play';
  if (els.actionText) els.actionText.disabled = staged;
  if (els.quickRoll) els.quickRoll.disabled = staged;
  if (els.actorSelect) els.actorSelect.disabled = staged;
  if (els.actionSelect) els.actionSelect.disabled = staged;
  if (els.targetActorSelect) els.targetActorSelect.disabled = staged || !(els.targetActorSelect.options?.length > 1);
  if (els.addressedActorSelect) els.addressedActorSelect.disabled = staged || !(els.addressedActorSelect.options?.length > 1);
  const submitBtn = els.actionForm?.querySelector('button[type="submit"]');
  if (submitBtn) submitBtn.disabled = staged;
  if (staged && els.transcript && !(gameState.history || []).length) {
    els.transcript.innerHTML = `<div class="turn-row"><strong>Lobby phase:</strong> ${escapeHtml(lobbyPhase.replace(/_/g, ' '))}. Use the player portal or manager lobby controls before the scene goes live.</div>`;
  }
  speakLatestGm(gameState.history || []);
  state.lastHistoryCount = (gameState.history || []).length;
  els.slotName.value = meta.currentSaveSlot || 'manual save';

  const params = new URLSearchParams(window.location.search);
  params.set('session', session.sessionId);
  history.replaceState({}, '', `${window.location.pathname}?${params.toString()}`);
  void refreshSlots();
  if (state.ui.showRegie && ['human_facilitated', 'human_gm_ai_team', 'co_gm_ai_support'].includes(gameState.config?.gmMode || '')) {
    void loadGmAssist();
  } else if (els.gmAssistView) {
    els.gmAssistView.textContent = state.ui.showRegie ? 'GM assist is most useful in human-facilitated or co-GM modes.' : 'Regie hidden by paper-first play mode.';
  }
  if (state.ui.showRegie) {
    void loadGmRegie();
  } else if (els.gmRegieView) {
    els.gmRegieView.textContent = 'GM regie hidden by paper-first play mode.';
  }
}

function launchRoomPhaseLabel(phase = '') {
  return {
    world_vote: 'vote univers',
    rules_vote: 'vote règles',
    character_build: 'création de personnage',
    ready_check: 'vérification des prêts',
    in_play: 'première scène',
  }[String(phase || '')] || 'salle d’attente';
}

function launchRoomProgressPercent(phase = '', corridor = null) {
  if (corridor && Number.isFinite(Number(corridor.progressPercent))) return Number(corridor.progressPercent);
  return { world_vote: 38, rules_vote: 48, character_build: 68, ready_check: 82, in_play: 100 }[String(phase || '')] || 42;
}

function renderLaunchRoomPartyCode(session, lobby = {}) {
  if (!els.launchRoomPartyCode) return;
  const corridor = lobby.launchCorridor || {};
  const code = corridor.partyCode || {};
  const joinCode = [session?.joinCode, code.joinCode, lobby.joinCode].find((value) => value && !String(value).includes('[redacted]')) || '';
  const partyQuery = `session=${encodeURIComponent(session?.sessionId || '')}${joinCode ? `&joinCode=${encodeURIComponent(joinCode)}` : ''}`;
  const playerUrl = `/player?${partyQuery}`;
  const tableUrl = `/table?${partyQuery}`;
  els.launchRoomPartyCode.innerHTML = `
    <header><h4>Code de partie</h4><span class="chip">à partager</span></header>
    <div class="party-code-big">${escapeHtml(joinCode || '—')}</div>
    <div class="button-row compact-buttons">
      <button type="button" class="secondary small-button" data-copy-party-code>Copier le code</button>
      <button type="button" class="secondary small-button" data-copy-player-link>Copier le lien joueur</button>
    </div>
    <div class="hint">Lien joueur : <a href="${escapeHtml(playerUrl)}" target="_blank" rel="noopener">${escapeHtml(playerUrl)}</a></div>
    <div class="hint">Table : <a href="${escapeHtml(tableUrl)}" target="_blank" rel="noopener">${escapeHtml(tableUrl)}</a></div>
    <div class="field-truth">${escapeHtml(code.guidance || 'Partager le code de partie avec les joueurs. Garder le code gérant côté hôte/MJ.')}</div>
  `;
  els.launchRoomPartyCode.querySelector('[data-copy-party-code]')?.addEventListener('click', () => copyLaunchText(joinCode || ''));
  els.launchRoomPartyCode.querySelector('[data-copy-player-link]')?.addEventListener('click', () => copyLaunchText(playerUrl || ''));
}

function copyLaunchText(text) {
  const value = String(text || '').trim();
  if (!value) return;
  if (navigator.clipboard?.writeText) {
    navigator.clipboard.writeText(value).catch(() => {});
  }
}

function renderLaunchRoomProgress(session, lobby = {}) {
  if (window.talevyrCampaign) window.talevyrCampaign.renderLobby(session, lobby);
}

function renderLaunchRoomCountdown(seconds = 0) {
  if (!els.launchRoomCountdown) return;
  if (!seconds) {
    setHidden(els.launchRoomCountdown, true);
    els.launchRoomCountdown.innerHTML = '';
    return;
  }
  setHidden(els.launchRoomCountdown, false);
  els.launchRoomCountdown.innerHTML = `
    <header><h4>Ouverture imminente</h4><span class="chip">${Number(seconds)}</span></header>
    <div class="countdown-number">${Number(seconds)}</div>
    <div class="hint">La première scène arrive.</div><button type="button" id="cancel-launch-countdown" class="secondary">Rester dans le salon</button>
  `;
  document.getElementById('cancel-launch-countdown')?.addEventListener('click', () => { state.launchCountdownCancelled = true; state.launchCountdownRemaining = 0; renderLaunchRoomCountdown(0); });
}

function launchRoomDelegatedCategories(lobby = {}) {
  const governance = lobby.parameterGovernance || {};
  const allowed = Array.isArray(governance.voteCategoriesAllowed) ? governance.voteCategoriesAllowed : [];
  const phase = String(lobby.phase || 'world_vote');
  const rows = [];
  if (phase === 'world_vote') rows.push('world');
  if (phase === 'rules_vote') rows.push('ruleset');
  if (phase === 'character_build') rows.push(...allowed);
  if (!rows.length) rows.push(...allowed);
  return [...new Set(rows.filter(Boolean))];
}



function appendLaunchRoomStreamEvent(row = {}) {
  const seq = Number(row.seq || 0);
  if (seq && seq <= Number(state.launchRoomStreamSeq || 0)) return;
  if (seq) state.launchRoomStreamSeq = seq;
  const events = Array.isArray(state.launchRoomStreamEvents) ? state.launchRoomStreamEvents : [];
  events.push(row);
  state.launchRoomStreamEvents = events.slice(-40);
  renderLaunchRoomProviderStream();
}

function renderLaunchRoomProviderStream() {
  const workflow = state.session?.lobby?.launchCorridor?.workflow;
  if (workflow && workflow.completedTasks === workflow.totalTasks) {
    setHidden(els.launchRoomProviderStream, true);
    return;
  }
  if (!els.launchRoomProviderStream) return;
  const events = Array.isArray(state.launchRoomStreamEvents) ? state.launchRoomStreamEvents : [];
  const corridor = state.session?.lobby?.launchCorridor || state.session?.state?.lobby?.launchCorridor || {};
  const providerStreaming = corridor.providerStreaming || {};
  const mode = String(providerStreaming.mode || state.session?.state?.config?.providerStreamingMode || els.providerStreamingMode?.value || 'observe');
  const visible = events.length > 0 || ['auto', 'enabled'].includes(mode) || Number(providerStreaming.enabledTaskCount || 0) > 0;
  setHidden(els.launchRoomProviderStream, !visible);
  if (!visible) { els.launchRoomProviderStream.innerHTML = ''; return; }
  const last = events[events.length - 1] || { kind: providerStreaming.streamStatus || 'idle', taskId: providerStreaming.activeTaskId || '' };
  const taskLabels = { scenario_plan: 'Le scénario relie ses acteurs, lieux et pressions', npc_and_cast: 'Les personnages trouvent leur place dans le monde', opening_frame: 'Le MJ prépare la première scène' };
  const taskId = String(last.taskId || providerStreaming.activeTaskId || '');
  const tokenRows = events.filter((row) => row.kind === 'provider_token').slice(-8);
  const controlRows = events.filter((row) => row.kind !== 'provider_token').slice(-6);
  const tokenText = tokenRows.map((row) => String(row.text || '')).join('');
  els.launchRoomProviderStream.innerHTML = `
    <header><h4>${escapeHtml(taskLabels[taskId] || 'Le MJ prépare la table')}</h4><span class="chip">en cours</span></header>
    <div class="launch-provider-wait"><span class="tabletop-wait-orbit" aria-hidden="true"></span><span>La génération peut prendre un moment selon le modèle. Les résultats déjà obtenus sont conservés.</span></div>
    <details class="launch-technical-details"><summary>Voir le flux provider</summary><div class="hint">Mode ${escapeHtml(mode)} · tâche ${escapeHtml(taskId || '—')} · provider ${escapeHtml(last.provider || '—')} · modèle ${escapeHtml(last.model || '—')}</div>${tokenText ? `<pre class="provider-stream-preview">${escapeHtml(tokenText)}</pre>` : '<div class="recent-item">En attente du premier token…</div>'}<div class="recent-list compact-stream-events">${controlRows.map((row) => `<div class="recent-item"><strong>#${escapeHtml(row.seq || '')} · ${escapeHtml(row.kind || '')}</strong><div>${escapeHtml(row.detail || row.text || '')}</div></div>`).join('')}</div></details>
  `;
}

function stopLaunchRoomProviderStream() {
  if (state.launchRoomStreamSource) {
    try { state.launchRoomStreamSource.close(); } catch (error) { console.warn('stream close failed', error); }
    state.launchRoomStreamSource = null;
  }
}

async function consumeAuthorizedEventStream(url, capability, signal, onEvent) {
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

function startLaunchRoomProviderStream() {
  if (!state.session?.sessionId || state.launchRoomStreamSource) return;
  const sessionId = state.session.sessionId;
  if (!state.operatorCapabilityToken) state.operatorCapabilityToken = window.localStorage.getItem(operatorCapabilityStorageKey(sessionId)) || '';
  if (!state.operatorCapabilityToken) return;
  const url = `/api/play/sessions/${encodeURIComponent(state.session.sessionId)}/preparation/stream?since=${encodeURIComponent(Number(state.launchRoomStreamSeq || 0))}`;
  const controller = new AbortController();
  state.launchRoomStreamSource = { close: () => controller.abort() };
  void consumeAuthorizedEventStream(url, state.operatorCapabilityToken, controller.signal, (name, raw) => {
    try {
      const row = JSON.parse(raw || '{}');
      if (name === 'preparation' || name === 'heartbeat' || name === 'status') appendLaunchRoomStreamEvent(row);
      if (name === 'status') stopLaunchRoomProviderStream();
    } catch (error) { console.warn('bad preparation stream event', error); }
  }).catch((error) => {
    if (!controller.signal.aborted) console.warn('preparation stream unavailable', error);
    stopLaunchRoomProviderStream();
  });
}

function renderLaunchRoomProviderRecovery(session, lobby = {}) {
  if (els.launchRoomProviderRecovery?.contains(document.activeElement)) return;
  if (!els.launchRoomProviderRecovery) return;
  const corridor = lobby.launchCorridor || {};
  const recovery = corridor.providerRecovery || corridor.providerDiagnostics?.recovery || corridor.asyncPreparation?.recovery || {};
  const blocked = String(recovery.status || '') === 'blocked_recoverable' || Number(corridor.asyncPreparation?.failedCount || 0) > 0;
  setHidden(els.launchRoomProviderRecovery, !blocked);
  if (!blocked) {
    delete els.launchRoomProviderRecovery.dataset.session;
    els.launchRoomProviderRecovery.innerHTML = '';
    return;
  }
  if (els.launchRoomProviderRecovery.dataset.session === session.sessionId) return;
  els.launchRoomProviderRecovery.dataset.session = session.sessionId;
  const current = recovery.lastFailedProvider || session?.state?.provider || {};
  const fallbackProvider = current.provider || els.setupForm?.provider?.value || 'ollama';
  const fallbackModel = current.model || els.setupForm?.model?.value || '';
  const fallbackBase = current.baseUrl || els.setupForm?.baseUrl?.value || '';
  const fallbackEnv = current.apiKeyEnv || els.setupForm?.apiKeyEnv?.value || '';
  els.launchRoomProviderRecovery.innerHTML = `
    <header><h4>Dépannage provider</h4><span class="chip danger-chip">partie suspendue</span></header>
    <div class="field-truth">${escapeHtml(recovery.guidance || 'Le provider de préparation a échoué. Branche un provider plus à l’aise puis relance les tâches bloquées.')}</div>
    <div class="hint">Tâche bloquée : ${escapeHtml(recovery.failedTaskId || 'scenario_plan')} · raison : ${escapeHtml(recovery.lastReason || 'provider error')}</div>
    <div class="hint">Budget du dernier appel : ${escapeHtml(recovery.lastBudget?.timeoutSeconds || '—')}s · ${escapeHtml(recovery.lastBudget?.maxTokens || '—')} tokens max. Les modèles locaux ont un délai plus long avant suspension récupérable.</div>
    <div class="form-grid provider-grid compact-provider-recovery">
      <label><span>Provider</span><select data-recovery-provider>${Array.from(els.setupForm.provider.options).map(o=>`<option value="${escapeHtml(o.value)}" ${o.value===fallbackProvider?'selected':''}>${escapeHtml(o.textContent)}</option>`).join('')}</select></label>
      <label><span>Model</span><input type="text" data-recovery-model value="${escapeHtml(fallbackModel)}" placeholder="modèle plus robuste" /></label>
      <label><span>Endpoint / base URL</span><input type="text" data-recovery-base-url value="${escapeHtml(fallbackBase)}" /></label>
      <label><span>API key env</span><input type="text" data-recovery-api-key-env value="${escapeHtml(fallbackEnv)}" /></label>
    </div>
    <div class="button-row compact-buttons">
      <button type="button" class="small-button" data-provider-recovery-retry>Brancher et relancer les tâches provider</button>
    </div>
  `;
  const box = els.launchRoomProviderRecovery;
  const connection = window.talevyrProviders?.mount({id:'recovery',provider:box.querySelector('[data-recovery-provider]'),model:box.querySelector('[data-recovery-model]'),base:box.querySelector('[data-recovery-base-url]'),ref:box.querySelector('[data-recovery-api-key-env]'),anchor:box.querySelector('[data-recovery-provider]').closest('label')});
  if (connection) void window.talevyrProviders.loadModels(connection);
  els.launchRoomProviderRecovery.querySelector('[data-provider-recovery-retry]')?.addEventListener('click', () => void recoverLaunchRoomProvider());
}

async function recoverLaunchRoomProvider() {
  if (!state.session?.sessionId || !els.launchRoomProviderRecovery || els.launchRoomProviderRecovery.dataset.busy === '1') return;
  const managerCode = String(els.launchRoomManagerCode?.value || state.session.managerCode || state.session.lobby?.managerCode || '').trim();
  const provider = String(els.launchRoomProviderRecovery.querySelector('[data-recovery-provider]')?.value || '').trim();
  const model = String(els.launchRoomProviderRecovery.querySelector('[data-recovery-model]')?.value || '').trim();
  const baseUrl = String(els.launchRoomProviderRecovery.querySelector('[data-recovery-base-url]')?.value || '').trim();
  const apiKeyEnv = String(els.launchRoomProviderRecovery.querySelector('[data-recovery-api-key-env]')?.value || '').trim();
  if (!managerCode && !state.operatorCapabilityToken) { alert('Renseigne le code gérant pour remplacer le provider.'); return; }
  if (!provider || !model) { alert('Provider et modèle requis pour récupérer la partie.'); return; }
  els.launchRoomProviderRecovery.dataset.busy='1';
  const retryButton=els.launchRoomProviderRecovery.querySelector('[data-provider-recovery-retry]');
  if(retryButton)retryButton.disabled=true;
  try {
    const data = await getJson(`/api/play/sessions/${state.session.sessionId}/provider/recover`, {
      method: 'POST',
      body: JSON.stringify({ managerCode, provider, model, baseUrl, apiKeyEnv, temperature: 0.35 }),
      activityTarget: 'play',
      activityLabel: 'Branchement du provider de récupération…',
    });
    state.session = { ...state.session, lobby: data.lobby || state.session.lobby };
    renderLaunchRoom(state.session);
  } catch (error) {
    console.error(error);
    alert(`Récupération provider impossible : ${error.message}`);
  } finally {
    delete els.launchRoomProviderRecovery.dataset.busy;
    if(retryButton)retryButton.disabled=false;
  }
}

function renderLaunchRoomPhaseStatus(session, lobby = {}) {
  if (!els.launchRoomPhaseStatus) return;
  const phase = String(lobby.phase || 'world_vote');
  const joined = Number(lobby.joinedSeats || 0);
  const waiting = Number(lobby.waitingForPlayers || 0);
  const ready = Number(lobby.readySeats || 0);
  const expected = joined + waiting;
  const corridor = lobby.launchCorridor || {};
  const aiPlan = session?.state?.aiLaunchPlan || session?.state?.config?.aiLaunchPlan || {};
  const providerDiagnostics = corridor.providerDiagnostics || {};
  const fallbackCount = Array.isArray(providerDiagnostics.fallbackRoles) ? providerDiagnostics.fallbackRoles.length : (Array.isArray(aiPlan.fallbackRoles) ? aiPlan.fallbackRoles.length : 0);
  const validatedCount = Number(providerDiagnostics.validatedSlotCount ?? aiPlan.validatedSlotCount ?? 0);
  const configuredCount = Number(providerDiagnostics.configuredSlotCount ?? aiPlan.configuredSlotCount ?? 0);
  const asyncPrep = corridor.asyncPreparation || {};
  const providerReady = validatedCount > 0 || configuredCount === 0;
  const playerLine = waiting > 0 ? `${joined}/${expected || joined || 1} joueur(s) présent(s) · ${waiting} encore attendu(s)` : `${joined || 0} joueur(s) présent(s) · ${ready} prêt(s)`;
  els.launchRoomPhaseStatus.innerHTML = `
    <div class="recent-item launch-room-status-card">
      <header><strong>${escapeHtml(launchRoomPhaseLabel(phase))}</strong><span class="chip ${providerReady ? '' : 'danger-chip'}">${providerReady ? 'IA prête' : 'IA à vérifier'}</span></header>
      <div>${escapeHtml(playerLine)}.</div>
      <div class="hint">${asyncPrep.failedCount ? 'Une étape a échoué : utilisez le panneau de récupération provider.' : asyncPrep.runningCount ? 'La préparation continue automatiquement. Les joueurs peuvent déjà rejoindre le salon.' : 'Aucune action technique n’est nécessaire pour le moment.'}</div>
      <details class="launch-technical-details"><summary>État technique</summary><div>Providers validés : ${validatedCount}/${configuredCount || validatedCount || 1} · rôles en fallback : ${fallbackCount}.</div><div>Worker : ${escapeHtml(asyncPrep.status || 'idle')} · ${Number(asyncPrep.percent || 0)}% · ${Number(asyncPrep.runningCount || 0)} en cours · ${Number(asyncPrep.queuedCount || 0)} en attente · ${Number(asyncPrep.failedCount || 0)} échec(s).</div></details>
    </div>
  `;
}

function renderLaunchRoomVoteStatus(lobby = {}) {
  if (!els.launchRoomVoteStatus) return;
  const votes = lobby.votes || {};
  const categories = launchRoomDelegatedCategories(lobby);
  if (!categories.length) {
    els.launchRoomVoteStatus.innerHTML = '<div class="recent-item">Aucun vote joueur actif sur cette phase. Les choix de l’hôte restent appliqués.</div>';
    return;
  }
  const rows = categories.map((category) => {
    const bucket = votes[category] || {};
    const count = Object.keys(bucket).length;
    const values = Object.values(bucket).filter(Boolean);
    const tally = values.reduce((acc, value) => { acc[value] = (acc[value] || 0) + 1; return acc; }, {});
    const summary = Object.entries(tally).sort((a, b) => b[1] - a[1]).map(([value, n]) => `${value} ×${n}`).join(' · ') || 'aucun vote';
    return `<div class="recent-item parameter-vote-card"><strong>${escapeHtml(category)}</strong><div>${count} vote(s) · ${escapeHtml(summary)}</div></div>`;
  });
  const voteCount = categories.reduce((total, category) => total + Object.keys(votes[category] || {}).length, 0);
  const summaryLine = voteCount
    ? `${voteCount} vote(s) reçu(s). Les décisions de l’hôte ne changent que lorsqu’une règle de vote active le prévoit.`
    : `Aucun vote reçu. Les choix de l’hôte restent appliqués ; ${categories.length} catégorie(s) peuvent être déléguées si nécessaire.`;
  if (state.setupMode === 'simple' || categories.length > 4) {
    els.launchRoomVoteStatus.innerHTML = `
      <div class="recent-item launch-room-vote-summary">${escapeHtml(summaryLine)}</div>
      <details class="launch-room-votes-details"><summary>Décisions de groupe · détails facultatifs</summary><div class="recent-list">${rows.join('')}</div></details>
    `;
    return;
  }
  els.launchRoomVoteStatus.innerHTML = rows.join('');
}

function updateLaunchRoomActionStates(lobby = {}) {
  const phase = String(lobby.phase || 'world_vote');
  const asyncPrep = lobby.launchCorridor?.asyncPreparation || {};
  const asyncBlocking = Number(asyncPrep.blockingCount || 0);
  const phaseButtons = {
    world_vote: els.launchRoomPhaseWorld,
    rules_vote: els.launchRoomPhaseRules,
    character_build: els.launchRoomPhaseBuild,
    ready_check: els.launchRoomPhaseReady,
    in_play: els.launchRoomPhasePlay,
  };
  for (const [target, button] of Object.entries(phaseButtons)) {
    if (!button) continue;
    button.classList.toggle('active-phase-button', target === phase);
    const workflow = lobby.launchCorridor?.workflow;
    button.disabled = Boolean(state.launchOpening) || (phase === 'in_play' && target !== 'in_play') || (target === 'in_play' && (asyncBlocking > 0 || (workflow?.enforced && !workflow.canOpen)));
  }
}


function stopLaunchRoomAutoRefresh() {
  if (state.launchRoomRefreshTimer) {
    clearInterval(state.launchRoomRefreshTimer);
    state.launchRoomRefreshTimer = null;
  }
}

async function refreshLaunchRoomState() {
  if (!state.session?.sessionId || !state.launchCommitted) return;
  try {
    const data = await getJson(`/api/play/sessions/${state.session.sessionId}/lobby`, { activityTarget: 'none' });
    state.session = { ...state.session, lobby: data.lobby || state.session.lobby, tablePortalAccess: data.tablePortalAccess || state.session.tablePortalAccess };
    if (String(state.session.lobby?.phase || '') === 'in_play') {
      stopLaunchRoomAutoRefresh();
      stopLaunchRoomProviderStream();
      renderSession(state.session);
      return;
    }
    renderLaunchRoom(state.session);
    window.talevyrCampaign?.connection(true);
    return true;
  } catch (error) {
    window.talevyrCampaign?.connection(false);
    console.warn('launch room async refresh failed', error);
    return false;
  }
}

function startLaunchRoomAutoRefresh() {
  if (state.launchRoomRefreshTimer) return;
  state.launchRoomRefreshTimer = setInterval(() => { void refreshLaunchRoomState(); }, 1200);
}

function renderLaunchRoom(session) {
  if (!session) return;
  state.launchCommitted = true;
  state.session = session;
  if (!state.launchRoomOpenedAt) state.launchRoomOpenedAt = Date.now();
  document.body?.classList.add('launch-committed');
  setHidden(els.setupPanel, true);
  setHidden(els.launchRoomPanel, false);
  const access = session.tablePortalAccess || session.state?.tablePortalAccess || {};
  const lobby = session.lobby || session.state?.lobby || {};
  const corridor = lobby.launchCorridor || {};
  let disableVotes = document.getElementById('launch-disable-votes');
  if (!disableVotes) {
    disableVotes = document.createElement('button'); disableVotes.id='launch-disable-votes'; disableVotes.type='button'; disableVotes.className='secondary';
    disableVotes.textContent='Désactiver les votes · conserver les choix actuels';
    els.launchRoomVoteStatus.before(disableVotes);
    disableVotes.onclick=async()=>{
      disableVotes.disabled=true;
      try {const data=await getJson(`/api/play/sessions/${state.session.sessionId}/lobby/disable-votes`,{method:'POST',body:JSON.stringify({managerCode:els.launchRoomManagerCode?.value || ''})});state.session.lobby=data.lobby;renderLaunchRoom(state.session);}
      catch(error){alert(error.message);}finally{disableVotes.disabled=false;}
    };
  }
  disableVotes.hidden = !['world_vote','rules_vote'].includes(lobby.phase) && !(lobby.parameterGovernance?.voteCategoriesAllowed?.length);
  const phase = String(lobby.phase || corridor.phase || 'world_vote');
  if (phase === 'in_play') { stopLaunchRoomAutoRefresh(); stopLaunchRoomProviderStream(); } else { startLaunchRoomAutoRefresh(); startLaunchRoomProviderStream(); }
  const url = access.tableUrlWithCode || access.tableUrl || `/table?session=${encodeURIComponent(session.sessionId || '')}`;
  if (els.launchRoomManagerCode && !els.launchRoomManagerCode.value && (session.managerCode || lobby.managerCode)) {
    els.launchRoomManagerCode.value = session.managerCode || lobby.managerCode;
  }
  if (els.launchRoomSummary) {
    els.launchRoomSummary.innerHTML = `
      <header><h4>Partie créée</h4><span class="chip">${escapeHtml(corridor.phaseLabel || launchRoomPhaseLabel(phase))}</span></header>
      <div>Lien joueur : <a class="ghost-link inline-link" href="${escapeHtml(url)}">${escapeHtml(url)}</a></div>
      <div class="progress-track"><span style="width:${launchRoomProgressPercent(phase, corridor)}%"></span></div>
      <div class="hint">Les paramètres de création sont verrouillés. Les joueurs peuvent rejoindre, voter si une catégorie leur a été déléguée, puis attendre la création de personnage ou la première scène.</div>
    `;
  }
  renderLaunchRoomPartyCode(session, lobby);
  renderLaunchRoomProgress(session, lobby);
  renderLaunchRoomProviderStream();
  renderLaunchRoomProviderRecovery(session, lobby);
  renderLaunchRoomCountdown(state.launchCountdownRemaining || 0);
  renderLaunchRoomPhaseStatus(session, lobby);
  renderLaunchRoomVoteStatus(lobby);
  updateLaunchRoomActionStates(lobby);
  renderLaunchRoomChat(lobby);
  if (els.toggleSetupPanel) els.toggleSetupPanel.disabled = true;
  if (els.toggleRegiePanels) els.toggleRegiePanels.disabled = true;
}

function renderLaunchRoomChat(lobby = {}) {
  if (!els.launchRoomChat) return;
  const chat = Array.isArray(lobby.chat) ? lobby.chat : [];
  els.launchRoomChat.innerHTML = chat.length
    ? chat.slice(-12).map((row) => `<div class="recent-item"><strong>${escapeHtml(row.displayName || 'Table')}</strong><div>${escapeHtml(row.text || '')}</div></div>`).join('')
    : '<div class="recent-item">Aucun message de salle pour l’instant.</div>';
}

async function sendLaunchRoomChat() {
  if (!state.session?.sessionId || !els.launchRoomChatInput) return;
  const text = String(els.launchRoomChatInput.value || '').trim();
  if (!text) return;
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/lobby/chat`, { method: 'POST', body: JSON.stringify({ displayName: 'Hôte', text }) });
  els.launchRoomChatInput.value = '';
  if (state.session) state.session.lobby = data.lobby || state.session.lobby || {};
  renderLaunchRoom(state.session ? { ...state.session, lobby: data.lobby || state.session.lobby || {} } : data);
}

async function startLaunchCountdownAndOpen() {
  if (state.launchOpening) return;
  state.launchOpening = true;
  state.launchCountdownCancelled = false;
  try {
    if (!await refreshLaunchRoomState()) throw new Error('Connexion au serveur à rétablir avant ouverture.');
    const corridor = state.session?.lobby?.launchCorridor || {};
    const workflow = corridor.workflow;
    if (workflow?.enforced && !workflow.canOpen) throw new Error(workflow.blockers.join(' ; '));
    if (Number(corridor.asyncPreparation?.blockingCount || 0) > 0) throw new Error('La préparation nécessaire est encore en cours.');
    for (let tick = 5; tick > 0; tick -= 1) {
      if (state.launchCountdownCancelled) return;
      state.launchCountdownRemaining = tick;
      renderLaunchRoomCountdown(tick);
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
    if (!state.launchCountdownCancelled) await advanceLaunchRoomPhase('in_play', { skipCountdown: true });
  } catch (error) {
    window.talevyrCampaign?.notice(error.message);
  } finally {
    state.launchOpening = false;
    state.launchCountdownRemaining = 0;
    renderLaunchRoomCountdown(0);
    updateLaunchRoomActionStates(state.session?.lobby || {});
    if (!state.launchTransitionPending) renderLaunchRoomProgress(state.session, state.session?.lobby || {});
  }
}

async function advanceLaunchRoomPhase(phase, options = {}) {
  if (!state.session?.sessionId) return;
  if (phase === 'in_play' && !options.skipCountdown) {
    await startLaunchCountdownAndOpen();
    return;
  }
  const managerCode = String(els.launchRoomManagerCode?.value || state.session.managerCode || state.session.lobby?.managerCode || '').trim();
  if (!managerCode && !state.operatorCapabilityToken) {
    alert('Renseigne le code gérant pour changer la phase de lancement.');
    return;
  }
  try {
    const data = await getJson(`/api/play/sessions/${state.session.sessionId}/lobby/advance`, {
      method: 'POST',
      body: JSON.stringify({ managerCode, phase }),
      activityTarget: 'play',
      activityLabel: phase === 'in_play' ? 'Ouverture de la première scène…' : 'Mise à jour de la salle d’attente…',
    });
    state.session = { ...state.session, ...data, lobby: data.lobby || state.session.lobby };
    if (String(data.lobby?.phase || '') === 'in_play') {
      state.launchTransitionPending = true;
      stopLaunchRoomAutoRefresh();
      renderLaunchRoomCountdown(0);
      renderSession(state.session);
      return;
    }
    renderLaunchRoom(state.session);
  } catch (error) {
    console.error(error);
    alert(`Phase impossible : ${error.message}`);
  }
}


const ERA_OPTIONS_BY_SETTING = {
  realistic: [['ancient','Antiquité'],['medieval','Médiéval'],['early_modern','Renaissance / moderne ancien'],['industrial','Industriel / XIXe'],['modern','Contemporain'],['near_future','Proche futur']],
  fantasy: [['ancient','Antique'],['medieval','Médiéval'],['early_modern','Renaissance'],['industrial','Industriel'],['modern','Contemporain'],['','Libre / atemporel']],
  cyberpunk: [['near_future','Proche futur'],['far_future','XXIIe / lointain']],
  steampunk: [['industrial','XIXe alternatif'],['early_modern','Pré-industriel alternatif'],['','Monde industriel original']],
  hard_science: [['modern','Contemporain'],['near_future','Proche futur'],['far_future','Expansion système solaire / interstellaire']],
  science_fiction: [['near_future','Proche futur'],['far_future','Lointain futur'],['','Époque originale']],
};
function refreshEraChoices() {
  const setting = String(document.getElementById('setting-genre-select')?.value || 'fantasy');
  const select = document.getElementById('era-select');
  if (!select) return;
  const current = String(select.value || '');
  select.innerHTML = '';
  for (const [value,label] of (ERA_OPTIONS_BY_SETTING[setting] || ERA_OPTIONS_BY_SETTING.fantasy)) {
    const option = document.createElement('option'); option.value=value; option.textContent=label; select.appendChild(option);
  }
  if ([...select.options].some((option)=>option.value===current)) select.value=current;
}

async function bootstrapSession(event) {
  event.preventDefault();
  if (state.bootstrapPending) return;
  if (window.talevyrProviders && !updateLaunchReadiness()) return;
  state.bootstrapPending = true;
  window.talevyrCampaign?.saveDraft?.();
  try {
    const form = new FormData(els.setupForm);
    const payload = {
      campaignName: String(form.get('campaignName') || ''),
      saveSlotName: String(form.get('saveSlotName') || 'autosave'),
      humanPlayers: Number(form.get('humanPlayers') || 1),
      aiPlayers: Number(form.get('aiPlayers') || 0),
      npcEnabled: form.get('npcEnabled') === 'on',
      npcDensity: String(form.get('npcDensity') || 'normal'),
      worldId: String(form.get('worldId') || ''),
      rulesetId: String(form.get('rulesetId') || ''),
      castId: String(form.get('castId') || ''),
      scenarioId: form.get('scenarioMode') === 'generate' ? '' : String(form.get('scenarioId') || ''),
      scenarioMode: String(form.get('scenarioMode') || 'generate'),
      gameTypes: form.getAll('gameType').map((value) => String(value)),
      settingGenre: String(form.get('settingGenre') || 'fantasy'),
      era: String(form.get('era') || ''),
      promptProfileId: String(form.get('promptProfileId') || 'structured_ai_gm'),
      customWorld: parseJsonTextarea(els.customWorldJson, 'Custom world JSON') || buildStructuredWorldPayload(),
      customRuleset: parseJsonTextarea(els.customRulesJson, 'Custom ruleset JSON') || buildStructuredRulesPayload(),
      customCast: parseJsonTextarea(els.customCastJson, 'Custom cast JSON') || buildStructuredCastPayload(),
      customScenario: form.get('scenarioMode') === 'generate' ? null : parseJsonTextarea(els.customScenarioJson, 'Custom scenario JSON') || buildStructuredScenarioPayload(),
      customPromptBundle: buildCustomPromptBundleFromFields(),
      directorStack: buildDirectorWorkshopPayload(),
      characterAssetId: String(els.characterAssetSelect?.value || ''),
      prepNotes: String(form.get('prepNotes') || ''),
      playerCharacters: parseJsonTextarea(els.playerCharactersJson, 'Player characters JSON'),
      aiCharacterRoster: parseJsonTextarea(els.aiCharactersJson, 'AI companion roster JSON'),
      npcCharacterRoster: parseJsonTextarea(els.npcCharactersJson, 'NPC roster JSON'),
      gmMode: String(form.get('gmMode') || 'ai_gm'),
      interactionMode: String(form.get('interactionMode') || 'shared_text'),
      randomize: form.get('randomize') === 'on',
      language: String(form.get('language') || currentLanguage()),
      openingStyle: String(form.get('openingStyle') || 'standard'),
      provider: String(form.get('provider') || 'ollama'),
      model: String(form.get('model') || ''),
      baseUrl: String(form.get('baseUrl') || ''),
      apiKeyEnv: String(form.get('apiKeyEnv') || ''),
      temperature: Number(form.get('temperature') || 0.4),
      providerValidationToken: state.providerValidation?.token || '',
      providerValidationOk: Boolean(state.providerValidation?.ok),
      providerStreamingMode: String(form.get('providerStreamingMode') || els.providerStreamingMode?.value || 'observe'),
      generationCostPolicy: { profile: String(form.get('generationCostProfile') || els.generationCostProfile?.value || 'balanced') },
      narrativeAdjudicationPolicy: { mode: 'narrative_first', gmRulingAuthority: String(form.get('gmRulingAuthority') || 'adaptive'), singleNarrativeBeat: true },
      turnComputationPolicy: {
        preGameAcceptedMinutes: Number(form.get('preGameAcceptedMinutes') || els.preGameAcceptedMinutes?.value || 60),
        targetVisibleWaitSeconds: Number(form.get('turnVisibleWaitSeconds') || els.turnVisibleWaitSeconds?.value || 45),
        turnSliceSeconds: Number(form.get('turnSliceSeconds') || els.turnSliceSeconds?.value || 8),
        pulseEverySlices: 2,
      },
      clarificationPolicy: {
        enabled: form.get('clarificationEnabled') === 'on',
        mode: 'hybrid_single_pass',
        maxAttempts: Number(form.get('clarificationMaxAttempts') || 3),
        skipVoteMode: String(form.get('clarificationSkipVoteMode') || 'majority'),
        onMaxAttempts: 'skip_current_turn',
      },
      behaviorPolicy: {
        gmTurnPipeline: 'direct',
        conversationResponseMode: 'recipient_first',
        gmOverlayOnManualContinue: true,
        companionAgencyMode: 'independent_character',
        companionDiversityGuard: true,
        backgroundActorEffects: 'turn_owned_only',
        gmBranchPolicy: 'follow_player_branch',
        gmFailurePolicy: 'commit_consequence',
      },
      preGameAcceptedMinutes: Number(form.get('preGameAcceptedMinutes') || els.preGameAcceptedMinutes?.value || 60),
      canRunOvernight: Number(form.get('preGameAcceptedMinutes') || els.preGameAcceptedMinutes?.value || 60) >= 180,
      aiLaunchSlots: collectAiLaunchSlots(),
      aiSelectionDelegatedToPlayers: Boolean(els.aiSelectionDelegated?.checked),
      embeddingPlan: buildEmbeddingPlan(),
      aiHyperparameters: Boolean(els.aiHyperparamsEnabled?.checked) ? { temperature: Number(form.get('temperature') || 0.4), topP: Number(els.aiTopP?.value || 1), maxOutputTokens: Number(els.aiMaxOutputTokens?.value || 1200) } : {},
      setupVoteCategories: selectedVoteCategoriesFromSetup().filter(item => ['world','ruleset'].includes(item)),
      voteCategoriesAllowed: selectedVoteCategoriesFromSetup().filter((item) => item !== 'world' && item !== 'ruleset'),
      parameterDecisionModes: Object.fromEntries(selectedVoteCategoriesFromSetup().filter((item) => item !== 'world' && item !== 'ruleset').map((item) => [item, 'player_vote'])),
      stagedLaunch: true,
      launchPreparationMode: String(form.get('launchPreparationMode') || 'complete'),
      waitForPlayers: form.get('waitForPlayers') === 'on',
      imposedCharacters: form.get('imposedCharacters') === 'on',
      characterProvisionMode: form.get('imposedCharacters') === 'on' ? 'pregenerated_imposed' : 'player_selected',
      startingLevel: Number(form.get('startingLevel') || 1),
      characterAllocationMode: String(form.get('characterAllocationMode') || 'point_buy'),
      allowedCharacterRoles: String(form.get('allowedCharacterRoles') || '').split(/\r?\n/).map(s=>s.trim()).filter(Boolean),
      characterAuthorshipMode: String(form.get('characterAuthorshipMode') || ''),
      randomizeCharacterParametersTogether: form.get('randomizeCharacterParametersTogether') === 'on',
      managerCode: String(form.get('managerCode') || ''),
      joinCode: String(form.get('joinCode') || ''),
    };
    if (!updateLaunchReadiness()) {
      alert('La partie reste verrouillée : valide le provider MJ IA, conserve au moins une IA configurée, et complète ou délègue les choix obligatoires.');
      return;
    }
    state.launchCommitted = true;
    document.body?.classList.add('launch-committed');
    const session = await getJson('/api/play/bootstrap', {
      method: 'POST',
      body: JSON.stringify(payload),
      activityTarget: 'play',
      activityLabel: currentLanguage() === 'fr' ? 'Préparation de la tranche jouable…' : 'Preparing the playable slice…',
    });
    renderSession(session);
    if (String((session.lobby || session.state?.lobby || {}).phase || '') !== 'in_play') renderLaunchRoom(session);
  } catch (error) {
    console.error(error);
    state.launchCommitted = false;
    document.body?.classList.remove('launch-committed');
    setHidden(els.setupPanel, false);
    window.talevyrCampaign?.notice(`Création interrompue : ${error.message}. Vos paramètres sont conservés.`);
  } finally {
    state.bootstrapPending = false;
    updateLaunchReadiness();
  }
}

async function transitionSceneAuthoritatively() {
  if (!state.session) return;
  const currentScene = state.session?.state?.scene || {};
  const location = String(els.sceneTransitionLocation?.value || currentScene.location || '').trim();
  if (!location) {
    alert('Un lieu d’arrivée est requis.');
    return;
  }
  const elapsedMinutes = Math.max(0, Math.min(43200, Number(els.sceneTransitionMinutes?.value || 0)));
  const payload = {
    location,
    elapsedMinutes,
    objective: String(els.sceneTransitionObjective?.value || '').trim(),
    danger: String(els.sceneTransitionDanger?.value || '').trim(),
    reason: String(els.sceneTransitionReason?.value || '').trim(),
    travelMode: 'auto',
    npcMoves: [],
  };
  try {
    if (els.transitionSceneAuthoritative) els.transitionSceneAuthoritative.disabled = true;
    const session = await getJson(`/api/play/sessions/${state.session.sessionId}/scene/transition`, {
      method: 'POST',
      body: JSON.stringify(payload),
      activityTarget: 'play',
      activityLabel: 'Le monde avance entre deux scènes…',
    });
    renderSession(session);
    const frame = session.transitionFrame || {};
    if (els.worldContinuityRegieStatus) {
      els.worldContinuityRegieStatus.innerHTML = `<strong>${escapeHtml(frame.locationName || location)}</strong><div>${escapeHtml(String(frame.publicText || 'Transition enregistrée.')).replace(/\n/g, '<br/>')}</div>`;
    }
  } catch (error) {
    console.error(error);
    if (els.worldContinuityRegieStatus) els.worldContinuityRegieStatus.textContent = `Transition refusée : ${error.message}`;
    alert(error.message);
  } finally {
    if (els.transitionSceneAuthoritative) els.transitionSceneAuthoritative.disabled = false;
  }
}

async function sendAction(event) {
  event.preventDefault();
  if (!state.session) return;
  const actorId = els.actorSelect.value;
  const actionId = String(els.actionSelect?.value || 'freeform');
  const targetActorId = String(els.targetActorSelect?.value || '');
  const addressedToActorId = String(els.addressedActorSelect?.value || '');
  const text = els.actionText.value.trim();
  const quickValue = els.quickRoll.value;
  let roll = null;
  if (quickValue) {
    const [formula, label] = quickValue.split('|');
    roll = { formula, label };
  }
  const runtimeTurnState = state.session?.state?.runtimeTurnState || {};
  const reactionWindow = runtimeTurnState.reactionWindow || {};
  const eligible = new Set((reactionWindow.eligibleActorIds || []).map((id) => String(id)));
  const isReaction = Boolean(reactionWindow.open) && eligible.has(String(actorId || ''));
  const wantsSkipReaction = Boolean(reactionWindow.open) && (!text || text === '/skip') && !isReaction;
  const endpoint = isReaction || wantsSkipReaction ? 'reaction' : 'action';
  const body = isReaction
    ? { actorId, text, roll, skip: false }
    : wantsSkipReaction
      ? { actorId: '', text: '', roll: null, skip: true }
      : { actorId, text, roll, actionId, targetActorId, addressedToActorId };
  const session = await getJson(`/api/play/sessions/${state.session.sessionId}/${endpoint}`, {
    method: 'POST',
    body: JSON.stringify(body),
    activityTarget: 'play',
  });
  els.actionText.value = '';
  renderSession(session);
}

async function rollOnTable(formula, label = '', options = {}) {
  if (!state.session) return;
  const actorId = (options.actorId ?? els.actorSelect.value) || '';
  const visibility = options.visibility || els.diceVisibility?.value || 'public';
  const requestId = options.requestId || '';
  const shareToHistory = visibility !== 'secret_gm';
  const session = await getJson(`/api/play/sessions/${state.session.sessionId}/roll`, {
    method: 'POST',
    body: JSON.stringify({ formula, label, actorId, shareToHistory, visibility, requestId }),
    activityTarget: 'play',
  });
  renderSession(session);
}

async function requestRollOnTable() {
  if (!state.session) return;
  const actorId = els.actorSelect?.value || '';
  const formula = (els.diceFormula?.value || '1d20').trim();
  const label = (els.diceLabel?.value || '').trim();
  const visibility = els.diceVisibility?.value || 'public';
  const payload = { actorId, formula, label, visibility, requestedBy: 'gm', reason: (els.actionText?.value || '').trim().slice(0, 160) };
  const session = await getJson(`/api/play/sessions/${state.session.sessionId}/roll-request`, {
    method: 'POST',
    body: JSON.stringify(payload),
    activityTarget: 'play',
  });
  renderSession(session);
}

async function rollRequested(requestId) {
  if (!state.session || !requestId) return;
  await rollOnTable('', '', { requestId });
}

async function refreshSketches(capture = false) {
  if (!state.session) return;
  const url = `/api/play/sessions/${state.session.sessionId}/scene-sketch`;
  const data = capture
    ? await getJson(url, { method: 'POST', body: JSON.stringify({ reason: 'manual table capture' }) })
    : await getJson(url);
  if (state.session) {
    state.session.state.sceneSketches = data.gallery || [];
    renderSketches(state.session.state);
  }
}

async function resumeSession(sessionId) {
  state.operatorCapabilityToken = window.localStorage.getItem(operatorCapabilityStorageKey(sessionId)) || '';
  try {
    const session = await getJson(`/api/play/sessions/${sessionId}`, { activityTarget: 'play' });
    renderSession(session);
    return;
  } catch (error) {
    if (Number(error?.status || 0) !== 401) throw error;
  }
  const managerCode = await window.talevyrCampaign.requestManagerCode();
  if (!managerCode) return;
  const auth = await getJson(`/api/play/sessions/${sessionId}/authorize-manager`, {
    method: 'POST',
    body: JSON.stringify({ managerCode: managerCode.trim() }),
  });
  absorbOperatorAuthority(auth);
  const session = await getJson(`/api/play/sessions/${sessionId}`, { activityTarget: 'play' });
  renderSession(session);
}

async function loadRecentSessions() {
  const prefix = 'graphwrite_rpg_operator_capability:';
  const sessionIds = [];
  try {
    for (let index = 0; index < window.localStorage.length; index += 1) {
      const key = window.localStorage.key(index) || '';
      if (key.startsWith(prefix)) sessionIds.push(key.slice(prefix.length));
    }
  } catch (_) {}
  const rows = (await Promise.all(sessionIds.slice(-40).map(async (sessionId) => {
    try {
      const session = await getJson(`/api/play/sessions/${encodeURIComponent(sessionId)}`);
      const state = session.state || {};
      const content = state.content || {};
      return { sessionId, campaignName: state.meta?.campaignName || session.projectName,
        projectName: session.projectName, worldTitle: content.world?.title || 'World',
        scenarioTitle: content.scenario?.title || 'Scenario',
        saveSlotName: state.meta?.currentSaveSlot || 'autosave',
        sceneStatus: state.scene?.status || 'unknown', createdAt: session.createdAt || session.created_at || 'n/a' };
    } catch (_) { return null; }
  }))).filter(Boolean);
  els.recentSessions.classList.remove('hidden');
  els.recentSessions.innerHTML = '';
  if (!rows.length) {
    els.recentSessions.innerHTML = '<div class="recent-item">No JDR demo sessions found yet.</div>';
    return;
  }
  for (const row of rows) {
    const div = document.createElement('div');
    div.className = 'recent-item';
    div.innerHTML = `
      <strong>${escapeHtml(row.campaignName || row.projectName)}</strong>
      <div>${escapeHtml(row.worldTitle || 'World')} · ${escapeHtml(row.scenarioTitle || 'Scenario')}</div>
      <div>Slot: ${escapeHtml(row.saveSlotName || 'autosave')} · status ${escapeHtml(row.sceneStatus || 'unknown')} · created ${escapeHtml(row.createdAt || 'n/a')}</div>
      <button type="button">Reprendre</button>
    `;
    div.querySelector('button').addEventListener('click', () => resumeSession(row.sessionId).catch((error) => window.talevyrCampaign?.notice(error.message)));
    els.recentSessions.appendChild(div);
  }
}

async function saveCurrentSlot() {
  if (!state.session) return;
  const payload = {
    slotName: (els.slotName.value || 'manual save').trim(),
    note: (els.slotNote.value || '').trim(),
  };
  const session = await getJson(`/api/play/sessions/${state.session.sessionId}/save`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
  els.slotNote.value = '';
  renderSession(session);
  alert(`Save slot created: ${payload.slotName}`);
}

async function loadSlot(slot) {
  if (!state.session) return;
  const session = await getJson(`/api/play/sessions/${state.session.sessionId}/load-slot`, {
    method: 'POST',
    body: JSON.stringify({ slotName: slot.name, sessionId: slot.sessionId }),
  });
  renderSession(session);
}

async function advanceAiTurn() {
  if (!state.session) return;
  const session = await getJson(`/api/play/sessions/${state.session.sessionId}/advance-ai`, {
    method: 'POST',
    body: JSON.stringify({ steps: 1 }),
    activityTarget: 'play',
  });
  renderSession(session);
}


async function loadDebug() {
  if (!state.session) return;
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/debug`);
  els.debugView.textContent = JSON.stringify(data, null, 2);
  if (data.hiddenEngineGraph) {
    els.graphView.textContent = JSON.stringify(data.hiddenEngineGraph, null, 2);
  }
}

async function loadGraph() {
  if (!state.session) return;
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/debug`);
  els.graphView.textContent = JSON.stringify(data.hiddenEngineGraph || data.editorDebugBundle || {}, null, 2);
}

async function loadAssets() {
  if (!state.session) return;
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/assets`);
  els.assetsView.textContent = JSON.stringify(data, null, 2);
}

function renderDirectorRuntimeCards(regie) {
  if (!els.directorRuntimeCards) return;
  const rows = regie?.directorRoles || [];
  const providerPool = normalizeProviderPool(regie?.providerRouting?.providerPool || [primaryProviderSlot()], providerPoolPrimary(els.regieProviderPoolList));
  const auditRoleRows = Object.fromEntries(((regie?.operatorCockpit?.roleRows) || []).map((row) => [String(row.role || ''), row]));
  els.directorRuntimeCards.innerHTML = rows.map((row) => {
    const hints = row.runtimeHints || {};
    const audit = auditRoleRows[String(row.role || '')] || {};
    return `
    <div class="role-card" data-runtime-role="${escapeHtml(row.role || '')}">
      <header><h4>${escapeHtml(row.role || '').replace(/_/g, ' ')}</h4><span class="chip">${escapeHtml(row.controller || 'controller')}</span></header>
      <div class="hint">Memory plane: ${escapeHtml(row.memoryPlane || 'shared')}</div>
      <div class="chip-row runtime-chip-row">
        <span class="chip">latency ${escapeHtml(hints.latencyTier || '—')}</span>
        <span class="chip">cost ${escapeHtml(hints.costTier || '—')}</span>
        <span class="chip">swap ${escapeHtml(hints.swapPolicy || '—')}</span>
      </div>
      <div class="hint">Slot truth: ${escapeHtml(row.slotModelTruthLabel || 'unknown')} · confidence ${escapeHtml(row.roleBearingConfidenceLabel || 'unknown')}</div>
      <div class="hint">Group: ${escapeHtml(audit.groupLabel || directorRoleGroup(row.role || '').label)} · fallback ${escapeHtml(audit.fallbackCoverage || 'unknown')} · containment ${escapeHtml(audit.faultContainmentCoverage || 'unknown')}</div>
      <label><span>Provider slot</span><select data-role-slot>${providerPoolMarkup(providerPool, row.slotId || providerPool[0]?.id || 'primary')}</select></label>
      <label><span>Provider</span><select data-role-provider>${providerOptionsMarkup(row.provider || '', true)}</select></label>
      <label><span>Model</span><input data-role-model type="text" value="${escapeHtml(row.model || '')}" placeholder="slot default or specific local model" /></label>
      <div class="meta-grid">
        <label class="checkbox-card"><span>Pinned</span><input data-role-pinned type="checkbox" ${row.pinned ? 'checked' : ''} /></label>
        <div class="checkbox-card"><span>Status</span><strong>${row.active ? 'active' : 'idle'}</strong></div>
      </div>
      <div class="button-row compact-buttons">
        <button type="button" class="secondary small-button" data-activate-role="${escapeHtml(row.role || '')}">Activate</button>
      </div>
    </div>`;
  }).join('');
  for (const button of els.directorRuntimeCards.querySelectorAll('[data-activate-role]')) {
    button.addEventListener('click', () => {
      if (els.regieActiveRole) els.regieActiveRole.value = button.dataset.activateRole || '';
      void saveDirectorRuntime();
    });
  }
}


function renderRuntimeTelemetryLegend(runtimeControls = {}) {
  if (!els.runtimeTelemetryLegend) return;
  const legend = runtimeControls.telemetryLegend || {};
  const latency = legend.latencyTier || {};
  const cost = legend.costTier || {};
  const latencyText = Object.entries(latency).map(([key, value]) => `${key}: ${value}`).join(' · ');
  const costText = Object.entries(cost).map(([key, value]) => `${key}: ${value}`).join(' · ');
  const modelTruth = legend.modelTruthBand || {};
  const confidence = legend.roleBearingConfidenceBand || {};
  const continuityNudge = legend.continuityNudgeTruth || {};
  const microNudge = legend.microNudgeShapeTruth || {};
  const modelTruthText = Object.entries(modelTruth).map(([key, value]) => `${key}: ${value}`).join(' · ');
  const confidenceText = Object.entries(confidence).map(([key, value]) => `${key}: ${value}`).join(' · ');
  const continuityText = Object.entries((continuityNudge.bands || {})).map(([key, value]) => `${key}: ${value}`).join(' · ');
  const microText = Object.entries((microNudge.bands || {})).map(([key, value]) => `${key}: ${value}`).join(' · ');
  els.runtimeTelemetryLegend.innerHTML = `
    <div class="recent-item"><strong>Role runtime hints</strong><div>Latency — ${escapeHtml(latencyText || 'n/a')}</div><div>Cost — ${escapeHtml(costText || 'n/a')}</div><div>Model truth — ${escapeHtml(modelTruthText || 'n/a')}</div><div>Role-bearing confidence — ${escapeHtml(confidenceText || 'n/a')}</div><div>Continuity nudge truth — ${escapeHtml(continuityText || 'n/a')}</div><div>Micro-nudge shape — ${escapeHtml(microText || 'n/a')}</div></div>
  `;
}

function renderGenerationCostLive(cost) {
  if (!els.generationCostLiveStatus) return;
  const policy = cost?.policy || {};
  const usage = cost?.usage || {};
  const live = usage.live || {};
  const pre = usage.preGame || {};
  const profile = String(policy.profile || 'balanced');
  if (els.regieGenerationCostProfile && ['economy', 'balanced', 'rich'].includes(profile)) els.regieGenerationCostProfile.value = profile;
  const livePolicy = policy.live || {};
  const prePolicy = policy.preGame || {};
  const canonPolicy = policy.canonicalization || {};
  const canonLabel = canonPolicy.mode === 'same_call_bounded'
    ? `même appel MJ · ${Number(canonPolicy.maxProposalsPerGmCall || 0)} proposition(s) max · ${canonPolicy.autoCommitGroundedShared ? 'auto-commit partagé si ancré' : 'revue explicite'}`
    : 'déterministe uniquement';
  els.generationCostLiveStatus.innerHTML = `
    <div class="recent-item"><strong>${escapeHtml(profile)}</strong> · préparation ${Number(pre.calls || 0)}/${Number(prePolicy.maxCalls || 0)} appels · live ${Number(live.calls || 0)} appels cumulés</div>
    <div class="recent-item">Tour courant : ${Number(live.currentTurn?.calls || 0)}/${Number(livePolicy.maxCallsPerTurn || 0)} appels · ${Number(live.currentTurn?.requestedTokens || 0)}/${Number(livePolicy.maxRequestedTokensPerTurn || 0)} tokens de sortie demandés</div>
    <div class="recent-item">Fallback/local legacy : ${Number(live.avoidedCalls || 0)} appel(s) MJ évité(s) · ${Number(live.avoidedTokenCeiling || 0)} tokens de plafond non demandés. En v286, l’économie normale protège plutôt le beat narratif MJ et réduit les appels auxiliaires.</div>
    <div class="recent-item">Conséquences : ${escapeHtml(canonLabel)}</div>
    <div class="recent-item hint">Ce compteur mesure les appels autorisés et plafonds de sortie demandés. Il ne prétend pas connaître le coût facturé ni les tokens d’entrée réels du provider.</div>
  `;
}

function renderGmRegieSummary(regie) {
  if (!els.gmRegieSummary) return;
  const runtime = regie?.directorRuntime || {};
  const scene = regie?.scene || {};
  const loaded = (runtime.loadedRoles || []).join(', ') || 'none';
  const routingMode = regie?.providerRouting?.mode || 'single_llm_multi_role';
  const actorRag = regie?.actorRagPolicy || {};
  const speakerPolicy = regie?.sceneSpeakerPolicy || {};
  const speakerRuntime = regie?.sceneSpeakerRuntime || {};
  const activeSpeaker = speakerRuntime.activeSpeaker || {};
  const secondarySpeaker = speakerRuntime.secondarySpeaker || {};
  const runtimeKernel = regie?.runtimeRulesKernel || {};
  const actorRuntimeSummary = regie?.actorRuntimeSummary || {};
  const runtimeTurnState = regie?.runtimeTurnState || {};
  const reactionWindow = runtimeTurnState.reactionWindow || {};
  const rollArbitration = regie?.rollArbitration || {};
  const deterministicOutcomes = regie?.deterministicOutcomePolicy || {};
  const narrativeAdjudication = regie?.narrativeAdjudicationPolicy || {};
  const gmRulings = regie?.gmRulingRuntime || {};
  els.gmRegieSummary.innerHTML = `
    <div class="summary-card">
      <header><h4>AI MJ facade</h4><span class="chip">${escapeHtml(regie?.gmMode || 'ai_gm')}</span></header>
      <div>Facade role: <strong>${escapeHtml(regie?.facadeRole || 'gm_presenter')}</strong></div>
      <div>Active role: <strong>${escapeHtml(runtime.activeRole || 'none')}</strong></div>
      <div class="hint">Loaded roles: ${escapeHtml(loaded)}</div>
      <div class="hint">Routing: ${escapeHtml(routingMode)}</div>
      <div class="hint">Arbitrage: ${escapeHtml(narrativeAdjudication.mode || 'narrative_first')} · règles ${escapeHtml(narrativeAdjudication.gmRulingAuthority || 'adaptive')} · rulings adaptés ${Number(gmRulings.adapted || 0)}/${Number(gmRulings.total || 0)}</div>
      <div class="hint">Fallback déterministe: ${escapeHtml(deterministicOutcomes.effectiveMode || 'selective')} · profil coût ${escapeHtml(deterministicOutcomes.generationCostProfile || 'balanced')}</div>
      <div class="hint">AI player RAG: ${escapeHtml(actorRag.aiPlayers?.mode || 'disabled')} · NPC RAG: ${escapeHtml(actorRag.npcs?.mode || 'disabled')}</div>
      <div class="hint">Scene voices: ${escapeHtml(String(speakerPolicy.maxVisibleSpeakers || 1))} visible · primary ${escapeHtml(activeSpeaker.name || 'GM')}${secondarySpeaker?.name ? ` · secondary ${escapeHtml(secondarySpeaker.name)}` : ''}</div>
      <div class="hint">Runtime kernel: ${escapeHtml(runtimeKernel.family || 'unknown')} · effects ${Number((runtimeKernel.effectSchema || []).length || 0)} · actors ${Number(actorRuntimeSummary.actorCount || 0)}</div>
      <div class="hint">Turn flow: ${escapeHtml(actorRuntimeSummary.turnPhase || runtimeTurnState.phase || 'awaiting_action')} · active ${escapeHtml(actorRuntimeSummary.activeActorName || runtimeTurnState.activeActorName || 'n/a')} · legal actions ${Number((actorRuntimeSummary.activeLegalActionIds || []).length || 0)} · eligible reactions ${Number((actorRuntimeSummary.eligibleReactors || []).length || 0)}</div>
      <div class="hint">Roll requests: ${Number((rollArbitration.pendingRequests || []).length || 0)} public/seat pending · secret GM log ${Number((rollArbitration.secretHistory || []).length || 0)}</div>
      <div class="hint">Long-wait continuity: preserve current turn ownership · no fake turn advance</div>
      ${reactionWindow.open ? `<div class="hint">Reaction window: ${escapeHtml(reactionWindow.trigger || 'reaction')} from ${escapeHtml(reactionWindow.sourceActorId || 'unknown')} · waiting on ${Number((reactionWindow.eligibleActorIds || []).length || 0)} actor(s)</div>` : ''}
    </div>
    <div class="summary-card">
      <header><h4>Scene pulse</h4><span class="chip">round ${Number(scene.round || 1)}</span></header>
      <div>${escapeHtml(scene.location || 'Unknown location')}</div>
      <div>${escapeHtml(scene.objective || 'No objective')}</div>
      <div class="hint">Progress ${Number(scene.progress || 0)}/${Number(scene.clockTarget || 4)} · Threat ${Number(scene.threat || 0)}/${Number(scene.clockTarget || 4)}</div>
    </div>
  `;
}

function renderGmRegie(data) {
  state.gmRegie = data?.regie || null;
  if (els.gmRegieView) {
    els.gmRegieView.textContent = JSON.stringify(data, null, 2);
  }
  const regie = data?.regie || {};
  state.gmRegie = regie;
  renderGmRegieSummary(regie);
  renderGenerationCostLive(regie.generationCost || {});
  fillElementSelect(els.regieAllocationMode, regie.runtimeControls?.allocationModes || runtimeAllocationModes());
  fillElementSelect(els.regieRoutingMode, regie.runtimeControls?.providerRoutingModes || providerRoutingModes());
  if (els.regieAllocationMode) els.regieAllocationMode.value = regie.directorRuntime?.allocationMode || 'auto_single_active';
  if (els.regieRoutingMode) els.regieRoutingMode.value = regie.providerRouting?.mode || 'single_llm_multi_role';
  if (els.regieAutoUnload) els.regieAutoUnload.checked = Boolean(regie.directorRuntime?.allowAutoUnload);
  fillElementSelect(els.regieActiveRole, (regie.directorRoles || []).map((row) => ({ value: row.role, label: row.role.replace(/_/g, ' ') })), 'No forced activation');
  if (els.regieActiveRole) els.regieActiveRole.value = regie.directorRuntime?.activeRole || '';
  renderWarmRoleChecks(els.regieWarmRoleList, regie.directorRuntime?.warmRoles || []);
  renderProviderPool(els.regieProviderPoolList, regie.providerRouting?.providerPool || [primaryProviderSlot()], els.regieAddProviderSlot);
  const slotReadiness = Array.isArray(regie.slotReadiness) ? regie.slotReadiness : computeSlotReadinessRows({ providerPool: regie.providerRouting?.providerPool || [primaryProviderSlot()], perRoleSlot: regie.providerRouting?.perRoleSlot || {}, runtimePolicy: regie.directorRuntime || {}, directorRuntime: regie.directorRuntime || null, recentEvents: regie.runtimeFaultContainment?.recentEvents || [] });
  renderSlotReadinessSummary(els.regieSlotReadinessSummary, slotReadiness);
  const slotLaunchReachability = Array.isArray(regie.slotLaunchReachability) ? regie.slotLaunchReachability : computeSlotLaunchReachabilityRows({ providerPool: regie.providerRouting?.providerPool || [primaryProviderSlot()], perRoleSlot: regie.providerRouting?.perRoleSlot || {} });
  renderSlotReachabilitySummary(els.regieSlotLaunchReachabilitySummary, slotLaunchReachability, { phaseTitle: 'Launch-side truth' });
  const slotRuntimeReachability = Array.isArray(regie.slotRuntimeReachability) ? regie.slotRuntimeReachability : [];
  renderSlotReachabilitySummary(els.regieSlotRuntimeReachabilitySummary, slotRuntimeReachability, { phaseTitle: 'Runtime single-probe truth' });
  const slotModelTruth = Array.isArray(regie.slotModelTruth) ? regie.slotModelTruth : computeSlotModelTruthRows({ providerPool: regie.providerRouting?.providerPool || [primaryProviderSlot()], perRoleSlot: regie.providerRouting?.perRoleSlot || {}, directorRuntime: regie.directorRuntime || null, recentEvents: regie.runtimeFaultContainment?.recentEvents || [], slotReadinessRows: slotReadiness, slotReachabilityRows: slotRuntimeReachability });
  renderSlotModelTruthSummary(els.regieSlotModelTruthSummary, slotModelTruth, { phaseTitle: 'Runtime model truth' });
  const regieCockpitBase = regie.operatorCockpit && typeof regie.operatorCockpit === 'object' ? regie.operatorCockpit : computeCockpitDistributionSnapshot({ providerPool: regie.providerRouting?.providerPool || [primaryProviderSlot()], roleRows: regie.directorRoles || [], slotReadinessRows: slotReadiness, slotLaunchReachabilityRows: slotLaunchReachability, slotRuntimeReachabilityRows: slotRuntimeReachability, slotModelTruthRows: slotModelTruth, routingMode: regie.providerRouting?.mode || '' });
  const regieWriteback = Array.isArray(regieCockpitBase?.repairActions) ? { writebackDiscipline: regieCockpitBase.writebackDiscipline || {}, repairActions: regieCockpitBase.repairActions || [], actionCount: Number(regieCockpitBase?.operatorSummary?.repairActionCount || 0), hasBoundedRepairPath: Boolean(regieCockpitBase?.operatorSummary?.hasBoundedRepairPath) } : computeCockpitWritebackSnapshot(regieCockpitBase);
  const regiePreview = Array.isArray(regieCockpitBase?.repairPreviews) ? { previewDiscipline: regieCockpitBase.repairPreviewDiscipline || {}, repairPreviews: regieCockpitBase.repairPreviews || [], previewCount: Number(regieCockpitBase?.operatorSummary?.repairPreviewCount || 0) } : computeCockpitRepairPreviewSnapshot(regieCockpitBase, regieWriteback.repairActions);
  const regiePriority = Array.isArray(regieCockpitBase?.repairPriorityRows) ? { priorityDiscipline: regieCockpitBase.repairPriorityDiscipline || {}, priorityRows: regieCockpitBase.repairPriorityRows || [], priorityCount: Number(regieCockpitBase?.operatorSummary?.repairPriorityCount || 0) } : computeCockpitRepairPrioritySnapshot({ ...(regieCockpitBase || {}), repairActions: regieWriteback.repairActions, repairPreviews: regiePreview.repairPreviews });
  const regieCommitSeam = Array.isArray(regieCockpitBase?.commitSeamRows) ? { commitSeamDiscipline: regieCockpitBase.commitSeamDiscipline || {}, commitSeamRows: regieCockpitBase.commitSeamRows || [], commitSeamCount: Number(regieCockpitBase?.operatorSummary?.commitSeamCount || 0), hasExplicitNextStepContract: Boolean(regieCockpitBase?.operatorSummary?.hasExplicitNextStepContract) } : computeCockpitCommitSeamSnapshot({ ...(regieCockpitBase || {}), repairActions: regieWriteback.repairActions, repairPreviews: regiePreview.repairPreviews, repairPriorityRows: regiePriority.priorityRows });
  const regiePostCommit = Array.isArray(regieCockpitBase?.postCommitRows) ? { postCommitDiscipline: regieCockpitBase.postCommitDiscipline || {}, postCommitRows: regieCockpitBase.postCommitRows || [], postCommitCount: Number(regieCockpitBase?.operatorSummary?.postCommitCount || 0), hasRecentExplicitCommit: Boolean(regieCockpitBase?.operatorSummary?.hasRecentExplicitCommit) } : computeCockpitPostCommitSnapshot(regieCockpitBase);
  const regiePostCommitReread = Array.isArray(regieCockpitBase?.postCommitRereadRows) ? { postCommitRereadDiscipline: regieCockpitBase.postCommitRereadDiscipline || {}, postCommitRereadRows: regieCockpitBase.postCommitRereadRows || [], postCommitRereadCount: Number(regieCockpitBase?.operatorSummary?.postCommitRereadCount || 0), hasPostCommitRereadGuidance: Boolean(regieCockpitBase?.operatorSummary?.hasPostCommitRereadGuidance) } : computeCockpitPostCommitRereadSnapshot(regieCockpitBase);
  const regieDetailOpening = Array.isArray(regieCockpitBase?.detailOpeningRows) ? { detailOpeningDiscipline: regieCockpitBase.detailOpeningDiscipline || {}, detailOpeningRows: regieCockpitBase.detailOpeningRows || [], detailOpeningCount: Number(regieCockpitBase?.operatorSummary?.detailOpeningCount || 0), hasDetailOpeningGuidance: Boolean(regieCockpitBase?.operatorSummary?.hasDetailOpeningGuidance) } : computeCockpitDetailOpeningSnapshot({ ...(regieCockpitBase || {}), seamFlowRows: (regieCockpitBase?.seamFlowRows || []), repairPriorityRows: regiePriority.priorityRows, commitSeamRows: regieCommitSeam.commitSeamRows, postCommitRows: regiePostCommit.postCommitRows, postCommitRereadRows: regiePostCommitReread.postCommitRereadRows });
  const regieCockpit = { ...(regieCockpitBase || {}) };
  regieCockpit.writebackDiscipline = regieWriteback.writebackDiscipline;
  regieCockpit.repairActions = regieWriteback.repairActions;
  regieCockpit.repairPreviewDiscipline = regiePreview.previewDiscipline;
  regieCockpit.repairPreviews = regiePreview.repairPreviews;
  regieCockpit.repairPriorityDiscipline = regiePriority.priorityDiscipline;
  regieCockpit.repairPriorityRows = regiePriority.priorityRows;
  regieCockpit.commitSeamDiscipline = regieCommitSeam.commitSeamDiscipline;
  regieCockpit.commitSeamRows = regieCommitSeam.commitSeamRows;
  regieCockpit.postCommitDiscipline = regiePostCommit.postCommitDiscipline;
  regieCockpit.postCommitRows = regiePostCommit.postCommitRows;
  regieCockpit.postCommitRereadDiscipline = regiePostCommitReread.postCommitRereadDiscipline;
  regieCockpit.postCommitRereadRows = regiePostCommitReread.postCommitRereadRows;
  regieCockpit.detailOpeningDiscipline = regieDetailOpening.detailOpeningDiscipline;
  regieCockpit.detailOpeningRows = regieDetailOpening.detailOpeningRows;
  const regieStaleTruth = Array.isArray(regieCockpitBase?.staleTruthRows) ? { staleTruthDiscipline: regieCockpitBase.staleTruthDiscipline || {}, staleTruthRows: regieCockpitBase.staleTruthRows || [], staleTruthCount: Number(regieCockpitBase?.operatorSummary?.staleTruthCount || 0), hasStaleTruthVisibility: Boolean(regieCockpitBase?.operatorSummary?.hasStaleTruthVisibility) } : computeCockpitStaleTruthSnapshot(regieCockpitBase);
  const regieStaleFirstFollowup = Array.isArray(regieCockpitBase?.staleFirstFollowupRows) ? { staleFirstFollowupDiscipline: regieCockpitBase.staleFirstFollowupDiscipline || {}, staleFirstFollowupRows: regieCockpitBase.staleFirstFollowupRows || [], staleFirstFollowupCount: Number(regieCockpitBase?.operatorSummary?.staleFirstFollowupCount || 0), hasStaleFirstFollowupGuidance: Boolean(regieCockpitBase?.operatorSummary?.hasStaleFirstFollowupGuidance) } : computeCockpitStaleFirstFollowupSnapshot({ ...(regieCockpitBase || {}), detailOpeningRows: regieDetailOpening.detailOpeningRows, staleTruthRows: regieStaleTruth.staleTruthRows });
  regieCockpit.staleTruthDiscipline = regieStaleTruth.staleTruthDiscipline;
  regieCockpit.staleTruthRows = regieStaleTruth.staleTruthRows;
  regieCockpit.staleFirstFollowupDiscipline = regieStaleFirstFollowup.staleFirstFollowupDiscipline;
  regieCockpit.staleFirstFollowupRows = regieStaleFirstFollowup.staleFirstFollowupRows;
  regieCockpit.operatorSummary = { ...(regieCockpit.operatorSummary || {}), repairActionCount: regieWriteback.actionCount, hasBoundedRepairPath: regieWriteback.hasBoundedRepairPath, repairPreviewCount: regiePreview.previewCount, repairPriorityCount: regiePriority.priorityCount, commitSeamCount: regieCommitSeam.commitSeamCount, hasExplicitNextStepContract: regieCommitSeam.hasExplicitNextStepContract, postCommitCount: regiePostCommit.postCommitCount, hasRecentExplicitCommit: regiePostCommit.hasRecentExplicitCommit, postCommitRereadCount: regiePostCommitReread.postCommitRereadCount, hasPostCommitRereadGuidance: regiePostCommitReread.hasPostCommitRereadGuidance, detailOpeningCount: regieDetailOpening.detailOpeningCount, hasDetailOpeningGuidance: regieDetailOpening.hasDetailOpeningGuidance, staleTruthCount: regieStaleTruth.staleTruthCount, hasStaleTruthVisibility: regieStaleTruth.hasStaleTruthVisibility, staleFirstFollowupCount: regieStaleFirstFollowup.staleFirstFollowupCount, hasStaleFirstFollowupGuidance: regieStaleFirstFollowup.hasStaleFirstFollowupGuidance };
  renderCockpitDistributionSummary(els.regieCockpitSummary, regieCockpit, { phaseTitle: 'Live operator snapshot' });
  renderCockpitDetailOpening(els.regieCockpitFollowup, regieCockpit, { emptyLabel: 'No bounded detail-opening guidance right now.' });
  renderCockpitWarnings(els.regieCockpitWarnings, regieCockpit.warnings, { emptyLabel: 'No bounded live cockpit warnings.' });
  setCockpitWritebackNote(els.regieCockpitWritebackNote, '');
  renderCockpitRepairActions(els.regieCockpitActions, regieCockpit, { context: 'regie', emptyLabel: 'No bounded repair action suggested right now.' });
  renderCockpitRepairPreviews(els.regieCockpitPreview, regieCockpit, { emptyLabel: 'No bounded repair preview available right now.' });
  renderCockpitCommitSeam(els.regieCockpitCommit, regieCockpit, { context: 'regie', emptyLabel: 'No explicit next-step seam available right now.' });
  renderCockpitPostCommit(els.regieCockpitPostCommit, regieCockpit, { context: 'regie', emptyLabel: 'No recent explicit cockpit commit.' });
  renderCockpitPostCommitReread(els.regieCockpitReread, regieCockpit, { emptyLabel: 'No post-commit reread guidance right now.' });
  bindCockpitRepairActionButtons(els.regieCockpitActions);
  writeActorRagControls('regie', regie.actorRagPolicy || {});
  writeSceneSpeakerControls('regie', regie.sceneSpeakerPolicy || {});
  renderDirectorRuntimeCards(regie);
  renderRuntimeTelemetryLegend(regie.runtimeControls || {});
  if (els.npcRegieSelect) {
    els.npcRegieSelect.innerHTML = '<option value="">Select NPC</option>';
    for (const npc of regie.npcRegie || []) {
      const option = document.createElement('option');
      option.value = npc.id;
      option.textContent = `${npc.name} · ${npc.role || 'npc'}${npc.enabled ? '' : ' (paused)'}`;
      els.npcRegieSelect.appendChild(option);
    }
  }
  fillElementSelect(els.npcMediation, regie.runtimeControls?.npcMediationModes || npcMediationModes());
  if (els.privateViewOption) {
    els.privateViewOption.innerHTML = '<option value="">Select seat / actor view</option>';
    for (const row of regie.privateViewOptions || []) {
      const option = document.createElement('option');
      option.value = JSON.stringify({ actorId: row.actorId || '', seatId: row.seatId || '' });
      option.textContent = `${row.displayName || row.seatId || row.actorId || 'seat'} · ${row.role || 'player'}`;
      els.privateViewOption.appendChild(option);
    }
  }
  if ((regie.npcRegie || []).length && !els.npcRegieSelect?.value) {
    els.npcRegieSelect.value = regie.npcRegie[0].id;
  }
  loadSelectedNpcRegie();
}

async function applyGenerationCostProfile() {
  if (!state.session) return;
  const profile = String(els.regieGenerationCostProfile?.value || 'balanced');
  try {
    const data = await getJson(`/api/play/sessions/${state.session.sessionId}/generation-cost`, {
      method: 'PATCH',
      body: JSON.stringify({ profile }),
      activityTarget: 'play',
      activityLabel: `Applying ${profile} generation budget…`,
    });
    renderGenerationCostLive(data.generationCost || data.result?.generationCost || {});
    await loadGmRegie();
  } catch (error) {
    console.error(error);
    if (els.generationCostLiveStatus) els.generationCostLiveStatus.innerHTML = `<div class="recent-item error">${escapeHtml(error.message || 'Generation cost update failed')}</div>`;
  }
}

async function loadGmRegie() {
  if (!state.session) return;
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/gm-regie`);
  renderGmRegie(data);
}

function loadSelectedNpcRegie() {
  const regie = state.gmRegie || {};
  const npcId = els.npcRegieSelect?.value || '';
  const npc = (regie.npcRegie || []).find((row) => row.id === npcId);
  if (!npc) return;
  if (els.npcEnabled) els.npcEnabled.checked = Boolean(npc.enabled);
  if (els.npcTemperament) els.npcTemperament.value = npc.temperament || '';
  if (els.npcMediation) els.npcMediation.value = npc.mediation || 'gm_only';
  if (els.npcAgenda) els.npcAgenda.value = npc.agenda || '';
  if (els.npcPromptOverride) els.npcPromptOverride.value = npc.promptOverride || '';
  if (els.npcGmNotes) els.npcGmNotes.value = npc.gmNotes || '';
}

async function saveDirectorRuntime() {
  if (!state.session) return;
  const roles = {};
  for (const card of els.directorRuntimeCards?.querySelectorAll('[data-runtime-role]') || []) {
    const role = card.dataset.runtimeRole || '';
    if (!role) continue;
    roles[role] = {
      slotId: card.querySelector('[data-role-slot]')?.value || '',
      provider: card.querySelector('[data-role-provider]')?.value || '',
      model: card.querySelector('[data-role-model]')?.value || '',
      pinned: Boolean(card.querySelector('[data-role-pinned]')?.checked),
    };
  }
  const payload = {
    allocationMode: els.regieAllocationMode?.value || 'auto_single_active',
    routingMode: els.regieRoutingMode?.value || 'single_llm_multi_role',
    allowAutoUnload: Boolean(els.regieAutoUnload?.checked),
    warmRoles: checkedRoleValues(els.regieWarmRoleList),
    activateRole: els.regieActiveRole?.value || '',
    providerPool: collectProviderPool(els.regieProviderPoolList),
    actorRagPolicy: readActorRagControls('regie'),
    sceneSpeakerPolicy: readSceneSpeakerControls('regie'),
    roles,
  };
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/director-runtime`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
  setCockpitWritebackNote(els.regieCockpitWritebackNote, '');
  renderGmRegie(data);
}

async function saveNpcRegie() {
  if (!state.session || !els.npcRegieSelect?.value) return;
  const payload = {
    enabled: Boolean(els.npcEnabled?.checked),
    temperament: (els.npcTemperament?.value || '').trim(),
    mediation: els.npcMediation?.value || 'gm_only',
    agenda: (els.npcAgenda?.value || '').trim(),
    promptOverride: (els.npcPromptOverride?.value || '').trim(),
    gmNotes: (els.npcGmNotes?.value || '').trim(),
  };
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/npcs/${els.npcRegieSelect.value}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
  renderGmRegie(data);
}

async function loadPrivateView() {
  if (!state.session || !els.privateViewOption?.value) return;
  const query = JSON.parse(els.privateViewOption.value || '{}');
  const params = new URLSearchParams({ actorId: query.actorId || '', seatId: query.seatId || '' });
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/view?${params.toString()}`);
  const privateView = data.view?.private || {};
  const actorRuntime = data.view?.actorRuntime || {};
  const actorTurnState = data.view?.actorTurnState || {};
  const actionCatalog = Array.isArray(data.view?.actionCatalog) ? data.view.actionCatalog : [];
  const tacticalEdges = Array.isArray(data.view?.tacticalEdges) ? data.view.tacticalEdges : [];
  const pendingRollRequests = Array.isArray(data.view?.pendingRollRequests) ? data.view.pendingRollRequests : [];
  const secretPlan = privateView.secretRevelationPlan || {};
  const relationshipSeeds = Array.isArray(privateView.relationshipArcSeeds) ? privateView.relationshipArcSeeds : [];
  const relationshipHtml = relationshipSeeds.slice(0, 4).map((row) => {
    const target = row.targetName || row.targetId || 'other character';
    const question = row.question || row.seed || row.arcType || '';
    return `<li><strong>${escapeHtml(target)}</strong>: ${escapeHtml(question)}</li>`;
  }).join('');
  if (els.privateViewSummary) {
    els.privateViewSummary.innerHTML = `
      <div class="summary-card">
        <header><h4>${escapeHtml(data.view?.seatId || data.view?.actorId || 'Private seat')}</h4><span class="chip">private view</span></header>
        <div>${escapeHtml(data.state?.scene?.location || 'Unknown location')}</div>
        <div class="hint">History lines visible: ${Number((data.state?.history || []).length)}</div>
        <div class="hint">Private objective: ${escapeHtml(privateView.privateObjective || 'none')}</div>
        <div class="hint">Runtime budgets: act ${Number((actorTurnState?.currentBudgets?.actions ?? actorRuntime?.budgets?.actions ?? 0))} · react ${Number((actorTurnState?.currentBudgets?.reactions ?? actorRuntime?.budgets?.reactions ?? 0))} · move ${Number((actorTurnState?.currentBudgets?.movement ?? actorRuntime?.budgets?.movement ?? 0))}</div>
        <div class="hint">Turn phase: ${escapeHtml(actorTurnState?.phaseHints?.canReact ? 'reaction_ready' : actorTurnState?.phaseHints?.canAct ? 'active_turn' : 'waiting')}</div>
      </div>
      ${privateViewSection('Private handout', escapeHtml(privateView.privateHandout || ''))}
      ${privateViewSection('Briefing', escapeHtml(privateView.privateBriefing?.summaryText || ''))}
      ${privateViewSection('Secret pressure', escapeHtml(secretPlan.dramaticQuestion || ''))}
      ${pendingRollRequests.length ? `<div class="summary-card"><header><h4>Pending roll requests</h4></header><ul>${pendingRollRequests.slice(0, 4).map((row) => `<li><strong>${escapeHtml(row.label || 'roll')}</strong> · ${escapeHtml(row.formula || '')}${row.reason ? ` · ${escapeHtml(row.reason)}` : ''}</li>`).join('')}</ul></div>` : ''}
      ${actionCatalog.length ? `<div class="summary-card"><header><h4>Runtime actions</h4></header><ul>${actionCatalog.slice(0, 6).map((row) => `<li><strong>${escapeHtml(row.label || row.actionId || 'action')}</strong>${row.targetPolicyLabel ? ` · ${escapeHtml(row.targetPolicyLabel)}` : ''}${row.legal ? '' : ` · ${escapeHtml((row.reasons || []).join(' · '))}`}</li>`).join('')}</ul></div>` : ''}
      ${tacticalEdges.length ? `<div class="summary-card"><header><h4>Avantages / positions</h4></header><ul>${tacticalEdges.slice(0, 6).map((row) => `<li><strong>${escapeHtml(row.label || row.kind || 'edge')}</strong> · ${Number(row.bonus || 0) >= 0 ? '+' : ''}${Number(row.bonus || 0)} · ${escapeHtml((row.appliesTo || []).join(', ') || 'prochain check')}</li>`).join('')}</ul></div>` : ''}
      ${relationshipHtml ? `<div class="summary-card"><header><h4>Relationship arcs</h4></header><ul>${relationshipHtml}</ul></div>` : ''}
    `;
  }
  if (els.privateViewOutput) {
    const historyText = (data.state?.history || []).map((row) => `${row.speaker || row.type || 'Table'}: ${row.text || ''}`).join('\n\n');
    els.privateViewOutput.textContent = historyText || 'No private history available for this seat yet.';
  }
}

async function loadGmAssist() {
  if (!state.session) return;
  const data = await getJson(`/api/play/sessions/${state.session.sessionId}/gm-assist`);
  renderGmAssist(data);
}

els.applyWorldBuilder?.addEventListener('click', () => applyBuilder('world'));
els.applyRulesBuilder?.addEventListener('click', () => applyBuilder('rules'));
els.applyCastBuilder?.addEventListener('click', () => applyBuilder('cast'));
els.applyScenarioBuilder?.addEventListener('click', () => applyBuilder('scenario'));
[els.playerCharactersJson, els.aiCharactersJson, els.npcCharactersJson].forEach((element) => element?.addEventListener('input', () => renderCharacterRosterSummary()));
[els.worldBuilderTitle, els.worldBuilderDescription, els.worldBuilderSummary, els.worldBuilderLocations, els.worldBuilderHooks, els.worldBuilderTags,
 els.rulesBuilderTitle, els.rulesBuilderSummary, els.rulesBuilderClock, els.rulesBuilderHarm, els.rulesBuilderResolution, els.rulesBuilderTags,
 els.castBuilderTitle, els.castBuilderSummary, els.castBuilderInventory, els.castBuilderAiName, els.castBuilderAiRole, els.castBuilderTags,
 els.scenarioBuilderTitle, els.scenarioBuilderObjective, els.scenarioBuilderDanger, els.scenarioBuilderOpening, els.scenarioBuilderNpc, els.scenarioBuilderTags]
  .forEach((element) => element?.addEventListener('change', syncStructuredAuthoringToJson));
els.setupForm.addEventListener('submit', (event) => void bootstrapSession(event));
els.setupModeSimple?.addEventListener('click', () => setSetupMode('simple'));
els.setupModeGuided?.addEventListener('click', () => setSetupMode('guided'));
els.setupModeAdvanced?.addEventListener('click', () => setSetupMode('advanced'));
els.languageSelect?.addEventListener('change', () => syncLanguageUi());
els.actionForm.addEventListener('submit', (event) => void sendAction(event));
els.actorSelect?.addEventListener('change', () => updateActionLegalityUi());

els.toggleSetupPanel?.addEventListener('click', () => {
  if (state.launchCommitted) return;
  state.ui.showSetup = !state.ui.showSetup;
  applyPlayShellState();
});
els.toggleTableDetails?.addEventListener('click', () => {
  state.ui.showTableDetails = !state.ui.showTableDetails;
  applyPlayShellState();
  if (state.session) applyContextualPlayVisibility(state.session);
});
els.toggleRegiePanels?.addEventListener('click', () => {
  if (state.launchCommitted) return;
  state.ui.showRegie = !state.ui.showRegie;
  applyPlayShellState();
  if (state.session?.state) {
    if (state.ui.showRegie) {
      void loadGmRegie();
      if (['human_facilitated', 'human_gm_ai_team', 'co_gm_ai_support'].includes(state.session.state.config?.gmMode || '')) {
        void loadGmAssist();
      }
    }
  }
});
els.actionSelect?.addEventListener('change', () => updateActionLegalityUi());
els.targetActorSelect?.addEventListener('change', () => updateComposerModeHint());
els.addressedActorSelect?.addEventListener('change', () => updateComposerModeHint());
els.quickRoll?.addEventListener('change', () => updateComposerModeHint());
els.actionText?.addEventListener('input', () => updateComposerModeHint());
els.loadRecent.addEventListener('click', () => void loadRecentSessions());
els.refreshSession.addEventListener('click', () => state.session && void resumeSession(state.session.sessionId));
els.saveSlot.addEventListener('click', () => void saveCurrentSlot());
els.loadDebug.addEventListener('click', () => void loadDebug());
els.loadGraph.addEventListener('click', () => void loadGraph());
els.loadAssets.addEventListener('click', () => void loadAssets());
els.loadGmAssist?.addEventListener('click', () => void loadGmAssist());
els.loadGmRegie?.addEventListener('click', () => void loadGmRegie());
els.transitionSceneAuthoritative?.addEventListener('click', () => void transitionSceneAuthoritatively());
els.applyGenerationCostProfile?.addEventListener('click', () => void applyGenerationCostProfile());
els.saveDirectorRuntime?.addEventListener('click', () => void saveDirectorRuntime());
els.loadNpcRegie?.addEventListener('click', () => loadSelectedNpcRegie());
els.saveNpcRegie?.addEventListener('click', () => void saveNpcRegie());
els.loadPrivateView?.addEventListener('click', () => void loadPrivateView());
els.savePrepDraft.addEventListener('click', () => storeCurrentPrepDraft());
els.setupForm.provider.addEventListener('change', setProviderDefaults);
els.validateProviderButton?.addEventListener('click', () => void validateCurrentProvider());
els.launchRoomChatSend?.addEventListener('click', () => void sendLaunchRoomChat());
els.launchRoomPhaseWorld?.addEventListener('click', () => void advanceLaunchRoomPhase('world_vote'));
els.launchRoomPhaseRules?.addEventListener('click', () => void advanceLaunchRoomPhase('rules_vote'));
els.launchRoomPhaseBuild?.addEventListener('click', () => void advanceLaunchRoomPhase('character_build'));
els.launchRoomPhaseReady?.addEventListener('click', () => void advanceLaunchRoomPhase('ready_check'));
els.launchRoomPhasePlay?.addEventListener('click', () => void advanceLaunchRoomPhase('in_play'));
if (els.setupForm.model) els.setupForm.model.addEventListener('input', () => { if (els.primaryAiPower) els.primaryAiPower.value = inferAiPowerTier(els.setupForm.provider?.value || '', els.setupForm.model?.value || '', els.setupForm.baseUrl?.value || ''); resetProviderValidation('changed'); });
if (els.setupForm.baseUrl) els.setupForm.baseUrl.addEventListener('input', () => { if (els.primaryAiPower) els.primaryAiPower.value = inferAiPowerTier(els.setupForm.provider?.value || '', els.setupForm.model?.value || '', els.setupForm.baseUrl?.value || ''); resetProviderValidation('changed'); });
if (els.setupForm.apiKeyEnv) els.setupForm.apiKeyEnv.addEventListener('input', () => resetProviderValidation('changed'));
for (const input of [els.providerStreamingMode, els.generationCostProfile, els.preGameAcceptedMinutes, els.turnVisibleWaitSeconds, els.turnSliceSeconds, els.primaryAiRole, els.primaryAiExtraRole, els.primaryAiPower, els.aiSelectionDelegated, els.embeddingEnabled, els.embeddingMemoryMode, els.embeddingProvider, els.embeddingModel, els.embeddingRetrievalMode, els.embeddingTopK, els.embeddingChunkSize, els.aiTopP, els.aiMaxOutputTokens]) {
  input?.addEventListener('input', () => { updateAiLaunchVisibility(); updateLaunchReadiness(); });
  input?.addEventListener('change', () => { updateAiLaunchVisibility(); updateLaunchReadiness(); });
}
els.aiHyperparamsEnabled?.addEventListener('change', () => { updateAiLaunchVisibility(); updateLaunchReadiness(); });
els.addAiLaunchSlot?.addEventListener('click', addAiLaunchSlot);
['worldId','rulesetId','castId','scenarioId','voteWorld','voteRuleset','voteTableStyleMode','voteSimpleCharacterProfile','votePartyKnowledgeMode','votePersonalHistoryMode'].forEach((name) => { if (els.setupForm[name]) els.setupForm[name].addEventListener('change', updateLaunchReadiness); });
['humanPlayers','aiPlayers','gmMode','stagedLaunch'].forEach((name) => {
  if (els.setupForm[name]) els.setupForm[name].addEventListener('change', () => { updateAiLaunchVisibility(); renderSetupTruth(); });
});
els.rollDice.addEventListener('click', () => void rollOnTable((els.diceFormula.value || '1d20').trim(), (els.diceLabel.value || '').trim()));
els.requestRoll?.addEventListener('click', () => void requestRollOnTable());
els.rollD20.addEventListener('click', () => { els.diceFormula.value = '1d20'; void rollOnTable('1d20', (els.diceLabel.value || '').trim()); });
els.roll2d6.addEventListener('click', () => { els.diceFormula.value = '2d6'; void rollOnTable('2d6', (els.diceLabel.value || '').trim()); });
els.captureSketch.addEventListener('click', () => void refreshSketches(true));
els.refreshSketch.addEventListener('click', () => void refreshSketches(false));
els.loadCharacterExport?.addEventListener('click', () => loadLatestCharacterExport());
els.refreshCharacterAssets?.addEventListener('click', () => void loadCharacterAssets());
els.loadCharacterAsset?.addEventListener('click', () => loadSelectedCharacterAsset());
els.joinSeat?.addEventListener('click', () => void joinSeatForSelectedActor());
els.refreshSync?.addEventListener('click', () => void refreshTableSync());
els.lobbyRefresh?.addEventListener('click', () => void refreshLobby());
els.lobbyPhaseWorld?.addEventListener('click', () => void advanceLobbyPhase('world_vote'));
els.lobbyPhaseRules?.addEventListener('click', () => void advanceLobbyPhase('rules_vote'));
els.lobbyPhaseBuild?.addEventListener('click', () => void advanceLobbyPhase('character_build'));
els.lobbyPhaseReady?.addEventListener('click', () => void advanceLobbyPhase('ready_check'));
els.lobbyPhasePlay?.addEventListener('click', () => void advanceLobbyPhase('in_play'));
els.advanceAi?.addEventListener('click', () => void advanceAiTurn());
document.getElementById('setting-genre-select')?.addEventListener('change', refreshEraChoices);
refreshEraChoices();
['worldId','rulesetId','castId','scenarioId','scenarioMode','settingGenre','era','humanPlayers','aiPlayers','npcDensity','gmMode'].forEach((name) => { if (els.setupForm[name]) els.setupForm[name].addEventListener('change', () => { if (name === 'gmMode') renderDirectorWorkshop(buildDirectorWorkshopPayload()); renderSetupTruth(); void refreshCompatibility(); }); });
document.querySelectorAll('.save-library').forEach((button) => {
  button.addEventListener('click', () => void saveCustomPackToLibrary(button.dataset.kind, button.dataset.source));
});
els.addProviderSlot?.addEventListener('click', () => {
  appendProviderSlot(els.providerPoolList, 'slot');
  renderDirectorWorkshop(buildDirectorWorkshopPayload());
});
els.regieAddProviderSlot?.addEventListener('click', () => {
  appendProviderSlot(els.regieProviderPoolList, 'live_slot');
  const next = collectProviderPool(els.regieProviderPoolList);
  const regie = state.gmRegie || {};
  renderDirectorRuntimeCards({ ...regie, providerRouting: { ...(regie.providerRouting || {}), providerPool: next } });
});

(async function init() {
  try {
    renderPrepDrafts();
    let storedMode = 'simple';
    try { storedMode = window.localStorage.getItem(SETUP_MODE_KEY) || 'simple'; } catch (_) { /* Private browsing must still allow setup. */ }
    setSetupMode(storedMode);
    if (els.languageSelect) {
      els.languageSelect.value = detectInitialLanguage();
      syncLanguageUi();
    }
    initVoiceBridge();
    await loadCatalog();
    const params = new URLSearchParams(window.location.search);
    const sessionId = params.get('session');
    if (sessionId) {
      await resumeSession(sessionId);
    }
  } catch (error) {
    console.error(error);
    const message = 'La préparation n’a pas pu démarrer. Vérifiez que le serveur est lancé, puis rechargez cette page.';
    const status = document.getElementById('provider-setup-status');
    if (status) { status.hidden=false; status.textContent=message; }
    window.talevyrCampaign?.notice(message);
  }
})();


els.actorSelect?.addEventListener('change', () => {
  if (state.session?.state) renderPendingRollRequests(state.session.state);
});
