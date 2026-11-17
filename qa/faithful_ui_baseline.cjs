/* Read-only replay of real client functions. No browser/server/provider starts. */
'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),crypto=require('crypto'),path=require('path');
const root=path.resolve(__dirname,'..');
const {execFileSync}=require('child_process'),base='dfc447325e6edc34c045ba2b62c132620dd550a2';
const source=execFileSync('git',['show',base+':branch_demo_static/play-assets/table.js'],{cwd:root,encoding:'utf8'});
const durable=execFileSync('git',['show',base+':branch_demo_static/play-assets/table-contributions.js'],{cwd:root,encoding:'utf8'});
const infer=source.match(/function inferDeclarationExpressionClass\([\s\S]*?\n\}/)[0];
const payload=durable.match(/    function scenePayload\(text\)\{[\s\S]*?\n    \}/)[0];
const context={mode:'auto',assisted:false,nativeState:()=>({ui:{assistedDeclaration:context.assisted}}),$:id=>({value:id==='table-expression-class'?context.mode:''})};
vm.createContext(context);vm.runInContext(infer+'\n'+payload,context);
const corpus=[
 ['A-prelude','Avec les précautions expliquées sur place, je reprends le joint de la vanne sans déplacer les repères, en conservant la cale pendant le travail.','tentative matérielle actuelle'],
 ['A-no-prelude','Je reprends le joint de la vanne sans déplacer les repères, en conservant la cale pendant le travail.','même tentative matérielle actuelle'],
 ['B-mixed','« Je garde les repères », puis je reprends le joint de la vanne.','paroles conservées et tentative principale'],
 ['C-claim','Je dis à Aster que j’ai réparé la vanne.','affirmation rapportée, pas une réparation'],
 ['D-future','Je réparerai la vanne demain si tu apportes les pièces.','projet conditionnel, pas une exécution immédiate'],
 ['E-social','Je dis à Aster : « Prête-nous ton établi ; je te rends les outils ce soir. »','parole sociale soumise aux règles/acceptation'],
 ['F-trivial','Je hoche la tête et pose mon carnet.','geste sans jet automatique'],
 ['G-question','Est-ce que je pourrais réparer cette vanne ?','question ou précision, pas un effet matériel'],
 ['G-ambiguous','Je pourrais reprendre le joint de la vanne.','précision utile si action présente ou projet'],
 ['OOC','/ooc je propose une pause pour boire.','propos hors jeu'],
];
const rows=corpus.map(([id,text,expected])=>({id,text,requestedMode:'auto',expectedMeaning:expected,browserClass:context.inferDeclarationExpressionClass(text),durablePayload:JSON.parse(JSON.stringify(context.scenePayload(text)))}));
assert.equal(rows[0].browserClass,'roleplay_utterance');assert.equal(rows[1].browserClass,'declared_intent');
context.assisted=true;context.mode='declared_intent';const explicit=JSON.parse(JSON.stringify(context.scenePayload(corpus[1][1])));context.mode='auto';const automatic=JSON.parse(JSON.stringify(context.scenePayload(corpus[1][1])));
assert.deepEqual(explicit,automatic);
const proof={base:'dfc447325e6edc34c045ba2b62c132620dd550a2',utc:new Date().toISOString(),kind:'Actual base Git-blob table.js and durable scenePayload functions in isolated VM; no old app is started; authenticated server receipt reproduction is separate',sourceHashes:{table:crypto.createHash('sha256').update(source).digest('hex'),durable:crypto.createHash('sha256').update(durable).digest('hex')},rows,originLoss:{explicitActionPayload:explicit,automaticPayload:automatic,identical:true,reason:'Only expressionClass survives, no requested mode or automatic/explicit provenance'},heldOutNotExecuted:['Après avoir vérifié les appuis, je remets la courroie en tension.','Je préviens le groupe : « Je m’en occupe », puis je cale le support.','Demain, si le temps le permet, je regarderai le treuil.'],providerCalls:0,servicesStarted:0};
fs.writeFileSync(path.join(root,'qa/artifacts/vps/faithful-intentions/ui-before.json'),JSON.stringify(proof,null,2)+'\n');console.log(JSON.stringify({corpus:rows.length,historical:{withPrelude:rows[0].browserClass,withoutPrelude:rows[1].browserClass},explicitAndAutomaticWireIdentical:true,providerCalls:0}));
