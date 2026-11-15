/* Presentation only: commands, rules and filtered projections stay in table.js. */
(() => {
  'use strict';
  const narrow = window.matchMedia('(max-width: 800px)');
  const navigation = [...document.querySelectorAll('[data-table-pane]')];
  const panes = [...document.querySelectorAll('.table-tool-pane')];
  const input = document.getElementById('table-declaration-input');
  const draftStatus = document.getElementById('table-draft-status');
  const send = document.getElementById('table-send-declaration');
  const connection = document.getElementById('table-connection-status');
  const settings = document.getElementById('table-settings');
  let selected = narrow.matches ? 'story' : 'sheet';
  let lastTool = 'sheet';
  let draftKey = '';

  function showPane(name, focus = false) {
    if (!['story', 'sheet', 'inventory', 'dice', 'journal', 'knowledge'].includes(name)) return;
    if (name !== 'story') lastTool = name;
    selected = name;
    document.body.dataset.tablePane = name;
    for (const button of navigation) {
      button.setAttribute('aria-pressed', String(button.dataset.tablePane === name));
    }
    for (const pane of panes) {
      pane.dataset.active = String(pane.id === `table-pane-${name}`);
    }
    if (focus) {
      const target = document.getElementById(`table-pane-${name}`);
      target?.focus({ preventScroll: true });
      if (narrow.matches) document.getElementById('table-play-section')?.scrollIntoView({ block: 'start' });
    }
  }
  for (const button of navigation) {
    button.addEventListener('click', () => showPane(button.dataset.tablePane, true));
  }
  narrow.addEventListener('change', () => showPane(narrow.matches ? 'story' : lastTool));
  showPane(selected);

  function saveDraft() {
    if (!draftKey) return;
    try {
      if (input.value) window.localStorage.setItem(draftKey, input.value);
      else window.localStorage.removeItem(draftKey);
      draftStatus.textContent = input.value ? 'Brouillon enregistré ici' : '';
    } catch (_) {
      draftStatus.textContent = input.value ? 'Brouillon non enregistré' : '';
    }
  }
  input.addEventListener('input', saveDraft);
  input.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter' && !event.isComposing) {
      event.preventDefault();
      if (!send.disabled) send.click();
    }
  });
  window.addEventListener('talevyr:context', (event) => {
    const { sessionId, actorId, pendingRollCount, location, waiting } = event.detail;
    const nextKey = sessionId && actorId ? `talevyr:draft:${sessionId}:${actorId}` : '';
    if (nextKey !== draftKey) {
      saveDraft();
      draftKey = nextKey;
      let draft = '';
      try { draft = draftKey ? window.localStorage.getItem(draftKey) || '' : ''; } catch (_) { /* Storage is optional. */ }
      input.value = draft;
      draftStatus.textContent = draft ? 'Brouillon retrouvé dans ce navigateur' : '';
    }
    document.getElementById('table-scene-title').textContent = waiting ? 'Position de votre personnage : en attente du siège…' : `Position de votre personnage : ${location || 'Position inconnue'}`;
    const badge = document.getElementById('table-dice-badge');
    badge.hidden = !pendingRollCount;
    badge.textContent = String(pendingRollCount || '');
    const diceButton = document.querySelector('.table-tools-nav [data-table-pane="dice"]');
    diceButton.setAttribute('aria-label', pendingRollCount ? `Dés : ${pendingRollCount} jet(s) demandé(s)` : 'Dés');
    document.getElementById('table-open-pending-dice').hidden = !pendingRollCount;
  });
  document.getElementById('table-open-pending-dice').addEventListener('click', () => showPane('dice', true));
  window.addEventListener('talevyr:declaration-accepted', saveDraft);
  window.addEventListener('pagehide', saveDraft);

  window.addEventListener('talevyr:connection', (event) => {
    if (event.detail.joinRequired) {
      connection.dataset.status = 'waiting';
      connection.textContent = 'Choisissez votre place';
      connection.title = 'Rejoignez un siège avec le code joueur pour accéder à la partie.';
      return;
    }
    const connected = Boolean(event.detail.connected);
    connection.dataset.status = connected ? 'connected' : 'error';
    connection.textContent = connected ? 'À la table' : 'Connexion interrompue';
    connection.title = connected ? 'La dernière actualisation a réussi.' : 'Les informations peuvent être anciennes. Actualisation automatique en cours.';
  });
  let rememberedSession='';try{rememberedSession=window.localStorage.getItem('play_table_session') || '';}catch(_){}
  if (!new URLSearchParams(location.search).get('session') && !rememberedSession) {
    connection.textContent = 'Pas encore à table';
  }
  document.addEventListener('click', (event) => {
    if (!settings.contains(event.target)) settings.open = false;
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && settings.open) {
      settings.open = false;
      settings.querySelector('summary').focus();
    }
  });
  for (const id of ['toggle-table-join-details', 'toggle-table-details']) {
    document.getElementById(id).addEventListener('click', () => {
      settings.open = false;
      const button = document.getElementById(id);
      const panel = document.getElementById(button.getAttribute('aria-controls'));
      if (!panel.classList.contains('hidden')) {
        panel.scrollIntoView({ block: 'start', behavior: 'instant' });
        const field = panel.querySelector('input, textarea, button');
        field?.focus({ preventScroll: true });
      }
    });
  }

  const hostLink=document.createElement('a');hostLink.id='table-host-saves';hostLink.textContent='Sauvegardes · hôte';hostLink.hidden=true;
  document.querySelector('.table-settings-menu').append(hostLink);
  window.addEventListener('talevyr:context',()=>{
    const sid=currentSessionId();
    try{hostLink.hidden=!window.localStorage.getItem('graphwrite_rpg_operator_capability:'+sid);}catch(_){hostLink.hidden=true;}
    hostLink.href='/play?session='+encodeURIComponent(sid)+'&host=1#save-slots-block';
  });
  const story = document.getElementById('table-story-scroll');
  const newest = document.getElementById('table-new-message');
  newest.addEventListener('click', () => {
    story.scrollTop = story.scrollHeight;
    newest.hidden = true;
  });
  story.addEventListener('scroll', () => {
    if (story.scrollHeight - story.scrollTop - story.clientHeight < 60) newest.hidden = true;
  }, { passive: true });
})();
