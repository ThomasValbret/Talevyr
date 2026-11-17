/* Presentation-only fixture: real renderer, no claim of engine/authority proof. */
'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path'),{JSDOM}=require('jsdom');
const ROOT=path.resolve(__dirname,'..'),source=fs.readFileSync(ROOT+'/branch_demo_static/play-assets/table-round.js','utf8');
function fixture(){
 const html=fs.readFileSync(ROOT+'/branch_demo_static/table.html','utf8').replace(/<script\b[^>]*>[\s\S]*?<\/script>/g,'');
 const dom=new JSDOM(html,{url:'https://recipe.invalid/table',runScripts:'dangerously'}),w=dom.window,d=w.document;let actor='alice',session='branch-a',commands=0;
 w.state={live:{view:{sessionId:session,state:{config:{language:'fr'},actors:{humans:[{id:'alice',name:'Alice'}],npcs:[]}},view:{knowledge:{entries:[],answers:[]}}}}};
 w.currentSessionId=()=>session;w.currentActorId=()=>actor;
 w.escapeHtml=value=>String(value??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
 w.getJson=()=>{commands++;throw Error('No request is allowed by this read-only fixture')};w.refreshLiveMirror=()=>{throw Error('No game refresh is needed by the renderer')};w.setInterval=()=>0;
 w.eval(source);
 return {w,d,setActor:value=>{actor=value},setSession:value=>{session=value},render:rows=>{if(rows!==undefined)w.state.live.view.view.canonicalConsequences={actorId:actor,records:rows};w.talevyrRound.renderKnowledge()},list:()=>d.getElementById('known-world-consequence-list'),get commands(){return commands},close:()=>w.close()};
}
const material=(patch={})=>({family:'location_state',consequenceId:'internal-site',value:{label:'Passerelle de la cour',condition:'partially_repaired',accessible:false,transformations:['L’appui tient ; le joint reste à reprendre.'],...patch}});
const promise=(patch={})=>({family:'commitment',value:{text:'Réparer ce passage aujourd’hui seulement.',status:'active',promisorActorId:'alice',limits:['Pas d’entretien permanent.'],conditions:'Conserver les marques existantes.',...patch}});

test('missing or unmatched knowledge stays unavailable and never supplies a default repair',()=>{
 const f=fixture();try{f.render();assert(f.list().textContent.includes('indisponibles'));assert(!f.list().textContent.includes('Réparé'));f.render([]);assert(f.list().textContent.includes('Aucun état matériel'));assert.equal(f.commands,0)}finally{f.close()}
});
test('partial material state, access restriction and useful transformation are readable',()=>{
 const f=fixture();try{f.render([material()]);const text=f.list().textContent;assert(text.includes('Passerelle de la cour'));assert(text.includes('Réparation partielle'));assert(text.includes('Accès fermé'));assert(text.includes('joint reste à reprendre'));assert(!text.includes('internal-site'));assert(!text.includes('Fonction rétablie'))}finally{f.close()}
});
test('accepted, offered, fulfilled and broken commitments have distinct meanings',()=>{
 const f=fixture();try{for(const [status,label]of [['offered','Offre — pas encore acceptée'],['active','Accepté — à accomplir'],['fulfilled','Accompli'],['broken','Rompu']]){f.render([promise({status})]);assert(f.list().textContent.includes(label));assert(f.list().textContent.includes('Pas d’entretien permanent'));assert(f.list().textContent.includes('Conserver les marques'));assert(f.list().textContent.includes('Engagement de : Alice'));if(status==='active')assert(!f.list().textContent.includes('Accompli'))}}finally{f.close()}
});
test('only projected records and projected actor names are read, no hidden global truth',()=>{
 const f=fixture();try{f.w.state.live.view.state.canonicalConsequenceLedger={records:{secret:{value:{text:'HIDDEN_GLOBAL_WORLD'}}}};f.render([promise({promisorActorId:'hidden-npc',promisorActorIdName:'HIDDEN_NPC_NAME',fulfillmentCondition:{field:'SECRET_TECHNICAL_CONDITION'},isLie:'HIDDEN_TRUTH'}),{family:'clue',value:{text:'OTHER_FAMILY_CONTENT'}}]);const text=f.list().textContent;for(const secret of ['HIDDEN_GLOBAL_WORLD','HIDDEN_NPC_NAME','SECRET_TECHNICAL_CONDITION','HIDDEN_TRUTH','OTHER_FAMILY_CONTENT','hidden-npc'])assert(!text.includes(secret));assert.equal(f.commands,0)}finally{f.close()}
});
test('generated labels, conditions, scopes and terms are escaped before rendering',()=>{
 const f=fixture();try{const attack='<img src=x onerror=alert(1)>';f.render([material({label:attack,condition:'<script>bad()</script>',transformations:[attack]}),promise({text:attack,offerText:attack,limits:attack,conditions:[attack],scope:attack})]);assert.equal(f.list().querySelectorAll('img,script').length,0);assert(f.list().textContent.includes(attack));assert(!f.list().innerHTML.includes('<img'));assert.equal(f.commands,0)}finally{f.close()}
});
test('a changed consequence rerenders even when other knowledge does not change',()=>{
 const f=fixture();try{f.render([material()]);assert(f.list().textContent.includes('Accès fermé'));f.render([material({condition:'functional',accessible:true})]);assert(f.list().textContent.includes('Fonction rétablie'));assert(f.list().textContent.includes('Accès possible'));assert(!f.list().textContent.includes('Réparation partielle'))}finally{f.close()}
});
test('seat or branch context changes clear a stale character bundle before showing new data',()=>{
 const f=fixture();try{f.render([promise({text:'ALICE_PRIVATE_PROMISE'})]);f.setActor('bob');f.w.talevyrRound.renderKnowledge();assert(!f.list().textContent.includes('ALICE_PRIVATE_PROMISE'));assert(f.list().textContent.includes('indisponibles'));f.render([promise({text:'BOB_KNOWN_PROMISE'})]);assert(f.list().textContent.includes('BOB_KNOWN_PROMISE'));f.setSession('branch-b');f.w.state.live.view=null;f.w.talevyrRound.renderKnowledge();assert(!f.list().textContent.includes('BOB_KNOWN_PROMISE'));assert.equal(f.commands,0)}finally{f.close()}
});
test('ordinary reads do not send commands, affect drafts or expose absent access as open',()=>{
 const f=fixture();try{f.d.getElementById('table-declaration-input').value='Mon prochain brouillon';f.render([material({accessible:undefined,condition:undefined})]);f.render();assert(f.list().textContent.includes('État : non précisé'));assert(f.list().textContent.includes('Accès non précisé'));assert.equal(f.d.getElementById('table-declaration-input').value,'Mon prochain brouillon');assert.equal(f.commands,0)}finally{f.close()}
});
test('a late projection from another branch is unavailable even for the same character',()=>{
 const f=fixture();try{f.render([promise({text:'UNCHANGED_KNOWN_PROMISE'})]);f.setSession('branch-b');f.w.talevyrRound.renderKnowledge();assert(!f.list().textContent.includes('UNCHANGED_KNOWN_PROMISE'));assert(f.list().textContent.includes('indisponibles'));f.w.state.live.view.sessionId='branch-b';f.render();assert(f.list().textContent.includes('UNCHANGED_KNOWN_PROMISE'));assert.equal(f.commands,0)}finally{f.close()}
});

test('the complete recorded personal offer preserves limits omitted from a summary',()=>{
 const f=fixture();try{const full='Je peux aider aujourd’hui ; je ne promets pas un entretien régulier.';f.render([promise({text:'Aider au nettoyage.',offerText:full,limits:[],conditions:[]})]);assert(f.list().textContent.includes(full));assert(f.list().textContent.includes('Offre enregistrée — texte d’origine'));assert.equal(f.commands,0);f.render([promise({text:'Ancienne promesse sans capture complète.'})]);assert(!f.list().textContent.includes(full));assert(!f.list().textContent.includes('Offre enregistrée — texte d’origine'))}finally{f.close()}
});
