/* Actual isolated Chromium, no intercepted API or supplier responses.
   Accounts are synthetic, protected on the VPS. Not an external human trial. */
'use strict';
const fs=require('fs'),assert=require('assert/strict'),{chromium}=require('/tmp/talevyr-browser/node_modules/playwright');
const root='/var/lib/talevyr-world-consequences/stage/control',cfg=JSON.parse(fs.readFileSync(root+'/recipe.json')),accounts=JSON.parse(fs.readFileSync(root+'/qa-accounts.json')),url='https://localhost:18439',phase=process.argv[2]||'observe',label=process.argv[3]||phase;
assert(/^[a-zA-Z0-9_.-]{1,80}$/.test(label));assert(/^[a-f0-9-]{36}$/.test(cfg.space));assert(/^[a-f0-9-]{36}$/.test(cfg.party));
const base='/api/beta/spaces/'+cfg.space+'/parties/'+cfg.party;
const expectations=fs.existsSync(root+'/ui-expectations.json')?JSON.parse(fs.readFileSync(root+'/ui-expectations.json')):{};
function save(file,value){fs.writeFileSync(file,JSON.stringify(value,null,2),{mode:0o600});fs.chmodSync(file,0o600)}
async function screenshot(page,file){await page.screenshot({path:file});fs.chmodSync(file,0o600)}
(async()=>{const browser=await chromium.launch({executablePath:'/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome',args:['--no-sandbox']});const rows=[],errors=[],network=[],denials=[];
try{
 for(const who of phase==='regie'?['admin']:['alice','bob']){
  const saved=root+'/browser-'+who+'-session.json',context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1280,height:900},...(fs.existsSync(saved)?{storageState:saved}:{})}),page=await context.newPage();
  context.on('request',r=>network.push({method:r.method(),path:new URL(r.url()).pathname}));page.on('pageerror',error=>errors.push(error.message));
  const health=await(await context.request.get(url+'/healthz')).json();assert.equal(health.sha,cfg.servingSha||cfg.sha);
  await page.goto(url);if(await page.locator('#login').isVisible()){await page.locator('#login input[name=name]').fill(accounts[who].name);await page.locator('#login input[name=password]').fill(accounts[who].password);await page.locator('#login button').click();await page.locator('#login').waitFor({state:'detached'});}
  if(phase==='regie'){
   assert(fs.existsSync(root+'/regie-selection.json'),'Select recorded branch/step IDs explicitly before browser inspection');
   const selected=JSON.parse(fs.readFileSync(root+'/regie-selection.json'));assert(selected.length>=2);
   for(const width of[1280,390]){
    await page.setViewportSize({width,height:900});
    for(const [i,step]of selected.slice(0,2).entries()){
     await page.goto(url+'/regie?space='+cfg.space+'&party='+cfg.party+'&branch='+step.branch+'&step='+step.step);
     await page.locator('#detail h2').first().filter({hasText:step.step}).waitFor();const text=await page.locator('#detail').innerText();
     assert(text.includes('Scénario et préparation'));assert(!await page.locator('#detail img').count());await screenshot(page,root+'/browser-'+label+'-regie-'+i+'-'+width+'.png');
     rows.push({who,width,branch:step.branch,step:step.step,kind:'Actual authenticated historical regie DOM, recorded state only',overflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2)});
    }
   }
  }else{
   await page.goto(url+'/play?space='+cfg.space+'&party='+cfg.party);await page.locator('#beta-contributions').waitFor();await page.locator('button[data-table-pane=knowledge]').click();
   // The real client controls apply its projection; wait for its native render.
   await page.locator('#known-world-consequence-list .known-world-consequence').first().waitFor({timeout:30000});
   for(const width of[1280,390]){
    await page.setViewportSize({width,height:900});await page.locator('button[data-table-pane=knowledge]').click();
    await page.locator('#known-world-consequences').scrollIntoViewIfNeeded();
    for(const details of await page.locator('#known-world-consequence-list details').all()){if(await details.getAttribute('open')===null)await details.locator('summary').click();}
    const text=await page.locator('#known-world-consequences').innerText();
    for(const required of expectations[who]?.contains||[])assert(text.includes(required),'Missing expected known value: '+required);
    for(const forbidden of expectations[who]?.excludes||[])assert(!text.includes(forbidden),'Forbidden value reached '+who);
    const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2);assert.equal(overflow,false);await screenshot(page,root+'/browser-'+label+'-'+who+'-'+width+'.png');
    rows.push({who,width,kind:'Actual authenticated player known-state DOM','text':text,expected:expectations[who]||null,overflow});
   }
   for(const suffix of ['/regie','/regie/export.json','/regie/export.html']){const response=await context.request.get(url+base+suffix);assert.equal(response.status(),403);denials.push({who,path:suffix,status:403})}
  }
  await context.storageState({path:saved});fs.chmodSync(saved,0o600);await context.close();
 }
 assert.equal(errors.length,0,errors.join(';'));assert(network.filter(r=>r.method==='POST').every(r=>r.path==='/api/beta/login'),'Read-only browser must not issue game/AI commands');
 const proof={utc:new Date().toISOString(),phase,label,sha:cfg.servingSha||cfg.sha,kind:'Actual Codex-operated Chromium on isolated VPS loopback; supplier simulation separate; no exterior human qualification',rows,errors,denials,network:{count:network.length,postPaths:[...new Set(network.filter(r=>r.method==='POST').map(r=>r.path))],gameOrGenerationRequests:0},realProviderAttempts:0};
 save(root+'/browser-'+label+'.json',proof);console.log(JSON.stringify({label,phase,rows:rows.map(r=>({who:r.who,width:r.width,step:r.step,overflow:r.overflow})),denials:denials.length,errors,realProviderAttempts:0}));
}finally{await browser.close()}})().catch(error=>{let text=String(error);for(const account of Object.values(accounts))text=text.replaceAll(account.password,'[expurgé]');console.error(text);process.exitCode=1});
