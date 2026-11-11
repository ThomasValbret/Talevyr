/* Talevyr preparation: compose the existing form, keep its original bindings. */
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const draftKey = 'talevyr_preparation_draft_v2';
  const labels = { done: 'Prêt', running: 'En cours', pending: 'À préparer', failed: 'À reprendre' };
  const descriptions = {
    parameters: 'Les choix de la table sont enregistrés.',
    world: 'Le contexte du monde et le cadre de règles.',
    scenario: 'Les enjeux et la structure de l’aventure.',
    entities: 'La distribution et ses liens avec le scénario.',
    characters: 'Les joueurs finalisent leurs fiches et confirment être prêts.',
    opening: 'La mémoire initiale et la première situation jouable.',
  };
  let catalogReady = false;
  let draftDirty = false;
  let saveTimer;
  let resumeResolver;

  function notice(message) {
    const host = state.launchCommitted ? $('campaign-lobby-notice') : $('campaign-notice');
    if (host) { host.textContent = message; host.scrollIntoView({ block: 'nearest' }); }
  }

  function fieldKey(field) { return field.id ? `id:${field.id}` : `name:${field.name}:${field.type === 'checkbox' ? field.value : ''}`; }
  function draftFields() {
    return [...els.setupForm.querySelectorAll('input, select, textarea')].filter((field) =>
      (field.name || field.id) && !field.dataset.noDraft && field.type !== 'password' && !/managerCode|joinCode|validation|token/i.test(field.name || field.id));
  }
  function snapshot() {
    return {
      version: 2,
      fields: Object.fromEntries(draftFields().map((field) => [fieldKey(field), field.type === 'checkbox' ? field.checked : field.value])),
      slots: [...els.aiLaunchSecondarySlots.querySelectorAll('[data-ai-launch-slot]')].map((card) =>
        [...card.querySelectorAll('input, select')].map((field) => ({
          attr: [...field.attributes].find((attr) => attr.name.startsWith('data-ai-slot-'))?.name,
          value: field.type === 'checkbox' ? field.checked : field.value,
        })).filter((row) => row.attr)),
    };
  }
  function restore(draft) {
    if (!draft || draft.version !== 2 || !draft.fields) return;
    draftDirty = true;
    els.aiLaunchSecondarySlots.replaceChildren();
    for (const slot of (draft.slots || []).slice(0, 12)) {
      addAiLaunchSlot();
      const card = els.aiLaunchSecondarySlots.lastElementChild;
      for (const row of slot) {
        // Only previously observed data attributes on actual controls are accepted.
        for (const field of card.querySelectorAll('input, select')) {
          if (row.attr?.startsWith('data-ai-slot-') && field.hasAttribute(row.attr)) {
            if (field.type === 'checkbox') field.checked = row.value === true;
            else {
              if (field.tagName === 'SELECT' && row.attr === 'data-ai-slot-credential-choice' && ![...field.options].some(o => o.value === String(row.value))) field.add(new Option('Connexion enregistrée', String(row.value)));
              field.value = String(row.value ?? '');
            }
          }
        }
      }
      card.querySelector('[data-ai-slot-hyper-enabled]')?.dispatchEvent(new Event('change'));
    }
    for (const field of draftFields()) {
      const value = draft.fields[fieldKey(field)];
      if (value === undefined) continue;
      if (field.type === 'checkbox') field.checked = value === true;
      else {
        if (field.tagName === 'SELECT' && field.id.endsWith('-credential-choice') && ![...field.options].some(o => o.value === String(value))) field.add(new Option('Connexion enregistrée', String(value)));
        field.value = String(value);
      }
      if (field.name === 'settingGenre') field.dispatchEvent(new Event('change'));
    }
    state.providerValidation = { ok: false, token: '', fingerprint: '', status: 'draft' };
    window.talevyrProviders?.restored?.();
    renderProviderTruth(); // A restored draft must be retested against the running server.
    updateAiLaunchVisibility();
    syncLanguageUi();
    renderAiLaunchPlanSummary();
    updateLaunchReadiness();
    void refreshCompatibility();
    notice('Brouillon restauré. Vérifiez les choix et les connexions IA avant de créer la partie.');
  }

  function saveDraft() {
    if (!catalogReady || state.launchCommitted || !draftDirty) return;
    try {
      localStorage.setItem(draftKey, JSON.stringify({ savedAt: new Date().toISOString(), data: snapshot() }));
      $('campaign-draft-status').textContent = 'Brouillon enregistré dans ce navigateur';
      draftDirty = false;
    } catch (_) {
      $('campaign-draft-status').textContent = 'Brouillon non enregistré : stockage du navigateur indisponible ou plein.';
    }
  }
  function setupReady() {
    catalogReady = true;
    let stored;
    try { stored = JSON.parse(localStorage.getItem(draftKey) || 'null'); } catch (_) { /* no usable draft */ }
    if (stored?.data?.version === 2) {
      $('campaign-draft-restore').hidden = false;
      $('campaign-draft-restore').onclick = () => {
        try { restore(JSON.parse(localStorage.getItem(draftKey) || 'null')?.data); saveDraft(); }
        catch (_) { notice('Ce brouillon ne peut pas être lu. Vos saisies actuelles sont conservées.'); }
      };
      $('campaign-draft-status').textContent = 'Un brouillon est disponible dans ce navigateur';
    }
  }

  function renderLobby(session, lobby) {
    const root = $('launch-room-progress');
    if (!root || !session) return;
    const corridor = lobby.launchCorridor || {};
    const name = session.state?.meta?.campaignName || session.projectName;
    if (name) $('launch-room-panel').querySelector('h2').textContent = name;
    const workflow = corridor.workflow;
    if (!workflow) {
      root.textContent = 'Le serveur ne fournit pas encore le suivi détaillé. Consultez les étapes du salon ci-dessous.';
      return;
    }
    const phases = {
      world_vote: ['rules_vote', 'Valider l’univers et poursuivre'],
      rules_vote: ['character_build', 'Valider les règles et préparer les fiches'],
      character_build: ['ready_check', 'Passer à la vérification des joueurs'],
      ready_check: ['in_play', 'Ouvrir la table de jeu'],
    };
    const action = phases[workflow.phase];
    const disabled = state.launchOpening || (action?.[0] === 'in_play' && ((workflow.enforced && !workflow.canOpen) || Number(corridor.asyncPreparation?.blockingCount || 0) > 0));
    const html = `
      <header><div><div class="eyebrow">LE CARNET DE PRÉPARATION</div><h3>De l’idée à la première scène</h3></div><span class="chip">${workflow.stages.filter(row => row.status === 'done').length} / ${workflow.stages.length} étapes prêtes</span></header>
      <ol class="campaign-milestones">${workflow.stages.map((row, i) => `<li class="${escapeHtml(row.status)}"><span class="campaign-stage-number">${row.status === 'done' ? '✓' : i + 1}</span><div><h4>${escapeHtml(row.label)}</h4><p>${escapeHtml(descriptions[row.id] || '')}</p><span class="campaign-stage-status">${labels[row.status] || 'À vérifier'}</span></div></li>`).join('')}</ol>
      <div class="campaign-opening"><div><strong>${Number(workflow.joinedPlayers)} / ${Number(workflow.expectedPlayers)} joueurs présents · ${Number(workflow.readyPlayers)} prêts</strong><p>${workflow.mode === 'essential' ? 'Ouverture dès que le socle jouable est prêt.' : workflow.mode === 'complete' ? 'Toute la préparation est attendue avant l’ouverture.' : 'Cette partie conserve sa politique de lancement d’origine.'} ${workflow.waitForPlayers ? 'Les confirmations des joueurs sont attendues.' : 'Le départ avec des joueurs absents est autorisé.'}</p></div>${action ? `<button type="button" id="campaign-next" ${disabled ? 'disabled' : ''}>${escapeHtml(state.launchOpening ? 'Ouverture en cours…' : action[1])}</button>` : ''}</div>
      ${workflow.blockers.length ? `<details class="campaign-blockers" ${workflow.phase === 'ready_check' ? 'open' : ''}><summary>Ce qui reste avant la table</summary><ul>${workflow.blockers.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul></details>` : '<p class="campaign-ready">Les conditions d’ouverture choisies sont remplies.</p>'}
      <div class="campaign-player-roster">${(workflow.players || []).map(player => `<div class="recent-item"><strong>${escapeHtml(player.displayName)}</strong> · ${escapeHtml(player.characterName || 'Fiche à attribuer')}<div>${player.ready ? '✓ Fiche confirmée · prêt' : player.assigned ? 'Fiche attribuée · confirmation attendue' : 'Aucune fiche attribuée'}</div></div>`).join('')}</div>
      ${workflow.expectedPlayers > 0 ? `<p><a class="button secondary" href="/table?session=${encodeURIComponent(session.sessionId)}" target="_blank" rel="noopener">Préparer mon personnage ↗</a><span class="hint"> Si vous jouez aussi, rejoignez la table avec le code joueur affiché dans le salon.</span></p>` : ''}
      <p class="hint">La préparation du monde et les fiches peuvent avancer en parallèle. Les tâches terminées sont enregistrées côté serveur. Le serveur doit rester disponible pour poursuivre la préparation.</p>`;
    if (root.dataset.rendered !== html) {
      root.innerHTML = html;
      root.dataset.rendered = html;
      $('campaign-next')?.addEventListener('click', () => advanceLaunchRoomPhase(action[0]));
    }
    const resume = $('campaign-resume-link');
    resume.href = `/play?session=${encodeURIComponent(session.sessionId)}`;
    // A refresh of this tab resumes the same session; never add authority credentials to the URL.
    if (new URLSearchParams(location.search).get('session') !== session.sessionId) history.replaceState(null, '', resume.href);
  }

  function connection(online) {
    const status = $('campaign-connection');
    if (status) {
      status.textContent = online ? 'Suivi connecté au serveur' : 'Connexion interrompue · nouvel essai automatique';
      status.classList.toggle('offline', !online);
    }
  }
  function requestManagerCode() {
    if (resumeResolver) return Promise.resolve(null);
    $('campaign-resume-code').value = '';
    $('campaign-resume-dialog').showModal();
    $('campaign-resume-code').focus();
    return new Promise((resolve) => { resumeResolver = resolve; });
  }

  // Move controls, do not clone them: their listeners, FormData names and studio imports remain intact.
  const form = els.setupForm;
  const recap = document.createElement('details');
  recap.className = 'campaign-recap';
  recap.innerHTML = '<summary>Récapitulatif du fonctionnement de la table</summary>';
  els.launchPlayButton?.parentElement?.before(recap);
  if (!recap.isConnected) $('launch-play-button').parentElement.before(recap);
  recap.append($('setup-truth-summary'));
  $('launch-play-button').parentElement.before($('launch-readiness-summary'));
  const characters = $('campaign-characters');
  form.insertBefore(characters, $('campaign-providers'));
  const duration = $('pre-game-accepted-minutes').closest('label');
  duration.insertAdjacentHTML('beforeend', '<small class="field-truth">Jusqu’à 7 jours (10 080 min). C’est une tolérance d’attente, pas une durée de calcul garantie.</small>');
  $('campaign-opening-policy').querySelector('.field-grid').prepend(duration);
  const drafts = $('prep-drafts').closest('details');
  drafts.classList.remove('advanced-only');
  $('prep-draft-name').placeholder = 'Nom du brouillon';
  $('save-prep-draft').textContent = 'Enregistrer ce brouillon';
  const aiSection = $('ai-launch-section');
  const aiDetails = document.createElement('details');
  aiDetails.className = 'campaign-ai-details';
  aiDetails.innerHTML = '<summary>Répartir les rôles entre plusieurs IA</summary><p class="hint">Attribuez les tâches simples à Ollama ou à de petits modèles, puis réservez les modèles plus puissants aux rôles exigeants. Les connexions et les rôles utilisent le routage existant.</p>';
  aiSection.before(aiDetails); aiDetails.append(aiSection);
  // Group every technical control explicitly; simple mode keeps connection/model/test only.
  const aiSettings = $('advanced-ai-settings');
  aiSettings.querySelector('.stacked-form').append($('primary-connection-tuning'), $('embedding-launch-section'));
  $('show-expert-ai').onclick = () => {
    setSetupMode('advanced'); aiSettings.open = true;
    aiSettings.scrollIntoView({block:'start'}); aiSettings.querySelector('summary').focus();
  };
  const actions = document.querySelector('.launch-room-actions');
  const advanced = document.createElement('details');
  advanced.className = 'campaign-phase-tools';
  advanced.innerHTML = '<summary>Gestion manuelle des phases</summary>';
  actions.before(advanced); advanced.append(actions);
  advanced.prepend($('launch-room-manager-code').closest('label'));
  $('launch-room-summary').before($('launch-room-progress'));
  const oldStepper = $('launch-room-panel').querySelector('.flow-stepper');
  if (oldStepper) oldStepper.hidden = true;
  $('launch-room-panel').insertAdjacentHTML('afterbegin', '<div class="campaign-lobby-top"><span id="campaign-connection" role="status">Suivi de la préparation</span><a id="campaign-resume-link" href="#">Lien de reprise de cette partie</a></div><div id="campaign-lobby-notice" role="status" aria-live="polite"></div>');
  $('setup-flow-stepper').insertAdjacentHTML('afterend', '<div class="campaign-draft-bar"><span id="campaign-draft-status" role="status">Vos paramètres peuvent être repris dans ce navigateur</span><button type="button" class="secondary" id="campaign-settings-save">Enregistrer les paramètres</button><button type="button" class="secondary" id="campaign-draft-restore" hidden>Restaurer le brouillon</button></div>');
  const queueDraft = () => { draftDirty = true; clearTimeout(saveTimer); saveTimer = setTimeout(saveDraft, 600); };
  form.addEventListener('input', queueDraft);
  form.addEventListener('change', queueDraft);
  form.addEventListener('click', (event) => {
    if (event.target.closest('#add-ai-launch-slot, [data-remove-ai-launch-slot]')) queueDraft();
    const link = event.target.closest('a[href^="#"]');
    const target = link && $(link.getAttribute('href').slice(1));
    if (target) {
      if (target.closest('.advanced-only')) setSetupMode('advanced');
      for (let node = target; node && node !== form; node = node.parentElement) {
        if (node.tagName === 'DETAILS') node.open = true;
      }
    }
  });
  form.addEventListener('invalid', (event) => {
    if (event.target.closest('.advanced-only')) setSetupMode('advanced');
    for (let node = event.target.parentElement; node && node !== form; node = node.parentElement) {
      if (node.tagName === 'DETAILS') node.open = true;
    }
    notice('Un champ est à corriger avant la création de la partie.');
  }, true);
  $('campaign-settings-save').onclick = () => { draftDirty = true; saveDraft(); };
  window.addEventListener('talevyr:connections-ready', () => {
    if (new URLSearchParams(location.search).has('session')) return;
    try {
      const stored = JSON.parse(localStorage.getItem(draftKey) || 'null');
      if (stored?.data?.version === 2) { restore(stored.data); $('campaign-draft-status').textContent = 'Paramètres précédents restaurés automatiquement'; }
    } catch (_) { notice('Les paramètres précédents ne peuvent pas être restaurés.'); }
  });
  window.addEventListener('pagehide', saveDraft);
  window.addEventListener('talevyr:setup-ready', setupReady);
  if (state.setupReady) setupReady();
  $('campaign-resume-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const code = $('campaign-resume-code').value.trim();
    if (!code) return;
    const resolve = resumeResolver; resumeResolver = null;
    $('campaign-resume-dialog').close(); resolve?.(code);
  });
  $('campaign-resume-cancel').onclick = () => $('campaign-resume-dialog').close();
  $('campaign-resume-dialog').addEventListener('close', () => { resumeResolver?.(null); resumeResolver = null; });
  window.talevyrCampaign = { snapshot, restore, saveDraft, notice, renderLobby, connection, requestManagerCode };
})();
