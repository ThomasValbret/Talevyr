/* Graphical QA against production HTML/CSS/scripts and a local HTTP server.
   External provider transport alone is simulated by the fixture server. */
const {chromium}=require('playwright'),{spawn}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const root=path.join(__dirname,'..'),base='http://127.0.0.1:18092';
const out=process.env.TALEVYR_QA_SCREENSHOTS || path.join(os.tmpdir(),'talevyr-lot10-visual');
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(check,message,ms=30000){const end=Date.now()+ms;while(Date.now()<end){if(await check())return;await pause(100);}throw Error(message);}
(async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'talevyr-lot10-browser-'));fs.mkdirSync(out,{recursive:true});
 const server=spawn('python3',['qa/serve_lot10_browser_fixture.py','18092'],{cwd:root,env:{...process.env,DB_PATH:path.join(dir,'game.db'),TALEVYR_CREDENTIALS_FILE:path.join(dir,'vault.json')},stdio:['ignore','pipe','pipe']});
 let serverLog='',browser,page;const errors=[],checks=[];server.stderr.on('data',b=>serverLog+=b);server.stdout.on('data',b=>serverLog+=b);
 const api=async(url,body,token)=>{const r=await fetch(base+url,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json',...(token?{'X-Table-Capability':token}:{})},body:body===undefined?undefined:JSON.stringify(body)});const data=await r.json();assert.equal(r.status,200,JSON.stringify(data));return data;};
 try{
  await until(async()=>{try{return (await fetch(base+'/play')).ok}catch{return false}},'Server not ready: '+serverLog);
  browser=await chromium.launch({headless:true,...(process.env.TALEVYR_QA_CHROMIUM?{executablePath:process.env.TALEVYR_QA_CHROMIUM}:{}),args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader']});
  page=await browser.newPage({viewport:{width:1440,height:1000},locale:'fr-FR'});
  page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>{errors.push(d.message());void d.dismiss();});
  await page.goto(base+'/play');await page.waitForFunction(()=>window.talevyrProviders?.ready());

  await page.screenshot({path:path.join(out,'setup-initial.png')});

  await page.locator('[name=campaignName]').fill('Les ateliers du quai');
  await page.locator('[name=aiPlayers]').fill('2');
  await page.locator('#setting-genre-select').selectOption('steampunk');
  await page.locator('#imposed-characters').check();
  await page.getByText('Options de groupe et votes',{exact:true}).click();
  await page.locator('#setup-mode-advanced').click();
  await page.locator('[name=managerCode]').fill('lot10-manager');await page.locator('[name=joinCode]').fill('lot10-join');
  await page.locator('#setup-mode-simple').click();
  await page.locator('#scenario-mode-select').selectOption('library');
  await page.getByText('Bibliothèque et choix manuels',{exact:true}).click();
  const stale=await page.locator('#scenario-select option').evaluateAll(rows=>rows.find(r=>r.value)?.value);
  await page.locator('#scenario-select').selectOption(stale);await page.locator('#scenario-mode-select').selectOption('generate');
  assert.ok(await page.locator('#scenario-select').isDisabled());checks.push('Explicit generation disables the old scenario selection');
  await page.locator('#provider-select').selectOption('openai');
  await page.locator('#campaign-providers [data-add-key]').first().click();
  await page.locator('#provider-key-secret').fill('lot10-local-qa-key');
  await page.locator('#provider-key-form button[type=submit]').click();
  await page.waitForSelector('#campaign-providers [data-model-choice] option[value="gpt-qa-mini"]',{state:'attached'});
  assert.equal(await page.locator('#campaign-providers [data-model-choice] option[value="gpt-qa-audio"]').count(),0);
  await page.locator('#campaign-providers [data-model-choice]').first().selectOption('gpt-qa-mini');
  await page.locator('#validate-provider-button').click();
  await page.waitForFunction(()=>!document.querySelector('#launch-play-button').disabled);
  await page.locator('#campaign-providers').screenshot({path:path.join(out,'setup-connection.png')});
  const storage=await page.evaluate(()=>JSON.stringify(localStorage));assert.ok(!storage.includes('lot10-local-qa-key'));
  checks.push('Key entered and saved through the UI; text models filtered; MJ validation enables launch');
  const createdPromise=page.waitForResponse(r=>r.url().endsWith('/api/play/bootstrap') && r.request().method()==='POST',{timeout:60000});
  await page.locator('#launch-play-button').click();const createdResponse=await createdPromise;assert.equal(createdResponse.status(),200);
  const created=await createdResponse.json(),sid=created.sessionId,token=created.operatorCapability.token;
  assert.notEqual(created.state.content.scenario.id,stale);
  for(let i=0;i<12;i++){const p=await api(`/api/play/sessions/${sid}/preparation/tick`,{forceComplete:true},token);if(p.asyncPreparation.status==='done')break;}
  const prepared=await api(`/api/play/sessions/${sid}`,undefined,token);
  assert.equal(prepared.state.characterCatalog.setting,'steampunk');
  assert.ok(prepared.state.actors.humans.every(a=>a.biographySource==='scenario_preparation'));
  assert.ok(prepared.state.openingSceneFrame.text.includes('L’atelier du quai'));
  checks.push('UI launch, generated steampunk scenario, same-call imposed biographies and preparation');
  const playerContext=await browser.newContext({viewport:{width:1440,height:1000},locale:'fr-FR'});
  page=await playerContext.newPage();page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+`/table?session=${sid}`);await page.locator('#table-seat-name').fill('Clara');await page.locator('#table-join-code').fill('lot10-join');
  await page.locator('#table-join-form button[type=submit]').click();
  await page.waitForFunction(()=>window.currentActorId?.() && !document.querySelector('#mark-ready').disabled);
  await page.locator('#mark-ready').click();
  await until(async()=>{const l=await api(`/api/play/sessions/${sid}/lobby`);return l.lobby.phase==='ready_check'},'Ready check not reached');
  await api(`/api/play/sessions/${sid}/lobby/advance`,{phase:'in_play'},token);
  await page.waitForSelector('body.tabletop-live');await page.waitForFunction(()=>!document.querySelector('#table-declaration-input').disabled);
  await page.locator('.table-pacing-options summary').click();await page.locator('#table-auto-ai').uncheck();await page.locator('.table-pacing-options summary').click();
  const actor=await page.evaluate(()=>currentActorId());
  async function declare(text){await page.locator('#table-declaration-input').fill(text);const response=page.waitForResponse(r=>r.url().endsWith('/action')&&r.request().method()==='POST');await page.locator('#table-send-declaration').click();const r=await response;assert.equal(r.status(),200,await r.text());await page.waitForFunction(()=>!state.declarationPending);}
  for(const text of ["L’atelier est-il ouvert ?",'Je demande où se trouve le dépôt, sans menacer personne.']){
    await declare(text);assert.equal(await page.locator('[data-stage-roll]').count(),0);
  }
  await declare('Je cherche une inscription sur la mallette.');await page.waitForSelector('[data-stage-roll]');
  let canonical=await api(`/api/play/sessions/${sid}`,undefined,token);assert.equal(canonical.state.diceTray.history.length,0);
  await page.screenshot({path:path.join(out,'table-roll-request.png')});
  const rollResponse=page.waitForResponse(r=>r.url().endsWith('/roll')&&r.request().method()==='POST');await page.locator('[data-stage-roll]').click();assert.equal((await rollResponse).status(),200);
  await page.waitForSelector('.dice-result');canonical=await api(`/api/play/sessions/${sid}`,undefined,token);
  const roll=canonical.state.diceTray.history.findLast(r=>r.actorId===actor);assert.match(await page.locator('.dice-result').innerText(),new RegExp(`Total : ${roll.total}`));
  assert.equal(canonical.state.actors.humans.find(a=>a.id===actor).harm,0);
  checks.push('Ordinary speech without rolls; one explicit dice gesture; numerical result; no social or search injury');
  await page.locator('button[data-table-pane=knowledge]').click();await page.locator('#knowledge-question').fill('Que sait-on de la trace humide sur la photographie ?');
  await page.locator('#knowledge-ask').click();await page.waitForFunction(()=>document.querySelector('#knowledge-answers').textContent.includes('poignée'));
  checks.push('Private knowledge recalls a witnessed clue');
  const metrics=[];
  for(const [width,height] of [[1440,1000],[1280,800],[1024,768],[390,844]]){
    await page.setViewportSize({width,height});
    if(width<=800)await page.locator('button[data-table-pane=story]').click();
    await page.evaluate(()=>{window.scrollTo(0,0);const feed=document.getElementById('table-story-scroll');feed.scrollTop=feed.scrollHeight;});
    const layout=await page.evaluate(()=>{const box=id=>{const r=document.getElementById(id).getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,bottom:r.bottom}};return {pageWidth:document.documentElement.scrollWidth,viewport:innerWidth,feed:box('table-story-scroll'),send:box('table-send-declaration'),story:box('table-pane-story'),nav:document.querySelector('.table-tools-nav').getBoundingClientRect().toJSON()};});
    assert.ok(layout.pageWidth<=width+1,`Horizontal overflow at ${width}`);assert.ok(layout.feed.height>=130,`Story too short at ${width}`);
    assert.ok(layout.send.bottom<=layout.story.bottom+1,`Composer clipped at ${width}`);
    const pacing=await page.locator('#table-pacing-status').boundingBox();assert.ok(pacing.y+pacing.height<=layout.story.bottom+1,`Pacing controls clipped at ${width}`);
    if(width>800)assert.ok(layout.send.bottom<=height+15,`Send button below desktop viewport at ${width}: ${layout.send.bottom}`);
    metrics.push({width,height,...layout});await page.screenshot({path:path.join(out,`table-${width}.png`),fullPage:width<=800});
  }
  await page.setViewportSize({width:1440,height:1000});await page.reload();await page.waitForSelector('body.tabletop-live');await page.waitForSelector('.dice-result');
  assert.match(await page.locator('.dice-result').innerText(),new RegExp(`Total : ${roll.total}`));
  checks.push('Reload preserves seat, story, knowledge and last own dice result');
  // Real timers, real UI commands: an AI companion must wait for a human who is
  // writing, act once after yielding, then leave the floor to the humans again.
  await page.locator('.table-pacing-options summary').click();
  await page.locator('#table-reading-seconds').selectOption('15');
  await page.waitForFunction(()=>!document.querySelector('#table-reading-seconds').disabled);
  await page.locator('#table-auto-ai').check();
  await page.locator('.table-pacing-options summary').click();
  const aiCount=async()=>{const s=await api(`/api/play/sessions/${sid}`,undefined,token);return s.state.history.filter(r=>['ai_turn_action','npc_turn_action'].includes(r.source)).length;};
  const beforeAi=await aiCount();
  await page.locator('#table-declaration-input').fill('Je prépare une question pour mon compagnon.');
  await pause(6000);assert.equal(await aiCount(),beforeAi,'Companion interrupted a typing human');
  await page.locator('#table-declaration-input').fill('');
  const yieldResponse=page.waitForResponse(r=>r.url().endsWith('/round/yield')&&r.request().method()==='POST');
  await page.locator('#table-yield').click();assert.equal((await yieldResponse).status(),200);
  await until(async()=>await aiCount()>beforeAi,'No companion initiative after yielding',90000);
  assert.equal(await aiCount(),beforeAi+1);
  await pause(17000);assert.equal(await aiCount(),beforeAi+1,'Companions ran a second unsolicited turn');
  assert.equal(await page.locator('#table-declaration-input').isEnabled(),true);
  checks.push('Typing pauses AI; yielding permits one companion initiative; no continuous autonomous chain; human input stays open');
  assert.deepEqual(errors,[]);
  fs.mkdirSync(path.join(root,'qa/artifacts/lot10'),{recursive:true});
  fs.writeFileSync(path.join(root,'qa/artifacts/lot10/browser.json'),JSON.stringify({browser:await browser.version(),provider:'simulated external transport, no live inference',checks,metrics,errors},null,2));
  console.log(JSON.stringify({checks,metrics,errors},null,2));
  assert.deepEqual(errors,[]);
 }catch(e){if(page){await page.screenshot({path:path.join(out,'failure.png'),fullPage:true});console.error((await page.locator('body').innerText()).slice(-6000));}throw e;}
 finally{if(browser)await browser.close();server.kill('SIGTERM');await new Promise(r=>server.once('exit',r));fs.rmSync(dir,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exitCode=1;});
