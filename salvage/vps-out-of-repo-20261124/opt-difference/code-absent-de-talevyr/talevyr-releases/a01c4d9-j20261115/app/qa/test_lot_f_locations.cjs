// PR #2's four location examples adapted to the shared server contract.
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync(require('path').join(__dirname,'../branch_demo_static/play-assets/table.js'),'utf8');
const c={};vm.createContext(c);vm.runInContext(source.match(/function tableLocationPresentation\([\s\S]*?\n\}/)[0],c);
test('three locations come only from the shared contract, never narrative or scene fallback',()=>{
 const d=c.tableLocationPresentation({state:{scene:{location:'Wrong'},actors:{humans:[{id:'a',currentLocation:'Wrong'}]}},view:{locations:{playerLocation:'Cour',sceneLocation:'Salle',lastPassage:{recorded:true,location:'Atelier',text:'Passage'}}}});
 assert.equal(d.playerLocation,'Cour');assert.equal(d.sceneLocation,'Salle');assert.equal(d.transitionLocation,'Atelier');assert.equal(d.differs,true);
});
test('a later player move never rewrites the historical passage',()=>{
 const locations={playerLocation:'Moulin',sceneLocation:'Salle',lastPassage:{recorded:true,location:'Atelier',text:'Passage'}};
 assert.equal(c.tableLocationPresentation({view:{locations}}).transitionLocation,'Atelier');
});
test('equal player and scene locations retain both meanings',()=>{
 const d=c.tableLocationPresentation({view:{locations:{playerLocation:'Salle',sceneLocation:'Salle'}}});assert.equal(d.differs,false);assert.equal(d.sceneLocation,'Salle');assert.equal(d.playerLocation,'Salle');
});
test('unknown position, no passage and unknown passage place remain distinct',()=>{
 let d=c.tableLocationPresentation({state:{scene:{location:'Do not infer'}},view:{locations:{sceneLocation:'Salle',lastPassage:{recorded:false,location:null}}}});
 assert.equal(d.playerLocation,'');assert.equal(d.passageRecorded,false);
 d=c.tableLocationPresentation({view:{locations:{lastPassage:{recorded:true,location:null,text:'Passage'}}}});assert.equal(d.passageRecorded,true);assert.equal(d.transitionLocation,'');
});
