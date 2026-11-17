/* Presentation-only capture fixture. No game authority or provider is simulated here. */
const{test}=require('node:test'),assert=require('node:assert/strict'),fs=require('fs'),{JSDOM}=require('jsdom');
const source=fs.readFileSync(__dirname+'/../beta/regie.html','utf8'),tick=()=>new Promise(r=>setImmediate(r));
function captured(branch='current',step='third',run=''){
 let rows=['first','second','third'].map((id,i)=>({id,sid:branch,run:i<2?'r1':'r2',kind:'POST',started:'2026-11-17T10:0'+i+':00Z',ended:'2026-11-17T10:0'+i+':00Z',before_id:'b-'+id,after_id:'a-'+id,captureLoaded:id===step,payload:{path:'/action',applicationSha:'SIMULATION17'}}));if(run)rows=rows.filter(r=>r.run===run);
 const chosen=rows.find(r=>r.id===step)||rows.at(-1);if(!chosen)return {steps:[],timeline:[],snapshots:{},context:{branch}};
 const full={...chosen,payload:{...chosen.payload,request:{text:'Texte <img src=x onerror=alert(1)>'}}};
 return {available:true,captureMode:'selected_instant_v1',selectedStep:chosen.id,steps:[full],timeline:rows,runs:['r1','r2'],snapshots:{[chosen.before_id]:{revision:1,state:{scene:{location:'avant '+chosen.id}}},[chosen.after_id]:{revision:2,state:{scene:{location:branch+' '+chosen.id},actors:{humans:[{id:'alice',name:'Alice'}]}}}},attempts:[],annotations:[],context:{space:'S',party:'P',partyName:'Partie simulée17',branch,currentBranch:'current',branches:['current','restored'],historical:branch!=='current'},exportScope:'Un instant détaillé et son index chronologique; les autres états capturés ne sont pas inclus dans cet export.'};
}
function response(status,value){return {status,ok:status<400,json:async()=>structuredClone(value),text:async()=>JSON.stringify(value)}}
function fixture({offline}={}){
 const calls=[],downloads=[];let handler=async(url)=>{const u=new URL(url,'https://regie.test');if(u.pathname==='/api/beta/me')return response(200,{csrf:'synthetic-not-secret'});return response(200,captured(u.searchParams.get('branch')||'current',u.searchParams.get('step')||'third',u.searchParams.get('run')||''))};
 const html=offline?source.replace('<!--CAPTURE-->','<script id="captured" type="application/json">'+JSON.stringify(offline).replaceAll('<','\\u003c')+'</script>'):source;
 const dom=new JSDOM(html,{url:'https://regie.test/regie?space=S&party=P',runScripts:'dangerously',pretendToBeVisual:true,beforeParse(w){w.fetch=(url,options={})=>{calls.push({url,options});return handler(url,options)};w.URL.createObjectURL=()=> 'blob:synthetic';w.URL.revokeObjectURL=()=>{};w.HTMLAnchorElement.prototype.click=function(){downloads.push(this.download)}}});
 return {w:dom.window,d:dom.window.document,calls,downloads,replace:f=>{handler=f},close:()=>dom.window.close()};
}
const button=(f,id)=>[...f.d.querySelectorAll('#timeline button')].find(b=>b.textContent.includes('/action')&&b.closest('li').textContent.includes('10:0'+(['first','second','third'].indexOf(id))))||f.d.querySelectorAll('#timeline button')[['first','second','third'].indexOf(id)];

test('one loaded instant, fresh GET per click and export scoped to the visible instant',async()=>{
 const f=fixture();try{await tick();await tick();assert(f.d.getElementById('detail').textContent.includes('current third'));assert.equal(f.d.querySelectorAll('#timeline button').length,3);f.d.querySelectorAll('#timeline button')[0].click();await tick();await tick();assert(f.d.getElementById('detail').textContent.includes('current first'));assert(!f.d.getElementById('detail').textContent.includes('current third'));assert.equal(f.d.querySelectorAll('#detail img').length,0);assert(f.calls.some(c=>new URL(c.url,'https://regie.test').searchParams.get('step')==='first'));
 f.d.getElementById('export-json').click();await tick();const call=f.calls.find(c=>c.url.includes('/export.json'));assert.equal(new URL(call.url,'https://regie.test').searchParams.get('step'),'first');assert.equal(f.downloads[0],'talevyr-regie-first.json');assert(f.calls.every(c=>!c.options.method||c.options.method==='GET'));
 }finally{f.close()}
});

test('a slow earlier instant cannot overwrite a more recently selected instant',async()=>{
 const f=fixture();try{await tick();await tick();let release;f.replace(async(url)=>{const u=new URL(url,'https://regie.test'),step=u.searchParams.get('step');if(step==='first')return new Promise(resolve=>release=()=>resolve(response(200,captured('current','first'))));return response(200,captured('current',step||'third'))});f.d.querySelectorAll('#timeline button')[0].click();await tick();f.d.querySelectorAll('#timeline button')[1].click();await tick();await tick();assert(f.d.getElementById('detail').textContent.includes('current second'));release();await tick();await tick();assert(f.d.getElementById('detail').textContent.includes('current second'));assert(!f.d.getElementById('detail').textContent.includes('current first'));
 }finally{f.close()}
});

test('late revoked old branch cannot clear the current branch, but current revocation does',async()=>{
 const f=fixture();try{await tick();await tick();let release;f.replace(async(url)=>{const u=new URL(url,'https://regie.test');if(u.searchParams.get('step')==='first'&&u.searchParams.get('branch')==='current')return new Promise(resolve=>release=()=>resolve(response(403,{detail:'old authority withdrawn'})));return response(200,captured(u.searchParams.get('branch')||'current',u.searchParams.get('step')||'third'))});f.d.querySelectorAll('#timeline button')[0].click();await tick();const branch=f.d.getElementById('branch');branch.value='restored';branch.dispatchEvent(new f.w.Event('change'));await tick();await tick();assert(f.d.getElementById('detail').textContent.includes('restored third'));release();await tick();await tick();assert(f.d.getElementById('detail').textContent.includes('restored third'));f.replace(async()=>response(403,{detail:'current authority withdrawn'}));f.d.getElementById('refresh').click();await tick();await tick();assert.equal(f.d.getElementById('detail').textContent,'');assert.equal(f.d.getElementById('timeline').textContent,'');
 }finally{f.close()}
});

test('offline index distinguishes captured-but-not-included from missing capture, without network',async()=>{
 const f=fixture({offline:captured('current','second')});try{await tick();assert.equal(f.calls.length,0);assert(f.d.getElementById('detail').textContent.includes('current second'));f.d.querySelectorAll('#timeline button')[0].click();assert(f.d.getElementById('detail').textContent.includes('Instant capturé non inclus dans cet export'));assert(!f.d.getElementById('detail').textContent.includes('non capturé'));assert(f.d.getElementById('export-json').disabled);assert.equal(f.calls.length,0);f.d.querySelectorAll('#timeline button')[1].click();assert(f.d.getElementById('detail').textContent.includes('current second'));assert(!f.d.getElementById('export-json').disabled);
 }finally{f.close()}
});

test('changing run requests its filtered latest instant instead of reusing another run detail',async()=>{
 const f=fixture();try{await tick();await tick();const run=f.d.getElementById('run');run.value='r1';run.dispatchEvent(new f.w.Event('change'));await tick();await tick();assert(f.d.getElementById('detail').textContent.includes('current second'));const call=f.calls.at(-1),url=new URL(call.url,'https://regie.test');assert.equal(url.searchParams.get('run'),'r1');assert.equal(url.searchParams.get('step'),null);assert.equal(f.d.querySelectorAll('#timeline button').length,2);
 }finally{f.close()}
});
