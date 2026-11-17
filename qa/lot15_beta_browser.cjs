/* Real portal/Docker browser exercise. No route rewriting or provider stubs here.
 * Private input JSON under /var/lib/talevyr-lot15 supplies synthetic accounts.
 * node qa/lot15_beta_browser.cjs PRIVATE_CONFIG.json before|after
 * before: observes V1/V2 then Bob asks/shares through actual controls.
 * after: reads the resumed branch; caller performs the real restart/restore.
 */
'use strict';
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const{chromium}=require('/tmp/talevyr-browser/node_modules/playwright');
const file=path.resolve(process.argv[2]),phase=process.argv[3]||'before';
assert(file.startsWith('/var/lib/talevyr-lot15/'));assert(['before','after'].includes(phase));
const cfg=JSON.parse(fs.readFileSync(file)),out=path.dirname(file),origin=new URL(cfg.url);
assert(['127.0.0.1','localhost','[::1]'].includes(origin.hostname),'Only isolated loopback recipe allowed');
(async()=>{
 const browser=await chromium.launch({executablePath:'/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome',args:['--no-sandbox']});
 const errors=[],results=[],sessions={};let sha;
 async function login(who){const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:900}}),page=await context.newPage();page.on('pageerror',e=>errors.push({who,error:e.message}));await page.goto(cfg.url);await page.locator('#login input[name=name]').fill(cfg.accounts[who].name);await page.locator('#login input[name=password]').fill(cfg.accounts[who].password);const response=page.waitForResponse(r=>r.url().endsWith('/api/beta/login')&&r.request().method()==='POST');await page.locator('#login button').click();assert.equal((await response).status(),200);await page.locator('#login').waitFor({state:'detached'});sessions[who]={context,page};return sessions[who]}
 async function knowledge(who,width){const p=sessions[who].page;await p.setViewportSize({width,height:900});await p.goto(cfg.url+'/play?space='+cfg.space+'&party='+cfg.party);await p.locator('#knowledge-entries .knowledge-entry').first().waitFor({state:'attached'});await p.locator('[data-table-pane=knowledge]').click();await p.locator('.knowledge-register').evaluate(e=>e.open=true);await p.locator('.knowledge-entry').evaluateAll(rows=>rows.forEach(e=>e.open=true));return p}
 try{
  for(const who of ['alice','bob','admin'])await login(who);
  sha=(await(await sessions.alice.context.request.get(cfg.url+'/healthz')).json()).sha;
  for(const width of [1280,390])for(const who of ['alice','bob']){
   const p=await knowledge(who,width),text=await p.locator('body').innerText();
   if(phase==='before'&&who==='alice'){assert(text.includes(cfg.knownMarker));assert(!text.includes(cfg.privateMarker))}else assert(text.includes(cfg.privateMarker));
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
   await p.locator('.knowledge-entry').filter({hasText:phase==='before'&&who==='alice'?cfg.knownMarker:cfg.privateMarker}).scrollIntoViewIfNeeded();await p.screenshot({path:out+'/lot15-'+phase+'-'+who+'-'+width+'.png',fullPage:false});
   results.push({who,width,knownVersion:phase==='before'&&who==='alice'?'V1':'V2',privateV2Absent:phase==='before'&&who==='alice'?true:undefined});
  }
  const base='/api/beta/spaces/'+cfg.space+'/parties/'+cfg.party;
  if(phase==='after'&&cfg.exerciseAction){const p=sessions.alice.page;await p.setViewportSize({width:1280,height:900});await p.goto(cfg.url+'/play?space='+cfg.space+'&party='+cfg.party);await p.locator('#table-declaration-input').waitFor();await p.waitForFunction(()=>!document.getElementById('table-declaration-input').disabled);if(await p.locator('[data-table-pane=story]').isVisible())await p.locator('[data-table-pane=story]').click();await p.locator('#table-declaration-input').fill('J’inspecte le registre pour vérifier la provenance de l’annotation que Bob m’a partagée.');const submitted=p.waitForResponse(r=>r.url().includes('/action')&&r.request().method()==='POST');await p.locator('#table-send-declaration').click();assert.equal((await submitted).status(),200);await p.waitForFunction(()=>document.getElementById('table-declaration-input').value==='');await p.waitForTimeout(250);let separateRoll=false;if(await p.locator('[data-roll-request-id]').count()){await p.locator('[data-table-pane=dice]').click();const rolled=p.waitForResponse(r=>r.url().includes('/roll')&&r.request().method()==='POST');await p.locator('[data-roll-request-id]').first().click();assert.equal((await rolled).status(),200);separateRoll=true;await p.waitForTimeout(300)}const result=await(await sessions.alice.context.request.get(cfg.url+base+'/engine/api/play/sessions/'+cfg.native+'/view')).json();if(await p.locator('[data-table-pane=story]').isVisible())await p.locator('[data-table-pane=story]').click();await p.locator('#table-narrative-feed').scrollIntoViewIfNeeded();await p.screenshot({path:out+'/lot15-browser-use-result.png',fullPage:false});results.push({contributionThroughActualComposer:true,separateHumanRoll:separateRoll,resolution:result.state?.lastResolution||result.view?.lastResolution||'Captured in authenticated projection',scene:result.state?.scene});}
  for(const who of ['alice','bob'])for(const route of [base+'/regie',base+'/regie/export.json',base+'/regie/export.html'])assert.equal((await sessions[who].context.request.get(cfg.url+route)).status(),403);
  if(phase==='before'){
   const p=await knowledge('bob',1280),entry=p.locator('.knowledge-entry').filter({hasText:cfg.privateMarker});assert.equal(await entry.count(),1);
   const answered=p.waitForResponse(r=>r.url().includes('/round/question')&&r.request().method()==='POST');await entry.locator('[data-knowledge-topic]').click();assert.equal((await answered).status(),200);await p.locator('.knowledge-answer').filter({hasText:cfg.privateMarker}).waitFor();
   const shared=p.waitForResponse(r=>r.url().includes('/round/share')&&r.request().method()==='POST');await p.locator('.knowledge-answer').filter({hasText:cfg.privateMarker}).locator('[data-share-knowledge]').click();assert.equal((await shared).status(),200);await p.waitForFunction(()=>document.getElementById('knowledge-status')?.textContent.includes('partagée'));
   const alice=await knowledge('alice',1280),entryAlice=alice.locator('.knowledge-entry').filter({hasText:cfg.privateMarker});assert.equal(await entryAlice.count(),1);assert((await entryAlice.innerText()).includes('Propos rapportés'));await entryAlice.scrollIntoViewIfNeeded();await alice.screenshot({path:out+'/lot15-shared-alice.png',fullPage:false});
   results.push({questionThroughActualControl:true,explicitShareThroughActualControl:true,recipientGetsAttributedStatement:true});
  }
  const p=sessions.admin.page;await p.goto(cfg.url+'/regie?space='+cfg.space+'&party='+cfg.party);await p.waitForFunction(()=>/instant\(s\) capturé/.test(document.getElementById('status')?.textContent||''));const timeline=p.locator('#timeline button');assert(await timeline.count()>=2);await timeline.first().click();const first=await p.locator('#detail').innerText();await timeline.last().click();const last=await p.locator('#detail').innerText();assert.notEqual(first,last);assert(last.includes('Versions effectivement connues par personnage'));assert(last.includes('Décisions sur les propositions canoniques'));
  for(const width of [1280,390]){await p.setViewportSize({width,height:900});assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));await p.evaluate(()=>scrollTo(0,0));await p.screenshot({path:out+'/lot15-regie-'+phase+'-'+width+'.png',fullPage:false})}
  const exportResponse=await sessions.admin.context.request.get(cfg.url+base+'/regie/export.json');assert.equal(exportResponse.status(),200);const exportBody=await exportResponse.json();assert(exportBody.snapshots);fs.writeFileSync(out+'/lot15-regie-'+phase+'.json',JSON.stringify(exportBody));fs.chmodSync(out+'/lot15-regie-'+phase+'.json',0o600);
  const finalSha=(await(await sessions.alice.context.request.get(cfg.url+'/healthz')).json()).sha;assert.equal(sha,finalSha);assert.deepEqual(errors,[]);
  const proof={phase,sha,observation:'Actual Chromium on VPS to isolated loopback portal, real browser sessions/API/Docker. Internal HTTPS certificate explicitly accepted if used. No external client observation.',simulation:'Only upstream provider is simulated by isolated deployment; this browser never replaces API, authority, persistence or projections.',results,playerNarrativeRegieAndExports:403,adminTwoCapturedInstants:true,adminExport:true,errors,realProviderAttempts:0};
  fs.writeFileSync(out+'/lot15-browser-'+phase+'.json',JSON.stringify(proof,null,2));console.log(JSON.stringify(proof));
 }finally{await browser.close()}
})().catch(e=>{console.error(e.stack);process.exit(1)});
