/* Beta durable reception. The inbox is not a second game engine or canonical log. */
(() => {
  'use strict';
  const LABELS={received:'Reçue durablement',waiting:'En attente',dispatching:'En cours',done:'Traitée',needs_confirmation:'Intervention requise',cancelled:'Annulée avant traitement',uncertain:'Issue incertaine'};
  function install({ctx,account,request=window.fetch.bind(window),storage=window.localStorage,pollMilliseconds=2000}) {
    if(ctx.costs || !ctx.actor || document.getElementById('beta-contributions'))return null;
    const $=id=>document.getElementById(id),input=$('table-declaration-input'),send=$('table-send-declaration'),question=$('knowledge-question');
    if(!input || !send)return null;
    const base='/api/beta/spaces/'+encodeURIComponent(ctx.space)+'/parties/'+encodeURIComponent(ctx.party);
    const scope=[account.id,ctx.space,ctx.party,ctx.native,ctx.actor].map(encodeURIComponent).join(':');
    const draftKey='talevyr:contribution-draft:'+scope,pendingKey='talevyr:contribution-pending:'+scope;
    let active=true,busy=false,polling=false,firstContext=false,timer=0,rows=[],generation=0,refreshing=false,renderSignature="";
    let draft={mode:'scene',sceneText:'',privateText:'',knowledgeText:''},pending=[];
    const read=key=>{try{return JSON.parse(storage.getItem(key)||'null')}catch(_){return null}};
    const write=(key,value)=>{try{storage.setItem(key,JSON.stringify(value));return true}catch(_){return false}};
    const saved=read(draftKey);if(saved && typeof saved==='object')draft={...draft,...saved};
    if(!['scene','private_question'].includes(draft.mode))draft.mode='scene';
    const stored=read(pendingKey);if(Array.isArray(stored))pending=stored.filter(e=>e && e.native===ctx.native && e.actorId===ctx.actor && typeof e.id==='string');
    function nativeState(){try{return state}catch(_){return null}}
    function sameContext(){
      if(!active)return false;
      try{return currentSessionId()===ctx.native && currentActorId()===ctx.actor}catch(_){return false}
    }
    function revision(){const s=nativeState();return Number(s?.live?.view?.authority?.revision ?? s?.authorityRevision ?? -1)}
    function node(parent,tag,text,attrs={}){const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,String(v));parent.append(e);return e}
    const style=node(document.head,'style',`#beta-contribution-mode-box{display:grid;gap:.45rem;margin:.6rem 0}#beta-contribution-mode-box select{width:100%;max-width:100%;padding:.6rem}#beta-contributions{margin:1rem 0;padding:.9rem;border:1px solid var(--line,#a6aaa3);border-radius:.65rem;max-width:100%;box-sizing:border-box}#beta-contributions h3{margin:.2rem 0 .7rem}#beta-contributions p{overflow-wrap:anywhere;white-space:pre-wrap}#beta-contribution-list{display:grid;gap:.65rem;max-height:22rem;overflow-y:auto;overscroll-behavior:contain}#beta-contribution-list article{padding:.65rem;border:1px solid var(--line,#a6aaa3);border-radius:.45rem;min-width:0}#beta-contribution-list summary{overflow-wrap:anywhere;cursor:pointer}#beta-contributions .contribution-controls{display:flex;gap:.5rem;flex-wrap:wrap}#beta-contributions button{white-space:normal}#beta-contributions small{overflow-wrap:anywhere}#beta-contributions time{font-size:.85em;opacity:.8}#beta-contribution-status{min-height:1.5em}#beta-contribution-mode-box [hidden]{display:none!important}`);
    const modeBox=document.createElement('div');modeBox.id='beta-contribution-mode-box';input.before(modeBox);
    const modeLabel=node(modeBox,'label','Mode de contribution');const mode=node(modeLabel,'select',undefined,{id:'beta-contribution-mode'});
    node(mode,'option','Parole ou intention en scène',{value:'scene'});node(mode,'option','Question privée sur mes connaissances',{value:'private_question'});mode.value=draft.mode;
    const help=node(modeBox,'p','',{id:'beta-contribution-audience',class:'hint'});input.setAttribute('aria-describedby',(input.getAttribute('aria-describedby')||'')+' beta-contribution-audience');input.maxLength=2000;
    const panel=document.createElement('section');panel.id='beta-contributions';panel.setAttribute('aria-label','Suivi privé de mes contributions');
    // Receipts remain readable even while the native scene projection is loading.
    // The native play section starts hidden and may wait behind a resolution.
    const main=document.querySelector('main.table-portal-grid');
    if(main)main.before(panel);else document.body.append(panel);
    node(panel,'h3','Mes contributions');node(panel,'p','Votre suivi personnel pour '+(ctx.partyName||'cette partie')+'. Recevoir une contribution ne signifie pas encore appliquer une action.',{class:'hint'});
    const status=node(panel,'p','Chargement de votre suivi…',{id:'beta-contribution-status',role:'status','aria-live':'polite'});
    const controls=node(panel,'div',undefined,{class:'contribution-controls'}),refresh=node(controls,'button','Actualiser le suivi',{type:'button',class:'secondary'});
    const list=node(panel,'div',undefined,{id:'beta-contribution-list'});
    if(question){const qhelp=node(question.parentElement,'p','Question privée : uniquement ce que votre personnage peut savoir. Ce mode ne permet pas une action mécanique secrète. Votre texte et la réponse sont réservés à vous et aux habilitations MJ/audit. Partager une réponse reste une action distincte.',{class:'hint',id:'beta-private-question-help'});question.setAttribute('aria-describedby',qhelp.id);}
    function message(text){if(status.textContent!==text)status.textContent=text;}
    function saveDraft(){if(!active)return;draft[draft.mode==='scene'?'sceneText':'privateText']=input.value;if(question)draft.knowledgeText=question.value;write(draftKey,draft)}
    function restoreDraft(){input.value=String(draft[draft.mode==='scene'?'sceneText':'privateText']||'');if(question)question.value=String(draft.knowledgeText||'')}
    function updateControls(){
      const valid=sameContext();mode.disabled=!active;
      help.textContent=mode.value==='private_question'?'Privé : question sur le savoir de votre personnage, pas une action secrète. Votre réponse ne sera pas partagée sans une action distincte.':'Audience : toute la table par le parcours normal de la scène, même si vous vous adressez à un personnage précis. La réception seule ne publie pas encore une conséquence.';
      if(active){send.disabled=busy||!valid||!input.value.trim();send.textContent=mode.value==='private_question'?'Déposer la question privée':'Déposer à la table';send.setAttribute('aria-busy',String(busy));input.disabled=!valid;}
      const aids=$('table-declaration-aids');if(aids)aids.hidden=mode.value==='private_question';
      if($('knowledge-ask'))$('knowledge-ask').disabled=busy||!valid;
    }
    function relinquish(text){
      if(!active)return;active=false;generation++;clearInterval(timer);input.value='';input.disabled=true;send.disabled=true;
      if(question)question.value='';for(const id of ['knowledge-entries','knowledge-answers'])$(id)?.replaceChildren();
      rows=[];list.replaceChildren();mode.disabled=true;message(text);
    }
    function parseDate(value){const d=new Date(typeof value==='number'?value*1000:value);return Number.isFinite(d.getTime())?d:null}
    function formatDate(value){const d=parseDate(value);return d?new Intl.DateTimeFormat('fr-FR',{dateStyle:'short',timeStyle:'long'}).format(d):'Date non disponible'}
    function resultText(row){if(row.result?.answer?.answer)return row.result.answer.answer;return typeof row.resultSummary==='string'?row.resultSummary:''}
    function render(){
      const nextSignature=JSON.stringify([rows,pending]);if(nextSignature===renderSignature)return;renderSignature=nextSignature;
      const opened=new Set([...list.querySelectorAll('details[open]')].map(e=>e.dataset.contribution));list.replaceChildren();
      for(const envelope of pending.filter(e=>!rows.some(r=>r.id===e.id))){const a=node(list,'article');node(a,'strong','Envoi non confirmé');node(a,'p',envelope.text);node(a,'p','Le reçu HTTP manque. Vérifiez ou renvoyez le même identifiant; ne recréez pas cette contribution.');const retry=node(a,'button','Vérifier / renvoyer le même envoi',{type:'button'});retry.onclick=()=>void transmit(envelope);}
      for(const row of rows){
        const a=node(list,'article',undefined,{'data-contribution-id':row.id,'data-contribution-status':row.status});
        const details=node(a,'details',undefined,{'data-contribution':row.id});details.open=opened.has(row.id)||row.status==='uncertain'||row.status==='needs_confirmation';
        node(details,'summary',(LABELS[row.status]||'État à vérifier')+' · '+(row.type==='private_question'?'Question privée':'Contribution à la table'));
        node(details,'p',row.text);node(details,'p',(row.actorLabel||row.actorName)?('Personnage : '+(row.actorLabel||row.actorName)):(row.actorId===ctx.actor?'Votre personnage associé à cet envoi.':'Personnage antérieurement associé : aucune réattribution à votre personnage actuel.'));node(details,'p',row.audience?.label||(row.type==='private_question'?'Privée : auteur et habilitations MJ/audit.':'Audience : table.'));
        if(row.historicalBranch || row.native!==ctx.native)node(details,'p',row.historicalBranch?'Branche antérieure : cet envoi ne sera pas réattribué à votre branche actuelle.':'Autre branche : ce résultat reste lié à son contexte d’origine, pas à cette page.');
        node(details,'time','Reçue le '+formatDate(row.receivedAt));if(row.contentRedacted)node(details,'p','Des secrets techniques ont été expurgés avant l’enregistrement. Le texte enregistré ci-dessus est celui transmis au moteur.');if(row.reason)node(details,'p',row.reason);
        const text=resultText(row);if(text){node(details,'h4',row.type==='private_question'?'Réponse privée':'Résultat ou décision');node(details,'p',text);}
        if(row.status==='done'&&!row.historicalBranch&&row.native===ctx.native){const b=node(details,'button',row.type==='private_question'?'Consulter mes savoirs':'Consulter le récit et les dés',{type:'button',class:'secondary'});b.onclick=()=>{document.querySelector('[data-table-pane="'+(row.type==='private_question'?'knowledge':'story')+'"]')?.click();if(sameContext()&&row.native===ctx.native)requestNativeRefresh();};}
        if(row.status==='done'&&(row.historicalBranch||row.native!==ctx.native))node(details,'p','Résultat conservé dans sa branche d’origine. Aucune ouverture ni actualisation automatique de la branche courante.');
        if(row.canCancel){const b=node(details,'button','Annuler avant traitement',{type:'button',class:'secondary'});b.onclick=()=>void cancel(row,b);}
        if(row.status==='needs_confirmation')node(details,'p','Relisez la situation. Pour formuler une intention adaptée, créez volontairement une nouvelle contribution; l’ancienne reste conservée.');
        if(row.status==='uncertain')node(details,'p','Ne renvoyez pas une nouvelle commande : le service doit réconcilier le reçu existant. Aucun nouvel appel n’est lancé par cette consultation.');
        node(details,'small','Référence de suivi : '+row.id);
      }
      if(!rows.length&&!pending.length)node(list,'p','Aucune contribution reçue pour votre compte dans cette partie.');
    }
    function requestNativeRefresh(){if(refreshing||!sameContext())return;refreshing=true;try{Promise.resolve(refreshLiveMirror({silent:true})).catch(()=>{}).finally(()=>{refreshing=false})}catch(_){refreshing=false}}
    async function api(path,options={}){
      const r=await request(base+path,{...options,headers:{'Content-Type':'application/json',...(options.headers||{})}});
      let value;try{value=await r.json()}catch(_){value={}}
      if(!r.ok){if(r.status===401||r.status===403)relinquish('Votre accès a été retiré ou votre session a expiré. Les données du suivi ont été retirées.');const e=new Error(typeof value.detail==='string'?value.detail:value.detail?.message||'Demande non confirmée. Votre texte est conservé.');e.status=r.status;throw e;}return value;
    }
    async function poll(){
      if(!active||polling)return;polling=true;const cycle=generation;
      try{
        const value=await api('/contributions');if(!active||generation!==cycle)return;
        const previous=new Map(rows.map(r=>[r.id,r.status]));rows=Array.isArray(value.contributions)?value.contributions:[];
        const acknowledged=pending.filter(e=>rows.some(r=>r.id===e.id));for(const e of acknowledged)clearAcknowledged(e);pending=pending.filter(e=>!rows.some(r=>r.id===e.id));write(pendingKey,pending);render();
        message('Suivi actualisé. Les envois reçus restent conservés pendant l’attente; aucun délai de jeu n’est imposé.');
        if(rows.some(r=>r.native===ctx.native&&!r.historicalBranch&&r.status==='done'&&previous.get(r.id)!=='done'))requestNativeRefresh();
      }catch(e){if(active&&generation===cycle)message('Suivi indisponible : '+e.message+' Les envois non confirmés gardent leur identifiant.');}
      finally{polling=false;}
    }
    function clearAcknowledged(envelope){
      if(mode.value===envelope.type && input.value.trim()===envelope.text && (envelope.type!=='scene'||JSON.stringify(scenePayload(envelope.text))===JSON.stringify(envelope.payload))){input.value='';window.dispatchEvent(new CustomEvent('talevyr:declaration-accepted'));}
      if(envelope.type==='private_question' && question?.value.trim()===envelope.text)question.value='';
      saveDraft();updateControls();
    }
    async function transmit(envelope){
      if(!active||busy||!sameContext())return;busy=true;updateControls();const cycle=generation;
      message('Envoi non confirmé : attente du reçu durable. Votre texte reste conservé.');
      try{
        const receipt=await api('/contributions',{method:'POST',body:JSON.stringify(envelope)});if(!active||generation!==cycle||!sameContext())return;
        const row=receipt.contribution||receipt;rows=[row,...rows.filter(r=>r.id!==row.id)];pending=pending.filter(e=>e.id!==envelope.id);write(pendingKey,pending);render();
        clearAcknowledged(envelope);
        message('Reçue durablement. Votre texte est conservé dans le suivi; le traitement peut encore attendre.');
        if(envelope.type==='private_question'){$('knowledge-status').textContent='Question reçue durablement. Suivez sa réponse dans « Mes contributions ». Aucun partage automatique.';}
      }catch(e){
        if(active&&generation===cycle){if(e.status&&e.status<500){pending=pending.filter(x=>x.id!==envelope.id);write(pendingKey,pending)}render();message(e.message+(e.status&&e.status<500?' Aucun nouvel envoi automatique; votre brouillon reste ici.':' L’envoi reste non confirmé. Utilisez son même identifiant dans le suivi.'));}
      }finally{busy=false;if(active){updateControls();void poll()}}
    }
    function scenePayload(text){
      const s=nativeState(),assisted=Boolean(s?.ui?.assistedDeclaration),selected=String($('table-expression-class')?.value||'auto');
      const addressed=assisted?String($('table-addressed-actor')?.value||''):'';const target=assisted?String($('table-mechanical-target')?.value||''):'';
      let expressionClass=assisted&&selected!=='auto'?selected:'';
      try{expressionClass||=inferDeclarationExpressionClass(text,addressed,target)}catch(_){expressionClass='roleplay_utterance'}
      return {expressionClass,addressedToActorId:addressed,targetActorId:expressionClass==='declared_intent'?target:''};
    }
    async function submit(type=mode.value,topicId='',fromKnowledge=false){
      if(!sameContext()){message('Votre contexte de personnage a changé. Rouvrez cette partie depuis le portail; aucun envoi redirigé.');return}
      if(busy)return;
      const text=String(fromKnowledge?(question?.value.trim()||(topicId?'Que sais-je sur ce sujet ?':'')):input.value.trim());
      if(!text)return;
      if(type==='private_question'&&!topicId&&!text.endsWith('?')){message('Ce mode attend une question sur vos connaissances. Ajoutez une question explicite; aucune conversion en action publique.');return}
      const rev=revision();if(!Number.isInteger(rev)||rev<0){message('Lisez d’abord la projection de votre personnage. Votre brouillon est conservé.');return}
      saveDraft();const payload=type==='private_question'?(topicId?{topicId}:{}):scenePayload(text);
      let envelope=pending.find(e=>e.type===type&&e.text===text&&JSON.stringify(e.payload)===JSON.stringify(payload));
      if(!envelope){envelope={id:crypto.randomUUID(),native:ctx.native,actorId:ctx.actor,type,text,revision:rev,payload,audience:type==='private_question'?'private_self':'table'};pending.push(envelope);if(!write(pendingKey,pending)){pending=pending.filter(e=>e.id!==envelope.id);message('Le navigateur ne peut pas conserver l’identifiant de cet envoi. Rien n’a été envoyé; gardez votre texte et autorisez le stockage local.');return}}
      render();await transmit(envelope);
    }
    async function cancel(row,button){
      if(!active)return;button.disabled=true;const cycle=generation;
      try{const result=await api('/contributions/'+encodeURIComponent(row.id)+'/cancel',{method:'POST',body:'{}'});if(!active||generation!==cycle)return;const fresh=result.contribution||result;rows=rows.map(r=>r.id===row.id?fresh:r);render();message(fresh.status==='cancelled'?'Annulation enregistrée avant traitement.':'Le traitement a déjà commencé; aucun effet ou coût ne peut être effacé par cette demande.');}
      catch(e){if(active&&generation===cycle)message(e.message)}finally{if(active)button.disabled=false}
    }
    mode.onchange=()=>{saveDraft();draft.mode=mode.value;restoreDraft();saveDraft();updateControls()};
    input.addEventListener('input',()=>{saveDraft();updateControls()});question?.addEventListener('input',saveDraft);
    document.addEventListener('click',event=>{
      const t=event.target.closest?.('#table-send-declaration,#knowledge-ask,[data-knowledge-topic]');if(!t)return;
      event.preventDefault();event.stopImmediatePropagation();
      if(t.id==='table-send-declaration')void submit();else void submit('private_question',t.dataset.knowledgeTopic||'',true);
    },true);
    document.addEventListener('keydown',event=>{if(!(event.ctrlKey||event.metaKey)||event.key!=='Enter'||event.isComposing)return;if(event.target!==input&&event.target!==question)return;event.preventDefault();event.stopImmediatePropagation();void(event.target===question?submit('private_question','',true):submit())},true);
    function onContext(){
      if(!active)return;
      if(!sameContext()){if(firstContext)relinquish('Contexte de personnage ou de branche changé. Rouvrez la partie depuis le portail; aucun résultat réattribué.');return}
      if(!firstContext){firstContext=true;restoreDraft()}
      queueMicrotask(updateControls);
    }
    window.addEventListener('talevyr:context',onContext);window.addEventListener('pagehide',()=>{saveDraft();active=false;generation++;clearInterval(timer)});
    refresh.onclick=()=>void poll();restoreDraft();updateControls();onContext();render();void poll();timer=window.setInterval(()=>{if(!document.hidden)void poll()},pollMilliseconds);
    return {submit,poll,destroy:()=>relinquish('Suivi fermé.'),context:Object.freeze({...ctx}),getPending:()=>pending.map(e=>({...e}))};
  }
  window.talevyrContributions={install,labels:Object.freeze({...LABELS})};
})();
