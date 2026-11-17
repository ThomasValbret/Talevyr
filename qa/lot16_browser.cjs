/* Real browser sessions on the isolated Lot16 Docker recipe. No request stubs.
 * node qa/lot16_browser.cjs PRIVATE_CONFIG main|after_restart
 * Only supplier-barrier fixture files are controlled from this runner.
 */
'use strict';
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const{chromium}=require('/tmp/talevyr-browser/node_modules/playwright');
const configFile=path.resolve(process.argv[2]),phase=process.argv[3]||'main';assert(configFile.startsWith('/var/lib/talevyr-lot16/'));assert(['main','after_restart'].includes(phase));
const cfg=JSON.parse(fs.readFileSync(configFile)),out=path.dirname(configFile),host=new URL(cfg.url);assert(['localhost','127.0.0.1','[::1]'].includes(host.hostname));
const secrets=Object.values(cfg.accounts||{}).map(a=>a.password).filter(Boolean);
const redact=error=>{let s=String(error?.stack||error);for(const x of secrets)s=s.replaceAll(x,'[expurgé]');return s};
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function waitUntil(fn,timeout=30000){const start=Date.now();while(Date.now()-start<timeout){const value=await fn();if(value)return value;await pause(100)}throw Error('Isolated recipe wait timed out')}
(async()=>{
 const browser=await chromium.launch({executablePath:'/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome',args:['--no-sandbox']});
 const sessions={},errors=[],receipts=[],postPaths=[],progress={phase,startedUtc:new Date().toISOString(),checks:{}},progressFile=out+'/lot16-browser-progress-'+Date.now()+'.json',base='/api/beta/spaces/'+cfg.space+'/parties/'+cfg.party;let releaseFile;
 async function login(who,resume=false){const saved=out+'/browser-'+who+'-cookies.json';const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:900},...(resume?{storageState:saved}:{})}),page=await context.newPage();page.on('pageerror',e=>errors.push({who,message:e.message}));page.on('request',r=>{if(r.method()==='POST')postPaths.push({who,path:new URL(r.url()).pathname})});
  if(!resume){await page.goto(cfg.url);await page.locator('#login input[name=name]').fill(cfg.accounts[who].name);await page.locator('#login input[name=password]').fill(cfg.accounts[who].password);const logged=page.waitForResponse(r=>r.url().endsWith('/api/beta/login')&&r.request().method()==='POST');await page.locator('#login button').click();assert.equal((await logged).status(),200);await page.locator('#login').waitFor({state:'detached'});}
  await page.goto(cfg.url+'/play?space='+cfg.space+'&party='+cfg.party);await page.locator('#beta-contributions').waitFor();sessions[who]={context,page};return sessions[who];
 }
 async function mine(who){const r=await sessions[who].context.request.get(cfg.url+base+'/contributions');assert.equal(r.status(),200);return (await r.json()).contributions}
 async function received(who,text,type='scene'){
  const p=sessions[who].page;if(await p.locator('button[data-table-pane=story]').isVisible())await p.locator('button[data-table-pane=story]').click();await p.locator('#beta-contribution-mode').selectOption(type);await p.locator('#table-declaration-input').fill(text);
  const start=Date.now(),ack=p.waitForResponse(r=>r.url().endsWith(base+'/contributions')&&r.request().method()==='POST');await p.locator('#table-send-declaration').click();const r=await ack;assert([200,201,202].includes(r.status()));const raw=await r.json(),row=raw.contribution||raw;
  assert.equal(row.text,text);assert.equal(row.type,type);assert.equal(row.native,cfg.native);assert.equal(row.audience.decided,type==='scene'?'table':'private_self');
  const receipt={id:row.id,who,type,text,statusAtAck:row.status,ackStatus:r.status(),ackMilliseconds:Date.now()-start,nativeCommandId:row.nativeCommandId,receivedAt:row.receivedAt,revision:row.revision};receipts.push(receipt);fs.writeFileSync(progressFile,JSON.stringify({...progress,receipts},null,2),{mode:0o600});return receipt;
 }
 async function rowVisible(who,id){const p=sessions[who].page,el=p.locator('[data-contribution-id="'+id+'"]');await el.waitFor();if((await el.locator('details').getAttribute('open'))===null)await el.locator('summary').click();await el.scrollIntoViewIfNeeded();return el}
 async function screenshots(who,label,id){const p=sessions[who].page;for(const width of[1280,390]){await p.setViewportSize({width,height:900});if(await p.locator('button[data-table-pane=story]').isVisible())await p.locator('button[data-table-pane=story]').click();if(id)await rowVisible(who,id);assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));await p.screenshot({path:out+'/lot16-'+label+'-'+who+'-'+width+'.png',fullPage:false})}}
 try{
  await login('alice',phase==='after_restart');await login('bob',phase==='after_restart');
  const sha=(await(await sessions.alice.context.request.get(cfg.url+'/healthz')).json()).sha;
  if(phase==='main'){
   const barrier='browser16_'+Date.now();const arm=path.join(out,'supplier-barrier.arm');releaseFile=path.join(out,'supplier-barrier-'+barrier+'.release');const entered=path.join(out,'supplier-barrier-'+barrier+'.entered');fs.writeFileSync(arm,barrier,{flag:'wx',mode:0o644});
   const a=await received('alice','Je dis : « Gardons le signal en vue avant de décider. »');await waitUntil(()=>fs.existsSync(entered));
   const b=await received('bob','Je dis : « Je peux rester attentif pendant que vous observez. »');assert(!fs.existsSync(releaseFile));progress.checks.bobDurableBeforeAliceReleased=true;fs.writeFileSync(progressFile,JSON.stringify({...progress,receipts},null,2),{mode:0o600});
   const privateText='Que sais-je de l’annotation privée16 BOB_CONFIDENTIEL_LOT16 ?';const q=await received('bob',privateText,'private_question');
   const cancelled=await received('bob','Je dis : « Cette contribution doit être annulée avant traitement. »');const cancelRow=await rowVisible('bob',cancelled.id);const cancellation=sessions.bob.page.waitForResponse(r=>r.url().endsWith('/contributions/'+cancelled.id+'/cancel')&&r.request().method()==='POST');await cancelRow.getByRole('button',{name:'Annuler avant traitement',exact:true}).click();const cr=await cancellation;assert.equal(cr.status(),200);assert.equal((await cr.json()).status,'cancelled');progress.checks.cancellationBeforeDispatch=true;fs.writeFileSync(progressFile,JSON.stringify({...progress,receipts},null,2),{mode:0o600});
   const navigation=sessions.bob.context.newPage();const navPage=await navigation;const navStart=Date.now();await navPage.goto(cfg.url+'/?space='+cfg.space);await navPage.locator('#login').waitFor({state:'detached'});const navigationMilliseconds=Date.now()-navStart;await navPage.close();
   const heldAlice=await mine('alice'),heldBob=await mine('bob');assert(!heldAlice.some(r=>r.text.includes('BOB_CONFIDENTIEL_LOT16')));assert(heldBob.some(r=>r.id===b.id));assert(!fs.existsSync(releaseFile));
   const peer=await sessions.alice.context.request.get(cfg.url+base+'/contributions/'+q.id);assert([403,404].includes(peer.status()));assert(!(await peer.text()).includes('BOB_CONFIDENTIEL_LOT16'));
   await screenshots('bob','waiting',b.id);
   await sessions.bob.context.storageState({path:out+'/browser-bob-cookies.json'});fs.chmodSync(out+'/browser-bob-cookies.json',0o600);
   const preReload=Date.now();await sessions.bob.page.reload({waitUntil:'domcontentloaded'});await sessions.bob.page.locator('#beta-contributions').waitFor();await rowVisible('bob',b.id);assert(!fs.existsSync(releaseFile));const reconnectReceiptBeforeRelease=true;const nativeSceneHiddenWhileReceiptVisible=await sessions.bob.page.locator('#table-play-section').evaluate(e=>e.classList.contains('hidden'));
   fs.writeFileSync(releaseFile,'release',{mode:0o644});
   const finalAlice=await waitUntil(async()=>{const r=(await mine('alice')).find(x=>x.id===a.id);return r?.status==='done'?r:null});
   const finalBob=await waitUntil(async()=>{const rows=await mine('bob');return [b,q].every(x=>rows.some(r=>r.id===x.id&&r.status==='done'))?rows:null});
   assert.equal(finalBob.find(r=>r.id===cancelled.id).status,'cancelled');assert.equal(finalBob.find(r=>r.id===b.id).nativeCommandId,b.nativeCommandId);
   await sessions.alice.page.locator('#beta-contributions').getByRole('button',{name:'Actualiser le suivi',exact:true}).click();await sessions.bob.page.locator('#beta-contributions').getByRole('button',{name:'Actualiser le suivi',exact:true}).click();
   await waitUntil(async()=>!(await sessions.alice.page.locator('body').innerText()).includes('BOB_CONFIDENTIEL_LOT16'));
   await screenshots('alice','result',a.id);await screenshots('bob','private-result',q.id);
   const current=await sessions.alice.page.evaluate(()=>({session:currentSessionId(),actor:currentActorId()}));const vr=await sessions.alice.context.request.get(cfg.url+base+'/engine/api/play/sessions/'+current.session+'/view');assert.equal(vr.status(),200);const aliceProjection=await vr.text();assert(!aliceProjection.includes('BOB_CONFIDENTIEL_LOT16'));if(cfg.privateMarker)assert(!aliceProjection.includes(cfg.privateMarker));
   for(const who of['alice','bob']){await sessions[who].context.storageState({path:out+'/browser-'+who+'-cookies.json'});fs.chmodSync(out+'/browser-'+who+'-cookies.json',0o600)}
   const proof={phase,sha,observation:'Chromium on VPS, two distinct authenticated contexts, isolated HTTPS certificate explicitly accepted. Codex-piloted synthetic players, not two independent humans.',provider:'Only upstream supplier is simulated; barrier suspends real engine resolution, not reception or authority.',receipts,navigationMilliseconds,reconnectReceiptBeforeRelease,nativeSceneHiddenWhileReceiptVisible,bobDurableBeforeAliceReleased:true,cancellationBeforeDispatch:true,peerPrivateDetailStatus:peer.status(),privateMarkerAbsentFromAliceProjection:true,bobPrivateAnswerUsesKnownVersion:cfg.privateMarker?String(finalBob.find(r=>r.id===q.id).resultSummary||'').includes(cfg.privateMarker):'fixture marker unavailable',aliceFinal:{id:finalAlice.id,status:finalAlice.status,nativeCommandId:finalAlice.nativeCommandId,receivedAt:finalAlice.receivedAt,resultAt:finalAlice.updatedAt,endToEndMilliseconds:Math.round((finalAlice.updatedAt-finalAlice.receivedAt)*1000)},bobFinal:finalBob.filter(r=>receipts.some(x=>x.id===r.id)).map(r=>({id:r.id,status:r.status,nativeCommandId:r.nativeCommandId,receivedAt:r.receivedAt,resultAt:r.updatedAt,endToEndMilliseconds:Math.round((r.updatedAt-r.receivedAt)*1000),resultSummary:r.resultSummary})),errors,realProviderAttempts:0};assert.deepEqual(errors,[]);fs.writeFileSync(out+'/lot16-browser-main.json',JSON.stringify(proof,null,2));console.log(JSON.stringify(proof));
  }else{
   const prior=JSON.parse(fs.readFileSync(out+'/lot16-browser-main.json')),checks=[];
   for(const who of['alice','bob']){const rows=await mine(who);for(const before of prior.receipts.filter(r=>r.who===who)){const r=rows.find(x=>x.id===before.id);assert(r);assert.equal(r.text,before.text);assert.equal(r.nativeCommandId,before.nativeCommandId);assert.equal(r.status,before.id===prior.receipts.at(-1).id?'cancelled':'done');checks.push({who,id:r.id,nativeCommandId:r.nativeCommandId,status:r.status,textPreserved:true})}await screenshots(who,'reconnected',prior.receipts.find(r=>r.who===who).id)}
   assert.deepEqual(errors,[]);assert.deepEqual(postPaths,[]);const proof={phase,sha,observation:'Read-only fresh Chromium contexts using prior synthetic sessions after actual owner-component restart performed by the companion recipe.',checks,noPostOrRedispatchByThisPhase:postPaths.length===0,postPaths,errors,realProviderAttempts:0};fs.writeFileSync(out+'/lot16-browser-after-restart.json',JSON.stringify(proof,null,2));console.log(JSON.stringify(proof));
  }
 }finally{
  // Never leave an owned provider barrier wedged after a UI assertion failure.
  if(releaseFile&&!fs.existsSync(releaseFile))fs.writeFileSync(releaseFile,'release after browser failure',{mode:0o644});
  fs.writeFileSync(progressFile,JSON.stringify({...progress,receipts,endedUtc:new Date().toISOString()},null,2),{mode:0o600});await browser.close();
 }
})().catch(e=>{console.error(redact(e));process.exit(1)});
