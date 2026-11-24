const $ = (id) => document.getElementById(id);

function splitCsv(value) {
  return String(value || '').split(',').map((item) => item.trim()).filter(Boolean);
}

function renderSummary(payload) {
  const root = $('memory-cluster-summary');
  const cluster = payload?.memoryCluster || payload;
  if (!cluster) {
    root.innerHTML = '<div class="muted">No memory cluster loaded yet.</div>';
    return;
  }
  const rows = (cluster.collections || []).map((item) => `
    <div class="list-card">
      <strong>${item.title}</strong>
      <div class="muted">${item.kind} · ${item.entryCount || 0} entrées</div>
      <div class="muted">${(item.description || '').slice(0, 220)}</div>
    </div>
  `).join('');
  const runtime = payload?.memoryRuntime || cluster.memoryRuntime || {};
  const runtimeLine = runtime.activeBackend
    ? `<div class="hint">Runtime: ${runtime.activeBackend} · ${runtime.adapterStatus || 'fallback'} · topK ${runtime.effectiveTopK ?? 6} · chunk ${runtime.chunkSize ?? 900}</div>`
    : '';
  root.innerHTML = `<div class="hint">Total entries: ${cluster.totalEntries || 0}</div>${runtimeLine}${rows || '<div class="muted">No collections.</div>'}`;
  const select = $('memory-collection-key');
  select.innerHTML = (cluster.collections || []).map((item) => `<option value="${item.key}">${item.title}</option>`).join('');
}

async function fetchJson(url, options = {}) {
  const sessionId = String(url.match(/\/api\/play\/sessions\/([^/?]+)/)?.[1] || '').trim();
  let capability = '';
  try { if (sessionId) capability = window.localStorage.getItem(`graphwrite_rpg_operator_capability:${decodeURIComponent(sessionId)}`) || ''; } catch (_) {}
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(capability ? { 'X-Table-Capability': capability } : {}), ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 || response.status === 403) throw new Error('Autorisez d’abord cette partie comme hôte depuis l’écran de jeu, puis réessayez.');
    throw new Error(data?.detail || response.statusText || 'Request failed');
  }
  return data;
}

$('memory-load').addEventListener('click', async () => {
  const sessionId = $('memory-session-id').value.trim();
  if (!sessionId) return;
  const data = await fetchJson(`/api/play/sessions/${sessionId}/memory`);
  renderSummary(data);
});

$('memory-ingest').addEventListener('click', async () => {
  const sessionId = $('memory-session-id').value.trim();
  if (!sessionId) return;
  const payload = {
    collectionKey: $('memory-collection-key').value,
    title: $('memory-title').value.trim() || 'Untitled memory note',
    text: $('memory-body').value,
    tags: splitCsv($('memory-tags').value),
    sourceKind: 'note',
    sourceLabel: $('memory-source-label').value.trim(),
  };
  const data = await fetchJson(`/api/play/sessions/${sessionId}/memory/ingest`, { method: 'POST', body: JSON.stringify(payload) });
  $('memory-ingest-result').innerHTML = `<div class="list-card"><strong>${data.ingested.title}</strong><div class="muted">${data.ingested.chunkCount} chunks created.</div></div>`;
  renderSummary(data);
});

$('memory-search').addEventListener('click', async () => {
  const sessionId = $('memory-session-id').value.trim();
  if (!sessionId) return;
  const payload = {
    query: $('memory-query').value,
    tags: splitCsv($('memory-search-tags').value),
    topK: 10,
  };
  const data = await fetchJson(`/api/play/sessions/${sessionId}/memory/search`, { method: 'POST', body: JSON.stringify(payload) });
  const root = $('memory-search-results');
  const items = data?.search?.items || [];
  root.innerHTML = items.map((item) => `
    <div class="list-card">
      <strong>${item.title}</strong>
      <div class="muted">${item.collectionTitle} · score ${item.score} · ${item.fallbackCategory || 'context'}</div>
      <div>${item.fallbackSummary || item.snippet}</div>
      ${(item.grepMatches || []).map((match) => `<div class="muted">grep L${match.line}: ${match.text}</div>`).join('')}
    </div>
  `).join('') || '<div class="muted">No matching memory yet.</div>';
});
