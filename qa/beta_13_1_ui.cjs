/* Isolated UI transport fixture. Serves the actual portal and synthetic JSON over
 * loopback, never connects to Talevyr data, Docker or a provider. This verifies
 * browser callbacks/forms only; server authority has separate integration tests.
 * node qa/beta_13_1_ui.cjs --before --source /path/portal.html --out /private/result.json
 */
const fs=require('fs'),http=require('http'),assert=require('assert/strict'),crypto=require('crypto');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'/tmp/talevyr-browser/node_modules/playwright');
const arg=n=>{const i=process.argv.indexOf(n);return i<0?null:process.argv[i+1]},before=process.argv.includes('--before');
const source=arg('--source')||require('path').join(__dirname,'../beta/portal.html');
const out=arg('--out')||'/var/lib/talevyr-beta13-1-qa/ui/result.json';
const version='a'.repeat(40),uid='fixture-admin';let anonymous=false,delayed=null,held=null,requests=[],patches=[],organizerA=true;
const users=()=>[{id:uid,name:'Synthetic admin',status:'active',level:'manager',super:1,preferences:'{}'}, {id:'manager',name:'Synthetic manager',status:'active',level:'manager',super:0,preferences:'{}'}, {id:'pending',name:'Synthetic pending',status:'pending',level:'player',super:0,preferences:'{}'}, {id:'activation',name:'Synthetic activation',status:'activation',level:'manager',super:0,preferences:'{}'}];
const send=(r,data,status=200)=>{r.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});r.end(JSON.stringify(data))};
const server=http.createServer(async(req,res)=>{
 if(req.url==='/'){res.writeHead(200,{'Content-Type':'text/html'});return res.end(fs.readFileSync(source))}
 const url=new URL(req.url,'http://fixture');const path=url.pathname;let chunks=[];for await(const c of req)chunks.push(c);const body=chunks.length?JSON.parse(Buffer.concat(chunks)):undefined;
 requests.push({method:req.method,path,body});
 if(path==='/api/beta/logout'){anonymous=true;return send(res,{loggedOut:true})}
 if(path==='/healthz')return send(res,{sha:version,status:'ok'});
 if(path==='/api/beta/me')return anonymous?send(res,{detail:'fixture anonymous'},401):send(res,{user:users()[0],csrf:'synthetic-fixture-only',version,spaces:[{id:'A',name:'Espace A',role:'owner',status:'ready'},{id:'B',name:'Espace B',role:'owner',status:'ready'}]});
 if(path==='/api/beta/admin'&&req.method==='GET')return send(res,{users:users(),invitations:[],spaces:[]});
 if(/^\/api\/beta\/spaces\/[AB]\/members$/.test(path)&&req.method==='PUT')return send(res,{updated:true});
 if(path.startsWith('/api/beta/admin/users/')&&req.method==='PATCH'){patches.push({id:path.split('/').at(-1),body});return send(res,{updated:true})}
 if(delayed&&path===delayed&&req.method!=='GET'){held={res,path,body};return}
 if(path==='/api/beta/admin/invitations')return send(res,{code:'SYNTHETIC-ADMIN-CODE'});
 const sm=path.match(/^\/api\/beta\/spaces\/([AB])$/);if(sm)return send(res,{space:{id:sm[1],name:'Espace '+sm[1],status:'ready'},role:'owner',parties:[{id:sm[1],name:'Partie '+sm[1],status:'playable'}],members:[],funding:'SIMULATION; aucun financement'});
 const pm=path.match(/^\/api\/beta\/spaces\/([AB])\/parties\/([AB])$/);if(pm){if(pm[1]!==pm[2])return send(res,{detail:'wrong context'},404);return send(res,{id:pm[2],name:'Partie '+pm[2],status:'playable',organize:pm[2]!=='A'||organizerA,participant:true,saves:[{id:'save-'+pm[2],created:1700000000}]})}
 return send(res,{detail:'Unexpected fixture path '+path},404);
});
(async()=>{await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||'/tmp/talevyr-browsers/chromium-1254/chrome-linux64/chrome',args:['--no-sandbox']});const page=await browser.newPage({viewport:{width:1280,height:900}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const proof={kind:'synthetic UI transport fixture, not server authority',source,sourceSha256:crypto.createHash('sha256').update(fs.readFileSync(source)).digest('hex'),sourceRef:arg('--ref'),mode:before?'before':'after',admin:{},late:[],anonymousVersion:null};
 async function reset(){anonymous=false;organizerA=true;delayed=null;held=null;requests=[];patches=[];await page.goto(origin);await page.locator('#admin').waitFor()}
 async function openParty(id){await page.locator('[data-space="'+id+'"]').click();await page.locator('[data-party="'+id+'"]').click();await page.waitForFunction(id=>document.getElementById('context').textContent.endsWith('Partie : Partie '+id),id)}
 async function moveB(){await page.locator('#back').click();await page.locator('#back').click();await page.locator('[data-space="B"]').click();await page.locator('[data-party="B"]').click();await page.waitForFunction(()=>document.getElementById('context').textContent.endsWith('Partie : Partie B'))}
 await reset();await page.locator('#admin').click();await page.locator('#status-manager').waitFor();proof.admin.initialManagerLevel=await page.locator('#level-manager').inputValue();proof.admin.initialPendingStatus=await page.locator('#status-pending').inputValue();
 await page.locator('[data-user="manager"]').click();await page.waitForTimeout(50);proof.admin.noChangePayload=patches.at(-1)?.body||null;
 await page.locator('#status-manager').selectOption('suspended');await page.locator('[data-user="manager"]').click();await page.waitForTimeout(50);proof.admin.suspendManagerPayload=patches.at(-1)?.body;
 await page.locator('#level-pending').selectOption('manager');await page.locator('[data-user="pending"]').click();await page.waitForTimeout(50);proof.admin.pendingLevelPayload=patches.at(-1)?.body;
 for(const kind of ['invitations','prepare','status','restore','launch']){
   await reset();await openParty('A');delayed='/api/beta/spaces/A/parties/A/'+kind;
   const button={invitations:'#invite',prepare:'#prepare',status:'#pause',restore:'[data-restore="save-A"]',launch:'#launch'}[kind];await page.locator(button).click();await page.waitForTimeout(20);assert(held, 'fixture did not intercept '+kind);
   await moveB();const getCount=requests.filter(r=>r.method==='GET').length;
   send(held.res,kind==='invitations'?{code:'SYNTHETIC-INVITE-A'}:kind==='prepare'?{status:'done'}:{updated:true});held=null;await page.waitForTimeout(120);
   const context=await page.locator('#context').innerText(),visible=await page.locator('body').innerText();const extraGets=requests.filter(r=>r.method==='GET').slice(getCount).map(r=>r.path);
   proof.late.push({kind,contextStayedB:context.endsWith('Partie : Partie B'),invitationNotShownAsB:!visible.includes('SYNTHETIC-INVITE-A'),extraGetPaths:extraGets,completionNotice:await page.locator('#status').innerText()});
   if(!before){assert(context.endsWith('Partie : Partie B'),kind+' replaced current page');assert(!visible.includes('SYNTHETIC-INVITE-A'),kind+' leaked A code into B');assert(!extraGets.some(x=>x.includes('/parties/')),kind+' refreshed an abandoned party');assert((await page.locator('#status').innerText()).includes('Partie A'),kind+' result lost its source context');
      if(kind==='invitations'){await page.locator('#back').click();await page.locator('#back').click();await openParty('A');assert((await page.locator('#code').innerText()).includes('SYNTHETIC-INVITE-A'),'successful code not recoverable in original authorized page')}
   }
 }
 if(!before){
   // Explicit membership transitions, no legacy active default in these requests.
   await reset();await page.locator('[data-space="A"]').click();await page.locator('#member').waitFor();
   proof.membershipTransitions=[];
   for(const transition of ['suspend','resume','revoke','grant']){
      await page.locator('#member input[name=user]').fill('member-fixture');await page.locator('#member select[name=transition]').selectOption(transition);
      await page.locator('#member button').click();await page.waitForTimeout(80);await page.locator('#member').waitFor();
      const sent=requests.filter(r=>r.method==='PUT'&&r.path.endsWith('/members')).at(-1).body;assert.equal(sent.transition,transition);assert(!('active' in sent));proof.membershipTransitions.push(sent.transition);
   }
   // Lost response keeps the command ID across reload; confirmed success starts
   // a new command for the next deliberate restore of the same stable slot.
   await reset();await openParty('A');delayed='/api/beta/spaces/A/parties/A/restore';await page.locator('[data-restore]').click();await page.waitForTimeout(30);const first=held.body.commandId;assert(first);held.res.destroy();held=null;
   await page.waitForTimeout(80);await page.reload();await page.locator('[data-space="A"]').waitFor();await openParty('A');await page.locator('[data-restore]').click();await page.waitForTimeout(30);const retry=held.body.commandId;assert.equal(first,retry);send(held.res,{restored:true});held=null;await page.waitForTimeout(80);await page.locator('[data-restore]').click();await page.waitForTimeout(30);const next=held.body.commandId;assert.notEqual(first,next);send(held.res,{restored:true});held=null;await page.waitForTimeout(80);proof.restoreCommand={retainedOnLostResponseAndReload:first===retry,freshAfterConfirmedSuccess:next!==first};
 }
 // Global admin codes are bound to the administration cycle too.
 await reset();await page.locator('#admin').click();await page.locator('#invite-global').waitFor();delayed='/api/beta/admin/invitations';await page.locator('#invite-global button').click();await page.waitForTimeout(20);assert(held);
 await page.locator('#back').click();await openParty('B');send(held.res,{code:'SYNTHETIC-ADMIN-CODE'});held=null;await page.waitForTimeout(100);
 const adminBody=await page.locator('body').innerText();proof.lateAdminInvitation={contextStayedB:(await page.locator('#context').innerText()).endsWith('Partie : Partie B'),codeNotShownAsB:!adminBody.includes('SYNTHETIC-ADMIN-CODE'),completionNotice:await page.locator('#status').innerText()};
 if(!before){assert(proof.lateAdminInvitation.contextStayedB);assert(proof.lateAdminInvitation.codeNotShownAsB);assert(proof.lateAdminInvitation.completionNotice.includes('administration des comptes'));await page.locator('#back').click();await page.locator('#back').click();await page.locator('#admin').click();await page.locator('#private-code').waitFor();assert((await page.locator('#private-code').innerText()).includes('SYNTHETIC-ADMIN-CODE'))}
 // A fresh detail without organization authority must not render a retained code.
 await reset();await openParty('A');delayed='/api/beta/spaces/A/parties/A/invitations';await page.locator('#invite').click();await page.waitForTimeout(20);send(held.res,{code:'SYNTHETIC-REVOKED-A'});held=null;await page.waitForTimeout(60);organizerA=false;await page.locator('#back').click();await page.locator('[data-party="A"]').click();await page.locator('#play').waitFor();proof.retainedCodeAfterFreshOrganizationRevocation=!(await page.locator('body').innerText()).includes('SYNTHETIC-REVOKED-A');assert(proof.retainedCodeAfterFreshOrganizationRevocation);
 // Logout cancels delivery to this browser identity, not the server operation.
 await reset();await openParty('A');delayed='/api/beta/spaces/A/parties/A/invitations';await page.locator('#invite').click();await page.waitForTimeout(20);await page.locator('#back').click();await page.locator('#back').click();await page.locator('#logout').click();await page.locator('#login').waitFor();send(held.res,{code:'SYNTHETIC-PREVIOUS-ACCOUNT'});held=null;await page.waitForTimeout(100);proof.loggedOutCodeNotDisplayed=!(await page.locator('body').innerText()).includes('SYNTHETIC-PREVIOUS-ACCOUNT');assert(proof.loggedOutCodeNotDisplayed);
 anonymous=true;await page.goto(origin);await page.locator('#login').waitFor();await page.waitForTimeout(100);proof.anonymousVersion=await page.locator('#version').innerText();
 if(before){assert.equal(proof.admin.initialManagerLevel,'player');assert.equal(proof.admin.initialPendingStatus,'active');assert(proof.late.some(x=>!x.invitationNotShownAsB));assert.equal(proof.anonymousVersion,'Version en cours de lecture')}
 else {assert.equal(proof.admin.initialManagerLevel,'manager');assert.equal(proof.admin.initialPendingStatus,'pending');assert.equal(proof.admin.noChangePayload,null);assert.deepEqual(proof.admin.suspendManagerPayload,{status:'suspended'});assert.deepEqual(proof.admin.pendingLevelPayload,{level:'manager'});assert(proof.anonymousVersion.includes(version.slice(0,12)));assert.equal(errors.length,0,errors.join('; '))}
 proof.pageErrors=errors;fs.mkdirSync(require('path').dirname(out),{recursive:true});fs.writeFileSync(out,JSON.stringify(proof,null,2));console.log(JSON.stringify(proof));await browser.close();await new Promise(r=>server.close(r));
})().catch(e=>{console.error(e.stack);server.close();process.exit(1)});
