// Fetch production /play, CSS and deferred scripts over real HTTP. Only the
// provider transport is simulated, in a separate Python QA server process.
const {test}=require('node:test'),assert=require('node:assert/strict');
const {JSDOM,VirtualConsole,ResourceLoader}=require('jsdom');
const {spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(check,message,ms=12000){const end=Date.now()+ms;while(Date.now()<end){if(await check())return;await pause(40);}throw Error(message);}
const root=path.join(__dirname,'..');
const names=[...fs.readFileSync(path.join(root,'branch_demo_static/play.html'),'utf8').matchAll(/ name="([^"]+)"/g)].map(m=>m[1]);
test('actual setup page: startup, keys, models, saved settings and simple mode', {timeout:90000},async t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'talevyr-setup-')),port=18181,base=`http://127.0.0.1:${port}`;
 const env={...process.env,DB_PATH:path.join(dir,'game.db'),TALEVYR_CREDENTIALS_FILE:path.join(dir,'credentials.json')};
 delete env.OPENAI_API_KEY;delete env.OLLAMA_API_KEY;
 const server=spawn('python3',['qa/serve_lot9_setup_fixture.py',String(port)],{cwd:root,env,stdio:['ignore','pipe','pipe']});
 let serverLog='',saved,reference;const tabs=[];server.stdout.on('data',b=>serverLog+=b);server.stderr.on('data',b=>serverLog+=b);
 class Resources extends ResourceLoader {
   constructor(delay){super();this.delay=delay;}
   fetch(url,options){const result=super.fetch(url,options);return this.delay && url.includes('/provider-settings.js')?result.then(async data=>{await pause(400);return data;}):result;}
 }
 async function page({storage={},failOptional=false,holdOptional=false,delayScript=false,noStorage=false}={}){
   const errors=[],calls=[],pending=[];const vc=new VirtualConsole();
   vc.on('jsdomError',e=>errors.push(e.detail?.stack||e.message));vc.on('error',e=>errors.push(String(e)));
   const dom=await JSDOM.fromURL(base+'/play',{resources:new Resources(delayScript),runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
     Object.defineProperty(w.navigator,'language',{value:'fr-FR'});
     // jsdom lacks native named form access and modal dialogs. Application code is unmodified.
     for(const name of new Set(names))if(!(name in w.HTMLFormElement.prototype))Object.defineProperty(w.HTMLFormElement.prototype,name,{get(){return this.elements.namedItem(name);}});
     w.HTMLElement.prototype.scrollIntoView=function(){};
     w.HTMLDialogElement.prototype.showModal=function(){this.open=true;};
     w.HTMLDialogElement.prototype.close=function(){this.open=false;this.dispatchEvent(new w.Event('close'));};
     w.alert=m=>errors.push(String(m));w.confirm=()=>true;
     for(const [key,value]of Object.entries(storage))w.localStorage.setItem(key,value);
     if(noStorage)Object.defineProperty(w,'localStorage',{get(){throw new w.DOMException('Blocked storage','SecurityError');}});
     w.fetch=async(url,options={})=>{
       calls.push(String(url));
       if(String(url).includes('/compatibility') || String(url).includes('/character/library')){
         if(holdOptional)await new Promise(resolve=>pending.push(resolve));
         if(failOptional)return new Response(JSON.stringify({detail:'QA unavailable'}),{status:503,headers:{'Content-Type':'application/json'}});
       }
       return fetch(new URL(url,base),options);
     };
   }});tabs.push(dom);
   const w=dom.window,d=w.document;
   await until(()=>w.talevyrProviders?.ready(),'Connection widget absent after real page load: '+errors.join('\n'));
   await until(()=>calls.includes('/api/play/settings/credentials'),'Credentials not loaded');
   // Allow the credentials response / saved draft restoration to settle.
   await pause(130);
   const change=(selector,value)=>{const e=d.querySelector(selector);assert.ok(e,selector);if(e.type==='checkbox')e.checked=value;else e.value=value;e.dispatchEvent(new w.Event('change',{bubbles:true}));return e;};
   const visible=selector=>{
     let e=d.querySelector(selector);assert.ok(e,selector);
     for(;e;e=e.parentElement){if(e.hidden||w.getComputedStyle(e).display==='none'||(e.tagName==='DETAILS'&&!e.open))return false;}
     return true;
   };
   return {w,d,errors,calls,change,visible,close(){pending.forEach(r=>r());w.close();},storage:()=>Object.fromEntries(Object.keys(w.localStorage).map(k=>[k,w.localStorage.getItem(k)]))};
 }
 try{
   await until(async()=>{try{return(await fetch(base+'/play')).ok;}catch{return false;}},'Server unavailable: '+serverLog);
   await t.test('automatic and partial content selections are valid; unknown IDs still fail',async()=>{
     let r=await fetch(base+'/api/play/compatibility?worldId=&rulesetId=&castId=&scenarioId=');assert.equal(r.status,200);
     let data=await r.json();assert.equal(data.complete,false);assert.equal(data.score,null);assert.equal(data.automatic.length,4);
     r=await fetch(base+'/api/play/compatibility?worldId=black_lodge_mythos&rulesetId=d20_light');assert.equal(r.status,200);data=await r.json();assert.equal(data.automatic.length,2);assert.ok(data.warnings.some(r=>r.code==='rules_tension'));
     r=await fetch(base+'/api/play/compatibility?worldId=missing-qa-world');assert.equal(r.status,404);
   });
   await t.test('fresh setup: OpenAI key entry visible and technical controls hidden in simple mode',async()=>{
     const p=await page();try{
       assert.equal(p.d.querySelector('#world-select').value,'');p.change('#provider-select','openai');
       assert.ok(p.visible('#campaign-providers [data-add-key]'));
       assert.ok(p.visible('#campaign-providers [data-model-choice]'));
       for(const s of ['#provider-streaming-mode','.clarification-policy-card','#turn-slice-seconds','#ai-launch-section','#embedding-provider','[name=apiKeyEnv]','[name=baseUrl]','[name=model]'])assert.equal(p.visible(s),false,s);
       p.d.querySelector('#show-expert-ai').click();assert.equal(p.d.querySelector('#setup-mode-advanced').getAttribute('aria-selected'),'true');assert.ok(p.visible('#provider-streaming-mode'));
       p.d.querySelector('#setup-mode-simple').click();assert.equal(p.visible('#provider-streaming-mode'),false);assert.equal(p.d.querySelector('#provider-select').value,'openai');
       p.d.querySelector('#launch-readiness-summary a[href="#embedding-launch-section"]').click();assert.ok(p.visible('#embedding-provider'));
       p.d.querySelector('#setup-mode-simple').click();assert.equal(p.visible('#embedding-provider'),false);
       p.d.querySelector('#campaign-providers [data-add-key]').click();assert.ok(p.d.querySelector('#provider-key-dialog').open);assert.equal(p.d.querySelector('#provider-key-secret').type,'password');
       p.d.querySelector('#provider-key-cancel').click();assert.deepEqual(p.errors,[]);
     }finally{p.close();}
   });
   await t.test('save API key through HTTP, list models, validate MJ and enable creation',async()=>{
     const p=await page();try{
       p.change('#provider-select','openai');p.d.querySelector('#campaign-providers [data-add-key]').click();
       p.d.querySelector('#provider-key-secret').value='lot9-fake-key-not-a-real-secret';
       p.d.querySelector('#provider-key-form').dispatchEvent(new p.w.Event('submit',{bubbles:true,cancelable:true}));
       await until(()=>!!p.d.querySelector('#campaign-providers [data-model-choice] option[value="gpt-qa-mini"]'),'Model list absent');
       assert.equal(p.d.querySelector('#provider-key-dialog').open,false);assert.equal(p.d.querySelector('#provider-key-secret').value,'');
       reference=p.d.querySelector('[name=apiKeyEnv]').value;assert.match(reference,/^talevyr-key:/);
       p.change('#campaign-providers [data-model-choice]','gpt-qa-mini');p.d.querySelector('#validate-provider-button').click();
       await until(()=>!p.d.querySelector('#launch-play-button').disabled,'Creation remains locked after valid key/model');
       assert.equal(p.w.buildEmbeddingPlan().apiKeyEnv,reference);assert.equal(p.w.buildEmbeddingPlan().model,'text-embedding-3-small');
       p.change('[name=campaignName]','Les quais de verre');p.d.querySelector('#campaign-settings-save').click();saved=p.storage();
       assert.ok(!JSON.stringify(saved).includes('lot9-fake-key-not-a-real-secret'));
       const response=await fetch(base+'/api/play/settings/credentials',{headers:{'X-Talevyr-Settings':'1'}});assert.equal(response.status,200);assert.ok(!(await response.text()).includes('lot9-fake-key-not-a-real-secret'));
       p.change('#provider-select','ollama');await until(()=>!!p.d.querySelector('#campaign-providers [data-model-choice] option[value="local-qa"]'),'Local models absent');
       assert.equal(p.visible('#campaign-providers [data-key-wrap]'),false);assert.equal(p.d.querySelector('[name=apiKeyEnv]').value,'');
       assert.deepEqual(p.errors,[]);
     }finally{p.close();}
   });
   await t.test('new page restores connection and model, requires a fresh validation',async()=>{
     const p=await page({storage:saved});try{
       await until(()=>p.d.querySelector('[name=campaignName]').value==='Les quais de verre','Draft not restored');
       assert.equal(p.d.querySelector('#provider-select').value,'openai');assert.equal(p.d.querySelector('[name=apiKeyEnv]').value,reference);
       assert.equal(p.d.querySelector('#campaign-providers [data-model-choice]').value,'gpt-qa-mini');assert.ok(p.d.querySelector('#launch-play-button').disabled);
       assert.ok(p.d.querySelector('#campaign-providers [data-model-choice] option[value="gpt-qa-other"]'));assert.deepEqual(p.errors,[]);
     }finally{p.close();}
   });
   await t.test('an invalid saved key can be replaced directly without restarting setup',async()=>{
     const p=await page({storage:saved});try{
       const add=()=>p.d.querySelector('#campaign-providers [data-add-key]').click();
       const submit=secret=>{p.d.querySelector('#provider-key-secret').value=secret;p.d.querySelector('#provider-key-form').dispatchEvent(new p.w.Event('submit',{bubbles:true,cancelable:true}));};
       add();submit('lot9-fake-invalid-key');
       await until(()=>p.d.querySelector('[name=apiKeyEnv]').value!==reference && !p.d.querySelector('#provider-key-dialog').open,'Replacement key not saved');
       await until(()=>!p.d.querySelector('#campaign-providers [data-refresh-models]').disabled,'Model request did not finish');
       assert.ok(p.d.querySelector('#launch-play-button').disabled);assert.ok(p.visible('#campaign-providers [data-add-key]'));
       add();submit('lot9-fake-key-not-a-real-secret');
       await until(()=>p.d.querySelector('[name=apiKeyEnv]').value===reference && !p.d.querySelector('#provider-key-dialog').open,'Correct key not selected again');
       assert.equal(p.d.querySelector('[name=campaignName]').value,'Les quais de verre');assert.deepEqual(p.errors,[]);
     }finally{p.close();}
   });
   await t.test('slow optional libraries do not delay the key form',async()=>{
     const p=await page({holdOptional:true});try{p.change('#provider-select','openai');assert.ok(p.visible('#campaign-providers [data-add-key]'));assert.deepEqual(p.errors,[]);}finally{p.close();}
   });
   await t.test('failed optional checks and late provider script do not break startup',async()=>{
     const p=await page({failOptional:true,delayScript:true});try{
       p.change('#provider-select','openai');assert.ok(p.visible('#campaign-providers [data-add-key]'));assert.match(p.d.querySelector('#compatibility-view').textContent,/indisponible/);assert.deepEqual(p.errors,[]);
     }finally{p.close();}
   });
   await t.test('blocked browser storage still permits connection setup',async()=>{
     const p=await page({noStorage:true});try{p.change('#provider-select','openai');assert.ok(p.visible('#campaign-providers [data-add-key]'));assert.deepEqual(p.errors,[]);}finally{p.close();}
   });
 }finally{
   tabs.forEach(d=>d.window.close());server.kill('SIGTERM');await new Promise(r=>server.once('exit',r));fs.rmSync(dir,{recursive:true,force:true});
 }
});
