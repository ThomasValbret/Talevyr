// Exercise real browser orchestration functions without a provider or DOM framework.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../branch_demo_static/play-assets/play.js'), 'utf8');
function load(name, context) {
  vm.createContext(context);
  const code = source.match(new RegExp(`(?:async )?function ${name}\\([\\s\\S]*?\\n\\}`));
  assert.ok(code);
  vm.runInContext(code[0], context);
  return context;
}
function harness() {
  const opened = [], notices = [];
  const c = {
    state: {session: {lobby: {launchCorridor: {workflow: {enforced: true, canOpen: true, blockers: []}, asyncPreparation: {blockingCount:0}}}}},
    refreshLaunchRoomState: async () => true,
    renderLaunchRoomCountdown: () => {},
    updateLaunchRoomActionStates: () => {}, renderLaunchRoomProgress: () => {},
    advanceLaunchRoomPhase: async (phase) => opened.push(phase),
    window: {talevyrCampaign: {notice: message => notices.push(message)}},
    setTimeout: resolve => resolve(),
  };
  return {c:load('startLaunchCountdownAndOpen',c),opened,notices};
}
test('opening is blocked on a fresh server readiness refusal', async () => {
  const {c,opened,notices}=harness();
  Object.assign(c.state.session.lobby.launchCorridor.workflow,{canOpen:false,blockers:['Scénario']});
  await c.startLaunchCountdownAndOpen();
  assert.deepEqual(opened,[]); assert.equal(notices[0],'Scénario');
  assert.equal(c.state.launchOpening,false);
});
test('loss of connection cannot start the countdown', async () => {
  const {c,opened,notices}=harness(); c.refreshLaunchRoomState=async()=>false;
  await c.startLaunchCountdownAndOpen();
  assert.equal(opened.length,0); assert.match(notices[0],/Connexion/);
});
test('repeated clicks produce one transition only', async () => {
  const {c,opened}=harness(); let finish;
  c.refreshLaunchRoomState=()=>new Promise(resolve=>{finish=resolve;});
  const first=c.startLaunchCountdownAndOpen();
  await c.startLaunchCountdownAndOpen(); finish(true); await first;
  assert.deepEqual(opened,['in_play']);
});
test('cancelling during countdown keeps the lobby open', async () => {
  const {c,opened}=harness();
  c.setTimeout=resolve=>{c.state.launchCountdownCancelled=true;resolve();};
  await c.startLaunchCountdownAndOpen();
  assert.equal(opened.length,0); assert.equal(c.state.launchCountdownRemaining,0);
});
test('creation failure releases the setup and preserves its fields', async () => {
  const hidden=[], notices=[];
  const c = load('bootstrapSession', {
    state:{}, els:{setupPanel:{},setupForm:{campaignName:'My draft'}},
    FormData:class {constructor(){throw new Error('offline');}},
    document:{body:{classList:{remove:()=>{}}}},
    window:{talevyrCampaign:{notice:message=>notices.push(message)}},
    setHidden:(el,value)=>hidden.push(value), updateLaunchReadiness:()=>{},console:{error:()=>{}},
  });
  await c.bootstrapSession({preventDefault(){}});
  assert.equal(c.state.bootstrapPending,false); assert.equal(c.state.launchCommitted,false);
  assert.equal(c.els.setupForm.campaignName,'My draft'); assert.deepEqual(hidden,[false]);
  assert.match(notices[0],/offline/);
});
test('lobby refresh never replaces a working invitation with a redacted URL', () => {
  const el = {innerHTML:'',querySelector:()=>null};
  const c = load('renderLaunchRoomPartyCode', {
    els:{launchRoomPartyCode:el}, escapeHtml:String,
  });
  c.renderLaunchRoomPartyCode({sessionId:'qa-session',joinCode:'ABC123'}, {
    launchCorridor:{partyCode:{joinCode:'[redacted]',playerUrlWithCode:'/player?joinCode=[redacted]'}},
  });
  assert.ok(el.innerHTML.includes('/player?session=qa-session&joinCode=ABC123'));
  assert.ok(!el.innerHTML.includes('[redacted]'));
});
test('handoff retains the host invitation when the projection URL omits the code', () => {
  const c = load('tablePortalUrl', {state:{session:null}});
  assert.equal(c.tablePortalUrl('s1', {joinCode:'ABC123',tablePortalAccess:{tableUrlWithCode:'/table?session=s1'}}), '/table?session=s1&joinCode=ABC123');
});
test('loading a roster also sets the exact human and AI seat counts',()=>{
 const field=()=>({value:''});const els={playerCharactersJson:field(),aiCharactersJson:field(),npcCharactersJson:field(),setupForm:{worldId:field(),rulesetId:field(),humanPlayers:field(),aiPlayers:field()}};
 const c=load('applyCharacterAssetToPrep',{els,renderCharacterRosterSummary(){}});
 c.applyCharacterAssetToPrep({worldId:'world',rulesetId:'rules',playerCharacters:[{name:'A'},{name:'B'}],aiCharacters:[{name:'C'}]});
 assert.equal(els.setupForm.humanPlayers.value,2);assert.equal(els.setupForm.aiPlayers.value,1);
});
