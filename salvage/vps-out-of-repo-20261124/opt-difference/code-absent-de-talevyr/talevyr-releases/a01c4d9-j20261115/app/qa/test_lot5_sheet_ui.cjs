const {test}=require('node:test');const assert=require('node:assert/strict');
const {JSDOM,VirtualConsole}=require('jsdom');const fs=require('node:fs'),path=require('node:path');
const root=path.join(__dirname,'..');const wait=()=>new Promise(r=>setTimeout(r,35));
async function setup({imposed=false,ready=false,mode='point_buy'}={}){
 const errors=[],calls=[];const vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));
 const html=fs.readFileSync(path.join(root,'branch_demo_static/table.html'),'utf8').replace(/<script[^>]*src=[\s\S]*?<\/script>/g,'');
 const dom=new JSDOM(html,{url:'http://localhost:8000/table?session=game',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc});
 const w=dom.window,d=w.document;w.localStorage.setItem('play_table_seat','alice');w.localStorage.setItem('graphwrite_rpg_player_capability:game','cap-alice');w.HTMLElement.prototype.scrollIntoView=function(){};w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){}});
 const own=JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures/lot5_character.json'),'utf8'));own.ready=ready;own.creation.imposed=imposed;own.creation.mode=mode;own.editable=!imposed;
 const data={sessionId:'game',projectName:'Station',authority:{revision:3},ownCharacter:own,lobby:{phase:'character_build',ready:{alice:ready},seatClaims:[{seatId:'alice',actorId:'h1'}],availableActors:[{id:'h1',name:'Ariane'}],players:[{seatId:'alice',characterName:'Ariane',assigned:true,ready}],selected:{},votes:{},chat:[]},options:{worlds:[],rulesets:[],parameters:{}},content:{}};
 w.fetch=async(url,options={})=>{const body=options.body?JSON.parse(options.body):{};calls.push({url,body,headers:options.headers});
  if(w.fail&&url.endsWith('/character/preview'))return {ok:false,status:422,json:async()=>({detail:'Métier indisponible'})};
  if(url.endsWith('/character/preview')){const model=structuredClone(own);model.build.revision++;model.build.roleId=body.roleId;model.build.speciesId=body.speciesId;return {ok:true,json:async()=>({character:model})};}
  if(url.endsWith('/character/save')){own.build.allocation=body.allocation;own.build.roleId=body.roleId;own.build.speciesId=body.speciesId;own.build.revision++;own.ready=false;data.lobby.ready.alice=false;}
  if(url.endsWith('/ready')){own.ready=body.ready;data.lobby.ready.alice=body.ready;}
  return {ok:true,json:async()=>JSON.parse(JSON.stringify(data))};};
 for(const name of ['table.js','character-sheet-ui.js','table-ui.js']){const s=d.createElement('script');s.textContent=fs.readFileSync(path.join(root,'branch_demo_static/play-assets',name),'utf8');d.body.append(s);}
 await wait();
 const edit=(id,value)=>{const el=d.querySelector(`[data-sheet-stat="${id}"]`);el.value=value;el.dispatchEvent(new w.Event('input',{bubbles:true}));};
 return {w,d,own,data,calls,errors,edit,close:()=>w.close()};
}
test('real page displays native sheet and blocks incomplete budget',async()=>{const h=await setup();try{
 assert.deepEqual(h.errors,[]);assert.equal(h.d.querySelectorAll('[data-sheet-stat]').length,6);assert.match(h.d.querySelector('#sheet-budget').textContent,/24 \/ 24/);
 h.edit('strength',h.own.build.allocation.strength+1);assert.equal(h.d.querySelector('#sheet-save').disabled,true);assert.equal(h.d.getElementById('mark-ready').disabled,true);
 await h.w.refreshLobby();assert.equal(Number(h.d.querySelector('[data-sheet-stat="strength"]').value),h.own.build.allocation.strength+1);
}finally{h.close();}});
test('balanced edits revoke ready and persist before confirmation',async()=>{const h=await setup({ready:true});try{
 h.edit('strength',h.own.build.allocation.strength+1);h.edit('dexterity',h.own.build.allocation.dexterity-1);await wait();
 assert.equal(h.own.ready,false);assert.equal(h.d.querySelector('#sheet-save').disabled,false);
 h.d.querySelector('#sheet-save').click();await wait();assert.equal(h.d.getElementById('mark-ready').disabled,false);
 const save=h.calls.find(c=>c.url.endsWith('/character/save'));assert.equal(save.headers['X-Table-Capability'],'cap-alice');assert.equal(save.body.expectedRevision,1);
 h.d.getElementById('mark-ready').click();await wait();assert.equal(h.own.ready,true);
}finally{h.close();}});
test('imposed and random modes lock only the intended controls',async()=>{
 const a=await setup({imposed:true});try{assert.ok([...a.d.querySelectorAll('[data-sheet-stat],#sheet-role,#sheet-species')].every(el=>el.disabled));assert.equal(a.d.querySelector('#sheet-save'),null);assert.equal(a.d.getElementById('mark-ready').disabled,false);}finally{a.close();}
 const b=await setup({mode:'random'});try{assert.ok([...b.d.querySelectorAll('[data-sheet-stat]')].every(el=>el.disabled));assert.equal(b.d.querySelector('#sheet-random').disabled,false);}finally{b.close();}
});
test('preview failure restores editable controls and safe labels',async()=>{const h=await setup();try{
 h.w.fail=true;h.d.querySelector('#sheet-random').click();await wait();assert.match(h.d.querySelector('#sheet-status').textContent,/indisponible/);assert.equal(h.d.querySelector('#sheet-role').disabled,false);assert.equal(h.d.querySelector('[data-sheet-stat]').disabled,false);
 h.own.creation.worldTitle='<img src=x onerror=alert(1)>';await h.w.refreshLobby();assert.equal(h.d.querySelectorAll('#table-character-creation img').length,0);
 assert.equal(h.w.isAuthoritativeMutation('/api/play/sessions/game/character/ability','POST'),true);
}finally{h.close();}});
test('pending draft survives refresh and stale server revision prevents silent overwrite',async()=>{const h=await setup();try{
 h.edit('strength',h.own.build.allocation.strength+1);h.own.build.revision=5;await h.w.refreshLobby();assert.match(h.d.querySelector('#sheet-status').textContent,/changé/);
 h.d.querySelector('#sheet-cancel').click();assert.equal(h.d.getElementById('mark-ready').disabled,false);
}finally{h.close();}});
test('unsaved biography cannot be overwritten while applying a mechanical draft',async()=>{const h=await setup();try{
 h.edit('strength',h.own.build.allocation.strength+1);h.edit('dexterity',h.own.build.allocation.dexterity-1);
 const bio=h.d.getElementById('table-bio-edit');bio.value='Mon texte non enregistré';bio.dispatchEvent(new h.w.Event('input',{bubbles:true}));
 h.d.querySelector('#sheet-save').click();await wait();
 assert.equal(h.calls.filter(c=>c.url.endsWith('/character/save')).length,0);
 assert.match(h.d.querySelector('#sheet-status').textContent,/Enregistrez votre bio/);assert.equal(bio.value,'Mon texte non enregistré');
}finally{h.close();}});
