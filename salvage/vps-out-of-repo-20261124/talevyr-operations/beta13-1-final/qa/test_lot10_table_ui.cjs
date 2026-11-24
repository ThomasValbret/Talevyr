const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),{JSDOM}=require('jsdom');
const root=path.join(__dirname,'..'),asset=name=>fs.readFileSync(path.join(root,'branch_demo_static/play-assets',name),'utf8');
function table(){
 const html=fs.readFileSync(path.join(root,'branch_demo_static/table.html'),'utf8').replace(/<script[^>]*src=[\s\S]*?<\/script>/g,'');
 const dom=new JSDOM(html,{url:'http://localhost/table',runScripts:'dangerously',pretendToBeVisual:true}),w=dom.window,d=w.document;
 w.setInterval=()=>1;w.state={live:{view:{lobby:{phase:'in_play'},state:{config:{language:'fr'}},view:{knowledge:{entries:[],answers:[]}}}}};
 w.currentSessionId=()=> 's';w.currentActorId=()=> 'alice';w.escapeHtml=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 w.getJson=async()=>({});w.refreshLiveMirror=async()=>{};w.setTableActionStatus=()=>{};w.rollPendingRequest=()=>{};
 w.eval(asset('table-round.js'));w.eval(asset('table-dice-stage.js'));
 return {w,d,view:w.state.live.view.view,close:()=>w.close()};
}
const pause=()=>new Promise(r=>setTimeout(r,0));
test('roll response wins over a stale concurrent read and remains numeric',()=>{const t=table();try{
 t.view.lastOwnRoll={actorId:'alice',requestId:'old',rolls:[15],total:15,createdAt:'2026-11-02T00:00:01Z'};t.w.talevyrDice.pending([]);
 t.w.talevyrDice.result({view:{lastOwnRoll:{actorId:'alice',requestId:'new',formula:'1d20',rolls:[5],total:5,createdAt:'2026-11-02T00:00:02Z'}}},'new');
 assert.match(t.d.querySelector('.dice-result').textContent,/Total : 5/);
 t.w.talevyrDice.pending([]);assert.match(t.d.querySelector('.dice-result').textContent,/Total : 5/);
 t.view.lastOwnRoll={actorId:'alice',requestId:'next',rolls:[18],total:18,createdAt:'2026-11-02T00:00:03Z'};t.w.talevyrDice.pending([]);
 assert.match(t.d.querySelector('.dice-result').textContent,/Total : 18/);
 t.d.querySelector('#dice-stage-dismiss').click();t.w.talevyrDice.pending([]);assert.equal(t.d.querySelector('.dice-result'),null);
}finally{t.close();}});
test('unchanged polls preserve the exact dice button through a pointer gesture',()=>{const t=table();try{
 const requests=[{id:'r',actorId:'alice',formula:'1d20'}];t.w.talevyrDice.pending(requests);
 const button=t.d.querySelector('[data-stage-roll]');t.w.talevyrDice.pending(requests);assert.equal(t.d.querySelector('[data-stage-roll]'),button);
}finally{t.close();}});
test('yield is not silently lost while the AI is responding',async()=>{const t=table();try{
 let finish;const calls=[];t.w.getJson=async url=>{calls.push(url);if(url.endsWith('/auto'))await new Promise(r=>finish=r);return {advanced:false};};
 const tick=t.w.talevyrRound.tick();await pause();assert.ok(finish);
 t.d.querySelector('#table-yield').click();await pause();
 assert.ok(calls.some(u=>u.endsWith('/yield')));assert.match(t.d.querySelector('#table-pacing-status').textContent,/laissez la main/);
 t.w.talevyrRound.renderPacing();assert.match(t.d.querySelector('#table-pacing-status').textContent,/laissez la main/);
 finish();await tick;
}finally{t.close();}});
test('authoritative commands wait for the previous revision; failed commands do not block the lane',async()=>{
 const source=asset('table.js');const code=source.slice(source.indexOf('let tableCommandTail'),source.indexOf('async function requestJson'));
 const calls=[];let release;let revision=1;
 const ctx={Promise,commandId:()=> 'stable-command-id',isAuthoritativeMutation:(_,method)=>method==='POST',requestJson:async url=>{calls.push([url,revision]);if(url==='one'){await new Promise(r=>release=r);revision=2;}if(url==='fail')throw Error('conflict');return {};}};
 vm.createContext(ctx);vm.runInContext(code,ctx);
 const one=ctx.getJson('one',{method:'POST'}),two=ctx.getJson('two',{method:'POST'});await pause();assert.deepEqual(calls,[['one',1]]);
 release();await Promise.all([one,two]);assert.deepEqual(calls,[['one',1],['two',2]]);
 await assert.rejects(ctx.getJson('fail',{method:'POST'}));await ctx.getJson('three',{method:'POST'});assert.equal(calls.at(-1)[0],'three');
});
test('inherited director slot uses the actual primary connection, explicit slots retain overrides',()=>{
 const source=asset('play.js'),code=source.slice(source.indexOf('function primaryProviderSlot'),source.indexOf('function providerPoolMarkup'));
 const ctx={els:{setupForm:{provider:{value:'openai'},model:{value:'gpt-test'},baseUrl:{value:'official'},apiKeyEnv:{value:'key-ref'}}}};vm.createContext(ctx);vm.runInContext(code,ctx);
 const inherited=ctx.normalizeProviderPool([{id:'primary',provider:'ollama',model:'',apiKeyEnv:''}],ctx.primaryProviderSlot())[0];
 assert.equal(inherited.model,'gpt-test');assert.equal(inherited.provider,'openai');assert.equal(inherited.apiKeyEnv,'key-ref');
 assert.equal(ctx.normalizeProviderPool([{id:'secondary',inheritPrimary:false,provider:'ollama',model:'small-local'}])[0].model,'small-local');
});
test('live director settings inherit the running session, not an unrelated setup draft',()=>{
 const source=asset('play.js'),code=source.slice(source.indexOf('function primaryProviderSlot'),source.indexOf('function providerPoolMarkup'));
 const live={},draft={};const ctx={els:{regieProviderPoolList:live,setupForm:{provider:{value:'ollama'},model:{value:'draft-only'}}},state:{session:{state:{provider:{provider:'openai',model:'running-model',apiKeyEnv:'running-key'}}}}};
 vm.createContext(ctx);vm.runInContext(code,ctx);
 const pool=[{id:'primary',inheritPrimary:true,provider:'old',model:'old'}];
 const running=ctx.normalizeProviderPool(pool,ctx.providerPoolPrimary(live))[0];
 assert.equal(running.provider,'openai');assert.equal(running.model,'running-model');assert.equal(running.apiKeyEnv,'running-key');
 assert.equal(ctx.normalizeProviderPool(pool,ctx.providerPoolPrimary(draft))[0].model,'draft-only');
 assert.equal(ctx.normalizeProviderPool([running])[0].model,'running-model');
});
