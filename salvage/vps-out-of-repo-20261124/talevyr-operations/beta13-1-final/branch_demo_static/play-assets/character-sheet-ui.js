/* Uses the existing lobby capability, session and optimistic sheet revision. */
(() => {
  'use strict';
  const root=document.getElementById('table-character-creation');if(!root)return;
  const esc=escapeHtml;
  const editor={key:'',own:null,preview:null,dirty:false,busy:false,revision:0,rollSeed:0,randomize:false};
  const current=()=>editor.preview||editor.own;
  const values=()=>Object.fromEntries([...root.querySelectorAll('[data-sheet-stat]')].map(el=>[el.dataset.sheetStat,Number(el.value)]));
  function status(text,error=false){const el=root.querySelector('#sheet-status');if(el){el.textContent=text;el.classList.toggle('bio-error',error);}}
  function request(include=false){const m=current();return {seatId:state.seatId,roleId:root.querySelector('#sheet-role').value||m.build.roleId,
    speciesId:root.querySelector('#sheet-species').value||m.build.speciesId,expectedRevision:editor.revision,
    allocation:include?values():null,rollSeed:editor.rollSeed,randomize:editor.randomize};}
  function dirty(){editor.dirty=true;
    if(biographyEditor.character?.ready){biographyEditor.character.ready=false;
      void getJson(`/api/play/sessions/${state.sessionId}/lobby/ready`,{method:'POST',body:JSON.stringify({seatId:state.seatId,ready:false})}).then(renderLobby).catch(e=>status(`Confirmation non retirée : ${e.message}`,true));}
    updateBiographyControls();
  }
  function totals(){const m=current();if(!m?.creation)return;let spent=0,invalid=false;
    for(const a of m.creation.template.attributes){const input=root.querySelector(`[data-sheet-stat="${a.id}"]`);if(!input)continue;
      const value=Number(input.value),bonus=m.sheet.attributes.find(s=>s.id===a.id)?.originBonus||0;
      spent+=(value-a.min)/a.step;
      if(input.value===''||!Number.isInteger(value)||value<a.min||value>a.max||(value-a.min)%a.step||value+bonus<m.sheet.creation.minimums[a.id]||value+bonus>a.max)invalid=true;
      root.querySelector(`[data-stat-total="${a.id}"]`).textContent=String(value+bonus);
    }
    const left=m.creation.template.budget-spent;
    root.querySelector('#sheet-budget').textContent=`${spent} / ${m.creation.template.budget} points répartis · ${left} restants`;
    const save=root.querySelector('#sheet-save');if(save)save.disabled=editor.busy||!editor.dirty||invalid||left!==0;
    updateBiographyControls();
  }
  function details(s){return `<div class="sheet-skills">${s.skills.map(k=>`<div><strong>${esc(k.name)}</strong><span>${k.value}${s.family==='d100'?' %':s.family==='d10_pool'?' dés':''}</span><small>Caractéristique ${k.attributeContribution} · formation ${k.training} · atout ${k.perkBonus}${k.cap===k.value?' · plafond atteint':''}</small></div>`).join('')}</div>
    <h5>Atouts</h5>${s.perks.map(p=>`<p>${esc(p.name)} : ${esc(p.description)}</p>`).join('')}
    <h5>Capacités</h5>${s.powers.map(p=>`<p><strong>${esc(p.name)}</strong> · bonus ${p.bonus} · coût ${p.cost}<br><small>${esc(p.description)}</small></p>`).join('')}`;}
  function lock(){root.querySelectorAll('button,select,input').forEach(el=>{
    if(editor.busy){if(el.dataset.previousDisabled===undefined)el.dataset.previousDisabled=String(el.disabled);el.disabled=true;}
    else if(el.dataset.previousDisabled!==undefined){el.disabled=el.dataset.previousDisabled==='true';delete el.dataset.previousDisabled;}
  });updateBiographyControls();}
  function draw(){const m=current();if(!m?.creation){root.replaceChildren();return;}
    const c=m.creation,s=m.sheet,imposed=c.imposed,fixed=imposed||c.mode!=='point_buy';
    root.innerHTML=`<header class="sheet-heading"><div><h4>La fiche qui sert au jeu</h4><p>${esc(c.worldTitle)} · ${esc(s.profileLabel)} · niveau ${m.build.level}</p></div><span class="chip">${imposed?'Personnage imposé':c.mode==='random'?'Répartition au hasard':c.mode==='fixed'?'Répartition de métier':'Budget de points'}</span></header>
      <p class="hint">${esc(c.scenarioBrief||'')}</p><div class="field-grid">
      <label><span>Métier / rôle</span><select id="sheet-role" ${imposed?'disabled':''}>${c.roles.map(r=>`<option value="${esc(r.id)}" ${r.id===m.build.roleId?'selected':''}>${esc(r.label)}</option>`).join('')}</select></label>
      <label><span>Origine / espèce</span><select id="sheet-species" ${imposed?'disabled':''}>${c.species.map(r=>`<option value="${esc(r.id)}" ${r.id===m.build.speciesId?'selected':''}>${esc(r.label)}</option>`).join('')}</select></label></div>
      <p class="hint">${imposed?'Relisez la fiche et sa biographie, puis confirmez que vous êtes prêt.':'Les minimums du métier et les bonus d’origine sont contrôlés. Un changement de métier ou d’origine prépare une nouvelle base biographique.'}</p>
      <div class="sheet-scroll"><table class="sheet-stats"><thead><tr><th>Caractéristique</th><th>Base</th><th>Origine</th><th>Total</th><th>Minimum</th></tr></thead><tbody>${s.attributes.map(a=>`<tr><th scope="row">${esc(a.name)}</th><td><input aria-label="${esc(a.name)} : valeur de base" data-sheet-stat="${esc(a.id)}" type="number" min="${a.min}" max="${a.max}" step="${a.step}" value="${m.build.allocation[a.id]}" ${fixed?'disabled':''} /></td><td>${a.originBonus>0?'+':''}${a.originBonus}</td><td data-stat-total="${esc(a.id)}">${a.value}</td><td>${s.creation.minimums[a.id]}</td></tr>`).join('')}</tbody></table></div>
      <p id="sheet-budget" class="sheet-budget"></p><details ${imposed?'open':''}><summary>Compétences, atouts et capacités</summary>${details(s)}</details>
      ${imposed?'':`<div class="button-row"><button type="button" id="sheet-random" class="secondary" ${c.mode==='fixed'?'hidden':''}>Répartir au hasard</button><button type="button" id="sheet-save" disabled>Appliquer la fiche</button><button type="button" id="sheet-cancel" class="secondary">Revenir à la fiche enregistrée</button></div>`}
      <p id="sheet-status" class="hint" role="status" aria-live="polite">${editor.dirty?'Modifications à appliquer. Les compétences seront recalculées.':'Fiche enregistrée. Ces valeurs sont utilisées pour les jets.'}</p>`;
    root.querySelectorAll('[data-sheet-stat]').forEach(el=>el.addEventListener('input',()=>{dirty();status('Répartition non enregistrée. Les compétences seront recalculées après application.');totals();}));
    root.querySelector('#sheet-role').addEventListener('change',()=>{const role=c.roles.find(r=>r.id===root.querySelector('#sheet-role').value);const origin=root.querySelector('#sheet-species');if(role.species?.length&&!role.species.includes(origin.value))origin.value=role.species[0];void propose(false);});
    root.querySelector('#sheet-species').addEventListener('change',()=>void propose(false));
    root.querySelector('#sheet-random')?.addEventListener('click',()=>void propose(true));
    root.querySelector('#sheet-save')?.addEventListener('click',()=>void save());
    root.querySelector('#sheet-cancel')?.addEventListener('click',()=>{editor.preview=null;editor.dirty=false;editor.revision=editor.own.build.revision;draw();});
    totals();lock();
  }
  async function propose(randomize){if(editor.busy)return;
    if(biographyEditor.dirty){draw();status('Enregistrez votre bio avant de changer de métier ou de répartition.',true);return;}
    editor.randomize=randomize;editor.rollSeed=randomize?Math.floor(Math.random()*2147483647):0;
    const body=request();editor.busy=true;lock();status('Calcul de la fiche…');
    try{const data=await getJson(`/api/play/sessions/${state.sessionId}/lobby/character/preview`,{method:'POST',body:JSON.stringify(body)});editor.preview=data.character;dirty();editor.busy=false;draw();}
    catch(e){editor.busy=false;draw();status(e.message,true);}finally{editor.busy=false;lock();totals();}
  }
  async function save(){if(editor.busy||!editor.dirty)return;
    if(biographyEditor.dirty){status('Enregistrez votre bio avant d’appliquer la fiche. Un changement de métier ou d’origine remplacera sa base biographique.',true);return;}
    const body=request(true);editor.busy=true;lock();status('Enregistrement…');
    try{const data=await getJson(`/api/play/sessions/${state.sessionId}/lobby/character/save`,{method:'POST',body:JSON.stringify(body)});
      editor.dirty=false;editor.preview=null;editor.busy=false;renderLobby(data);status('Fiche enregistrée. Relisez la bio, puis confirmez que vous êtes prêt.');}
    catch(e){status(e.message,true);}finally{editor.busy=false;lock();totals();}
  }
  function render(data){const own=data?.ownCharacter;if(!own?.sheet||!own.creation)return;
    const key=`${data.sessionId}:${own.actorId}`;
    if(editor.key!==key){editor.key=key;editor.dirty=false;editor.preview=null;}
    editor.own=own;
    if(!editor.dirty&&!editor.busy){editor.preview=null;editor.revision=own.build.revision;draw();}
    else if(own.build.revision!==editor.revision)status('La fiche a changé sur le serveur. Revenez à la fiche enregistrée.',true);
  }
  function liveMarkup(actor){const s=actor.rulesSheet;if(s?.version!=='talevyr_sheet_v1')return '';
    const reserve=(actor.resources||[]).find(r=>r.id==='character_effort');
    return `<details class="tabletop-sheet-details"><summary>Atouts et capacités · niveau ${actor.level||1}</summary>${s.perks.map(p=>`<p><strong>${esc(p.name)}</strong> · ${esc(p.description)}</p>`).join('')}
      ${s.powers.map(p=>`<div class="sheet-live-power"><strong>${esc(p.name)}</strong><p>${esc(p.description)} Coût : ${p.cost}.</p><button type="button" data-character-ability="${esc(p.id)}" ${s.activeAbility||(reserve?.current||0)<p.cost?'disabled':''}>Préparer cette capacité</button></div>`).join('')}
      ${s.activeAbility?`<p class="hint">Capacité en attente : ${esc(s.activeAbility.name)}</p>`:''}<p class="hint">Réserve : ${reserve?.current||0} / ${reserve?.max||0}. Une action de récupération réussie restitue un point.</p></details>`;
  }
  let pendingAbility=false;
  document.addEventListener('click',async event=>{const button=event.target.closest('[data-character-ability]');if(!button||pendingAbility)return;
    pendingAbility=true;button.disabled=true;
    try{await getJson(`/api/play/sessions/${currentSessionId()}/character/ability`,{method:'POST',body:JSON.stringify({actorId:currentActorId(),abilityId:button.dataset.characterAbility})});await refreshLiveMirror();}
    catch(e){setTableActionStatus('error','Capacité non préparée',e.message);button.disabled=false;}finally{pendingAbility=false;}
  });
  window.addEventListener('beforeunload',event=>{if(editor.dirty){event.preventDefault();event.returnValue='';}});
  window.talevyrSheet={render,liveMarkup,pending:()=>editor.dirty||editor.busy};
  if(state.lobby)render(state.lobby);
})();
