// Real HTTP server + real deferred HTML scripts. No mocked fetch or game state.
// jsdom does not provide a visual renderer; this test makes no layout claim.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {JSDOM,VirtualConsole}=require('jsdom');
const {spawn}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path');
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(check,message,ms=15000){const end=Date.now()+ms;while(Date.now()<end){if(await check())return;await pause(80);}throw Error(message);}

test('lot7 HTTP journey: join, ready without reopening, host opens, free text, click to roll', {timeout:60000}, async()=>{
  const root=path.join(__dirname,'..'),port=18179,base=`http://127.0.0.1:${port}`;
  const db=`/tmp/talevyr-ui-http-${process.pid}.db`;
  const server=spawn('python3',['-m','uvicorn','main:app','--host','127.0.0.1','--port',String(port)],{cwd:root,env:{...process.env,DB_PATH:db},stdio:['ignore','pipe','pipe']});
  let serverLog='',dom;
  server.stdout.on('data',b=>serverLog+=b);server.stderr.on('data',b=>serverLog+=b);
  const requests=[],errors=[];
  async function api(url,body,token){const r=await fetch(base+url,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json',...(token?{'X-Table-Capability':token}:{})},body:body===undefined?undefined:JSON.stringify(body)});const data=await r.json();assert.equal(r.status,200,JSON.stringify(data));return data;}
  try {
    await until(async()=>{try{return (await fetch(base+'/table')).ok;}catch{return false;}},'Server failed: '+serverLog);
    const created=await api('/api/play/bootstrap',{humanPlayers:1,aiPlayers:0,gmMode:'human_gm',stagedLaunch:true,scenarioMode:'generate',settingGenre:'hard_science',managerCode:'local-qa-owner',joinCode:'local-qa-join',language:'fr',launchPreparationMode:'complete',waitForPlayers:true,openingStyle:'social',seed:742});
    const sid=created.sessionId,token=created.operatorCapability.token;
    assert.equal(created.state.lobby.phase,'character_build');
    for(let n=0;n<12;n++) {const p=await api(`/api/play/sessions/${sid}/preparation/tick`,{forceComplete:true},token);if(p.asyncPreparation.status==='done')break;}
    const vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));vc.on('error',e=>errors.push(String(e)));
    dom=await JSDOM.fromURL(base+`/table?session=${sid}`,{resources:'usable',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
      w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){}});
      w.HTMLElement.prototype.scrollIntoView=function(){};
      w.fetch=(url,options={})=>{requests.push({url,body:options.body?JSON.parse(options.body):null});return fetch(new URL(url,base),options);};
      w.alert=message=>errors.push(String(message));
    }});
    const w=dom.window,d=w.document;
    await until(()=>typeof w.talevyrDice==='object','Deferred scripts failed: '+errors.join('\n'));
    d.getElementById('table-seat-name').value='Alice';d.getElementById('table-join-code').value='local-qa-join';
    d.getElementById('table-join-form').dispatchEvent(new w.Event('submit',{bubbles:true,cancelable:true}));
    await until(()=>!!w.currentActorId() && !d.getElementById('mark-ready').disabled && !!d.getElementById('table-bio-edit').value,'Character not ready to edit');
    d.getElementById('mark-ready').click();
    await until(async()=>{const r=await api(`/api/play/sessions/${sid}/lobby`);return r.lobby.phase==='ready_check';},'Readiness failed without reload');
    await api(`/api/play/sessions/${sid}/lobby/advance`,{managerCode:'[redacted]',phase:'in_play'},token);
    await until(()=>d.body.classList.contains('tabletop-live') && !d.getElementById('table-declaration-input').disabled,'Player did not enter table automatically');
    const canonical=await api(`/api/play/sessions/${sid}`,undefined,token),target=canonical.state.actors.npcs[0];
    const input=d.getElementById('table-declaration-input');input.value=`Je frappe ${target.name}.`;input.dispatchEvent(new w.Event('input',{bubbles:true}));
    assert.equal(d.getElementById('table-assisted-declaration-enabled').checked,false);
    d.getElementById('table-send-declaration').click();
    await until(()=>!!d.querySelector('[data-stage-roll]'),'No visible dice request: '+errors.join('\n'));
    assert.equal(requests.filter(r=>r.url.endsWith('/roll')).length,0);
    assert.equal(d.getElementById('table-dice-stage').hidden,false);
    const button=d.querySelector('[data-stage-roll]');button.click();button.click();
    await until(()=>requests.some(r=>r.url.endsWith('/roll')),'Click did not request a roll');
    await until(()=>d.querySelector('.dice-result') || d.getElementById('table-dice-stage-content').textContent.includes('Jet envoyé'),'No visible roll result');
    const rolls=requests.filter(r=>r.url.endsWith('/roll'));
    assert.equal(rolls.length,1);assert.ok(!('forcedRolls' in rolls[0].body));
    assert.deepEqual(errors,[]);
  } catch(error) {
    console.error({error:String(error),errors,requests:requests.slice(-10),status:dom?.window.document.getElementById('table-bio-status')?.textContent,server:serverLog.slice(-3000)});throw error;
  } finally {
    dom?.window.close();server.kill('SIGTERM');
    await new Promise(resolve=>server.once('exit',resolve));
    for(const suffix of ['', '-shm','-wal'])fs.rmSync(db+suffix,{force:true});
  }
});
