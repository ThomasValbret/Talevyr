const TOKEN_KEY = 'play_admin_token';

async function getJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `HTTP ${response.status}`);
  }
  return response.json();
}

function fillSelect(id, values) {
  const select = document.getElementById(id);
  select.innerHTML = '';
  for (const value of values || []) {
    const opt = document.createElement('option');
    opt.value = value;
    opt.textContent = value.replaceAll('_', ' ');
    select.appendChild(opt);
  }
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function renderPreview(data) {
  const host = document.getElementById('world-foundry-preview');
  const preview = data?.generated?.preview || {};
  const rows = [
    { title: 'Frame', body: `<div class="mini-card"><strong>Complexity</strong><div>${escapeHtml(preview.complexityLevel || '')}</div></div><div class="mini-card"><strong>Depth</strong><div>${escapeHtml((preview.complexityProfile || {}).timeline_depth || '')}</div></div><p>${escapeHtml(preview.premise || '')}</p>` },
    { title: 'Pillars', body: `<ul class="summary-list">${(preview.pillars || []).map((row) => `<li>${escapeHtml(row)}</li>`).join('')}</ul>` },
    { title: 'Invariants', body: `<ul class="summary-list">${(preview.invariants || []).map((row) => `<li>${escapeHtml(row)}</li>`).join('')}</ul>` },
    { title: 'Scenario affinities', body: (preview.scenarioAffinities || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.scenario || '')}</strong><div>${escapeHtml(row.fit || '')}</div><div>${escapeHtml(row.why || '')}</div></div>`).join('') },
    { title: 'Story engines', body: (preview.storyEngines || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name || '')}</strong><div>${escapeHtml(row.use || '')}</div><div>${escapeHtml(row.fuel || '')}</div></div>`).join('') },
    { title: 'Regions', body: (preview.regions || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name)}</strong><div>${escapeHtml(row.function || '')}</div><div>${escapeHtml(row.pressure || '')}</div></div>`).join('') },
    { title: 'Factions', body: (preview.factions || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name)}</strong><div>${escapeHtml(row.agenda || '')}</div><div>${escapeHtml(row.method || '')}</div></div>`).join('') },
    { title: 'Adventure seeds', body: (preview.adventureSeeds || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.title)}</strong><div>${escapeHtml(row.hook || '')}</div><div>${escapeHtml(row.stakes || '')}</div></div>`).join('') },
    { title: 'Coherence tests', body: (preview.coherenceTests || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name || '')}</strong><div>${escapeHtml(row.question || '')}</div><div>${escapeHtml(row.failureMode || '')}</div></div>`).join('') },
    { title: 'Improv lanes', body: (preview.improvLanes || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.lane || '')}</strong><div>${escapeHtml(row.guidance || '')}</div></div>`).join('') },
    { title: 'Public atlas', body: `<div class="mini-card"><strong>Pitch</strong><div>${escapeHtml((preview.publicAtlas || {}).elevatorPitch || '')}</div></div><div class="mini-card"><strong>Known truths</strong><div>${escapeHtml(((preview.publicAtlas || {}).knownTruths || []).join(' · '))}</div></div><div class="mini-card"><strong>Region postcards</strong><div>${escapeHtml(((preview.publicAtlas || {}).regionPostcards || []).join(' | '))}</div></div>` },
    { title: 'Hidden atlas', body: `<div class="mini-card"><strong>GM truths</strong><div>${escapeHtml(((preview.hiddenAtlas || {}).gmTruths || []).join(' | '))}</div></div><div class="mini-card"><strong>Private leverage</strong><div>${escapeHtml(((preview.hiddenAtlas || {}).privateFactionLeverage || []).join(' | '))}</div></div>` },
    { title: 'World timeline', body: (preview.worldTimeline || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.age || '')}</strong><div>${escapeHtml(row.text || '')}</div><div>${escapeHtml(row.impact || '')}</div></div>`).join('') },
    { title: 'World clocks', body: (preview.worldClockworks || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name || '')}</strong><div>${escapeHtml(row.scope || '')}</div><div>${escapeHtml(row.stakes || '')}</div></div>`).join('') },
    { title: 'State vectors', body: (preview.worldStateVectors || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name || '')}</strong><div>${escapeHtml(row.bias || '')}</div><div>${escapeHtml(row.source || '')}</div></div>`).join('') },
    { title: 'Critique lane', body: `<div class="mini-card"><strong>Confidence</strong><div>${escapeHtml((preview.worldCritique || {}).confidence || '')}</div></div><div class="mini-card"><strong>Strengths</strong><div>${escapeHtml(((preview.worldCritique || {}).strengths || []).join(' | '))}</div></div><div class="mini-card"><strong>Risks</strong><div>${escapeHtml(((preview.worldCritique || {}).risks || []).join(' | '))}</div></div><div class="mini-card"><strong>Contradictions</strong><div>${escapeHtml(((preview.worldCritique || {}).contradictionRisks || []).join(' | '))}</div></div>` },
    { title: 'Meeting affordances', body: (preview.meetingAffordances || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.kind || '')}</strong><div>${escapeHtml(row.site || '')}</div><div>${escapeHtml(row.playerFacingUse || '')}</div></div>`).join('') },
    { title: 'Documents', body: `<div class="mini-card"><strong>Table situation</strong><div>${escapeHtml((preview.documentBundle || {}).tableSituation || '')}</div></div><div class="mini-card"><strong>Assembly atlas</strong><div>${escapeHtml((preview.documentBundle || {}).assemblyAtlas || '')}</div></div><div class="mini-card"><strong>Contradiction sheet</strong><div>${escapeHtml((preview.documentBundle || {}).contradictionSheet || '')}</div></div><div class="mini-card"><strong>GM escalation sheet</strong><div>${escapeHtml((preview.documentBundle || {}).gmEscalationSheet || '')}</div></div>` },
    { title: 'Guardrails', body: `<ul class="summary-list">${(preview.guardrails || []).map((row) => `<li>${escapeHtml(row)}</li>`).join('')}</ul>` },
    { title: 'Player-facing brief', body: `<p>${escapeHtml(preview.playerFacingBrief || '')}</p>` },
  ];
  host.innerHTML = rows.map((row) => `
    <section class="stat-block">
      <h3>${escapeHtml(row.title)}</h3>
      ${row.body || '<div class="hint">No generated content yet.</div>'}
    </section>
  `).join('');
  document.getElementById('world-preview-raw').textContent = JSON.stringify(data, null, 2);
}

async function refreshStatus() {
  const data = await getJson('/api/play/admin/status');
  document.getElementById('admin-status-view').textContent = JSON.stringify({ ...data, tokenPresent: Boolean(localStorage.getItem(TOKEN_KEY)) }, null, 2);
}

async function authAction(kind) {
  const password = document.getElementById('admin-password').value || '';
  const code = document.getElementById('delegate-code').value || '';
  let data;
  if (kind === 'configure') data = await getJson('/api/play/admin/configure', { method: 'POST', body: JSON.stringify({ password }) });
  if (kind === 'login') data = await getJson('/api/play/admin/login', { method: 'POST', body: JSON.stringify({ password }) });
  if (kind === 'redeem') data = await getJson('/api/play/admin/redeem', { method: 'POST', body: JSON.stringify({ code }) });
  if (data?.token) localStorage.setItem(TOKEN_KEY, data.token);
  await refreshStatus();
}

async function loadOptions() {
  const data = await getJson('/api/play/world-studio/options');
  fillSelect('world-era', data.options.era);
  fillSelect('world-genre', data.options.genre);
  fillSelect('world-tone', data.options.tone);
  fillSelect('world-magic', data.options.magicLevel);
  fillSelect('world-tech', data.options.techLevel);
  fillSelect('world-horror', data.options.horrorMode);
  fillSelect('world-secrecy', data.options.secrecy);
  fillSelect('world-depth', data.options.detailDepth);
  fillSelect('world-surprise', data.options.surpriseMode);
  fillSelect('world-coherence', data.options.coherenceBias);
  fillSelect('world-complexity', data.options.complexityLevel);
}


let lastPreviewId = '';
async function generate(saveToLibrary = false) {
  if (saveToLibrary && !lastPreviewId) throw new Error('Générez et examinez un aperçu avant de publier.');
  const form = new FormData(document.getElementById('world-form'));
  const payload = Object.fromEntries(form.entries());
  payload.seed = Number(payload.seed || 1);
  const data = await getJson('/api/play/world-studio/generate', {
    method: 'POST',
    body: JSON.stringify({ adminToken: localStorage.getItem(TOKEN_KEY) || '', ...(saveToLibrary ? {previewId: lastPreviewId} : {payload}), saveToLibrary }),
  });
  lastPreviewId = data.previewId || '';
  renderPreview(data);
}

document.getElementById('admin-configure').addEventListener('click', () => authAction('configure').catch((e) => alert(e.message)));
document.getElementById('admin-login').addEventListener('click', () => authAction('login').catch((e) => alert(e.message)));
document.getElementById('admin-redeem').addEventListener('click', () => authAction('redeem').catch((e) => alert(e.message)));
document.getElementById('admin-status-refresh').addEventListener('click', () => refreshStatus().catch((e) => alert(e.message)));
document.getElementById('world-form').addEventListener('input', () => { lastPreviewId = ''; });
document.getElementById('world-form').addEventListener('submit', (event) => { event.preventDefault(); generate(false).catch((e) => alert(e.message)); });
document.getElementById('save-world-library').addEventListener('click', () => generate(true).catch((e) => alert(e.message)));

void loadOptions();
void refreshStatus();
