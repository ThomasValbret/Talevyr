/* Connections are reusable; the browser persists references, never API secrets. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const contexts = new Map();
  const modelCache = new Map();
  let credentials = [], environment = {}, initialized = false, embeddingProof = '', dialogContext;
  const esc = escapeHtml;
  const fixed = provider => ['openai', 'ollama_cloud'].includes(provider);
  const signature = c => JSON.stringify([c.provider.value, c.base.value, c.ref.value]);
  const dispatch = field => field?.dispatchEvent(new Event('change', {bubbles: true}));
  const endpointOf = c => fixed(c.provider.value) ? providerMeta(c.provider.value).defaultBaseUrl || '' : c.base.value || providerMeta(c.provider.value).defaultBaseUrl || '';
  const matches = (key, c) => key.provider === c.provider.value && key.baseUrl.replace(/\/$/, '') === endpointOf(c).replace(/\/$/, '');

  async function api(path, data, method = 'POST') {
    const response = await fetch(`/api/play/settings/${path}`, {method, cache:'no-store', headers:{'Content-Type':'application/json', 'X-Talevyr-Settings':'1'}, ...(data === undefined ? {} : {body:JSON.stringify(data)})});
    const result = await response.json();
    if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Réglage refusé par le serveur.');
    return result;
  }
  const connection = c => ({provider:c.provider.value, baseUrl:endpointOf(c), apiKeyEnv:c.ref.value});
  const hasKey = c => credentials.some(key => key.id === c.ref.value && matches(key,c)) || Boolean(!c.ref.value.startsWith('talevyr-key:') && environment[c.provider.value]);
  const canList = c => !providerMeta(c.provider.value).requiresApiKeyEnv || hasKey(c);

  function choices(c) {
    const current = c.choice.value || c.restoredChoice || (c.id === 'primary' ? c.ref.value : 'inherit');
    const list = credentials.filter(key => matches(key, c));
    c.choice.replaceChildren();
    c.choice.add(new Option(c.id === 'primary' ? (environment[c.provider.value] ? 'Clé déjà configurée sur le serveur' : 'Choisir une clé enregistrée') : 'Même connexion que le MJ, si possible', c.id === 'primary' ? '' : 'inherit'));
    list.forEach(key => c.choice.add(new Option(key.label, key.id)));
    if (environment[c.provider.value] && c.id !== 'primary') c.choice.add(new Option('Clé configurée sur le serveur', ''));
    if ([...c.choice.options].some(option => option.value === current)) c.choice.value = current;
    else if (c.id === 'primary' && list.length) c.choice.value = list[0].id;
    else if (current.startsWith('talevyr-key:')) {
      c.choice.add(new Option('Clé absente — choisir une autre clé', current)); c.choice.value = current;
    }
    c.restoredChoice = '';
  }

  function sync(c, {defaults = false} = {}) {
    const previous = signature(c);
    const primary = contexts.get('primary');
    const inherit = c.id === 'embedding' ? $('embedding-inherit')?.checked : c.inherit?.checked;
    if (inherit && primary) {
      const changed = c.provider.value !== primary.provider.value;
      c.provider.value = primary.provider.value; c.base.value = endpointOf(primary); c.ref.value = primary.ref.value;
      c.choice.value = 'inherit';
      if (c.id !== 'embedding') c.model.value = primary.model.value;
      else if (changed) c.model.value = '';
      if (c.id === 'embedding' && c.provider.value === 'openai' && !c.model.value) c.model.value = 'text-embedding-3-small';
    }
    if (c.inherit) {c.root.hidden=Boolean(inherit);c.provider.closest('label').hidden=Boolean(inherit);}
    const meta = providerMeta(c.provider.value);
    if (fixed(c.provider.value) || defaults || !c.base.value) c.base.value = meta.defaultBaseUrl || '';
    choices(c);
    if (c.choice.value === 'inherit') {
      const primary = contexts.get('primary');
      c.ref.value = primary && c.provider.value === primary.provider.value && endpointOf(c) === endpointOf(primary)
        ? primary.ref.value : (credentials.find(key => matches(key,c))?.id || meta.defaultApiKeyEnv || '');
    } else c.ref.value = c.choice.value || meta.defaultApiKeyEnv || '';
    c.urlWrap.hidden = fixed(c.provider.value);
    c.endpoint.textContent = fixed(c.provider.value) ? 'Adresse officielle configurée automatiquement' : 'Service local ou adresse personnalisée';
    const localNoKey = ['ollama','lm_studio','llama_cpp'].includes(c.provider.value) && !credentials.some(key=>matches(key,c));
    c.keyWrap.hidden = localNoKey;
    c.optionalKey.hidden = !localNoKey;
    c.keyState.textContent = hasKey(c) ? (c.choice.value === 'inherit' ? 'Connexion partagée : aucune clé à ressaisir.' : 'Clé disponible sur cette installation.') : meta.requiresApiKeyEnv ? 'Ajoutez une clé pour consulter les modèles.' : 'Aucune clé requise par défaut pour ce service.';
    c.remove.hidden = !c.choice.value.startsWith('talevyr-key:');
    showModel(c);
    if (previous !== signature(c)) invalidate(c);
  }
  function syncAll() {
    const primary = contexts.get('primary'); if (primary) sync(primary);
    for (const c of contexts.values()) if (c !== primary && c.root.isConnected) sync(c);
    refreshMemoryVisibility();
    updateLaunchReadiness();
  }
  function invalidate(c) {
    if (c.id === 'primary') {
      state.providerValidation = {ok:false, token:'', fingerprint:'', status:'changed'};
      renderProviderTruth();
    } else if (c.id === 'embedding') embeddingProof = '';
    else if (c.card?.hasAttribute('data-ai-launch-slot')) resetAiLaunchCardValidation(c.card);
    renderAiLaunchPlanSummary(); updateLaunchReadiness();
  }
  function showModel(c, models = modelCache.get(signature(c))) {
    const current = c.model.value;
    c.models.replaceChildren(new Option('Choisir un modèle…', ''));
    if (Array.isArray(models)) {
      const preferred = models.filter(row => c.id === 'embedding' ? row.kind === 'embedding' : row.kind === 'text');
      const other = c.specialized.checked ? models.filter(row => !preferred.includes(row)) : [];
      const hidden = models.length - preferred.length - other.length;
      c.status.textContent = models.length ? `${preferred.length + other.length} modèles proposés${hidden ? ` · ${hidden} modèles spécialisés masqués` : ''}. Le test vérifie celui que vous choisissez.` : 'Aucun modèle renvoyé par ce fournisseur.';
      for (const [title, rows] of [['Modèles proposés',preferred], ['Autres modèles disponibles · compatibilité à tester',other]]) {
        if (!rows.length) continue;
        const group = document.createElement('optgroup'); group.label = title;
        rows.forEach(row=>group.append(new Option(row.id,row.id))); c.models.append(group);
      }
    }
    if (current && ![...c.models.options].some(row=>row.value===current)) c.models.add(new Option(`${current} · à vérifier`,current));
    c.models.value = current;
    c.manual.value = current;
  }
  async function loadModels(c, force=false) {
    if (!canList(c)) {c.status.textContent='Ajoutez ou sélectionnez une clé pour afficher les modèles.'; return;}
    const sig = signature(c);
    if (!force && Array.isArray(modelCache.get(sig))) {showModel(c); return;}
    const request = (c.request || 0) + 1; c.request = request;
    c.refresh.disabled = true; c.status.textContent='Lecture des modèles disponibles…';
    try {
      const result = await api('models', connection(c));
      if (sig !== signature(c) || request !== c.request || !c.root.isConnected) return;
      modelCache.set(sig,result.models); showModel(c,result.models);
    } catch(error) {
      if (sig === signature(c) && request === c.request) c.status.textContent=error.message;
    } finally { if (request === c.request) c.refresh.disabled=false; }
  }
  function addControl(parent, tag, attrs={}) {
    const el=document.createElement(tag); Object.assign(el,attrs); parent.append(el); return el;
  }
  function mount({id,provider,model,base,ref,card,anchor}) {
    if (contexts.has(id) && contexts.get(id).root.isConnected) return contexts.get(id);
    const root=document.createElement('div'); root.className='provider-connection'; anchor.after(root);
    // Retain the original fields for all existing serialization and engine wiring.
    for (const field of [model,base,ref]) {field.closest('label').hidden=true;}
    root.innerHTML=`<div class="provider-connection-heading"><span class="connection-dot"></span><span data-endpoint></span></div>
      <div data-key-wrap><label><span>Connexion enregistrée</span><select data-credential-choice></select></label><div class="connection-actions"><button type="button" class="secondary small-button" data-add-key>Saisir une clé API</button><button type="button" class="ghost-button" data-remove-key hidden>Oublier cette clé</button></div></div>
      <button type="button" class="secondary small-button" data-optional-key hidden>Ce service demande une clé</button><p class="hint" data-key-state></p>
      <label class="model-choice"><span>${id==='embedding'?'Modèle d’embeddings':'Modèle de langage'}</span><select data-model-choice aria-label="${id==='embedding'?'Modèle d’embeddings':id==='primary'?'Modèle du MJ':'Modèle de cette IA'}"></select></label>
      <div class="connection-actions"><button type="button" class="secondary small-button" data-refresh-models>Actualiser les modèles</button><span role="status" class="hint" data-model-status>La liste provient du fournisseur.</span></div>
      <details class="connection-advanced"><summary>Réglages de connexion avancés</summary><label class="checkbox-row"><input type="checkbox" data-specialized-models /> Afficher aussi les modèles spécialisés ou de compatibilité inconnue</label><label data-url-wrap><span>Adresse du service</span><input type="url" data-url placeholder="http://127.0.0.1:1234/v1" /></label><label><span>Modèle non proposé dans la liste</span><input type="text" data-manual-model placeholder="Identifiant exact du modèle" /></label><p class="hint">Utile pour un modèle privé ou un service compatible OpenAI. La validation reste nécessaire.</p></details>`;
    const c={id,root,provider,model,base,ref,card};
    c.specialized=root.querySelector('[data-specialized-models]');
    c.specialized.onchange=()=>showModel(c);
    for(const [key,selector] of Object.entries({choice:'[data-credential-choice]',keyWrap:'[data-key-wrap]',optionalKey:'[data-optional-key]',keyState:'[data-key-state]',remove:'[data-remove-key]',endpoint:'[data-endpoint]',models:'[data-model-choice]',refresh:'[data-refresh-models]',status:'[data-model-status]',urlWrap:'[data-url-wrap]',url:'[data-url]',manual:'[data-manual-model]'})) c[key]=root.querySelector(selector);
    c.choice.id=`${id}-credential-choice`;
    if(card) c.choice.setAttribute('data-ai-slot-credential-choice','');
    c.models.dataset.noDraft='true'; c.manual.dataset.noDraft='true'; c.url.dataset.noDraft='true';
    contexts.set(id,c);
    c.choice.addEventListener('change',()=>{if(c.id==='embedding' && c.choice.value!=='inherit')$('embedding-inherit').checked=false;syncAll(); invalidate(c); void loadModels(c);});
    provider.addEventListener('change',()=>{if(c.id==='embedding' && $('embedding-inherit'))$('embedding-inherit').checked=false;c.model.value='';c.ref.value='';c.choice.value='';sync(c,{defaults:true});c.url.value=c.base.value;syncAll();invalidate(c);void loadModels(c);});
    c.models.addEventListener('change',()=>{model.value=c.models.value;c.manual.value=model.value;dispatch(model);syncAll();invalidate(c);});
    c.manual.addEventListener('change',()=>{model.value=c.manual.value.trim();showModel(c);dispatch(model);invalidate(c);});
    c.url.addEventListener('change',()=>{base.value=c.url.value.trim();syncAll();dispatch(base);invalidate(c);void loadModels(c);});
    c.refresh.onclick=()=>loadModels(c,true);
    root.querySelector('[data-add-key]').onclick=()=>openKeyDialog(c);
    c.optionalKey.onclick=()=>openKeyDialog(c);
    c.remove.onclick=async()=>{
      if(!confirm('Supprimer cette clé de l’installation ? Les IA et parties qui l’utilisent devront choisir une autre connexion.'))return;
      try{await api(`credentials/${encodeURIComponent(c.choice.value)}`,undefined,'DELETE');await reloadCredentials();syncAll();invalidate(c);dispatch(c.choice);}
      catch(error){c.status.textContent=error.message;}
    };
    sync(c); c.url.value=c.base.value; return c;
  }
  async function reloadCredentials() {
    const result=await api('credentials',undefined,'GET'); credentials=result.credentials;environment=result.environment;
  }
  function openKeyDialog(c) {
    dialogContext=c; $('provider-key-title').textContent=`Ajouter une clé · ${providerMeta(c.provider.value).label || c.provider.value}`;
    $('provider-key-label').value='Clé principale';$('provider-key-secret').value='';$('provider-key-error').textContent='';
    $('provider-key-dialog').showModal();$('provider-key-secret').focus();
  }
  function refreshMemoryVisibility() {
    const panel=$('embedding-settings-fields'); if(panel) panel.hidden=!els.embeddingEnabled.checked;
    $('embedding-test-status').textContent = !els.embeddingEnabled.checked ? 'La mémoire textuelle reste active, sans appel d’embeddings.' : embeddingProof===embeddingFingerprint() ? 'Connexion embeddings testée avec succès.' : 'Mémoire sémantique activée. Le test est conseillé ; la recherche textuelle prend le relais si le modèle manque ou ne répond pas.';
  }
  function embeddingFingerprint() {const c=contexts.get('embedding');return c?signature(c)+'|'+c.model.value:'';}
  function embeddingPlan() {
    const c=contexts.get('embedding');
    return {baseUrl:c?endpointOf(c):'',apiKeyEnv:c?.ref.value||'',inheritPrimary:Boolean($('embedding-inherit')?.checked),instantiation:'provider_vectors_v1'};
  }
  function checklist({providerOk,choices:gameChoices,aiPlan}) {
    if(!initialized)return true;
    const memoryOk=true; // Optional semantic search must never block a playable table.
    const c=contexts.get('primary'); const keyOk=canList(c);
    const rows=[
      ['Paramètres de partie',gameChoices.ok?'Prêts':'À compléter',gameChoices.ok?'Les choix obligatoires sont présents ou confiés aux joueurs.':gameChoices.missing.join(', '),'#campaign-settings',gameChoices.ok],
      ['Connexion du MJ',keyOk?'Prête':'Clé à ajouter',keyOk?'Connexion disponible pour le fournisseur choisi.':'Ajoutez une clé dans le bloc IA.','#campaign-providers',keyOk],
      ['Réponse du MJ',providerOk?'Testée':'À tester',providerOk?'Le modèle a répondu à une courte amorce.':'Choisissez un modèle et cliquez sur Tester le MJ.','#provider-validation-card',providerOk],
      ['Mémoire',els.embeddingEnabled.checked?(embeddingProof===embeddingFingerprint()?'Testée':'Activée · repli texte'):'Texte seul',els.embeddingEnabled.checked?'Les embeddings complètent la recherche textuelle ; elle prend le relais en cas d’erreur.':'Aucun modèle local ni clé supplémentaire nécessaire.','#embedding-launch-section',memoryOk],
      ['IA spécialisées','Facultatif',aiPlan.slots.length>1?`${aiPlan.usable.length} IA validée(s). Les rôles non validés reviennent au généraliste.`:'Un seul MJ suffit pour commencer.','#ai-launch-section',true],
    ];
    const root=$('launch-readiness-summary');
    root.className='launch-readiness-summary launch-checklist';
    root.innerHTML=`<h3>Avant de créer la partie</h3><div class="launch-checklist-table"><table><thead><tr><th>À vérifier</th><th>État</th><th>Action</th></tr></thead><tbody>${rows.map(([title,status,detail,href,ok])=>`<tr><td><strong>${esc(title)}</strong><small>${esc(detail)}</small></td><td><span class="check-status ${ok?'ready':'pending'}">${esc(status)}</span></td><td><a href="${href}">${ok?'Voir':'Compléter'}</a></td></tr>`).join('')}</tbody></table></div><p class="hint">Le monde, le scénario et les fiches se préparent ensuite dans le salon. Les joueurs n’ont pas besoin de fournir une clé.</p>`;
    return memoryOk && keyOk;
  }
  function mountSlots() {
    for(const card of els.aiLaunchSecondarySlots.querySelectorAll('[data-ai-launch-slot]')) {
      mount({id:card.dataset.aiLaunchSlot,card,provider:card.querySelector('[data-ai-slot-provider]'),model:card.querySelector('[data-ai-slot-model]'),base:card.querySelector('[data-ai-slot-base-url]'),ref:card.querySelector('[data-ai-slot-api-key-env]'),anchor:card.querySelector('[data-ai-slot-provider]').closest('label')});
    }
  }
  function mountPool(container) {
    for (const card of container.querySelectorAll('[data-provider-slot]')) {
      const provider=card.querySelector('[data-slot-provider]');
      const c=mount({id:`pool-${container.id}-${card.dataset.providerSlot}`,card,provider,model:card.querySelector('[data-slot-model]'),base:card.querySelector('[data-slot-base-url]'),ref:card.querySelector('[data-slot-api-key-env]'),anchor:provider.closest('label')});
      c.inherit=card.querySelector('[data-slot-inherit]');
      c.inherit.onchange=()=>syncAll();sync(c);
    }
  }
  function restored() {
    mountSlots();
    for(const c of contexts.values()) {sync(c);showModel(c);c.url.value=c.base.value;}
    embeddingProof=''; refreshMemoryVisibility(); updateLaunchReadiness();
    const primary = contexts.get('primary');
    if (primary && hasKey(primary)) void loadModels(primary);
  }
  async function init() {
    if(initialized)return;
    mount({id:'primary',provider:els.setupForm.provider,model:els.setupForm.model,base:els.setupForm.baseUrl,ref:els.setupForm.apiKeyEnv,anchor:els.setupForm.provider.closest('label')});
    const embedding=$('embedding-launch-section');
    embedding.querySelector('summary').textContent='Mémoire de la partie';
    embedding.querySelector('p').textContent='La partie conserve les faits et les conséquences. Les embeddings permettent aussi de retrouver les souvenirs par leur sens. La connexion du MJ est partagée par défaut ; vous pouvez choisir un autre modèle ou une autre clé ici.';
    embedding.insertAdjacentHTML('beforeend','<label class="checkbox-card"><span>Même fournisseur et même clé que l’IA principale</span><input id="embedding-inherit" type="checkbox" checked /></label>');
    $('embedding-inherit').addEventListener('change',syncAll);
    const fields=embedding.querySelector('.form-grid');
    const toggle=els.embeddingEnabled.closest('label');fields.before(toggle);fields.id='embedding-settings-fields';
    const ref=addControl(addControl(fields,'label',{hidden:true}),'input',{type:'hidden',id:'embedding-key-reference'});
    const base=addControl(addControl(fields,'label',{hidden:true}),'input',{type:'hidden',id:'embedding-base-url'});
    mount({id:'embedding',provider:els.embeddingProvider,model:els.embeddingModel,base,ref,anchor:els.embeddingProvider.closest('label')});
    fields.insertAdjacentHTML('beforeend','<div class="embedding-check"><button type="button" class="secondary" id="test-embedding">Tester la mémoire</button></div>');
    embedding.insertAdjacentHTML('beforeend','<p id="embedding-test-status" role="status" class="hint"></p>');
    // Keep technical tuning out of the normal setup.
    const advanced=document.createElement('details'); advanced.innerHTML='<summary>Réglages de recherche</summary>';advanced.className='connection-advanced'; fields.append(advanced);
    for(const field of [els.embeddingMemoryMode,els.embeddingRetrievalMode,els.embeddingTopK,els.embeddingChunkSize])advanced.append(field.closest('label'));
    $('test-embedding').onclick=async()=>{
      const c=contexts.get('embedding'), fingerprint=embeddingFingerprint(), button=$('test-embedding');
      if(!c.model.value){$('embedding-test-status').textContent='Choisissez un modèle d’embeddings.';return;}
      button.disabled=true; $('embedding-test-status').textContent='Test de la connexion mémoire…';
      try{await api('embedding-test',{...connection(c),model:c.model.value});if(fingerprint===embeddingFingerprint())embeddingProof=fingerprint;refreshMemoryVisibility();}
      catch(error){embeddingProof='';$('embedding-test-status').textContent=error.message;}
      finally{button.disabled=false;updateLaunchReadiness();}
    };
    els.embeddingEnabled.addEventListener('change',()=>{
      if (els.embeddingEnabled.checked && !els.embeddingProvider.value) {els.embeddingProvider.value=els.setupForm.provider.value;dispatch(els.embeddingProvider);}
      refreshMemoryVisibility();updateLaunchReadiness();
    });
    $('validate-provider-button').textContent='Tester le MJ';
    // No redundant automatically-filled environment-variable controls in the normal UI.
    const oldDetails=els.setupForm.baseUrl.closest('details');if(oldDetails){const summary=oldDetails.querySelector('summary');summary.removeAttribute('data-i18n');summary.textContent='Créativité du MJ';}
    $('campaign-providers').querySelector('p.hint').textContent='Choisissez le fournisseur, enregistrez sa clé, puis sélectionnez un modèle. Une seule connexion peut alimenter plusieurs IA et la mémoire.';
    initialized=true; mountSlots();
    $('provider-setup-status').hidden=true;
    for (const pool of document.querySelectorAll('#provider-pool-list,#regie-provider-pool-list')) mountPool(pool);
    new MutationObserver(mountSlots).observe(els.aiLaunchSecondarySlots,{childList:true});
    try{await reloadCredentials();syncAll();}catch(error){contexts.get('primary').status.textContent=error.message;}
    window.dispatchEvent(new Event('talevyr:connections-ready'));
    refreshMemoryVisibility();updateLaunchReadiness();
    const primary = contexts.get('primary');
    if (hasKey(primary)) void loadModels(primary);
  }
  document.body.insertAdjacentHTML('beforeend',`<dialog id="provider-key-dialog" aria-labelledby="provider-key-title"><form id="provider-key-form"><h2 id="provider-key-title">Ajouter une clé</h2><p>La clé reste sur cette installation, dans un fichier privé de votre compte système. Elle ne sera pas réaffichée ni copiée dans les sauvegardes de partie.</p><label><span>Clé API</span><input id="provider-key-secret" type="password" autocomplete="off" minlength="8" maxlength="4096" required /></label><details><summary>Nom de cette connexion (facultatif)</summary><label><span>Nom, par exemple « Contribution de Quentin »</span><input id="provider-key-label" maxlength="80" /></label></details><p id="provider-key-error" role="alert"></p><div class="button-row"><button type="submit" id="provider-key-save">Enregistrer la clé</button><button type="button" class="secondary" id="provider-key-cancel">Annuler</button></div></form></dialog>`);
  $('provider-key-cancel').onclick=()=>$('provider-key-dialog').close();
  $('provider-key-dialog').addEventListener('close',()=>{$('provider-key-secret').value='';});
  $('provider-key-form').addEventListener('submit',async event=>{
    event.preventDefault(); const c=dialogContext, sig=signature(c);const button=$('provider-key-save');button.disabled=true;
    try{
      const result=await api('credentials',{provider:c.provider.value,baseUrl:endpointOf(c),label:$('provider-key-label').value,secret:$('provider-key-secret').value});
      $('provider-key-secret').value='';await reloadCredentials();
      if(sig===signature(c)){c.restoredChoice=result.id;c.choice.value='';}
      syncAll();invalidate(c);$('provider-key-dialog').close();dispatch(c.choice);void loadModels(c);
    }catch(error){$('provider-key-error').textContent=error.message;}
    finally{button.disabled=false;}
  });
  window.talevyrProviders={mount,loadModels,embeddingPlan,checklist,restored,mountSlots,mountPool,ready:()=>initialized};
  const start = () => void init().catch(() => {
    const status = $('provider-setup-status'); status.hidden=false;
    status.textContent='Le formulaire de connexion n’a pas pu démarrer. Rechargez la page pour réessayer ; vos paramètres enregistrés sont conservés.';
  });
  window.addEventListener('talevyr:setup-ready',start);
  if(state.setupReady)start();
})();
