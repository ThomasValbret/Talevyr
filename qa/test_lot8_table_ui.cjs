const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{JSDOM}=require('jsdom');
function fixture(){
 const html=fs.readFileSync(path.join(__dirname,'../branch_demo_static/table.html'),'utf8').replace(/<script[^>]*src=[\s\S]*?<\/script>/g,'');
 const dom=new JSDOM(html,{url:'http://localhost/table',runScripts:'dangerously',pretendToBeVisual:true}),w=dom.window,d=w.document,calls=[];
 w.setInterval=()=>1;w.state={live:{view:{lobby:{phase:'in_play'},state:{config:{language:'fr'}},view:{knowledge:{entries:[],answers:[]}}}}};
 w.currentSessionId=()=> 's';w.currentActorId=()=> 'alice';w.escapeHtml=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 w.getJson=async(url,options)=>{calls.push({url,body:JSON.parse(options.body)});return {advanced:false};};w.refreshLiveMirror=async()=>{};w.setTableActionStatus=()=>{};
 w.rollPendingRequest=async id=>calls.push({id});
 for(const file of ['table-round.js','table-dice-stage.js'])w.eval(fs.readFileSync(path.join(__dirname,'../branch_demo_static/play-assets',file),'utf8'));
 return {w,d,calls,view:w.state.live.view.view,close:()=>w.close()};
}
test('the initiating player sees who is awaited and can suspend',async()=>{const h=fixture();try{
 h.view.socialOppositions=[{sourceActorId:'alice',defenderActorId:'bob',defenderName:'Bob'}];h.w.talevyrDice.pending([]);
 assert.equal(h.d.querySelector('#table-dice-stage').hidden,false);assert.match(h.d.querySelector('.dice-stage-waiting').textContent,/Bob/);
 h.d.querySelector('#dice-stage-cancel').click();await new Promise(r=>setTimeout(r,0));assert.ok(h.calls.some(c=>c.url.endsWith('/round/yield')));
}finally{h.close();}});
test('the defender sees their own result rather than the initiating roll',()=>{const h=fixture();try{
 h.w.currentActorId=()=> 'bob';h.w.talevyrDice.pending([]);
 h.view.tableResolutionTruth={actorId:'alice',roll:{formula:'1d20',rolls:[20],total:20}};
 h.view.lastOwnRoll={actorId:'bob',requestId:'defense',formula:'2d6',rolls:[2,3],total:5};h.w.talevyrDice.result({},'defense');
 assert.match(h.d.querySelector('.dice-result').textContent,/2 · 3/);assert.match(h.d.querySelector('.dice-result').textContent,/Total : 5/);
}finally{h.close();}});
test('a changed seat clears the prior dice result and pending labels are escaped',()=>{const h=fixture();try{
 h.w.talevyrDice.pending([]);h.view.lastOwnRoll={actorId:'alice',requestId:'r',formula:'1d20',rolls:[17],total:17};h.w.talevyrDice.result({},'r');
 h.w.currentActorId=()=> 'bob';h.w.talevyrDice.pending([{id:'x',actorId:'bob',formula:'2d6',reason:'<img src=x onerror=alert(1)>'}]);
 assert.equal(h.d.querySelector('.dice-result'),null);assert.equal(h.d.querySelector('#table-dice-stage-content img'),null);
}finally{h.close();}});
test('an explicit click is still required, and busy requests stay disabled',async()=>{const h=fixture();try{
 h.w.state.rollPending=true;h.w.talevyrDice.pending([{id:'r',actorId:'alice',formula:'2d6'}]);h.d.querySelector('[data-stage-roll]').click();
 assert.equal(h.calls.length,0);h.w.state.rollPending=false;h.w.talevyrDice.pending([{id:'r',actorId:'alice',formula:'2d6'}]);h.d.querySelector('[data-stage-roll]').click();
 assert.deepEqual(h.calls,[{id:'r'}]);
}finally{h.close();}});
test('reading countdown and table tempo are explicit and configurable',async()=>{const h=fixture();try{
 h.view.tablePacing={autoEnabled:true,readingSeconds:75,reason:'reading',waitSeconds:70};h.w.dispatchEvent(new h.w.Event('talevyr:context'));
 assert.match(h.d.querySelector('#table-pacing-status').textContent,/lecture.*70/);assert.equal(h.d.querySelector('#table-reading-seconds').value,'75');
 const select=h.d.querySelector('#table-reading-seconds');select.value='120';select.dispatchEvent(new h.w.Event('change'));await new Promise(r=>setTimeout(r,0));
 assert.equal(h.calls[0].body.readingSeconds,120);assert.ok(h.calls[0].url.endsWith('/round/pacing'));
}finally{h.close();}});
test('human roll wait is distinguished from a provider pause',()=>{const h=fixture();try{
 h.view.tablePacing={autoEnabled:true,reason:'roll'};h.w.dispatchEvent(new h.w.Event('talevyr:context'));
 assert.match(h.d.querySelector('#table-pacing-status').textContent,/jet est attendu/);
}finally{h.close();}});
test('free text preserves Auto until the authoritative server interpretation',()=>{
 const vm=require('node:vm'),source=fs.readFileSync(path.join(__dirname,'../branch_demo_static/play-assets/table.js'),'utf8');
 const fn=source.slice(source.indexOf('function declarationScenePayload('),source.indexOf('\nfunction populateDeclarationActorSelect'));
 const ctx={state:{ui:{assistedDeclaration:false}},els:{expressionClass:{value:'auto'}}};vm.createContext(ctx);vm.runInContext(fn,ctx);
 for(const text of ['Bob, tu viens avec moi ?','Où est la sortie ?','Je tente de forcer la porte.','/ooc je reviens']){const p=ctx.declarationScenePayload(text);assert.equal(p.expressionMode,'auto');assert.equal(p.expressionClass,'auto');}
 ctx.els.expressionClass.value='declared_intent';assert.equal(ctx.declarationScenePayload('Je tente de forcer la porte.').expressionMode,'declared_intent');
});
test('late polling never moves the session revision backwards',()=>{
 const vm=require('node:vm'),source=fs.readFileSync(path.join(__dirname,'../branch_demo_static/play-assets/table.js'),'utf8');
 const fn=source.slice(source.indexOf('function absorbAuthority('),source.indexOf('\nasync function getJson'));
 const ctx={state:{sessionId:'s',authorityRevision:10,authoritySessionId:'s'},window:{localStorage:{setItem(){}}}};
 vm.createContext(ctx);vm.runInContext(fn,ctx);ctx.absorbAuthority({sessionId:'s',authority:{revision:12}});ctx.absorbAuthority({sessionId:'s',authority:{revision:11}});
 assert.equal(ctx.state.authorityRevision,12);ctx.absorbAuthority({sessionId:'t',authority:{revision:3}});assert.equal(ctx.state.authorityRevision,3);
});
