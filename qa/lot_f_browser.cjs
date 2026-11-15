const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {chromium}=require('/tmp/talevyr-browser/node_modules/playwright');
(async()=>{
 const run=process.argv[2],ctx=JSON.parse(fs.readFileSync(path.join(run,'web-context.json')));
 const browser=await chromium.launch({headless:true,executablePath:'/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome',args:['--no-sandbox']});
 try {
 const page=await browser.newPage({viewport:{width:1280,height:900}});
 await page.addInitScript(c=>{
  localStorage.setItem(`graphwrite_rpg_player_capability:${c.sid}`,c.Alice.token);
  localStorage.setItem('play_table_session',c.sid);localStorage.setItem('play_table_seat',c.Alice.seat);
 },ctx);
 await page.goto(`${ctx.origin}/table?session=${ctx.sid}&seatId=${ctx.Alice.seat}`);
 if (process.argv[3]) {
  await page.waitForFunction(()=>document.querySelector('#table-scene-title')?.textContent.includes('Position inconnue'));
  const text=await page.locator('#table-narrative-feed').innerText();
  if(process.argv[3]==='unknown') assert.match(text,/Lieu du dernier passage inter-scène : Lieu inconnu/);
  else {assert.match(text,/Lieu du dernier passage inter-scène : Aucun passage enregistré/);assert.match(await page.locator('#table-live-mirror-summary').innerText(),/Lieu de la scène : Lieu inconnu/);}
  console.log('PASS: live DOM absence case '+process.argv[3]);return;
 }
 await page.waitForFunction(()=>document.querySelector('#table-scene-title')?.textContent.includes('Cour des archives'));
 assert.match(await page.locator('#table-live-mirror-summary').innerText(),/Lieu de la scène : Salle de débriefing/);
 assert.match(await page.locator('#table-narrative-feed').innerText(),/Lieu du dernier passage inter-scène : Atelier des cartes/);
 assert.ok(!(await page.locator('body').innerText()).includes('CHAMBRE_PRIVEE_B'));
 await page.screenshot({path:path.join(run,'web-alice.png'),fullPage:true});
 // Delay an actual old-seat response, then use the real join handler to reconnect as Bob.
 let release,observed;const wait=new Promise(r=>release=r),seen=new Promise(r=>observed=r);let held=false;
 await page.route('**/api/play/sessions/*/view?*',async route=>{
  if(!held && route.request().url().includes(ctx.Alice.actor)) {held=true;const response=await route.fetch();observed();await wait;await route.fulfill({response});}
  else await route.continue();
 });
 await page.evaluate(()=>{void refreshLiveMirror({silent:true});});await seen;
 await page.evaluate(c=>{state.seatId=c.Bob.seat;absorbAuthority(c.Bob.joinPayload);renderLobby(c.Bob.joinPayload);},ctx);
 assert.match(await page.locator('#table-scene-title').textContent(),/en attente du siège/);
 release();
 await page.waitForFunction(()=>document.querySelector('#table-scene-title')?.textContent.includes('CHAMBRE_PRIVEE_B'));
 assert.ok(!(await page.locator('#table-scene-title').innerText()).includes('Cour des archives'));
 await page.screenshot({path:path.join(run,'web-bob.png'),fullPage:true});
 fs.writeFileSync(path.join(run,'browser-result.json'),JSON.stringify({projection:'served by isolated RPG app',dom:'three labels rendered from view.locations',seatChange:'legitimately provisioned Bob reconnect; held Alice response discarded; waiting then Bob position',visual:'desktop screenshot inspected separately; no mobile qualification'},null,2));
 console.log('PASS: live DOM, same served contract, real seat change with delayed response');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
