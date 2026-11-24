/* Authenticated loopback Chromium recall probe. Raw captures stay in protected VPS control storage. */
'use strict';
const fs = require('fs');
const assert = require('assert/strict');
const { chromium } = require('/tmp/talevyr-browser/node_modules/playwright');
const root = '/var/lib/talevyr-autonomous-gm/stage/control';
const cfg = JSON.parse(fs.readFileSync(root + '/recipe.json'));
const approved = JSON.parse(fs.readFileSync('/var/lib/talevyr-autonomous-gm/stage/approved-image.json'));
const accounts = JSON.parse(fs.readFileSync(root + '/qa-accounts.json'));
const url = 'https://localhost:18442';
const who = process.argv[2] || 'alice';
const width = Number(process.argv[3] || 1280);
const text = process.argv.slice(4).join(' ');
assert.equal(cfg.sha, approved.sha);
assert.equal(cfg.party, '81803788-067b-455a-b2b4-4c8e04fda56c');
assert(['alice', 'bob'].includes(who));
assert([1280, 390].includes(width));
assert(text.length >= 20 && text.length <= 2000);

(async () => {
  const browser = await chromium.launch({executablePath:'/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome',args:['--no-sandbox']});
  const name = 'canonical-recall-' + Date.now();
  const result = {utc:new Date().toISOString(),sha:cfg.sha,party:cfg.party,space:cfg.space,actor:who,width,kind:'actual authenticated Chromium input; Codex pilot; OpenAI provenance checked in finance ledger'};
  try {
    const session = root + '/browser-' + who + '-session.json';
    const context = await browser.newContext({ignoreHTTPSErrors:true,viewport:{width,height:900},...(fs.existsSync(session)?{storageState:session}:{})});
    const page = await context.newPage(); page.setDefaultTimeout(30000);
    const errors=[]; page.on('pageerror',e=>errors.push(String(e.message).slice(0,500)));
    await page.goto(url);
    if (await page.locator('#login').isVisible()) {
      await page.locator('#login input[name=name]').fill(accounts[who].name);
      await page.locator('#login input[name=password]').fill(accounts[who].password);
      await page.locator('#login button').click();
      await page.locator('#login').waitFor({state:'detached'});
    }
    const health=await page.evaluate(async()=>{const r=await fetch('/healthz');return r.ok?await r.json():{status:r.status}});
    assert.equal(health.sha,cfg.sha);
    await page.goto(url+'/play?space='+encodeURIComponent(cfg.space)+'&party='+encodeURIComponent(cfg.party));
    await page.locator('#beta-contributions').waitFor();
    await page.locator('button[data-table-pane=story]').click().catch(()=>{});
    const input=page.locator('#table-declaration-input'); await input.fill(text);
    const box=page.locator('#beta-contribution-mode'); if(await box.count())await box.selectOption('scene');
    result.healthSha=health.sha; result.before={draft:await input.inputValue(),sendEnabled:await page.locator('#table-send-declaration').isEnabled(),mode:await box.inputValue().catch(()=>null)};
    await page.screenshot({path:root+'/'+name+'-before.png'});
    const responseWait=page.waitForResponse(r=>r.request().method()==='POST'&&r.url().endsWith('/contributions'),{timeout:30000});
    await page.locator('#table-send-declaration').click();
    const response=await responseWait; assert.equal(response.status(),201);
    const receipt=await response.json(); const row=receipt.contribution||receipt; result.receipt={id:row.id,status:row.status,native:row.native,actorId:row.actorId,receivedAt:row.receivedAt,text:row.text,interpretation:row.interpretation};
    assert.equal(row.text,text);
    const article=page.locator('[data-contribution-id="'+row.id+'"]'); await article.waitFor();
    await page.waitForFunction(id=>{const e=document.querySelector('[data-contribution-id="'+CSS.escape(id)+'"]');return e&&['done','needs_confirmation','uncertain','cancelled'].includes(e.getAttribute('data-contribution-status'))},row.id,{timeout:600000}).catch(async()=>{result.pollTimeout=true});
    result.observations=[];
    for(const w of [1280,390]){
      await page.setViewportSize({width:w,height:900});
      await page.waitForTimeout(250);
      const live=page.locator('[data-contribution-id="'+row.id+'"]');
      const details=live.locator('details[data-contribution]');
      if(await details.count() && await details.getAttribute('open')===null)await details.locator('summary').click();
      result.observations.push({width:w,status:await live.getAttribute('data-contribution-status'),text:await live.innerText(),overflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2)});
      await page.screenshot({path:root+'/'+name+'-'+w+'.png'});
    }
    result.pageErrors=errors; result.finishedUtc=new Date().toISOString();
    const path=root+'/'+name+'.json'; fs.writeFileSync(path,JSON.stringify(result,null,2),{mode:0o600});fs.chmodSync(path,0o600);
    await context.storageState({path:session});fs.chmodSync(session,0o600);await context.close();
    console.log(JSON.stringify({capture:path,receipt:result.receipt.id,terminal:result.observations.map(x=>x.status),healthSha:result.healthSha,pollTimeout:Boolean(result.pollTimeout),pageErrors:errors.length}));
  } finally { await browser.close(); }
})().catch(e=>{console.error(String(e).slice(0,1000));process.exitCode=1});
