// Real player HTML and scripts in a DOM; all HTTP calls are explicit offline fixtures.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { JSDOM, VirtualConsole } = require('jsdom');
const fs = require('node:fs'), path = require('node:path');
const root = path.join(__dirname, '..');
const wait = () => new Promise(resolve => setTimeout(resolve, 30));
async function setup({ready=false, editable=true, storedSeat='alice'}={}) {
  const errors=[], calls=[];
  const vc = new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));vc.on('error',e=>errors.push(String(e)));
  const html=fs.readFileSync(path.join(root,'branch_demo_static/table.html'),'utf8').replace(/<script[^>]*src=[\s\S]*?<\/script>/g,'');
  const dom=new JSDOM(html,{url:'http://localhost:8000/table?session=game',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc});
  const w=dom.window,d=w.document;
  w.localStorage.setItem('play_table_seat',storedSeat);
  w.localStorage.setItem('graphwrite_rpg_player_capability:game','cap-alice');
  w.HTMLElement.prototype.scrollIntoView=function(){};
  w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){}});
  const data={sessionId:'game',projectName:'Les brumes',authority:{revision:0},
    lobby:{phase:'character_build',ready:{alice:ready},readySeats:ready?1:0,seatClaims:[{seatId:'alice',actorId:'h1',displayName:'Alice'}],
      availableActors:[{id:'h1',name:'Ariane'}],players:[{seatId:'alice',characterName:'Ariane',assigned:true,ready}],selected:{},votes:{},chat:[]},
    ownCharacter:{seatId:'alice',actorId:'h1',name:'Ariane',archetype:'Cartographe',biography:'Une histoire déjà enregistrée.',editable,ready,maxChars:4000,aiAvailable:editable},
    options:{worlds:[],rulesets:[],parameters:{}},content:{}};
  let release;w.fetch=async(url,options={})=>{
    const body=options.body?JSON.parse(options.body):{};calls.push({url,body,headers:options.headers});
    if(url.endsWith('/bio/propose')) {
      if(w.delayGeneration)await new Promise(resolve=>{release=resolve;});
      return {ok:true,json:async()=>({model:'petit-modèle',proposals:[{title:'<img src=x onerror=alert(1)>',bio:'Une cartographe veut retrouver sa sœur.'},{title:'Deuxième voie',bio:'Une soigneuse recherche un remède.'}]})};
    }
    if(url.endsWith('/bio')) {
      if(w.failSave)return {ok:false,status:422,statusText:'Unavailable',json:async()=>({detail:'Échec simulé'})};
      if(w.delaySave)await new Promise(resolve=>{release=resolve;});
      data.ownCharacter.biography=body.bio.trim();data.ownCharacter.ready=false;data.lobby.ready.alice=false;
    }
    if(url.endsWith('/ready')) {data.ownCharacter.ready=body.ready;data.lobby.ready.alice=body.ready;}
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(data))};
  };
  for(const name of ['table.js','table-ui.js']) {
    const script=d.createElement('script');script.textContent=fs.readFileSync(path.join(root,'branch_demo_static/play-assets',name),'utf8');d.body.append(script);
  }
  await wait();
  const edit=text=>{d.getElementById('table-bio-edit').value=text;d.getElementById('table-bio-edit').dispatchEvent(new w.Event('input',{bubbles:true}));};
  return {w,d,data,calls,errors,edit,release:()=>release?.(),close:()=>w.close()};
}

test('private biography is prefilled, editable, and polling preserves a draft',async()=>{
  const h=await setup();try {
    assert.deepEqual(h.errors,[]);
    assert.equal(h.d.getElementById('table-bio-edit').value,'Une histoire déjà enregistrée.');
    assert.equal(h.d.getElementById('table-character-name').textContent,'Ariane');
    h.edit('Mon histoire en cours');await h.w.refreshLobby();
    assert.equal(h.d.getElementById('table-bio-edit').value,'Mon histoire en cours');
  }finally{h.close();}
});

test('AI proposals require explicit selection and render as text',async()=>{
  const h=await setup();try {
    h.d.getElementById('generate-bio').click();await wait();
    assert.equal(h.d.querySelectorAll('[data-bio-proposal]').length,2);
    assert.equal(h.d.querySelectorAll('#table-bio-proposals img').length,0);
    assert.equal(h.d.getElementById('table-bio-edit').value,'Une histoire déjà enregistrée.');
    h.d.querySelector('[data-bio-proposal="1"]').click();
    assert.equal(h.d.getElementById('table-bio-edit').value,'Une soigneuse recherche un remède.');
    assert.equal(h.calls.filter(c=>c.url.endsWith('/bio')).length,0);
    assert.equal(h.calls.find(c=>c.url.endsWith('/bio/propose')).headers['X-Table-Capability'],'cap-alice');
  }finally{h.close();}
});

test('confirm saves the edited bio before marking ready',async()=>{
  const h=await setup();try {
    h.edit('Bio corrigée.');h.d.getElementById('mark-ready').click();await wait();
    const mutations=h.calls.filter(c=>c.url.endsWith('/bio')||c.url.endsWith('/ready'));
    assert.ok(mutations[0].url.endsWith('/bio'));assert.ok(mutations[1].url.endsWith('/ready'));
    assert.equal(h.data.ownCharacter.biography,'Bio corrigée.');assert.equal(h.data.ownCharacter.ready,true);
    assert.equal(h.d.getElementById('mark-ready').disabled,true);
  }finally{h.close();}
});

test('a failed save keeps the draft and never marks ready',async()=>{
  const h=await setup();try {
    h.w.failSave=true;h.edit('Ne pas perdre ce texte');h.d.getElementById('mark-ready').click();await wait();
    assert.equal(h.calls.filter(c=>c.url.endsWith('/ready')).length,0);
    assert.equal(h.d.getElementById('table-bio-edit').value,'Ne pas perdre ce texte');
    assert.match(h.d.getElementById('table-bio-status').textContent,/impossible/);
    assert.equal(h.d.getElementById('mark-ready').disabled,false);
  }finally{h.close();}
});

test('continued typing during save prevents stale confirmation',async()=>{
  const h=await setup();try {
    h.w.delaySave=true;h.edit('Première version');h.d.getElementById('mark-ready').click();await wait();
    h.edit('Nouvelle version');h.release();await wait();
    assert.equal(h.calls.filter(c=>c.url.endsWith('/ready')).length,0);
    assert.equal(h.d.getElementById('table-bio-edit').value,'Nouvelle version');
    assert.match(h.d.getElementById('table-bio-status').textContent,/continué/);
  }finally{h.close();}
});

test('editing a ready character withdraws confirmation immediately',async()=>{
  const h=await setup({ready:true});try {
    h.edit('Une révision');await wait();
    assert.equal(h.data.ownCharacter.ready,false);
    assert.equal(h.calls.find(c=>c.url.endsWith('/ready')).body.ready,false);
    assert.equal(h.d.getElementById('table-bio-edit').value,'Une révision');
  }finally{h.close();}
});

test('generation double-click makes one request and never overwrites typing',async()=>{
  const h=await setup();try {
    h.w.delayGeneration=true;h.d.getElementById('generate-bio').click();h.d.getElementById('generate-bio').click();await wait();
    await h.w.refreshLobby();assert.equal(h.d.getElementById('generate-bio').disabled,true);
    h.edit('Texte pendant la génération');h.release();await wait();
    assert.equal(h.calls.filter(c=>c.url.endsWith('/bio/propose')).length,1);
    assert.equal(h.d.getElementById('table-bio-edit').value,'Texte pendant la génération');
  }finally{h.close();}
});

test('imposed sheet is readable and can be confirmed without editing',async()=>{
  const h=await setup({editable:false});try {
    assert.equal(h.d.getElementById('table-bio-edit').readOnly,true);
    assert.equal(h.d.getElementById('bio-ai-controls').hidden,true);
    assert.equal(h.d.getElementById('mark-ready').disabled,false);
    h.d.getElementById('mark-ready').click();await wait();
    assert.equal(h.calls.filter(c=>c.url.endsWith('/bio')).length,0);
    assert.equal(h.data.ownCharacter.ready,true);
  }finally{h.close();}
});


test('resume uses the authenticated seat even after another game was opened',async()=>{
  const h=await setup({storedSeat:'a-seat-from-another-game'});try {
    assert.equal(h.w.localStorage.getItem('play_table_seat'),'alice');
    assert.equal(h.d.getElementById('table-bio-section').classList.contains('hidden'),false);
    assert.equal(h.d.getElementById('table-bio-edit').value,'Une histoire déjà enregistrée.');
  }finally{h.close();}
});

test('lot7 an already open player tab detects character preparation and offers ready without reopening',async()=>{
  const h=await setup();try {
    h.data.lobby.phase='world_vote';h.w.renderLobby(h.data);
    assert.ok(h.d.getElementById('mark-ready').disabled || h.d.getElementById('table-bio-edit').closest('section')?.classList.contains('hidden') || !h.d.getElementById('table-bio-edit').offsetParent);
    h.data.lobby.phase='character_build';
    await new Promise(resolve=>setTimeout(resolve,3200));
    assert.equal(h.d.getElementById('mark-ready').disabled,false);
    assert.ok(h.calls.filter(r=>r.url.endsWith('/lobby')).length>=2);
    assert.deepEqual(h.errors,[]);
  }finally{h.close();}
});

test('lot7 story retains 100 entries and journal hides internal director telemetry',async()=>{
  const h=await setup();try {
    const feed=Array.from({length:120},(_,i)=>({type:'gm',kind:'gm',speaker:'MJ',text:'Récit '+i}));
    h.w.renderNarrativeFeed({view:{tableNarrative:{feed}}},{});
    assert.equal(h.d.querySelectorAll('.tabletop-narrative-line').length,100);
    assert.match(h.d.getElementById('table-narrative-feed').textContent,/Récit 20/);
    h.w.renderSceneExposition({location:'La gare',recapText:'La porte est ouverte.',npcRumorContaminationText:'local_to_institutional',pressureText:'Pressure closes in.'});
    assert.ok(!h.d.getElementById('table-scene-exposition').textContent.includes('Pressure closes'));
    assert.ok(!h.d.getElementById('table-scene-exposition').textContent.includes('local_to_institutional'));
  }finally{h.close();}
});
