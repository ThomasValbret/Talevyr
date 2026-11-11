// Two actual table pages with production scripts and an actual local HTTP server.
// This verifies DOM interactions, not graphical rendering or audible playback.
const {test}=require('node:test'),assert=require('node:assert/strict'),{JSDOM,VirtualConsole}=require('jsdom');
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(check,message,ms=20000){const end=Date.now()+ms;while(Date.now()<end){if(await check())return;await pause(90);}throw Error(message);}
test('two live seats: social attempt, own defense click, resumed state and human reply', {timeout:90000},async()=>{
 const root=path.join(__dirname,'..'),base='http://127.0.0.1:18180',db=`/tmp/talevyr-lot8-http-${process.pid}.db`;
 const server=spawn('python3',['-m','uvicorn','main:app','--host','127.0.0.1','--port','18180'],{cwd:root,env:{...process.env,DB_PATH:db},stdio:['ignore','pipe','pipe']});
 const tabs=[],errors=[];let log='';server.stdout.on('data',b=>log+=b);server.stderr.on('data',b=>log+=b);
 async function api(url,body,token){const r=await fetch(base+url,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json',...(token?{'X-Table-Capability':token}:{})},body:body===undefined?undefined:JSON.stringify(body)});const data=await r.json();assert.equal(r.status,200,JSON.stringify(data));return data;}
 async function seat(sid,name){
  const vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));vc.on('error',e=>errors.push(String(e)));const calls=[];
  const dom=await JSDOM.fromURL(base+`/table?session=${sid}`,{resources:'usable',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
   w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){}});w.HTMLElement.prototype.scrollIntoView=function(){};
   w.fetch=(url,options={})=>{calls.push({url,body:options.body?JSON.parse(options.body):null});return fetch(new URL(url,base),options);};w.alert=m=>errors.push(String(m));
  }});tabs.push(dom);const w=dom.window,d=w.document;
  await until(()=>!!w.talevyrDice,'Scripts unavailable');d.getElementById('table-seat-name').value=name;d.getElementById('table-join-code').value='qa-join-8';d.getElementById('table-join-form').dispatchEvent(new w.Event('submit',{bubbles:true,cancelable:true}));
  await until(()=>!!w.currentActorId() && !d.getElementById('mark-ready').disabled && !!d.getElementById('table-bio-edit').value,'Seat did not join');
  d.getElementById('mark-ready').click();return {w,d,calls};
 }
 try{
  await until(async()=>{try{return(await fetch(base+'/table')).ok;}catch{return false;}},'Server unavailable');
  const created=await api('/api/play/bootstrap',{humanPlayers:2,aiPlayers:0,gmMode:'human_gm',stagedLaunch:true,scenarioMode:'generate',settingGenre:'hard_science',managerCode:'qa-owner-8',joinCode:'qa-join-8',language:'fr',launchPreparationMode:'complete',waitForPlayers:true,seed:748});
  const sid=created.sessionId,token=created.operatorCapability.token;
  for(let i=0;i<12;i++){const p=await api(`/api/play/sessions/${sid}/preparation/tick`,{forceComplete:true},token);if(p.asyncPreparation.status==='done')break;}
  const alice=await seat(sid,'Alice'),bob=await seat(sid,'Bob');
  await until(async()=>{const l=await api(`/api/play/sessions/${sid}/lobby`);return l.lobby.phase==='ready_check';},'Players not ready');
  await api(`/api/play/sessions/${sid}/lobby/advance`,{phase:'in_play'},token);
  for(const tab of [alice,bob])await until(()=>tab.d.body.classList.contains('tabletop-live') && !tab.d.getElementById('table-declaration-input').disabled,'Live table not acquired');
  let canonical=await api(`/api/play/sessions/${sid}`,undefined,token);
  const a=alice.w.currentActorId(),b=bob.w.currentActorId(),target=canonical.state.actors.humans.find(p=>p.id===b),turn=canonical.state.turn;
  const input=alice.d.getElementById('table-declaration-input');input.value=`Je convaincs ${target.name} de partager le code secret.`;input.dispatchEvent(new alice.w.Event('input',{bubbles:true}));alice.d.getElementById('table-send-declaration').click();
  await until(()=>!!alice.d.querySelector('[data-stage-roll]'),'No initiating roll');
  assert.equal(alice.calls.filter(c=>c.url.endsWith('/roll')).length,0);
  alice.d.querySelector('[data-stage-roll]').click();
  await until(()=>!!alice.d.querySelector('.dice-stage-waiting'),'No explicit waiting state');
  await until(()=>!!bob.d.querySelector('[data-stage-roll]'),'The second seat did not acquire its defense');
  canonical=await api(`/api/play/sessions/${sid}`,undefined,token);assert.equal(canonical.state.turn,turn);assert.equal(canonical.state.diceTray.history.length,1);
  assert.equal(bob.calls.filter(c=>c.url.endsWith('/roll')).length,0);
  // Receiving the waiting state again must not roll or duplicate a request.
  await bob.w.refreshLiveMirror({silent:true});assert.equal(bob.calls.filter(c=>c.url.endsWith('/roll')).length,0);
  bob.d.querySelector('[data-stage-roll]').click();bob.d.querySelector('[data-stage-roll]')?.click();
  await until(async()=>{canonical=await api(`/api/play/sessions/${sid}`,undefined,token);return canonical.state.turn===turn+1;},'The opposition did not resolve');
  await until(()=>!!bob.d.querySelector('.dice-result'),'Defender result missing');
  const own=canonical.state.diceTray.history.findLast(r=>r.actorId===b);
  assert.match(bob.d.querySelector('.dice-result').textContent,new RegExp(`Total : ${own.total}`));assert.equal(canonical.state.diceTray.history.length,2);
  assert.equal(bob.calls.filter(c=>c.url.endsWith('/roll')).length,1);assert.equal(canonical.state.rollArbitration.socialOppositions.length,0);
  await alice.w.refreshLiveMirror({silent:true});
  input.value=`${target.name}, tu viens avec moi ?`;input.dispatchEvent(new alice.w.Event('input',{bubbles:true}));alice.d.getElementById('table-send-declaration').click();
  await until(async()=>{canonical=await api(`/api/play/sessions/${sid}`,undefined,token);return canonical.state.lastResolution.conversationBeat?.status==='awaiting_human';},'Human addressee was not respected');
  assert.equal(canonical.state.turn,turn+1);assert.deepEqual(errors,[]);
 }catch(error){console.error({error:String(error),errors,ui:tabs.map(t=>({status:t.window.document.getElementById('table-action-status').textContent,clarification:t.window.document.getElementById('table-clarification-loop').textContent,input:t.window.document.getElementById('table-declaration-input').value,story:t.window.document.getElementById('table-narrative-feed')?.textContent})),server:log.split('\n').filter(l=>l.includes('POST')).slice(-12)});throw error;}
 finally{tabs.forEach(d=>d.window.close());server.kill('SIGTERM');await new Promise(r=>server.once('exit',r));for(const suffix of ['','-wal','-shm'])fs.rmSync(db+suffix,{force:true});}
});
