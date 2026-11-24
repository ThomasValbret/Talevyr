const CHARACTER_EXPORT_KEY = 'langsuite_jdr_character_export_v1';
const state = { options: null, roster: [], library: [] };
const els = {
  form: document.getElementById('character-form'),
  world: document.getElementById('char-world'),
  ruleset: document.getElementById('char-ruleset'),
  roleType: document.getElementById('char-role-type'),
  count: document.getElementById('char-count'),
  archetype: document.getElementById('char-archetype'),
  seed: document.getElementById('char-seed'),
  optionsView: document.getElementById('character-options'),
  gallery: document.getElementById('character-gallery'),
  exportJson: document.getElementById('character-export-json'),
  saveExport: document.getElementById('save-character-export'),
  saveLibrary: document.getElementById('save-character-library'),
  loadExport: document.getElementById('load-character-export'),
  refreshLibrary: document.getElementById('refresh-character-library'),
  libraryList: document.getElementById('character-library-list'),
};

async function getJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) throw new Error(await response.text() || `HTTP ${response.status}`);
  return response.json();
}

function fillSelect(select, items, key = 'title') {
  select.innerHTML = '';
  for (const item of items || []) {
    const option = document.createElement('option');
    option.value = item.id || item.value || '';
    option.textContent = item[key] || item.label || item.id || item.value || 'item';
    select.appendChild(option);
  }
}

function renderOptions(data) {
  const previousRole = els.roleType.value || 'player_human';
  state.options = data;
  fillSelect(els.world, data.worlds || []);
  fillSelect(els.ruleset, data.rulesets || []);
  const options = data.options || {};
  fillSelect(els.roleType, data.actorCategories || options.actorCategories || []);
  if ([...(data.actorCategories || options.actorCategories || [])].some((row) => (row.id || row.value) === previousRole)) {
    els.roleType.value = previousRole;
  }
  fillSelect(els.archetype, [{ id: '', title: 'Auto archetype' }, ...(options.archetypes || []).map((row) => ({ id: row, title: row }))]);
  const rules = options.rulesProfile || {};
  els.optionsView.innerHTML = `
    <div class="recent-item"><strong>${data.selectedWorld?.title || ''}</strong><div>${data.selectedRuleset?.title || ''}</div></div>
    <div class="recent-item">Archetypes: ${(options.archetypes || []).join(', ') || '—'}</div>
    <div class="recent-item">Looks: ${(options.looks || []).join(', ') || '—'}</div>
    <div class="recent-item">Species: ${(options.species || []).join(', ') || '—'}</div>
    <div class="recent-item">Rules family: ${rules.label || rules.family || '—'} · columns ${(rules.characterColumns || []).join(' / ') || '—'}</div>
    <div class="recent-item">Dice: ${rules.primaryDie || '—'} · support ${(rules.supportDice || []).join(', ') || '—'}</div>
  `;
}

function renderRoster(bundle) {
  state.roster = bundle.characters || [];
  els.gallery.innerHTML = state.roster.length ? state.roster.map((row) => {
    const encoded = encodeURIComponent(row.portraitSvg || '');
    const resources = (row.resources || []).map((track) => `${track.label}:${track.current}/${track.max}`).join(' · ');
    const rules = row.rulesSheet || {};
    return `
      <div class="recent-item sketch-item">
        <strong>${row.name}</strong>
        <div>${row.actorCategoryLabel || row.actorCategory || row.type || ''}</div>
        <div>${row.archetype || row.role || ''} · ${row.species || ''} · ${row.look || ''}</div>
        <div>${rules.profileLabel || rules.family || ''} · ${rules.columns ? rules.columns.join(' / ') : ''}</div>
        <div>stats ${JSON.stringify(row.derivedStats || row.stats || {})}</div>
        <div>resources ${resources || '—'}</div>
        <div>inventory ${(row.inventory || []).join(', ') || '—'}</div>
        <img class="scene-sketch-thumb" alt="portrait" src="data:image/svg+xml;utf8,${encoded}" />
      </div>
    `;
  }).join('') : '<div class="recent-item">No generated roster yet.</div>';
  let previous = {};
  try { previous = JSON.parse(localStorage.getItem(CHARACTER_EXPORT_KEY) || '{}') || {}; } catch {}
  const currentRole = (state.options?.actorCategories || []).find((row) => (row.id || row.value) === els.roleType.value) || {};
  const bucket = currentRole.bucket || (els.roleType.value === 'player_human' ? 'playerCharacters' : (els.roleType.value === 'player_ai' ? 'aiCharacters' : 'npcCharacters'));
  const exportPayload = {
    worldId: bundle.world?.id || els.world.value,
    rulesetId: bundle.ruleset?.id || els.ruleset.value,
    playerCharacters: bucket === 'playerCharacters' ? state.roster : (previous.playerCharacters || []),
    aiCharacters: bucket === 'aiCharacters' ? state.roster : (previous.aiCharacters || []),
    npcCharacters: bucket === 'npcCharacters' ? state.roster : (previous.npcCharacters || []),
  };
  els.exportJson.value = JSON.stringify(exportPayload, null, 2);
}

async function refreshOptions() {
  const params = new URLSearchParams();
  if (els.world.value) params.set('worldId', els.world.value);
  if (els.ruleset.value) params.set('rulesetId', els.ruleset.value);
  const data = await getJson(`/api/play/character/options?${params.toString()}`);
  renderOptions(data);
  if (data.selectedWorld?.id) els.world.value = data.selectedWorld.id;
  if (data.selectedRuleset?.id) els.ruleset.value = data.selectedRuleset.id;
}

async function generateRoster(event) {
  event?.preventDefault();
  const body = {
    worldId: els.world.value,
    rulesetId: els.ruleset.value,
    roleType: els.roleType.value,
    count: Number(els.count.value || 1),
    archetype: els.archetype.value || '',
    seed: els.seed.value ? Number(els.seed.value) : null,
  };
  const bundle = await getJson('/api/play/character/generate', {
    method: 'POST',
    body: JSON.stringify(body),
  });
  renderRoster(bundle);
}



async function refreshLibrary() {
  const data = await getJson('/api/play/character/library');
  state.library = data.items || [];
  els.libraryList.innerHTML = state.library.length ? state.library.map((row) => `
    <div class="recent-item">
      <strong>${row.title}</strong>
      <div>${row.worldId || 'any'} · ${row.rulesetId || 'any'}</div>
      <div>players ${(row.playerCharacters || []).length} · ai ${(row.aiCharacters || []).length} · npcs ${(row.npcCharacters || []).length}</div>
    </div>
  `).join('') : '<div class="recent-item">No saved roster assets yet.</div>';
}

async function saveLibraryAsset() {
  try {
    const payload = JSON.parse(els.exportJson.value || '{}');
    payload.title = payload.title || `${els.world.value || 'world'} roster`;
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
    await getJson('/api/play/character/library', {
      method: 'POST',
      body: JSON.stringify({ payload, adminToken }),
    });
    await refreshLibrary();
    alert('Roster asset saved to the branch library.');
  } catch (error) {
    alert(`Invalid export JSON: ${error.message}`);
  }
}

function saveExport() {
  try {
    const payload = JSON.parse(els.exportJson.value || '{}');
    localStorage.setItem(CHARACTER_EXPORT_KEY, JSON.stringify(payload));
    alert('Character export saved for the campaign studio.');
  } catch (error) {
    alert(`Invalid export JSON: ${error.message}`);
  }
}

function loadExport() {
  try {
    const payload = JSON.parse(localStorage.getItem(CHARACTER_EXPORT_KEY) || '{}');
    els.exportJson.value = JSON.stringify(payload, null, 2);
  } catch (error) {
    alert(`Failed to load export: ${error.message}`);
  }
}

els.form.addEventListener('submit', (event) => void generateRoster(event));
els.saveExport.addEventListener('click', saveExport);
els.saveLibrary?.addEventListener('click', () => void saveLibraryAsset());
els.loadExport.addEventListener('click', loadExport);
els.refreshLibrary?.addEventListener('click', () => void refreshLibrary());
els.world.addEventListener('change', () => void refreshOptions());
els.ruleset.addEventListener('change', () => void refreshOptions());

(async function init() {
  try {
    await refreshOptions();
    await generateRoster();
    loadExport();
    await refreshLibrary();
  } catch (error) {
    console.error(error);
    alert(`Character studio failed: ${error.message}`);
  }
})();
