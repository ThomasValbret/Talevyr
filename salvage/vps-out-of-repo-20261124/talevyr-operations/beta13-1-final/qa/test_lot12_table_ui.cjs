const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),{JSDOM}=require('jsdom');
const root=path.join(__dirname,'..'),asset=name=>fs.readFileSync(path.join(root,'branch_demo_static/play-assets',name),'utf8');
function table(){
 const html=fs.readFileSync(path.join(root,'branch_demo_static/table.html'),'utf8').replace(/<script[^>]*src=[\s\S]*?<\/script>/g,'');
 const dom=new JSDOM(html,{url:'http://localhost/table',runScripts:'dangerously',pretendToBeVisual:true}),w=dom.window,d=w.document;
 w.setInterval=()=>1;w.state={live:{view:{state:{config:{language:'fr'}},view:{}}}};w.currentSessionId=()=> 's';w.currentActorId=()=> 'alice';w.escapeHtml=s=>String(s).replaceAll('<','&lt;');
 w.rollPendingRequest=()=>{};w.setTableActionStatus=()=>{};w.eval(asset('table-dice-stage.js'));
 return {w,d,view:w.state.live.view.view,close:()=>w.close()};
}
test('new roll demand never displays an old result above its launch button',()=>{const t=table();try{
 t.w.talevyrDice.result({roll:{actorId:'alice',requestId:'old',rolls:[5],total:5}},'old');assert.ok(t.d.querySelector('.dice-result'));
 t.w.talevyrDice.pending([{id:'next',actorId:'alice',formula:'1d20'}]);assert.equal(t.d.querySelector('.dice-result'),null);assert.ok(t.d.querySelector('[data-stage-roll="next"]'));
}finally{t.close();}});
test('dismissed result stays dismissed after script reload for same seat',()=>{const t=table();try{
 t.view.lastOwnRoll={actorId:'alice',requestId:'old',rolls:[5],total:5};t.w.talevyrDice.pending([]);t.d.querySelector('#dice-stage-dismiss').click();
 t.w.eval(asset('table-dice-stage.js'));assert.equal(t.d.querySelector('.dice-result'),null);
}finally{t.close();}});
test('busy command retries one stable identity only after revision refresh',async()=>{
 const source=asset('table.js'),code=source.slice(source.indexOf('let tableCommandTail'),source.indexOf('async function requestJson'));let calls=[],revision=1;
 const ctx={Promise,Date,setTimeout:fn=>fn(),commandId:()=> 'unique-id',setTableActionStatus:()=>{},refreshLiveMirror:async()=>{revision=2;},isAuthoritativeMutation:()=>true,
 requestJson:async(url,opts)=>{calls.push([revision,opts.headers['X-Command-Id']]);if(calls.length===1){const e=Error('busy');e.status=409;e.conflictKind='busy';throw e;}return {ok:true};}};
 vm.createContext(ctx);vm.runInContext(code,ctx);const result=await ctx.getJson('/action',{method:'POST'});
 assert.ok(result.ok);assert.deepEqual(calls,[[1,'unique-id'],[2,'unique-id']]);
});
test('ambiguous network failure is not blindly retried',async()=>{
 const source=asset('table.js'),code=source.slice(source.indexOf('let tableCommandTail'),source.indexOf('async function requestJson'));let calls=0;
 const ctx={Promise,Date,commandId:()=> 'id',isAuthoritativeMutation:()=>true,requestJson:async()=>{calls++;throw Error('network');}};vm.createContext(ctx);vm.runInContext(code,ctx);
 await assert.rejects(ctx.getJson('/action',{method:'POST'}),/network/);assert.equal(calls,1);
});
