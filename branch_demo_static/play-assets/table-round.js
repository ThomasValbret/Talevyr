/* Table commands reuse table.js capabilities, revisions and error handling. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  let readingDeadline=0, pacingReason='';
  let busy=false, yieldPending=false, lastTyping=0, lastInputAt=0, knowledgeSignature='', privateContext='';
  let statusUntil=0, automationPending=false;
  function status(text){$('table-pacing-status').textContent=text;statusUntil=Date.now()+12000;}
  const fr=()=>!(state.live.view?.state?.config?.language || 'fr').startsWith('en');
  const say=(a,b)=>fr()?a:b;
  async function command(op, body={}) {
    const sid=currentSessionId(), actorId=currentActorId();
    if (!sid || !actorId) throw new Error(say('Rejoignez votre personnage.','Join your character first.'));
    return getJson(`/api/play/sessions/${sid}/round/${op}`,{method:'POST',body:JSON.stringify({actorId,...body})});
  }
  function knowledgeSource(row) {
    const labels={observed_fact:['Observation acquise','Learned observation'],reported_statement:['Propos rapportés','Reported statement'],hypothesis:['Hypothèse','Hypothesis'],document:['Document consulté','Read document'],known_information:['Information connue — nature non précisée','Known information — kind unspecified'],own_biography:['Votre biographie','Your biography'],world_public:['Cadre connu','Known setting'],character_sheet:['Votre fiche','Your sheet'],character_brief:['Votre situation','Your situation'],own_objective:['Votre objectif','Your objective'],scenario_knowledge:['Connaissance du cadre','Setting knowledge'],shared_knowledge:['Information partagée','Shared information']};
    const pair=labels[row.source]||labels[{observation:'observed_fact',testimony:'reported_statement',hypothesis:'hypothesis',document:'document'}[row.informationKind]];
    let label=pair?say(...pair):say('Savoir accessible à votre personnage','Knowledge available to your character');
    const id=row.attributedToActorId;if(id){const roster=Object.values(state.live.view?.state?.actors||{}).filter(Array.isArray).flat();const name=roster.find(a=>a.id===id)?.name;if(name)label+=' · '+say('selon ','according to ')+name;}
    return label;
  }
  function renderKnownWorldConsequences(bundle) {
    const list=$('known-world-consequence-list');if(!list)return;
    list.replaceChildren();
    // The server supplies the character's known versions. A stale projection
    // must never be relabelled as the next character's knowledge.
    const projection=state.live.view;
    const matching=!!currentActorId() && bundle?.actorId===currentActorId()
      && (!projection?.sessionId || projection.sessionId===currentSessionId())
      && (!projection?.view?.actorId || projection.view.actorId===currentActorId());
    const rows=matching && Array.isArray(bundle.records)
      ?bundle.records.filter(row=>['location_state','commitment'].includes(row?.family) && row.value && typeof row.value==='object'):[];
    function add(parent,tag,text,className='') {
      const element=document.createElement(tag);element.textContent=text;if(className)element.className=className;parent.append(element);return element;
    }
    if(!rows.length){add(list,'p',matching?say('Aucun état matériel ni engagement connu n’est disponible.','No known material state or commitment is available.'):say('Informations du personnage indisponibles ou en attente.','Character information is unavailable or pending.'),'hint');return;}
    const roster=Object.values(state.live.view?.state?.actors||{}).filter(Array.isArray).flat();
    const terms=value=>(typeof value==='string'?[value]:Array.isArray(value)?value.filter(v=>typeof v==='string'):[]).filter(v=>v.trim()).slice(0,6);
    for(const row of rows){
      const value=row.value,details=document.createElement('details');details.className='recent-item known-world-consequence';list.append(details);
      if(row.family==='location_state'){
        add(details,'summary',value.label || say('Lieu connu','Known place'));
        const labels={stable:['Stable','Stable'],damaged:['Endommagé','Damaged'],partial:['Réparation partielle','Partially repaired'],partially_repaired:['Réparation partielle','Partially repaired'],repaired:['Réparé','Repaired'],restored:['Rétabli','Restored'],functional:['Fonction rétablie','Function restored'],operational:['Fonction rétablie','Function restored'],destroyed:['Détruit','Destroyed'],blocked:['Bloqué','Blocked']};
        const condition=typeof value.condition==='string'?value.condition:'';
        add(details,'p',say('État : ','State: ')+(labels[condition]?say(...labels[condition]):condition || say('non précisé','unspecified')));
        add(details,'p',value.accessible===true?say('Accès possible.','Access is possible.'):value.accessible===false?say('Accès fermé.','Access is closed.'):say('Accès non précisé.','Access is unspecified.'));
        for(const text of terms(value.transformations))add(details,'p',text);
      }else{
        add(details,'summary',value.text || value.label || say('Engagement connu','Known commitment'));
        const labels={offered:['Offre — pas encore acceptée','Offer — not yet accepted'],active:['Accepté — à accomplir','Accepted — not yet fulfilled'],fulfilled:['Accompli','Fulfilled'],broken:['Rompu','Broken'],cancelled:['Annulé','Cancelled']};
        add(details,'p',labels[value.status]?say(...labels[value.status]):say('État non précisé','State unspecified'));
        const promisor=roster.find(actor=>actor.id===value.promisorActorId)?.name;
        if(promisor)add(details,'p',say('Engagement de : ','Commitment by: ')+promisor);
        if(typeof value.offerText==='string' && value.offerText.trim())add(details,'p',say('Offre enregistrée — texte d’origine : ','Recorded offer — original contribution: ')+value.offerText);
        for(const [field,label] of [['limits',say('Limite : ','Limit: ')],['conditions',say('Condition : ','Condition: ')],['scope',say('Portée : ','Scope: ')]]){
          for(const text of terms(value[field]))add(details,'p',label+text);
        }
      }
      add(details,'p',say('Version connue de votre personnage.','Version known by your character.'),'hint');
    }
  }
  function renderKnowledge() {
    const nextContext=currentSessionId()+':'+currentActorId();
    if(nextContext!==privateContext) { $('knowledge-question').value='';knowledgeSignature='';privateContext=nextContext; }
    const k=state.live.view?.view?.knowledge || {entries:[],answers:[]};
    const consequences=state.live.view?.view?.canonicalConsequences;
    const signature=JSON.stringify([k,consequences,state.live.view?.sessionId,state.live.view?.view?.actorId,fr()]);if(signature===knowledgeSignature)return;knowledgeSignature=signature;
    renderKnownWorldConsequences(consequences);
    $('knowledge-entries').innerHTML=k.entries.map(r=>`<details class="knowledge-entry"><summary>${escapeHtml(r.title)}</summary><p class="knowledge-source">${escapeHtml(knowledgeSource(r))}</p><p>${escapeHtml(r.text).replace(/\n/g,'<br/>')}</p><button type="button" class="secondary small-button" data-knowledge-topic="${escapeHtml(r.id)}">${say('Interroger ce sujet','Ask about this topic')}</button></details>`).join('');
    $('knowledge-answers').innerHTML=k.answers.slice().reverse().map(r=>`<article class="knowledge-answer"><span class="private-tag">${say('Privé · MJ','Private · GM')}</span><h4>${escapeHtml(r.question)}</h4><p>${escapeHtml(r.answer).replace(/\n/g,'<br/>')}</p>${r.evidence?.length?`<button type="button" class="secondary small-button" data-share-knowledge="${escapeHtml(r.id)}">${say('Dire cela au groupe','Tell the group')}</button>`:''}</article>`).join('');
    for(const button of document.querySelectorAll('[data-knowledge-topic]'))button.onclick=()=>ask(button.dataset.knowledgeTopic);
    for(const button of document.querySelectorAll('[data-share-knowledge]'))button.onclick=async()=>{
      button.disabled=true;try{await command('share',{answerId:button.dataset.shareKnowledge});$('knowledge-status').textContent=say('Connaissance partagée à voix haute aux personnages présents.','Knowledge shared aloud with the characters present.');await refreshLiveMirror({silent:true});}catch(e){$('knowledge-status').textContent=e.message;}finally{button.disabled=false;}
    };
  }
  async function ask(topicId='') {
    const text=$('knowledge-question').value.trim() || (topicId?say('Que sais-je sur ce sujet ?','What do I know about this?'):'');
    if(!text || $('knowledge-ask').disabled)return;
    $('knowledge-ask').disabled=true;
    try {const result=await command('question',{text,topicId});
      if(state.live.view?.view)state.live.view.view.knowledge=result.knowledge;
      renderKnowledge();$('knowledge-status').textContent=say('Réponse privée, sans avancer le tour.','Private answer; the turn has not advanced.');
      if($('knowledge-question').value.trim()===text)$('knowledge-question').value='';
    } catch(e) {$('knowledge-status').textContent=e.message;}
    finally {$('knowledge-ask').disabled=false;}
  }
  $('knowledge-ask').onclick=()=>ask();
  $('knowledge-question').addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){e.preventDefault();void ask();}});
  async function typing() {
    if(Date.now()-lastTyping<4000 || !currentActorId())return;lastTyping=Date.now();
    try {await command('activity',{typing:true});}catch(_){/* The actual command reports connection errors. */}
  }
  for(const input of [$('table-declaration-input'),$('knowledge-question')]) {
    input.addEventListener('input',()=>{lastInputAt=Date.now();void typing();});
    input.addEventListener('focus',()=>{if(input.value.trim()){lastInputAt=Date.now();void typing();}});
  }
  function renderPacing() {
    if(busy || yieldPending || state.declarationPending || state.rollPending || Date.now()<statusUntil)return;
    const remaining=Math.max(0,Math.ceil((readingDeadline-Date.now())/1000));
    const labels={paused:say('Initiatives IA en pause.','AI initiatives paused.'),
      preparation:say('Préparation en cours.','Preparation in progress.'),
      scene_finished:say('Cette scène est terminée.','This scene is complete.'),
      roll:say('Un jet est attendu sur le plateau. La parole reste ouverte.','A roll is waiting on the tray. You can still speak.'),
      clarification:say('Une déclaration attend une précision.','A declaration needs clarification.'),
      typing:say('Un joueur écrit ; les compagnons attendent.','A player is typing; companions are waiting.'),
      human_turn:say('Tour humain : jouez ou laissez la main.','Human turn: act or yield.'),
      human_floor:say('La parole est aux joueurs. Écrivez ou laissez la main.','The floor is yours. Write or yield.'),
      human_reply:say('Un personnage joueur est interpellé ; les initiatives automatiques attendent une réponse ou un passage de main.','A player character has been addressed; automatic initiatives await a reply or a yield.'),
      ready:say('Un compagnon pourra prendre une initiative.','A companion may take an initiative.')};
    $('table-pacing-status').textContent=pacingReason==='reading' && remaining>0
      ?say(`Temps de lecture : encore ${remaining} s. Vous pouvez intervenir.`,`Reading time: ${remaining} s. You can still act.`)
      :(labels[pacingReason] || labels.ready);
  }
  $('table-reading-seconds')?.addEventListener('change',async()=>{
    const select=$('table-reading-seconds');select.disabled=true;
    try{await command('pacing',{readingSeconds:Number(select.value)});await refreshLiveMirror({silent:true});}
    catch(e){$('table-pacing-status').textContent=e.message;}
    finally{select.disabled=false;}
  });
  $('table-auto-ai').onchange=async()=>{const enabled=$('table-auto-ai').checked;automationPending=true;$('table-auto-ai').disabled=true;try{await command('automation',{enabled});await refreshLiveMirror({silent:true});}catch(e){$('table-pacing-status').textContent=e.message;}finally{automationPending=false;$('table-auto-ai').disabled=false;}};
  $('table-yield').onclick=async()=>{
    if(yieldPending)return;yieldPending=true;$('table-yield').disabled=true;
    status(say('Votre demande est enregistrée ; fin de la réponse en cours si nécessaire…','Your request is queued; waiting for any current reply…'));
    try {const result=await command('yield');status(result.oppositionCancelled?say('Opposition suspendue sans conséquence.','Contest suspended without consequence.'):say('Vous laissez la main. Les compagnons pourront agir après une courte pause.','You yield the floor. Companions may act after a short pause.'));await refreshLiveMirror({silent:true});}
    catch(e){status(e.message);}
    finally{yieldPending=false;$('table-yield').disabled=false;}
  };
  async function tick() {
    renderKnowledge();
    if(document.hidden || !currentActorId() || busy || yieldPending || state.declarationPending || state.rollPending || !$('table-auto-ai').checked)return;
    const active=document.activeElement;
    if((active===$('table-declaration-input') || active===$('knowledge-question')) && active.value.trim() && Date.now()-lastInputAt<30000){await typing();return;}
    if(state.live.view?.lobby?.phase!=='in_play')return;
    busy=true;
    try {const result=await command('auto');if(result.advanced){$('table-pacing-status').textContent=say('Un compagnon a agi. La parole revient aux joueurs.','A companion acted. The floor returns to the players.');await refreshLiveMirror({silent:true});}}
    catch(e){if(e.status!==409){$('table-auto-ai').checked=false;$('table-pacing-status').textContent=say('Initiatives automatiques mises en pause : ','Automatic initiatives paused: ')+e.message;}}
    finally{busy=false;}
  }
  window.addEventListener('talevyr:context',()=>{
    renderKnowledge();const pacing=state.live.view?.view?.tablePacing || {};
    if(!automationPending)$('table-auto-ai').checked=pacing.autoEnabled!==false;
    if($('table-reading-seconds') && !$('table-reading-seconds').disabled)$('table-reading-seconds').value=String(pacing.readingSeconds || 45);
    pacingReason=pacing.reason || '';readingDeadline=Date.now()+1000*(pacing.waitSeconds || 0);renderPacing();
  });
  window.setInterval(renderPacing,1000);
  window.setInterval(()=>void tick(),5000);
  window.talevyrRound={renderKnowledge,renderPacing,ask,tick};
})();
