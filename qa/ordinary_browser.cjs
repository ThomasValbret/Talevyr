/* Real loopback Chromium, no intercepted requests; private account/config files. */
'use strict';
const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('/tmp/talevyr-browser/node_modules/playwright');
const root='/var/lib/talevyr-ordinary-preparation/stage/control',cfg=JSON.parse(fs.readFileSync(root+'/recipe.json')),accounts=JSON.parse(fs.readFileSync(root+'/qa-accounts.json')),url='https://localhost:18440',phase=process.argv[2]||'observe';
(async()=>{const browser=await chromium.launch({executablePath:'/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome',args:['--no-sandbox']});const errors=[],rows=[];
try{for(const who of ['create','prepare','launch','save','restore'].includes(phase)?['alice']:['text','roll'].includes(phase)?[process.argv[3]]:phase==='reconsider'?['alice']:['alice','bob']){
 const saved=root+'/browser-'+who+'-session.json';const ctx=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:900},...(fs.existsSync(saved)?{storageState:saved}:{})}),page=await ctx.newPage();page.on('pageerror',e=>errors.push(e.message));await page.goto(url);if(await page.locator('#login').isVisible()){await page.locator('#login input[name=name]').fill(accounts[who].name);await page.locator('#login input[name=password]').fill(accounts[who].password);await page.locator('#login button').click();await page.locator('#login').waitFor({state:'detached'});}
 if(phase==='create'){
  await page.locator('[data-space="'+cfg.space+'"]').click();await page.locator('#party input[name=name]').fill('SIMULATION — le mécanisme et la reprise du travail');await page.locator('#party select[name=gmMode]').selectOption('ai_gm');await page.locator('#party textarea[name=prepNotes]').fill('Dans une communauté fantasy, un mécanisme ordinaire ne fonctionne plus correctement. Nous souhaitons pouvoir proposer une intervention, distinguer une aide partielle d’une réparation vérifiée, puis décider comment reprendre le travail. Sans violence obligatoire, sans solution imposée, avec des interlocuteurs concrets.');await page.locator('#party select[name=openingStyle]').selectOption('social');
  await page.screenshot({path:root+'/browser-creation-before.png'});const response=page.waitForResponse(r=>r.url().endsWith('/parties')&&r.request().method()==='POST');await page.locator('#party button').click();const r=await response;assert.equal(r.status(),200);rows.push({who,action:'actual browser creation',result:await r.json()});await page.locator('#prepare').waitFor();await page.screenshot({path:root+'/browser-created.png'});
 }else if(['prepare','launch','restore'].includes(phase)){
  await page.locator('[data-space="'+cfg.space+'"]').click();await page.locator('[data-party="'+cfg.party+'"]').click();await page.locator('#prepare').waitFor();
  const target=phase==='restore'?page.locator('[data-restore="'+cfg.saves[process.argv[3]].id+'"]'):page.locator('#'+phase);
  await page.screenshot({path:root+'/browser-'+phase+'-before.png'});
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&r.url().endsWith('/'+phase));await target.click();const r=await response;assert.equal(r.status(),200);rows.push({who,action:'actual browser '+phase,result:await r.json()});await page.waitForTimeout(1000);await page.screenshot({path:root+'/browser-'+phase+'-after.png'});
 }else{
  await page.goto(url+'/play?space='+cfg.space+'&party='+cfg.party);await page.locator('#beta-contributions').waitFor();await page.waitForTimeout(1500);
  if(phase==='save'){const response=page.waitForResponse(r=>r.url().endsWith('/save')&&r.request().method()==='POST');await page.locator('#beta-save').click();const r=await response;assert.equal(r.status(),200);rows.push({who,action:'actual browser save',result:await r.json()});}
  if(phase==='reconsider'){
   const original=cfg.stale17.id,el=page.locator('[data-contribution-id="'+original+'"]');await el.waitFor();const details=el.locator('details');if((await details.getAttribute('open'))===null)await el.locator('summary').click();await el.getByRole('button',{name:'Relire la situation puis adapter',exact:true}).click();await page.getByText('Intention à réexaminer avant un nouvel envoi',{exact:true}).waitFor();
   assert.equal(await page.locator('#table-declaration-input').inputValue(),cfg.stale17.text);await page.screenshot({path:root+'/browser-reconsider-before.png'});await page.locator('#table-declaration-input').fill(process.argv[3]);
   const response=page.waitForResponse(r=>r.url().endsWith('/contributions')&&r.request().method()==='POST');await page.locator('#table-send-declaration').click();const r=await response;assert.equal(r.status(),201);assert.equal(r.request().postDataJSON().supersedes,original);const receipt=await r.json();assert.equal(receipt.supersedes,original);rows.push({who,action:'actual browser reconsideration',receipt});fs.writeFileSync(root+'/browser-reconsider-ack-'+Date.now()+'.json',JSON.stringify({utc:new Date().toISOString(),phase,rows,errors},null,2),{mode:0o600});
  }
  if(phase==='roll'){
   const button=page.locator('[data-stage-roll]').first();await button.waitFor();
   await page.screenshot({path:root+'/browser-explicit-roll-before.png'});
   const response=page.waitForResponse(r=>r.url().endsWith('/roll')&&r.request().method()==='POST');
   await button.click();const r=await response;assert.equal(r.status(),200);rows.push({who,action:'explicit pilot-authorized actual browser dice gesture',receipt:await r.json()});
   fs.writeFileSync(root+'/browser-roll-ack-'+Date.now()+'.json',JSON.stringify({utc:new Date().toISOString(),phase,rows,errors},null,2),{mode:0o600});await page.waitForTimeout(1000);
  }
  if(phase==='text'){
   if(who!==process.argv[3]){await ctx.close();continue}
   await page.locator('button[data-table-pane=story]').click().catch(()=>{});await page.locator('#table-declaration-input').fill(process.argv[4]);const response=page.waitForResponse(r=>r.url().endsWith('/contributions')&&r.request().method()==='POST');await page.locator('#table-send-declaration').click();const r=await response;assert.equal(r.status(),201);rows.push({who,action:'actual browser contribution',receipt:await r.json()});fs.writeFileSync(root+'/browser-text-ack-'+Date.now()+'.json',JSON.stringify({utc:new Date().toISOString(),phase,rows,errors},null,2),{mode:0o600});await page.waitForTimeout(1000);
  }
  for(const width of[1280,390]){await page.setViewportSize({width,height:900});if(phase==='final_scene'){await page.locator('button[data-table-pane=story]').click().catch(()=>{});await page.locator('#table-play-section').scrollIntoViewIfNeeded();await page.locator('#table-story-scroll').evaluate(el=>{el.scrollTop=el.scrollHeight}).catch(()=>{});}await page.screenshot({path:root+'/browser-'+phase+'-'+who+'-'+width+'-'+Date.now()+'.png',fullPage:false});rows.push({who,width,action:'actual authenticated DOM read',text:(await page.locator('body').innerText()).slice(0,15000),overflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2)})}
 }
 await ctx.storageState({path:root+'/browser-'+who+'-session.json'});fs.chmodSync(root+'/browser-'+who+'-session.json',0o600);await ctx.close();}
 fs.writeFileSync(root+'/browser-'+phase+'-'+Date.now()+'.json',JSON.stringify({utc:new Date().toISOString(),observation:'Codex Chromium on VPS loopback, not outside authentication',phase,rows,errors},null,2),{mode:0o600});console.log(JSON.stringify({phase,checks:rows.map(r=>({who:r.who,action:r.action,width:r.width,overflow:r.overflow,...r.result})),errors}));
}finally{await browser.close()}})().catch(e=>{let t=String(e);for(const a of Object.values(accounts))t=t.replaceAll(a.password,'[expurgé]');console.error(t);process.exitCode=1});
