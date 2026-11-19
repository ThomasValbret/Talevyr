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
    let draft={mode:'scene',expressionMode:'auto',sceneText:'',privateText:'',knowledgeText:''},pending=[];
    const read=key=>{try{return JSON.parse(storage.getItem(key)||'null')}catch(_){return null}};
    const write=(key,value)=>{try{storage.setItem(key,JSON.stringify(value));return true}catch(_){return false}};
    const saved=read(draftKey);if(saved && typeof saved==='object')draft={...draft,...saved};
    if(!['scene','private_question'].includes(draft.mode))draft.mode='scene';
    if(!['auto','declared_intent','roleplay_utterance','table_talk'].includes(draft.expressionMode))draft.expressionMode='auto';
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
    const reconsideration=node(modeBox,'aside',undefined,{id:'beta-intention-reconsideration',hidden:true,'aria-live':'polite'});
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
    function saveDraft(){if(!active)return;draft.expressionMode=String($('table-expression-class')?.value||draft.expressionMode||'auto');draft[draft.mode==='scene'?'sceneText':'privateText']=input.value;if(question)draft.knowledgeText=question.value;write(draftKey,draft)}
    function restoreDraft(){input.value=String(draft[draft.mode==='scene'?'sceneText':'privateText']||'');if(question)question.value=String(draft.knowledgeText||'');if($('table-expression-class'))$('table-expression-class').value=draft.expressionMode;try{applyDeclarationAidState()}catch(_){}}
    function renderReconsideration(){
      reconsideration.replaceChildren();reconsideration.hidden=!draft.supersedes;
      if(!draft.supersedes)return;
      const original=rows.find(r=>r.id===draft.supersedes);
      const question=original?.interpretation?.question;
      node(reconsideration,'strong',question?'Intention à préciser avant un nouvel envoi':'Intention à réexaminer avant un nouvel envoi');
      node(reconsideration,'p',original?.text||'Texte initial conservé dans votre reçu d’origine.');
      node(reconsideration,'p',question?'Choisissez Parole ou Action, ou précisez votre texte, puis confirmez ce nouvel envoi. Rien n’a encore été exécuté ; le reçu et le texte d’origine restent conservés.':'La situation ou le contexte de cet envoi a changé. Relisez la table, puis confirmez ce texte ou adaptez-le ci-dessous. L’intention initiale reste conservée; cette décision créera un nouvel envoi lié, sans rejouer l’ancienne commande.');
      if(question)node(reconsideration,'p',question);
      for(const change of draft.reconsiderationChanges||[])node(reconsideration,'p',change);
      if(original?.originalKnownPosition)node(reconsideration,'p','Votre position connue lors du dépôt : '+original.originalKnownPosition);
      const position=draft.reconsiderationPosition;
      if(position)node(reconsideration,'p','Votre position dans la projection relue : '+position);
      if(original?.historicalBranch||original?.native&&original.native!==ctx.native)node(reconsideration,'p','Le reçu initial appartient à une branche antérieure. Seul le nouvel envoi sera rattaché à la branche affichée.');
      const unlink=node(reconsideration,'button','Quitter la reprise et garder ce brouillon',{type:'button',class:'secondary'});
      unlink.onclick=()=>{clearReconsideration();saveDraft();renderReconsideration();updateControls();message('Brouillon conservé. Un éventuel envoi sera indépendant de cette intention.');};
    }
    function clearReconsideration(){delete draft.supersedes;delete draft.reconsiderationRevision;delete draft.reconsiderationPosition;delete draft.reconsiderationChanges;}
    function knownChanges(original,current){
      const previous=original.contextAtDeposit||{},world=current.state||{},out=[];
      if(previous.sceneId&&world.scene?.id&&previous.sceneId!==world.scene.id)out.push('Vous consultez maintenant une autre scène.');
      const position=current.view?.locations?.playerLocation;
      if(original.originalKnownPosition&&position&&original.originalKnownPosition!==position)out.push('La position connue de votre personnage a changé.');
      const roster=new Map(Object.values(world.actors||{}).filter(Array.isArray).flat().filter(a=>a&&a.id).map(a=>[a.id,a]));
      for(const[id,before]of Object.entries(previous.targets||{})){
        const now=roster.get(id);
        if(before&&!now)out.push('Votre destinataire ou cible n’apparaît plus dans votre projection actuelle.');
        else if(before&&now){
          if(before.presence!==(now.presence||'present'))out.push('La présence visible de votre destinataire ou cible a changé.');
          if(before.lifeStatus!==(now.lifeStatus||'alive'))out.push('L’état visible de votre destinataire ou cible a changé.');
          if(before.location&&now.currentLocation&&before.location!==now.currentLocation)out.push('La position connue de votre destinataire ou cible a changé.');
        }
      }
      return [...new Set(out)];
    }
    function updateControls(){
      const valid=sameContext();mode.disabled=!active||Boolean(draft.supersedes);
      help.textContent=mode.value==='private_question'?'Privé : question sur le savoir de votre personnage, pas une action secrète. Votre réponse ne sera pas partagée sans une action distincte.':'Audience : toute la table par le parcours normal de la scène, même si vous vous adressez à un personnage précis. La réception seule ne publie pas encore une conséquence.';
      if(active){send.disabled=busy||!valid||!input.value.trim();send.textContent=draft.supersedes?'Confirmer cette intention adaptée':mode.value==='private_question'?'Déposer la question privée':'Déposer à la table';send.setAttribute('aria-busy',String(busy));input.disabled=!valid;}
      const aids=$('table-declaration-aids');if(aids)aids.hidden=mode.value==='private_question';
      const nature=$('table-intention-mode');if(nature)nature.hidden=mode.value==='private_question';
      if($('table-expression-class'))$('table-expression-class').disabled=!active||mode.value==='private_question';
      if($('knowledge-ask'))$('knowledge-ask').disabled=busy||!valid;
    }
    function relinquish(text){
      if(!active)return;active=false;generation++;clearInterval(timer);input.value='';input.disabled=true;send.disabled=true;
      if(question)question.value='';for(const id of ['knowledge-entries','knowledge-answers'])$(id)?.replaceChildren();
      rows=[];list.replaceChildren();reconsideration.replaceChildren();reconsideration.hidden=true;mode.disabled=true;if($('table-expression-class'))$('table-expression-class').disabled=true;message(text);
    }
    function parseDate(value){const d=new Date(typeof value==='number'?value*1000:value);return Number.isFinite(d.getTime())?d:null}
    function formatDate(value){const d=parseDate(value);return d?new Intl.DateTimeFormat('fr-FR',{dateStyle:'short',timeStyle:'long'}).format(d):'Date non disponible'}
    function resultText(row){if(typeof row.result?.text==='string')return row.result.text;return typeof row.resultSummary==='string'?row.resultSummary:''}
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
        if(row.type==='scene'&&row.interpretation){const i=row.interpretation,labels={auto:'Auto',declared_intent:'Action / tentative',roleplay_utterance:'Parole en jeu',table_talk:'Parole hors jeu'};node(details,'p',i.origin==='legacy_non_attested'?'Le mode choisi n’a pas été conservé pour cet ancien envoi.':'Votre choix : '+(labels[i.mode]||'à vérifier')+'.');if(i.retainedClass)node(details,'p','Traitement retenu : '+(labels[i.retainedClass]||'à préciser')+'.');if(i.question)node(details,'p',i.question);}
        node(details,'time','Reçue le '+formatDate(row.receivedAt));if(row.contentRedacted)node(details,'p','Des secrets techniques ont été expurgés avant l’enregistrement. Le texte enregistré ci-dessus est celui transmis au moteur.');if(row.reason)node(details,'p',row.reason);
        const text=resultText(row);if(text){node(details,'h4',row.type==='private_question'?'Réponse privée':row.historicalBranch?'Résultat historique en lecture seule':'Résultat ou décision');node(details,'p',text);if(row.result?.provenance==='simulation')node(details,'small','Réponse issue d’une simulation de recette.');else if(row.result?.provenance==='not_attested')node(details,'small','Provenance fournisseur non attestée.');}
        if(row.status==='done'&&!row.historicalBranch&&row.native===ctx.native){const b=node(details,'button',row.type==='private_question'?'Consulter mes savoirs':'Consulter le récit et les dés',{type:'button',class:'secondary'});b.onclick=()=>{document.querySelector('[data-table-pane="'+(row.type==='private_question'?'knowledge':'story')+'"]')?.click();if(sameContext()&&row.native===ctx.native)requestNativeRefresh();};}
        if(row.status==='done'&&(row.historicalBranch||row.native!==ctx.native))node(details,'p','Résultat conservé dans sa branche d’origine. Aucune ouverture ni actualisation automatique de la branche courante.');
        if(row.canCancel){const b=node(details,'button','Annuler avant traitement',{type:'button',class:'secondary'});b.onclick=()=>void cancel(row,b);}
        if(row.supersedes)node(details,'p','Nouvelle intention liée au reçu initial : '+row.supersedes);
        if(row.supersededBy)node(details,'p','Intention reprise explicitement dans le reçu : '+row.supersededBy+'. Son texte initial reste conservé ici.');
        if(row.status==='needs_confirmation'){
          if(row.canReformulate&&row.actorId===ctx.actor){const b=node(details,'button',row.interpretation?.question?'Préciser mon intention':'Relire la situation puis adapter',{type:'button',class:'secondary'});b.onclick=()=>void reconsider(row,b);}
          else if(!row.supersededBy)node(details,'p','Conservez ce reçu. Une demande déjà engagée ou liée à un autre personnage ne peut pas être confirmée ni rejouée depuis ce bouton.');
        }
        if(row.status==='uncertain')node(details,'p','Ne renvoyez pas une nouvelle commande : le service doit réconcilier le reçu existant. Aucun nouvel appel n’est lancé par cette consultation.');
        node(details,'small','Référence de suivi : '+row.id);
      }
      if(!rows.length&&!pending.length)node(list,'p','Aucune contribution reçue pour votre compte dans cette partie.');
      renderReconsideration();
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
      if(mode.value===envelope.type && input.value===envelope.text && (envelope.type!=='scene'||JSON.stringify(scenePayload(envelope.text))===JSON.stringify(envelope.payload))){input.value='';if(envelope.supersedes===draft.supersedes)clearReconsideration();window.dispatchEvent(new CustomEvent('talevyr:declaration-accepted'));}
      if(envelope.type==='private_question' && question?.value===envelope.text)question.value='';
      saveDraft();renderReconsideration();updateControls();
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
      if(typeof declarationScenePayload==='function')return declarationScenePayload(text);
      // Compatibility with a standalone durable client: carry only the same
      // control choice, never attempt another classification of the text.
      const s=nativeState(),assisted=Boolean(s?.ui?.assistedDeclaration),selected=String($('table-expression-class')?.value||'auto');
      const expressionMode=['auto','declared_intent','roleplay_utterance','table_talk'].includes(selected)?selected:'auto';
      return {expressionMode,expressionClass:'auto',addressedToActorId:assisted?String($('table-addressed-actor')?.value||''):'',targetActorId:assisted&&['auto','declared_intent'].includes(expressionMode)?String($('table-mechanical-target')?.value||''):''};
    }
    async function submit(type=mode.value,topicId='',fromKnowledge=false){
      if(!sameContext()){message('Votre contexte de personnage a changé. Rouvrez cette partie depuis le portail; aucun envoi redirigé.');return}
      if(busy)return;
      const text=String(fromKnowledge?(question?.value||(topicId?'Que sais-je sur ce sujet ?':'')):input.value);
      if(!text.trim())return;
      if(type==='private_question'&&!topicId&&!text.trim().endsWith('?')){message('Ce mode attend une question sur vos connaissances. Ajoutez une question explicite; aucune conversion en action publique.');return}
      const rev=!fromKnowledge&&draft.supersedes?draft.reconsiderationRevision:revision();if(!Number.isInteger(rev)||rev<0){message('Lisez d’abord la projection de votre personnage. Votre brouillon est conservé.');return}
      saveDraft();const payload=type==='private_question'?(topicId?{topicId}:{}):scenePayload(text);
      const supersedes=fromKnowledge?'':String(draft.supersedes||'');
      let envelope=pending.find(e=>e.type===type&&e.text===text&&JSON.stringify(e.payload)===JSON.stringify(payload)&&String(e.supersedes||'')===supersedes);
      if(!envelope){envelope={id:crypto.randomUUID(),native:ctx.native,actorId:ctx.actor,type,text,revision:rev,payload,audience:type==='private_question'?'private_self':'table',...(supersedes?{supersedes}:{})};pending.push(envelope);if(!write(pendingKey,pending)){pending=pending.filter(e=>e.id!==envelope.id);message('Le navigateur ne peut pas conserver l’identifiant de cet envoi. Rien n’a été envoyé; gardez votre texte et autorisez le stockage local.');return}}
      render();await transmit(envelope);
    }
    async function reconsider(row,button){
      if(!sameContext()||busy||!row.canReformulate||row.actorId!==ctx.actor)return;
      if(input.value.trim()&&input.value.trim()!==row.text){message('Votre brouillon actuel est conservé. Copiez-le ou videz-le avant de reprendre une autre intention.');return}
      button.disabled=true;const cycle=generation;
      try{
        // refreshLiveMirror deliberately swallows network errors. Obtain the
        // protected projection itself so "relue" means an actual successful
        // response, not a best-effort refresh or a cached sync counter.
        const current=await api('/engine/api/play/sessions/'+encodeURIComponent(ctx.native)+'/view?actorId='+encodeURIComponent(ctx.actor)+'&seatId='+encodeURIComponent(ctx.seat||''));
        if(!active||generation!==cycle||!sameContext())return;
        const reviewedRevision=current?.authority?.revision;
        if(!Number.isInteger(reviewedRevision)||reviewedRevision<0)throw Error('Projection non attestée');
        draft.mode=row.type;mode.value=row.type;draft.supersedes=row.id;
        if(row.type==='scene')draft.expressionMode=['auto','declared_intent','roleplay_utterance','table_talk'].includes(row.interpretation?.mode)?row.interpretation.mode:'auto';
        draft.reconsiderationRevision=reviewedRevision;
        draft.reconsiderationPosition=String(current?.view?.locations?.playerLocation||'');
        draft.reconsiderationChanges=knownChanges(row,current);
        draft[row.type==='scene'?'sceneText':'privateText']=row.text;restoreDraft();saveDraft();renderReconsideration();updateControls();
        input.focus();input.scrollIntoView?.({block:'center',behavior:'smooth'});
        message('Projection relue. Vérifiez ou modifiez votre intention, puis confirmez explicitement le nouvel envoi. Rien n’a encore été envoyé.');
      }catch(_){if(active&&generation===cycle)message('La situation actuelle n’a pas pu être relue. L’intention initiale reste conservée; aucun nouvel envoi.');}
      finally{if(active)button.disabled=false}
    }
    async function cancel(row,button){
      if(!active)return;button.disabled=true;const cycle=generation;
      try{const result=await api('/contributions/'+encodeURIComponent(row.id)+'/cancel',{method:'POST',body:'{}'});if(!active||generation!==cycle)return;const fresh=result.contribution||result;rows=rows.map(r=>r.id===row.id?fresh:r);render();message(fresh.status==='cancelled'?'Annulation enregistrée avant traitement.':'Le traitement a déjà commencé; aucun effet ou coût ne peut être effacé par cette demande.');}
      catch(e){if(active&&generation===cycle)message(e.message)}finally{if(active)button.disabled=false}
    }
    mode.onchange=()=>{saveDraft();draft.mode=mode.value;restoreDraft();saveDraft();updateControls()};
    $('table-expression-class')?.addEventListener('change',()=>{saveDraft();updateControls()});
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
    refresh.onclick=()=>void poll();restoreDraft();renderReconsideration();updateControls();onContext();render();void poll();timer=window.setInterval(()=>{if(!document.hidden)void poll()},pollMilliseconds);
    return {submit,poll,destroy:()=>relinquish('Suivi fermé.'),context:Object.freeze({...ctx}),getPending:()=>pending.map(e=>({...e}))};
  }
  window.talevyrContributions={install,labels:Object.freeze({...LABELS})};
})();
