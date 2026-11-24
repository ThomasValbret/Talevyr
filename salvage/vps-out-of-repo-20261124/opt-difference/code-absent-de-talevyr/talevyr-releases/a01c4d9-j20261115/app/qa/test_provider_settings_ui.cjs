// Full setup DOM + real application scripts, offline HTTP fixtures. Dev dependency: jsdom 26.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{execFileSync}=require('node:child_process');
const {JSDOM,VirtualConsole}=require('jsdom');
const root=path.join(__dirname,'..');
const catalog=JSON.parse(execFileSync('python3',['-c','import json;from branch_demo.content import list_catalog;print(json.dumps(list_catalog()))'],{cwd:root,encoding:'utf8'}));
const wait=()=>new Promise(resolve=>setTimeout(resolve,30));
async function setup({storage={},keys=[]}={}){
  const errors=[],requests=[];
  const vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));vc.on('error',e=>errors.push(String(e)));
  const dom=new JSDOM(fs.readFileSync(path.join(root,'branch_demo_static/play.html'),'utf8').replace(/<script[^>]*src=[\s\S]*?<\/script>/g,''),{url:'http://localhost:8000/play',runScripts:'dangerously',virtualConsole:vc,pretendToBeVisual:true});
  const w=dom.window,d=w.document;
  w.HTMLElement.prototype.scrollIntoView=function(){};
  w.HTMLDialogElement.prototype.showModal=function(){this.open=true;};
  w.HTMLDialogElement.prototype.close=function(){this.open=false;this.dispatchEvent(new w.Event('close'));};
  w.alert=message=>errors.push(String(message));w.confirm=()=>true;
  // jsdom lacks the browser's named form property accessor.
  for(const form of d.forms)for(const field of form.elements)if(field.name && !form[field.name])Object.defineProperty(form,field.name,{get:()=>form.elements.namedItem(field.name)});
  for(const [key,value] of Object.entries(storage))w.localStorage.setItem(key,value);
  let validateResolve;
  w.fetch=async(url,options={})=>{
    const body=options.body?JSON.parse(options.body):{};requests.push({url,body,method:options.method});
    let result={};
    if(url==='/api/play/catalog')result=catalog;
    else if(url.includes('settings/credentials')){
      if(options.method==='POST'){result={id:'talevyr-key:'+keys.length,provider:body.provider,baseUrl:body.baseUrl,label:body.label};keys.push(result);}
      else if(options.method==='DELETE'){keys=keys.filter(k=>!url.endsWith(encodeURIComponent(k.id)));result={ok:true};}
      else result={credentials:keys,environment:{}};
    }else if(url.endsWith('settings/models'))result={models:[{id:'gpt-test-mini',kind:'text'},{id:'text-embedding-test',kind:'embedding'}]};
    else if(url.endsWith('settings/embedding-test'))result={ok:true,dimensions:3};
    else if(url.endsWith('provider/validate')){
      if(w.deferValidation)await new Promise(resolve=>{validateResolve=resolve;});
      if(w.validationError)return {ok:false,status:502,json:async()=>({detail:w.validationError}),text:async()=>JSON.stringify({detail:w.validationError})};
      result={token:'validation-test-token',amorce:'Une porte s’ouvre.'};
    }else if(url.includes('character/assets'))result={items:[]};
    else if(url.includes('compatibility'))result={ok:true,issues:[],warnings:[],recommendations:[]};
    return {ok:true,json:async()=>result,text:async()=>JSON.stringify(result)};
  };
  for(const name of ['play.js','campaign-ui.js','provider-settings.js']){
    const script=d.createElement('script');script.textContent=fs.readFileSync(path.join(root,'branch_demo_static/play-assets',name),'utf8');d.body.append(script);
  }
  await wait();
  const change=(selector,value)=>{const el=d.querySelector(selector);assert.ok(el,selector);if(el.type==='checkbox')el.checked=value;else el.value=value;el.dispatchEvent(new w.Event('change',{bubbles:true}));return el;};
  return {w,d,requests,errors,change,keys,close:()=>w.close(),finishValidation:()=>validateResolve?.(),storage:()=>Object.fromEntries(Object.keys(w.localStorage).map(k=>[k,w.localStorage.getItem(k)]))};
}

test('setup initializes, saves a key, lists models and shares it with embeddings',async()=>{
  const h=await setup();try{
    assert.deepEqual(h.errors,[]);
    h.change('#provider-select','openai');
    h.d.querySelector('#campaign-providers [data-add-key]').click();
    assert.ok(h.d.querySelector('#provider-key-dialog').open);
    h.d.querySelector('#provider-key-secret').value='fake-key-for-dom-tests';
    h.d.querySelector('#provider-key-form').dispatchEvent(new h.w.Event('submit',{cancelable:true,bubbles:true}));await wait();
    assert.equal(h.d.querySelector('#provider-key-secret').value,'');
    assert.equal(h.d.querySelector('[name=apiKeyEnv]').value,'talevyr-key:0');
    assert.equal(h.d.querySelector('[name=baseUrl]').value,'https://api.openai.com/v1');
    assert.ok(h.d.querySelector('#campaign-providers [data-url-wrap]').hidden);
    h.change('#campaign-providers [data-model-choice]','gpt-test-mini');
    h.d.querySelector('#validate-provider-button').click();await wait();
    assert.match(h.d.querySelector('#provider-validation-status').textContent,/Provider OK/);
    h.change('#embedding-enabled',true);h.change('#embedding-provider','openai');await wait();
    h.change('#embedding-launch-section [data-model-choice]','text-embedding-test');
    h.d.querySelector('#test-embedding').click();await wait();
    const call=h.requests.find(r=>r.url.endsWith('/embedding-test'));
    assert.equal(call.body.apiKeyEnv,'talevyr-key:0');
    assert.match(h.d.querySelector('#launch-readiness-summary').textContent,/Testée/);
    const plan=h.w.buildEmbeddingPlan();
    assert.equal(plan.apiKeyEnv,'talevyr-key:0');
    assert.equal(plan.model,'text-embedding-test');
    assert.equal(plan.instantiation,'provider_vectors_v1');
    h.d.querySelector('#campaign-settings-save').click();
    assert.ok(!JSON.stringify(h.storage()).includes('fake-key-for-dom-tests'));
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});

test('settings and shared specialized IA survive page reload without a plaintext key',async()=>{
  const keys=[{id:'talevyr-key:qa',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Test'}];
  const first=await setup({keys});let saved;
  try{
    first.change('#provider-select','openai');await wait();
    first.change('#campaign-providers [data-model-choice]','gpt-test-mini');
    first.d.querySelector('#add-ai-launch-slot').click();
    first.change('[data-ai-slot-provider]','openai');await wait();
    first.change('[data-ai-launch-slot] [data-model-choice]','gpt-test-mini');
    first.change('[name=campaignName]','Les tours de verre');
    first.d.querySelector('#campaign-settings-save').click();saved=first.storage();
    assert.deepEqual(first.errors,[]);
  }finally{first.close();}
  const second=await setup({storage:saved,keys});try{
    assert.equal(second.d.querySelector('[name=campaignName]').value,'Les tours de verre');
    assert.equal(second.d.querySelector('#provider-select').value,'openai');
    assert.equal(second.d.querySelector('[name=model]').value,'gpt-test-mini');
    assert.equal(second.d.querySelector('[data-ai-slot-provider]').value,'openai');
    assert.equal(second.d.querySelector('[data-ai-slot-model]').value,'gpt-test-mini');
    assert.equal(second.d.querySelector('[data-ai-slot-api-key-env]').value,'talevyr-key:qa');
    assert.equal(second.d.querySelector('[data-ai-slot-credential-choice]').value,'inherit');
    assert.deepEqual(second.errors,[]);
  }finally{second.close();}
});

test('a validation response cannot validate a model selected later',async()=>{
  const h=await setup({keys:[{id:'talevyr-key:qa',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Test'}]});try{
    h.change('#provider-select','openai');await wait();h.change('#campaign-providers [data-model-choice]','gpt-test-mini');
    h.w.deferValidation=true;h.d.querySelector('#validate-provider-button').click();await wait();
    h.change('#campaign-providers [data-manual-model]','another-model');h.finishValidation();await wait();
    assert.doesNotMatch(h.d.querySelector('#provider-validation-status').textContent,/Provider OK/);
    assert.ok(h.d.querySelector('#launch-play-button').disabled);
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});

test('embeddings default on, can be disabled and remain nonblocking',async()=>{
  const h=await setup();try{
    assert.ok(h.d.querySelector('#embedding-enabled').checked);
    assert.ok(!h.d.querySelector('#embedding-settings-fields').hidden);
    assert.match(h.d.querySelector('#launch-readiness-summary').textContent,/Activée/);
    h.change('#embedding-enabled',true);assert.ok(!h.d.querySelector('#embedding-settings-fields').hidden);
    assert.match(h.d.querySelector('#launch-readiness-summary').textContent,/À tester/);
    h.change('#embedding-enabled',false);assert.ok(h.d.querySelector('#embedding-settings-fields').hidden);
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});

test('failed validation stays inline and key entry remains usable',async()=>{
  const h=await setup();try{
    h.change('#campaign-providers [data-manual-model]','qwen3:8b');
    h.w.validationError='Le modèle ne répond pas.';
    h.d.querySelector('#validate-provider-button').click();await wait();
    assert.match(h.d.querySelector('#provider-validation-status').textContent,/Le modèle ne répond pas/);
    assert.ok(!h.d.querySelector('#validate-provider-button').disabled);
    h.change('#provider-select','openai');
    h.d.querySelector('#campaign-providers [data-add-key]').click();
    assert.ok(h.d.querySelector('#provider-key-dialog').open);
    assert.doesNotMatch(h.d.querySelector('#provider-validation-status').textContent,/Le modèle ne répond pas/);
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});

test('late failure from old model cannot overwrite new connection status',async()=>{
  const h=await setup();try{
    h.change('#campaign-providers [data-manual-model]','qwen3:8b');
    h.w.deferValidation=true;h.w.validationError='OLD_MODEL_ERROR';
    h.d.querySelector('#validate-provider-button').click();await wait();
    h.change('#provider-select','openai');
    h.finishValidation();await wait();
    assert.doesNotMatch(h.d.querySelector('#provider-validation-status').textContent,/OLD_MODEL_ERROR/);
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});

test('model count describes visible choices and updates with specialized filter',async()=>{
  const h=await setup({keys:[{id:'talevyr-key:qa',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Test'}]});try{
    h.change('#provider-select','openai');await wait();
    assert.match(h.d.querySelector('#campaign-providers [data-model-status]').textContent,/1 modèles proposés · 1 modèles spécialisés masqués/);
    const control=h.d.querySelector('#campaign-providers');
    const checkbox=[...control.querySelectorAll('input[type=checkbox]')].find(el=>el.parentElement.textContent.includes('spécialisés'));
    assert.ok(checkbox);checkbox.checked=true;checkbox.dispatchEvent(new h.w.Event('change',{bubbles:true}));
    assert.match(control.querySelector('[data-model-status]').textContent,/2 modèles proposés/);
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});

test('a second contributor key is optional and does not replace the shared connection',async()=>{
  const keys=[{id:'talevyr-key:host',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Hôte'},
              {id:'talevyr-key:guest',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Contribution'}];
  const h=await setup({keys});try{
    h.change('#provider-select','openai');await wait();
    h.change('#primary-credential-choice','talevyr-key:host');
    h.d.querySelector('#add-ai-launch-slot').click();h.change('[data-ai-slot-provider]','openai');await wait();
    assert.equal(h.d.querySelector('[data-ai-slot-api-key-env]').value,'talevyr-key:host');
    h.change('[data-ai-slot-credential-choice]','talevyr-key:guest');
    assert.equal(h.d.querySelector('[data-ai-slot-api-key-env]').value,'talevyr-key:guest');
    assert.equal(h.d.querySelector('[name=apiKeyEnv]').value,'talevyr-key:host');
    h.change('[data-ai-slot-credential-choice]','inherit');
    assert.equal(h.d.querySelector('[data-ai-slot-api-key-env]').value,'talevyr-key:host');
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});

test('lot6 embeddings inherit OpenAI and its cheapest dedicated model by default',async()=>{
 const h=await setup({keys:[{id:'talevyr-key:qa',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Hôte'}]});try{
  h.change('#provider-select','openai');await wait();const plan=h.w.buildEmbeddingPlan();
  assert.equal(plan.enabled,true);assert.equal(plan.inheritPrimary,true);assert.equal(plan.provider,'openai');assert.equal(plan.model,'text-embedding-3-small');assert.equal(plan.apiKeyEnv,'talevyr-key:qa');assert.deepEqual(h.errors,[]);
 }finally{h.close();}
});
test('lot6 director pool inherits the primary connection and offers key/model controls',async()=>{
 const h=await setup({keys:[{id:'talevyr-key:qa',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Hôte'}]});try{
  h.change('#provider-select','openai');await wait();h.change('#campaign-providers [data-model-choice]','gpt-test-mini');
  const pool=h.d.querySelector('#provider-pool-list');h.w.renderProviderPool(pool,[{id:'primary',inheritPrimary:true,label:'IA principale'}]);
  assert.ok(pool.querySelector('[data-slot-inherit]').checked);assert.ok(pool.querySelector('.provider-connection').hidden);
  let data=h.w.collectProviderPool(pool)[0];assert.equal(data.apiKeyEnv,'talevyr-key:qa');assert.equal(data.model,'gpt-test-mini');
  h.change('#provider-pool-list [data-slot-inherit]',false);assert.ok(!pool.querySelector('.provider-connection').hidden);assert.ok(pool.querySelector('[data-add-key]'));assert.ok(pool.querySelector('[data-model-choice]'));assert.deepEqual(h.errors,[]);
 }finally{h.close();}
});


test('lot6 embedding key override disables connection inheritance without duplicating the key',async()=>{
 const h=await setup({keys:[{id:'talevyr-key:host',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Hôte'},{id:'talevyr-key:guest',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Autre connexion'}]});try{
  h.change('#provider-select','openai');await wait();h.change('#embedding-credential-choice','talevyr-key:guest');
  const plan=h.w.buildEmbeddingPlan();assert.equal(plan.apiKeyEnv,'talevyr-key:guest');assert.equal(plan.inheritPrimary,false);assert.equal(plan.provider,'openai');assert.deepEqual(h.errors,[]);
 }finally{h.close();}
});

test('lot7 defaults to generated choices and never silently selects the first content pack',async()=>{
  const h=await setup();try {
    assert.equal(h.d.querySelector('#world-select').value,'');
    assert.equal(h.d.querySelector('#scenario-select').value,'');
    assert.equal(h.d.querySelector('[name=voteWorld]').checked,false);
  }finally{h.close();}
});

test('lot7 recovery shares key/model widgets and preserves edits across notebook polling',async()=>{
  const h=await setup({keys:[{id:'talevyr-key:recovery',provider:'openai',baseUrl:'https://api.openai.com/v1',label:'Clé de test'}]});try{
    const session={sessionId:'recover-game',state:{provider:{provider:'openai',model:'gpt-4o',apiKeyEnv:'talevyr-key:recovery'}}};
    const lobby={launchCorridor:{providerRecovery:{status:'blocked_recoverable',lastReason:'timeout'}}};
    h.w.renderLaunchRoomProviderRecovery(session,lobby);await wait();
    const panel=h.d.querySelector('#launch-room-provider-recovery');
    assert.ok(panel.querySelector('[data-recovery-api-key-env]').closest('label').hidden);
    assert.ok(panel.querySelector('[data-recovery-base-url]').closest('label').hidden);
    assert.ok(panel.querySelector('[data-credential-choice]'));
    h.change('#launch-room-provider-recovery [data-model-choice]','gpt-test-mini');
    h.d.querySelector('#campaign-settings-save').focus();
    h.w.renderLaunchRoomProviderRecovery(session,lobby);
    assert.equal(panel.querySelector('[data-recovery-model]').value,'gpt-test-mini');
    h.change('#launch-room-provider-recovery [data-recovery-provider]','ollama');await wait();
    assert.equal(panel.querySelector('[data-recovery-api-key-env]').value,'');
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});
