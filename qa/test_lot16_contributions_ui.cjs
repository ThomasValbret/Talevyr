/* Explicit presentation fixture: no engine/authority/persistence claim. */
const{test}=require('node:test'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path'),{JSDOM}=require('jsdom');
const ROOT=path.resolve(__dirname,'..'),source=fs.readFileSync(ROOT+'/branch_demo_static/play-assets/table-contributions.js','utf8');
const tick=()=>new Promise(r=>setImmediate(r));
function fixture({storage,account='alice',server}={}){
 const html=fs.readFileSync(ROOT+'/branch_demo_static/table.html','utf8').replace(/<script\b[^>]*>[\s\S]*?<\/script>/g,'');
 const dom=new JSDOM(html,{url:'https://beta.example/play?space=A&party=P',runScripts:'dangerously',pretendToBeVisual:true}),w=dom.window,d=w.document;
 const map=storage||new Map(),store={getItem:k=>map.get(k)||null,setItem:(k,v)=>map.set(k,v)};
 let session='native-1',actor='actor-'+account,refreshes=0,nativePosts=0,n=0;const calls=[];
 const rows=server||[],ctx={space:'A',party:'P',native:session,actor,seat:'seat-'+account,partyName:'La partie de test'};
 w.state={authorityRevision:7,live:{view:{authority:{revision:3},view:{knowledge:{entries:[],answers:[]}}}},ui:{assistedDeclaration:false}};
 w.currentSessionId=()=>session;w.currentActorId=()=>actor;w.inferDeclarationExpressionClass=()=> 'roleplay_utterance';w.refreshLiveMirror=()=>{refreshes++;return Promise.resolve()};
 w.setInterval=()=>1;w.clearInterval=()=>{};Object.defineProperty(w.crypto,'randomUUID',{value:()=>`stable-${account}-${++n}`});
 d.getElementById('table-send-declaration').addEventListener('click',()=>nativePosts++);d.getElementById('knowledge-ask').onclick=()=>nativePosts++;
 let handler=async(url,options={})=>{
  calls.push({url,options,body:options.body?JSON.parse(options.body):null});
  if(options.method==='POST'&&url.endsWith('/cancel')){const row=rows.find(r=>url.includes(r.id));row.status='cancelled';row.canCancel=false;return response(200,row)}
  if(options.method==='POST'){const b=JSON.parse(options.body);let row=rows.find(r=>r.id===b.id);if(!row){row={...b,user:account,seq:rows.length+1,status:'received',receivedAt:1700000000,audience:{label:b.audience==='table'?'Toute la table':'Privée'},nativeCommandId:'native:'+b.id,canCancel:true};rows.push(row)}return response(202,row)}
  return response(200,{contributions:rows.filter(r=>r.user===account)});
 };
 function response(status,body){return {status,ok:status>=200&&status<300,json:async()=>JSON.parse(JSON.stringify(body))}}
 const request=(...args)=>handler(...args);w.eval(source);const ui=w.talevyrContributions.install({ctx,account:{id:account},request,storage:store});
 return {w,d,ui,ctx,rows,calls,map,response,request,replace:f=>{handler=f},get nativePosts(){return nativePosts},get refreshes(){return refreshes},changeContext:()=>{session='native-other';actor='other';w.dispatchEvent(new w.CustomEvent('talevyr:context'))},close:()=>w.close()};
}

test('composer receives202 durably without calling native action or claiming resolution',async()=>{
 const f=fixture();try{await tick();const input=f.d.getElementById('table-declaration-input');input.value='Je parle au gardien.';input.dispatchEvent(new f.w.Event('input'));f.d.getElementById('table-send-declaration').click();await tick();
 assert.equal(f.nativePosts,0);const post=f.calls.find(c=>c.options.method==='POST');assert(post.url.endsWith('/contributions'));assert.equal(post.body.type,'scene');assert.equal(post.body.audience,'table');assert.equal(post.body.revision,3,'uses actual view revision rather than newer sync counter');assert.equal(input.value,'');assert(f.d.getElementById('beta-contribution-list').textContent.includes('Reçue durablement'));assert.equal(f.refreshes,0,'reception alone does not refresh or resolve fiction');
 f.d.getElementById('table-send-declaration').click();assert.equal(f.calls.filter(c=>c.options.method==='POST').length,1);
 }finally{f.close()}
});

test('private mode refuses unsupported action, never falls back to table audience',async()=>{
 const f=fixture();try{await tick();const mode=f.d.getElementById('beta-contribution-mode'),input=f.d.getElementById('table-declaration-input');mode.value='private_question';mode.dispatchEvent(new f.w.Event('change'));input.value='Je frappe le gardien.';input.dispatchEvent(new f.w.Event('input'));await f.ui.submit();assert.equal(f.calls.filter(c=>c.options.method==='POST').length,0);assert.equal(input.value,'Je frappe le gardien.');assert(f.d.getElementById('beta-contribution-status').textContent.includes('aucune conversion'));
 input.value='Que sais-je de ce sceau ?';input.dispatchEvent(new f.w.Event('input'));await f.ui.submit();const b=f.calls.find(c=>c.options.method==='POST').body;assert.equal(b.type,'private_question');assert.equal(b.audience,'private_self');assert.deepEqual(b.payload,{});assert.equal(f.nativePosts,0);
 }finally{f.close()}
});

test('knowledge topic is received privately; sharing and dice keep native controls',async()=>{
 const f=fixture();try{await tick();const topic=f.d.createElement('button');topic.dataset.knowledgeTopic='fact:seal';f.d.getElementById('knowledge-entries').append(topic);topic.click();await tick();const b=f.calls.find(c=>c.options.method==='POST').body;assert.equal(b.type,'private_question');assert.equal(b.payload.topicId,'fact:seal');assert.equal(b.text,'Que sais-je sur ce sujet ?');
 let controls=0;for(const attr of ['data-share-knowledge','data-roll-request-id']){const button=f.d.createElement('button');button.setAttribute(attr,'id');button.onclick=()=>controls++;f.d.body.append(button);button.click()}assert.equal(controls,2);assert.equal(f.calls.filter(c=>c.options.method==='POST').length,1);
 }finally{f.close()}
});

test('lost acknowledgement keeps exactly the same envelope and original revision on retry',async()=>{
 const f=fixture();try{await tick();const original=f.request;let saved,posts=0;f.replace(async(url,opts={})=>{if(opts.method==='POST'){posts++;const b=JSON.parse(opts.body);if(!saved){saved=b;throw Error('simulated lost acknowledgement')}assert.deepEqual(b,saved);return f.response(202,{...b,status:'received',receivedAt:1700000000,canCancel:true})}throw Error('list temporarily unavailable')});
 const input=f.d.getElementById('table-declaration-input');input.value='Ma contribution durable.';input.dispatchEvent(new f.w.Event('input'));await f.ui.submit();assert.equal(input.value,'Ma contribution durable.');assert(f.d.getElementById('beta-contribution-list').textContent.includes('Envoi non confirmé'));f.w.state.live.view.authority.revision=9;await f.ui.submit();assert.equal(posts,2);assert.equal(saved.revision,3);assert.equal(f.ui.getPending().length,0);assert.equal(input.value,'');
 }finally{f.close()}
});

test('saturation refuses admission and preserves the draft',async()=>{
 const f=fixture();try{await tick();f.replace(async(url,opts={})=>opts.method==='POST'?f.response(429,{detail:'Capacité de réception atteinte; attendez une résolution.'}):f.response(200,{contributions:[]}));const input=f.d.getElementById('table-declaration-input');input.value='Mon brouillon saturé';await f.ui.submit();assert.equal(input.value,'Mon brouillon saturé');assert.equal(f.ui.getPending().length,0);assert(f.d.getElementById('beta-contribution-status').textContent.includes('Capacité'));
 }finally{f.close()}
});

test('a late acknowledgement cannot enter another actor/branch context',async()=>{
 const f=fixture();try{await tick();let release;f.replace(async(url,opts={})=>opts.method==='POST'?new Promise(r=>{release=()=>r(f.response(202,{...JSON.parse(opts.body),status:'received'}))}):f.response(200,{contributions:[]}));const input=f.d.getElementById('table-declaration-input');input.value='ALICE-PRIVATE';const sending=f.ui.submit();await tick();f.changeContext();release();await sending;assert.equal(input.value,'');assert.equal(input.disabled,true);assert(!f.d.getElementById('beta-contribution-list').textContent.includes('ALICE-PRIVATE'));assert(f.d.getElementById('beta-contribution-status').textContent.includes('Contexte'));
 }finally{f.close()}
});

test('revoked access removes private results and author-scoped drafts do not cross accounts',async()=>{
 const storage=new Map(),a=fixture({storage});try{await tick();a.d.getElementById('beta-contribution-mode').value='private_question';a.d.getElementById('beta-contribution-mode').dispatchEvent(new a.w.Event('change'));const input=a.d.getElementById('table-declaration-input');input.value='PRIVATE-DRAFT ?';input.dispatchEvent(new a.w.Event('input'));a.replace(async()=>a.response(403,{detail:'Participation retirée'}));await a.ui.poll();assert.equal(input.value,'');assert(input.disabled);assert.equal(a.d.getElementById('beta-contribution-list').textContent,'');}finally{a.close()}
 const b=fixture({storage,account:'bob'});try{await tick();assert.equal(b.d.getElementById('table-declaration-input').value,'');assert(!b.d.body.textContent.includes('PRIVATE-DRAFT'))}finally{b.close()}
});

test('results and wait reasons are readable, escaped and cancellation is explicit',async()=>{
 const f=fixture();try{await tick();f.rows.push({id:'received-id',user:'alice',native:f.ctx.native,type:'private_question',text:'Mon sujet ?',status:'waiting',reason:'Un jet humain est attendu.',receivedAt:1700000000,canCancel:true});await f.ui.poll();assert(f.d.getElementById('beta-contribution-list').textContent.includes('Un jet humain'));const cancel=[...f.d.querySelectorAll('#beta-contribution-list button')].find(b=>b.textContent.includes('Annuler'));cancel.click();await tick();assert(f.d.getElementById('beta-contribution-list').textContent.includes('Annulée avant traitement'));
 f.rows[0].status='done';f.rows[0].result={answer:{answer:'<img src=x onerror=alert(1)> témoignage connu'}};await f.ui.poll();assert.equal(f.d.querySelector('#beta-contribution-list img'),null);assert(f.d.getElementById('beta-contribution-list').textContent.includes('<img'));assert.equal(f.refreshes,1);
 }finally{f.close()}
});

test('a next draft survives a slow acknowledgement and rapid double click stays one admission',async()=>{
 const f=fixture();try{await tick();let release,posts=0;f.replace(async(url,opts={})=>{if(opts.method==='POST'){posts++;return new Promise(r=>release=()=>r(f.response(202,{...JSON.parse(opts.body),status:'received'})))}return f.response(200,{contributions:[]})});const input=f.d.getElementById('table-declaration-input');input.value='Première intention';const sending=f.ui.submit();await tick();await f.ui.submit();input.value='Deuxième brouillon, sans envoi';input.dispatchEvent(new f.w.Event('input'));release();await sending;assert.equal(posts,1);assert.equal(input.value,'Deuxième brouillon, sans envoi');
 }finally{f.close()}
});

test('reconnection restores the author draft and original unconfirmed request without sending it',async()=>{
 const shared=new Map(),a=fixture({storage:shared});try{await tick();a.replace(async()=>{throw Error('network unavailable')});const input=a.d.getElementById('table-declaration-input');input.value='Brouillon à retrouver';input.dispatchEvent(new a.w.Event('input'));await a.ui.submit();assert.equal(a.ui.getPending().length,1);}finally{a.close()}
 const b=fixture({storage:shared});try{await tick();assert.equal(b.d.getElementById('table-declaration-input').value,'Brouillon à retrouver');assert.equal(b.ui.getPending().length,1);assert.equal(b.calls.filter(c=>c.options.method==='POST').length,0);assert(b.d.getElementById('beta-contribution-list').textContent.includes('Envoi non confirmé'));}finally{b.close()}
});

test('received contributions remain outside the native scene loading visibility gate',async()=>{
 const f=fixture();try{await tick();const scene=f.d.getElementById('table-play-section');assert(scene.classList.contains('hidden'));const panel=f.d.getElementById('beta-contributions');assert(!panel.closest('#table-play-section'));assert(!panel.closest('.hidden'));assert(panel.isConnected);
 f.rows.push({id:'waiting-context',user:'alice',native:f.ctx.native,actorId:f.ctx.actor,text:'Texte durable pendant le chargement',type:'scene',status:'waiting',receivedAt:1700000000,reason:'Autre résolution en cours.'});await f.ui.poll();assert(panel.textContent.includes('Texte durable pendant le chargement'));assert(scene.classList.contains('hidden'),'reading the receipt does not force a scene projection open');
 }finally{f.close()}
});

test('server historical flag prevents stale-page results from refreshing the current branch',async()=>{
 const f=fixture();try{await tick();f.rows.push({id:'historical-id',user:'alice',native:f.ctx.native,actorId:f.ctx.actor,historicalBranch:true,text:'Intention de la branche initiale',type:'scene',status:'done',receivedAt:1700000000,resultSummary:'Ancien résultat conservé.'});await f.ui.poll();assert.equal(f.refreshes,0);const panel=f.d.getElementById('beta-contribution-list');assert(panel.textContent.includes('Branche antérieure'));assert(panel.textContent.includes('Aucune ouverture'));assert(![...panel.querySelectorAll('button')].some(b=>b.textContent.includes('Consulter le récit')));
 }finally{f.close()}
});

test('stale intention is explicitly reread, edited and linked without resending the original',async()=>{
 const f=fixture();try{await tick();f.rows.push({id:'original-intention17',user:'alice',native:f.ctx.native,actorId:f.ctx.actor,type:'scene',text:'Je parle au gardien.',status:'needs_confirmation',canReformulate:true,canCancel:true,reason:'La situation a changé.',originalKnownPosition:'Archive',contextAtDeposit:{targets:{guard:{location:'Archive',presence:'present',lifeStatus:'alive'}}},receivedAt:1700000000});await f.ui.poll();
 f.replace(async(url,opts={})=>{f.calls.push({url,options:opts,body:opts.body?JSON.parse(opts.body):null});if(url.includes('/engine/'))return f.response(200,{authority:{revision:8},view:{locations:{playerLocation:'Cour'}}});if(opts.method==='POST'){const body=JSON.parse(opts.body);return f.response(201,{...body,user:'alice',status:'received',receivedAt:1700000001,canCancel:true})}return f.response(200,{contributions:f.rows})});
 const button=[...f.d.querySelectorAll('#beta-contribution-list button')].find(b=>b.textContent.includes('Relire la situation'));button.click();await tick();
 assert.equal(f.calls.filter(c=>c.options.method==='POST').length,0);assert.equal(f.d.getElementById('table-declaration-input').value,'Je parle au gardien.');const banner=f.d.getElementById('beta-intention-reconsideration');assert(!banner.hidden);assert(banner.textContent.includes('Archive'));assert(banner.textContent.includes('Cour'));assert(banner.textContent.includes('n’apparaît plus dans votre projection actuelle'));assert(f.d.getElementById('table-send-declaration').textContent.includes('Confirmer'));assert(f.d.getElementById('beta-contribution-mode').disabled);
 f.d.getElementById('table-declaration-input').value='Je parle aux personnes encore présentes.';await f.ui.submit();const body=f.calls.find(c=>c.options.method==='POST').body;assert.equal(body.supersedes,'original-intention17');assert.equal(body.revision,8);assert.notEqual(body.id,'original-intention17');assert.equal(body.text,'Je parle aux personnes encore présentes.');assert(f.d.getElementById('beta-contribution-list').textContent.includes('Je parle au gardien.'));assert(banner.hidden);assert.equal(f.nativePosts,0);
 }finally{f.close()}
});

test('reread failure keeps stale receipt without creating a confirmation draft',async()=>{
 const f=fixture();try{await tick();f.rows.push({id:'unread-intention17',user:'alice',native:f.ctx.native,actorId:f.ctx.actor,type:'scene',text:'Mon ancienne intention.',status:'needs_confirmation',canReformulate:true,receivedAt:1700000000});await f.ui.poll();f.replace(async(url)=>url.includes('/engine/')?f.response(503,{detail:'Moteur indisponible.'}):f.response(200,{contributions:f.rows}));[...f.d.querySelectorAll('#beta-contribution-list button')].find(b=>b.textContent.includes('Relire')).click();await tick();assert.equal(f.d.getElementById('table-declaration-input').value,'');assert(f.d.getElementById('beta-intention-reconsideration').hidden);assert(f.d.getElementById('beta-contribution-status').textContent.includes('pas pu être relue'));
 }finally{f.close()}
});

test('a late reread cannot transplant an old intention to another actor or branch',async()=>{
 const f=fixture();try{await tick();f.rows.push({id:'late-intention17',user:'alice',native:f.ctx.native,actorId:f.ctx.actor,type:'private_question',text:'SECRET ALICE17 ?',status:'needs_confirmation',canReformulate:true,receivedAt:1700000000});await f.ui.poll();let release;f.replace(async(url)=>url.includes('/engine/')?new Promise(resolve=>release=()=>resolve(f.response(200,{authority:{revision:8},view:{locations:{playerLocation:'Cour'}}}))):f.response(200,{contributions:f.rows}));[...f.d.querySelectorAll('#beta-contribution-list button')].find(b=>b.textContent.includes('Relire')).click();await tick();f.changeContext();release();await tick();assert.equal(f.d.getElementById('table-declaration-input').value,'');assert(!f.d.getElementById('beta-intention-reconsideration').textContent.includes('SECRET ALICE17'));assert(f.d.getElementById('beta-intention-reconsideration').hidden);
 }finally{f.close()}
});

test('reconsidering never overwrites another draft or offers an uncertain resend',async()=>{
 const f=fixture();try{await tick();f.rows.push({id:'old-draft17',user:'alice',native:f.ctx.native,actorId:f.ctx.actor,type:'scene',text:'Ancien texte.',status:'needs_confirmation',canReformulate:true,receivedAt:1700000000},{id:'uncertain-intention17',user:'alice',native:f.ctx.native,actorId:f.ctx.actor,type:'scene',text:'Envoi incertain.',status:'uncertain',canReformulate:false,receivedAt:1700000000});await f.ui.poll();const input=f.d.getElementById('table-declaration-input');input.value='Mon brouillon plus récent.';input.dispatchEvent(new f.w.Event('input'));[...f.d.querySelectorAll('#beta-contribution-list button')].find(b=>b.textContent.includes('Relire')).click();await tick();assert.equal(input.value,'Mon brouillon plus récent.');assert(!f.calls.some(c=>c.url.includes('/engine/')));assert.equal(f.d.querySelectorAll('[data-contribution-id="uncertain-intention17"] button').length,0);assert(f.d.getElementById('beta-contribution-status').textContent.includes('brouillon actuel est conservé'));
 }finally{f.close()}
});

test('intention choice is visible without assisted mode and raw text reaches durable admission',async()=>{
 const f=fixture();try{await tick();const select=f.d.getElementById('table-expression-class'),row=f.d.getElementById('table-intention-mode');assert(!row.hidden);assert(!row.closest('details'));assert(!select.disabled);select.value='declared_intent';select.dispatchEvent(new f.w.Event('change'));const input=f.d.getElementById('table-declaration-input');input.value='  « Attention », puis je reprends le joint.  ';await f.ui.submit();const body=f.calls.find(c=>c.options.method==='POST').body;assert.equal(body.text,'  « Attention », puis je reprends le joint.  ');assert.equal(body.payload.expressionMode,'declared_intent');assert.equal(body.payload.expressionClass,'auto');const mode=f.d.getElementById('beta-contribution-mode');mode.value='private_question';mode.dispatchEvent(new f.w.Event('change'));assert(row.hidden);assert(select.disabled);
 }finally{f.close()}
});
test('mode draft reconnects only for its author',async()=>{
 const storage=new Map(),a=fixture({storage});try{await tick();const select=a.d.getElementById('table-expression-class');select.value='declared_intent';select.dispatchEvent(new a.w.Event('change'));a.d.getElementById('table-declaration-input').value='Brouillon';a.d.getElementById('table-declaration-input').dispatchEvent(new a.w.Event('input'));}finally{a.close()}
 const b=fixture({storage});try{await tick();assert.equal(b.d.getElementById('table-expression-class').value,'declared_intent');assert.equal(b.d.getElementById('table-declaration-input').value,'Brouillon');}finally{b.close()}
 const c=fixture({storage,account:'bob'});try{await tick();assert.equal(c.d.getElementById('table-expression-class').value,'auto');assert.equal(c.d.getElementById('table-declaration-input').value,'');}finally{c.close()}
});
test('lost receipt retries immutable mode and preserves next choice and text',async()=>{
 const f=fixture();try{await tick();let first,posts=0;f.replace(async(url,opts={})=>{if(opts.method==='POST'){posts++;const b=JSON.parse(opts.body);if(!first){first=b;throw Error('lost response')}assert.deepEqual(b,first);return f.response(202,{...b,status:'received'})}throw Error('offline')});const input=f.d.getElementById('table-declaration-input'),select=f.d.getElementById('table-expression-class');select.value='declared_intent';input.value='Je reprends le joint.';await f.ui.submit();select.value='roleplay_utterance';select.dispatchEvent(new f.w.Event('change'));input.value='Je dis que je vais le faire.';await f.ui.submit();assert.equal(posts,2);assert.equal(first.payload.expressionMode,'declared_intent');assert.equal(input.value,'Je dis que je vais le faire.');assert.equal(select.value,'roleplay_utterance');}finally{f.close()}
});
test('clarification uses existing explicit successor and renders its question as text',async()=>{
 const f=fixture();try{await tick();f.rows.push({id:'ambiguous-original',user:'alice',native:f.ctx.native,actorId:f.ctx.actor,type:'scene',text:'Je pourrais reprendre le joint.',status:'needs_confirmation',canReformulate:true,canCancel:true,receivedAt:1700000000,interpretation:{mode:'auto',origin:'automatic',status:'clarify',question:'<img src=x onerror=alert(1)> Expliquer ou tenter maintenant ?'}});await f.ui.poll();assert.equal(f.d.querySelector('#beta-contribution-list img'),null);f.replace(async(url,opts={})=>{f.calls.push({url,options:opts,body:opts.body?JSON.parse(opts.body):null});if(url.includes('/engine/'))return f.response(200,{authority:{revision:8},view:{locations:{playerLocation:'Atelier'}}});if(opts.method==='POST')return f.response(201,{...JSON.parse(opts.body),user:'alice',status:'received'});return f.response(200,{contributions:f.rows})});const button=[...f.d.querySelectorAll('#beta-contribution-list button')].find(b=>b.textContent.includes('Préciser mon intention'));assert(button);button.click();await tick();assert.equal(f.calls.filter(c=>c.options.method==='POST').length,0);const banner=f.d.getElementById('beta-intention-reconsideration');assert(banner.textContent.includes('Expliquer ou tenter maintenant'));assert.equal(banner.querySelector('img'),null);const select=f.d.getElementById('table-expression-class');select.value='declared_intent';select.dispatchEvent(new f.w.Event('change'));f.d.getElementById('table-declaration-input').value='Je tente de reprendre le joint maintenant.';await f.ui.submit();const body=f.calls.find(c=>c.options.method==='POST').body;assert.equal(body.supersedes,'ambiguous-original');assert.equal(body.payload.expressionMode,'declared_intent');assert.notEqual(body.id,'ambiguous-original');assert(f.d.getElementById('beta-contribution-list').textContent.includes('Je pourrais reprendre le joint.'));}finally{f.close()}
});
