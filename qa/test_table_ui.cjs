// Regression checks for browser-side command orchestration. No provider or DOM library required.
// Run from any directory: node --test qa/test_table_ui.cjs
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../branch_demo_static/play-assets/table.js'), 'utf8');
function load(context, names) {
  vm.createContext(context);
  for (const name of names) {
    const match = source.match(new RegExp(`(?:async )?function ${name}\\([\\s\\S]*?\\n\\}`));
    assert.ok(match, `Missing function ${name}`);
    vm.runInContext(match[0], context);
  }
  return context;
}
const noop = () => {};

test('host handoff without a player capability asks to join instead of polling protected views', async () => {
  const events = [];
  const c = {state:{live:{refreshing:false},capabilityToken:''},
    isInPlayPortal:()=>true,currentSessionId:()=> 'new-session',
    window:{dispatchEvent:event=>events.push(event)},CustomEvent:class{constructor(type,opts){this.type=type;this.detail=opts.detail;}},
  };
  load(c,['refreshLiveMirror']);
  await c.refreshLiveMirror();
  assert.equal(events[0].detail.joinRequired,true);
  assert.equal(c.state.live.refreshing,false);
});

test('activity starts and finishes without undeclared viewData / syncData', () => {
  const c = {state:{activity:{pending:0}}, Date, Math, Number, String, Boolean,
    window:{setTimeout:()=>1, clearTimeout:noop}, renderTableRuntimeActivity:noop,
    deriveTableWaitSnapshot:()=>({waitState:'grace_window',visible:false}),
    deriveTableMicroNudgeSceneSignature:()=>'', applyTableWaitTextureReset:noop,
    deriveTableWaitTextureResetSnapshot:()=>({}), deriveTableContinuityNudgeSnapshot:()=>({}),
    deriveTableMicroNudgeCooldownSnapshot:()=>({}), deriveTableMicroNudgeSnapshot:()=>({}),
    deriveTableWaitTextureSnapshot:()=>({}), tableWaitTruthConfig:()=>({perceptible:320}),
  };
  load(c, ['scheduleTableRuntimeActivityTick','beginTableRuntimeActivity','endTableRuntimeActivity']);
  c.beginTableRuntimeActivity('Le monde répond');
  assert.equal(c.state.activity.pending, 1);
  c.endTableRuntimeActivity();
  assert.equal(c.state.activity.pending, 0);
  assert.equal(c.state.activity.tickHandle, null);
});

function declarationHarness() {
  let resolve, reject, calls = 0;
  const result = new Promise((yes, no) => { resolve=yes; reject=no; });
  const c = {state:{ui:{assistedDeclaration:false},live:{},declarationPending:false},
    els:{declarationInput:{value:'Je parle au gardien.'},sendDeclaration:{disabled:false,setAttribute:noop}},
    currentSessionId:()=> 'test-session', currentActorId:()=> 'actor-1',
    inferDeclarationExpressionClass:()=> 'declared_intent', startTurnStream:noop,
    setTableActionStatus:noop, applyDeclarationAidState:noop,
    refreshLiveMirror:async()=>{}, console:{error:noop},
    window:{setTimeout:noop,dispatchEvent:noop}, CustomEvent:class {},
    getJson:()=>{calls++;return result;},
  };
  load(c, ['submitDeclaration']);
  return {c, resolve, reject, calls:()=>calls};
}
test('a rapid second submit issues only one command', async () => {
  const h=declarationHarness();
  const first=h.c.submitDeclaration();
  await h.c.submitDeclaration();
  assert.equal(h.calls(),1);
  assert.equal(h.c.els.sendDeclaration.disabled,true);
  h.resolve({}); await first;
  assert.equal(h.c.state.declarationPending,false);
});

test('table location labels keep player, current scene and last transition distinct', () => {
  const c = {};
  load(c, ['tableLocationPresentation']);
  const threeDifferentPlaces = c.tableLocationPresentation({
    // state.scene.location is actor-scoped by get_game_view; continuity is canonical.
    state:{scene:{location:'Atelier des cartes'},actors:{humans:[{id:'ilex',currentLocation:'Centre de coordination'}]}},
    view:{actorId:'ilex',worldContinuity:{currentScene:{locationName:'Salle de débriefing'},lastTransition:{locationName:'Atelier des cartes',locationChanged:true}}},
  });
  assert.deepEqual(JSON.parse(JSON.stringify(threeDifferentPlaces)), {
    playerLocation:'Centre de coordination',sceneLocation:'Salle de débriefing',
    transitionLocation:'Atelier des cartes',differs:true,
  });

  const movedAwayFromTransition = c.tableLocationPresentation({
    state:{scene:{location:'Salle de débriefing'},actors:{humans:[{id:'ilex',currentLocation:'Atelier des cartes'}]}},
    view:{actorId:'ilex',worldContinuity:{currentScene:{locationName:'Salle de débriefing'},lastTransition:{locationName:'Atelier des cartes',locationChanged:true}}},
  });
  assert.deepEqual(JSON.parse(JSON.stringify(movedAwayFromTransition)), {
    playerLocation:'Atelier des cartes',sceneLocation:'Salle de débriefing',
    transitionLocation:'Atelier des cartes',differs:true,
  });

  const samePlace = c.tableLocationPresentation({
    state:{scene:{location:'Salle de débriefing'},actors:{humans:[{id:'ilex',currentLocation:'Salle de débriefing'}]}},
    view:{actorId:'ilex',worldContinuity:{currentScene:{locationName:'Salle de débriefing'}}},
  });
  assert.deepEqual(JSON.parse(JSON.stringify(samePlace)), {
    playerLocation:'Salle de débriefing',sceneLocation:'Salle de débriefing',transitionLocation:'',differs:false,
  });

  const missingActorPosition = c.tableLocationPresentation({
    state:{scene:{location:'Salle projetée'},actors:{humans:[{id:'ilex'}]}},
    view:{actorId:'ilex',worldContinuity:{currentScene:{locationName:'Salle canonique'}}},
  });
  assert.equal(missingActorPosition.playerLocation,'');
  assert.equal(missingActorPosition.sceneLocation,'Salle canonique');
});
test('accepting a declaration clears only the submitted text', async () => {
  const h=declarationHarness();
  const first=h.c.submitDeclaration();
  h.c.els.declarationInput.value='Je prépare ma prochaine question.';
  h.resolve({}); await first;
  assert.equal(h.c.els.declarationInput.value,'Je prépare ma prochaine question.');
  assert.equal(h.c.els.sendDeclaration.disabled,false);
});
test('successful submission clears the unchanged draft', async () => {
  const h=declarationHarness(); const first=h.c.submitDeclaration(); h.resolve({}); await first;
  assert.equal(h.c.els.declarationInput.value,'');
  assert.equal(h.c.els.sendDeclaration.disabled,true);
});
test('failed submission keeps the text and releases the send lock', async () => {
  const h=declarationHarness(); const first=h.c.submitDeclaration();
  h.reject(Object.assign(new Error('Conflict'),{status:409})); await first;
  assert.equal(h.c.els.declarationInput.value,'Je parle au gardien.');
  assert.equal(h.c.state.declarationPending,false);
  assert.equal(h.c.els.sendDeclaration.disabled,false);
});
test('a requested roll cannot be submitted twice while waiting', async () => {
  let release, calls=0;
  const response=new Promise(resolve=>{release=resolve;});
  const c={document:{getElementById:()=>null},window:{},state:{rollPending:false,live:{view:{view:{pendingRollRequests:[{id:'roll-1',formula:'1d20'}]}}}},
    currentSessionId:()=> 'test-session',currentActorId:()=> 'actor-1',
    bindableFrontendRoll:()=>({id:'candidate',rolls:[12]}),renderPendingRolls:noop,
    getJson:()=>{calls++;return response;},patchFrontendRoll:noop,renderFrontendFreeRollTray:noop,
    refreshLiveMirror:async()=>{},
  };
  load(c,['rollPendingRequest']);
  const first=c.rollPendingRequest('roll-1');
  await c.rollPendingRequest('roll-1');
  assert.equal(calls,1); release({}); await first;
  assert.equal(c.state.rollPending,false);
});
