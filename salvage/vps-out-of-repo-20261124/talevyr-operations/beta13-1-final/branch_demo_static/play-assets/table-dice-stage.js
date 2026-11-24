/* One explicit gesture starts one authoritative roll. Animation is not a result. */
(() => {
  const $=id=>document.getElementById(id);
  let lastResult='', audio, context='', rendered='', seenRoll='', dismissedRoll='', seenTime=0;
  const fr=()=>!(state.live.view?.state?.config?.language || 'fr').startsWith('en');
  const say=(a,b)=>fr()?a:b;
  const dismissedKey=()=> 'talevyr:dice-dismissed:'+context;
  function readDismissed(){try{return window.sessionStorage.getItem(dismissedKey())||'';}catch(_){return '';}}
  function saveDismissed(){try{window.sessionStorage.setItem(dismissedKey(),dismissedRoll);}catch(_){/* Optional UI preference. */}}
  function pending(rows) {
    const stage=$('table-dice-stage'), content=$('table-dice-stage-content');
    if (!stage || !content) return;
    const nextContext=currentSessionId()+':'+currentActorId();
    if(context!==nextContext){context=nextContext;lastResult='';rendered='';seenRoll='';dismissedRoll=readDismissed();seenTime=0;}
    const saved=state.live.view?.view?.lastOwnRoll;
    if(saved?.actorId===currentActorId() && rollKey(saved)!==seenRoll && rollKey(saved)!==dismissedRoll && (!seenRoll || Date.parse(saved.createdAt)>seenTime)) remember(saved);
    const own=rows.filter(r=>!r.actorId || r.actorId===currentActorId());
    const oppositions=state.live.view?.view?.socialOppositions || [];
    stage.hidden=!own.length && !lastResult && !oppositions.length;
    const waiting=oppositions.filter(o=>o.sourceActorId===currentActorId()).map(o=>`<p class="dice-stage-waiting">${escapeHtml(say(`Votre jet attend la défense de ${o.defenderName}. Aucune conséquence appliquée.`,`Your roll awaits ${o.defenderName}'s defense. No consequence applied.`))}</p>`).join('');
    const html=(own.length?'':lastResult)+waiting+own.map(r=>`<div class="dice-stage-request"><p><strong>${escapeHtml(r.formula || '')}</strong> · ${escapeHtml(r.reason || say('Cette tentative attend votre jet.','This attempt is waiting for your roll.'))}<br><span class="hint">${say('Vous pouvez aussi retirer la tentative avec « Tour fini ».','You can also withdraw with “Yield the floor”.')}</span></p><button type="button" data-stage-roll="${escapeHtml(r.id)}" ${state.rollPending?'disabled':''}>${state.rollPending?say('Lancer en cours…','Rolling…'):say('Lancer les dés','Roll dice')}</button></div>`).join('')+(oppositions.length?`<button type="button" class="secondary" id="dice-stage-cancel" ${state.rollPending?'disabled':''}>${say('Suspendre cette opposition','Suspend this contest')}</button>`:'');
    // Polling must not replace the button between pointer-down and pointer-up.
    if(html===rendered)return;
    content.innerHTML=html;rendered=html;
    for (const button of content.querySelectorAll('[data-stage-roll]')) button.onclick=()=>void rollPendingRequest(button.dataset.stageRoll).catch(error=>setTableActionStatus('error','Jet non appliqué',error.message));
    $('dice-stage-cancel')?.addEventListener('click',()=>{$('dice-stage-cancel').disabled=true;$('table-yield')?.click();});
    $('dice-stage-dismiss')?.addEventListener('click',()=>{dismissedRoll=seenRoll;saveDismissed();lastResult='';pending(state.live.view?.view?.pendingRollRequests || []);});
  }
  function sound() {
    if (!$('table-dice-sound')?.checked) return;
    try {
      const Audio=window.AudioContext || window.webkitAudioContext;
      if (!Audio) return;
      audio ||= new Audio(); void audio.resume();
      for (let n=0;n<5;n++) {
        const oscillator=audio.createOscillator(), gain=audio.createGain(), time=audio.currentTime+n*.075;
        oscillator.type='triangle';oscillator.frequency.value=160+n*55;
        gain.gain.setValueAtTime(.10,time);gain.gain.exponentialRampToValueAtTime(.001,time+.07);
        oscillator.connect(gain);gain.connect(audio.destination);oscillator.start(time);oscillator.stop(time+.08);
      }
    } catch (_) { /* Sound is optional; the roll remains usable. */ }
  }
  const rollKey=roll=>String(roll.id || roll.requestId || roll.createdAt || '')+':'+String(roll.total);
  function remember(roll) {
    seenRoll=rollKey(roll);
    seenTime=Date.parse(roll.createdAt) || Date.now();
    const outcomes={'success':'Réussite','failure':'Échec','mishap':'Échec critique','mixed success':'Réussite partielle','strong success':'Réussite forte','critical success':'Réussite critique'};
    const outcome=roll.outcome?` · ${escapeHtml(fr() ? outcomes[roll.outcome] || roll.outcome : roll.outcome)}`:'';
    lastResult=`<div class="dice-result"><span>${say('Votre jet','Your roll')} · ${escapeHtml(roll.formula || '')}</span><strong>${escapeHtml((roll.rolls || []).join(' · '))}</strong><span>Total : ${escapeHtml(String(roll.total ?? ''))}${outcome}</span><button type="button" class="secondary" id="dice-stage-dismiss">${say('Fermer','Dismiss')}</button></div>`;
  }
  function result(payload, requestId='') {
    const truth=state.live.view?.view?.tableResolutionTruth || {};
    const own=state.live.view?.view?.lastOwnRoll;
    const roll=[payload.view?.lastOwnRoll,payload.roll,payload.entry,own,truth.actorId===currentActorId()?truth.roll:null].find(r=>r && (!r.actorId || r.actorId===currentActorId()) && (!requestId || r.requestId===requestId));
    if (roll && (roll.total!==undefined || roll.rolls?.length)) {
      remember(roll);
    } else lastResult=`<p>${say('Jet enregistré. Consultez le récit pour son état.','Roll recorded. Check the log for its status.')}</p>`;
    pending(state.live.view?.view?.pendingRollRequests || []);
  }
  window.talevyrDice={pending,sound,result};
  pending(state.live.view?.view?.pendingRollRequests || []);
})();
