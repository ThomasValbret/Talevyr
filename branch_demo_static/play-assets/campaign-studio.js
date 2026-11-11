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

function fillSelect(id, values, useObjects = false) {
  const select = document.getElementById(id);
  select.innerHTML = '';
  for (const value of values || []) {
    const opt = document.createElement('option');
    opt.value = useObjects ? value.id : value;
    opt.textContent = useObjects ? value.title : value.replaceAll('_', ' ');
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
  const host = document.getElementById('campaign-foundry-preview');
  const preview = data?.generated?.preview || {};
  const rows = [
    { title: 'Frame', body: `<div class="mini-card"><strong>Complexity</strong><div>${escapeHtml(preview.complexityLevel || '')}</div></div><div class="mini-card"><strong>Beat count</strong><div>${escapeHtml(String((preview.narrativeBeats || []).length || 0))}</div></div><p>${escapeHtml(preview.visibleHook || '')}</p>` },
    { title: 'Hidden truth', body: `<p>${escapeHtml(preview.hiddenTruth || '')}</p>` },
    { title: 'Scenario axes', body: `<div class="mini-card"><strong>Skeleton</strong><div>${escapeHtml((preview.scenarioAxes || {}).skeletonType || '')}</div></div><div class="mini-card"><strong>Reveal pace</strong><div>${escapeHtml((preview.scenarioAxes || {}).revelationPace || '')}</div></div><div class="mini-card"><strong>Difficulty</strong><div>${escapeHtml((preview.scenarioAxes || {}).difficulty || '')}</div></div><div class="mini-card"><strong>Twist budget</strong><div>${escapeHtml((preview.scenarioAxes || {}).twistBudget || '')}</div></div>` },
    { title: 'Fronts', body: (preview.fronts || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name)}</strong><div>${escapeHtml(row.drive || '')}</div><div>${escapeHtml(row.escalation || '')}</div></div>`).join('') },
    { title: 'Narrative beats', body: (preview.narrativeBeats || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name || '')}</strong><div>${escapeHtml(row.purpose || '')}</div><div>${escapeHtml(row.failureRedirect || '')}</div></div>`).join('') },
    { title: 'Hidden architecture', body: `<div class="mini-card"><strong>Public mask</strong><div>${escapeHtml((preview.hiddenArchitecture || {}).publicMask || '')}</div></div><div class="mini-card"><strong>True mover</strong><div>${escapeHtml((preview.hiddenArchitecture || {}).trueMover || '')}</div></div><div class="mini-card"><strong>Latent catastrophe</strong><div>${escapeHtml((preview.hiddenArchitecture || {}).latentCatastrophe || '')}</div></div>` },
    { title: 'Reveal schedule', body: (preview.revealSchedule || []).map((row) => `<div class="mini-card"><strong>Step ${escapeHtml(String(row.step || ''))}</strong><div>${escapeHtml(row.beat || '')}</div><div>${escapeHtml(row.visibility || '')}</div></div>`).join('') },
    { title: 'Pressure forecast', body: (preview.pressureForecast || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.front || '')}</strong><div>${escapeHtml(row.nextEscalation || '')}</div><div>${escapeHtml(row.window || '')}</div></div>`).join('') },
    { title: 'Campaign state vectors', body: (preview.campaignStateVectors || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name || '')}</strong><div>${escapeHtml(row.state || '')}</div><div>${escapeHtml(row.source || '')}</div></div>`).join('') },
    { title: 'Critique lane', body: `<div class="mini-card"><strong>Confidence</strong><div>${escapeHtml((preview.campaignCritique || {}).confidence || '')}</div></div><div class="mini-card"><strong>Strengths</strong><div>${escapeHtml(((preview.campaignCritique || {}).strengths || []).join(' | '))}</div></div><div class="mini-card"><strong>Risks</strong><div>${escapeHtml(((preview.campaignCritique || {}).risks || []).join(' | '))}</div></div><div class="mini-card"><strong>Rescue</strong><div>${escapeHtml(((preview.campaignCritique || {}).rescueMoves || []).join(' | '))}</div></div>` },
    { title: 'Revelation ladder', body: `<ul class="summary-list">${(preview.revelationLadder || []).map((row) => `<li>${escapeHtml(row.text || '')}</li>`).join('')}</ul>` },
    { title: 'Documents', body: `<div class="mini-card"><strong>Table situation</strong><div>${escapeHtml((preview.documentBundle || {}).tableSituation || '')}</div></div><div class="mini-card"><strong>Contradiction sheet</strong><div>${escapeHtml((preview.documentBundle || {}).contradictionSheet || '')}</div></div><div class="mini-card"><strong>GM rescue sheet</strong><div>${escapeHtml((preview.documentBundle || {}).gmRescueSheet || '')}</div></div>` },
    { title: 'Escape routes', body: `<ul class="summary-list">${(preview.escapeRoutes || []).map((row) => `<li>${escapeHtml(row)}</li>`).join('')}</ul>` },
    { title: 'Contingency routes', body: (preview.contingencyRoutes || []).map((row) => `<div class="mini-card"><strong>${escapeHtml(row.name || '')}</strong><div>${escapeHtml(row.guidance || '')}</div></div>`).join('') },
    { title: 'Opening variations', body: `<ul class="summary-list">${(preview.openingVariations || []).map((row) => `<li>${escapeHtml(row)}</li>`).join('')}</ul>` },
  ];
  host.innerHTML = rows.map((row) => `
    <section class="stat-block">
      <h3>${escapeHtml(row.title)}</h3>
      ${row.body || '<div class="hint">No generated content yet.</div>'}
    </section>
  `).join('');
  document.getElementById('campaign-preview-raw').textContent = JSON.stringify(data, null, 2);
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
  const [catalog, options] = await Promise.all([getJson('/api/play/catalog'), getJson('/api/play/campaign-studio/options')]);
  fillSelect('campaign-world-id', catalog.worlds || [], true);
  fillSelect('campaign-skeleton', options.options.skeletonType);
  fillSelect('campaign-revelation', options.options.revelationPace);
  fillSelect('campaign-difficulty', options.options.difficulty);
  fillSelect('campaign-party-bond', options.options.partyBond);
  fillSelect('campaign-opacity', options.options.mysteryOpacity);
  fillSelect('campaign-depth', options.options.prepDepth);
  fillSelect('campaign-twist', options.options.twistBudget);
  fillSelect('campaign-complexity', options.options.complexityLevel);
}


async function generate(saveToLibrary = false) {
  const form = new FormData(document.getElementById('campaign-form'));
  const payload = Object.fromEntries(form.entries());
  payload.seed = Number(payload.seed || 1);
  const worldId = payload.worldId;
  delete payload.worldId;
  const data = await getJson('/api/play/campaign-studio/generate', {
    method: 'POST',
    body: JSON.stringify({ adminToken: localStorage.getItem(TOKEN_KEY) || '', payload, worldId, saveToLibrary }),
  });
  renderPreview(data);
}

document.getElementById('admin-configure').addEventListener('click', () => authAction('configure').catch((e) => alert(e.message)));
document.getElementById('admin-login').addEventListener('click', () => authAction('login').catch((e) => alert(e.message)));
document.getElementById('admin-redeem').addEventListener('click', () => authAction('redeem').catch((e) => alert(e.message)));
document.getElementById('admin-status-refresh').addEventListener('click', () => refreshStatus().catch((e) => alert(e.message)));
document.getElementById('campaign-form').addEventListener('submit', (event) => { event.preventDefault(); generate(false).catch((e) => alert(e.message)); });
document.getElementById('save-campaign-library').addEventListener('click', () => generate(true).catch((e) => alert(e.message)));

void loadOptions();
void refreshStatus();
