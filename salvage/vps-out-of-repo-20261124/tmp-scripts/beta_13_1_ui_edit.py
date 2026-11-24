from pathlib import Path
p=Path('beta/portal.html');v=p.read_text()
v=v.replace("const data=await response.json();if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'Requête refusée ('+response.status+')');return data", "const data=await response.json();if(!response.ok){const error=Error(typeof data.detail==='string'?data.detail:'Requête refusée ('+response.status+')');error.status=response.status;throw error}return data")
needle="function message(x){$('status').textContent=x}\n"
helpers="""function message(x){$('status').textContent=x}
// Results stay bound to the account and navigation cycle that sent them. Codes
// are kept only in this page's memory and never inserted into another party.
const partyInvitationResults=new Map(),adminPrivateResults=new Map();
function pageContext(name){return Object.freeze({generation:navigation,account:me?.user?.id,space,party,name})}
function sameAccount(ctx){return Boolean(me?.user?.id)&&me.user.id===ctx.account}
function currentContext(ctx){return sameAccount(ctx)&&ctx.generation===navigation&&ctx.space===space&&ctx.party===party}
function partyResultKey(ctx){return JSON.stringify([ctx.account,ctx.space,ctx.party])}
function operationNotice(ctx,text){if(sameAccount(ctx))message(currentContext(ctx)?text:'Opération terminée pour « '+ctx.name+' » : '+text+' La page actuelle reste inchangée.')}
async function operation(ctx,request,{done='Opération enregistrée.',success,current,button}={}){
  if(button?.disabled)return;
  if(button)button.disabled=true;
  try{
    const result=await request();
    if(!sameAccount(ctx))return; // A different logged-in person must not receive this result.
    if(success)success(result);
    const text=typeof done==='function'?done(result):done;
    if(!currentContext(ctx)){operationNotice(ctx,text);return result}
    const refreshed=current?await current(result):null;
    if(refreshed&&typeof refreshed.generation==='number'){
      if(currentContext(refreshed))message(text);else operationNotice(ctx,text);
    }else operationNotice(ctx,text);
    return result;
  }catch(error){
    if(sameAccount(ctx)){
      const text=error.status?'Opération refusée : '+error.message:'Réponse non confirmée. Le serveur peut avoir traité la demande; vérifiez son état avant de la renvoyer.';
      message(currentContext(ctx)?text:'Pour « '+ctx.name+' » : '+text+' La page actuelle reste inchangée.');
    }
  }finally{if(button)button.disabled=false}
}
async function publicVersion(){
  $('version').textContent='Bêta — version publique indisponible';
  try{const response=await fetch('/healthz',{cache:'no-store'});if(!response.ok)return;const info=await response.json();if(typeof info.sha==='string'&&/^[a-f0-9]{7,64}$/.test(info.sha))$('version').textContent='Bêta '+info.sha.slice(0,12)}catch(error){}
}
"""
assert needle in v;v=v.replace(needle,helpers,1)
v=v.replace("async function load(){try{me=await api('/me');$('version').textContent='Bêta '+me.version.slice(0,12);home()}catch(e){me=null;guest()}}", "async function load(){const generation=++navigation;try{const result=await api('/me');if(generation!==navigation)return;me=result;$('version').textContent='Bêta '+String(me.version||'indisponible').slice(0,12);home()}catch(e){if(generation!==navigation)return;me=null;guest()}}")
v=v.replace("function guest(){space='';party='';", "function guest(){navigation++;partyInvitationResults.clear();adminPrivateResults.clear();message('');publicVersion();space='';party='';")
v=v.replace("function home(){navigation++;const u=me.user;", "function home(){navigation++;message('');const u=me.user;")
v=v.replace("function account(){navigation++;$('content')", "function account(){navigation++;message('');space='';party='';$('context').textContent='Espace : aucun · Partie : aucune';$('content')")
v=v.replace("async function showSpace(id){const generation=++navigation;space=id;party='';", "async function showSpace(id){const generation=++navigation;message('');space=id;party='';$('context').textContent='Espace : chargement · Partie : aucune';")
# Preserve creation/member results without sending late callbacks to another page.
old="$('back').onclick=load;$('refresh').onclick=()=>showSpace(id).catch(e=>message(e.message));document.querySelectorAll('[data-party]').forEach(b=>b.onclick=()=>showParty(id,b.dataset.party).catch(e=>message(e.message)));const partyRequestId=crypto.randomUUID();bind('party',async b=>{const r=await api('/spaces/'+id+'/parties','POST',{...b,humanPlayers:Number(b.humanPlayers),requestId:partyRequestId});await showParty(id,r.id)});bind('member',async b=>{await api('/spaces/'+id+'/members','PUT',{...b,active:b.active==='true'});message('Appartenance mise à jour.');await showSpace(id)});if($('retry'))$('retry').onclick=()=>api('/spaces/'+id+'/retry','POST',{}).then(()=>showSpace(id)).catch(e=>message(e.message));}"
new="""const ctx=pageContext(d.space.name);$('back').onclick=load;$('refresh').onclick=()=>showSpace(id).catch(e=>message(e.message));document.querySelectorAll('[data-party]').forEach(b=>b.onclick=()=>showParty(id,b.dataset.party).catch(e=>message(e.message)));const partyRequestId=crypto.randomUUID();bind('party',b=>operation(ctx,()=>api('/spaces/'+id+'/parties','POST',{...b,humanPlayers:Number(b.humanPlayers),requestId:partyRequestId}),{done:'Partie créée dans cet espace.',current:r=>showParty(id,r.id)}));bind('member',b=>operation(ctx,()=>api('/spaces/'+id+'/members','PUT',{...b,active:b.active==='true'}),{done:'Appartenance mise à jour.',current:()=>showSpace(id)}));if($('retry'))$('retry').onclick=()=>operation(ctx,()=>api('/spaces/'+id+'/retry','POST',{}),{done:'Reprise du provisionnement demandée.',current:()=>showSpace(id),button:$('retry')});return ctx;}"""
assert old in v;v=v.replace(old,new,1)
v=v.replace("async function showParty(sp,id){const generation=++navigation;space=sp;party=id;const d=", "async function showParty(sp,id){const generation=++navigation;message('');space=sp;party=id;$('content').innerHTML='<p>Chargement de la partie…</p><a href=\"/\">Accueil</a>';$('context').textContent='Espace : '+(me.spaces.find(x=>x.id===sp)?.name||sp)+' · Partie : chargement';const d=")
start=v.index("$('back').onclick=()=>showSpace(sp)");end=v.index("async function adminPage()",start)
v=v[:start]+"""const ctx=pageContext(d.name);$('back').onclick=()=>showSpace(sp).catch(e=>message(e.message));
if(d.organize){
  const prior=partyInvitationResults.get(partyResultKey(ctx));if(prior)$('code').textContent='Code privé à transmettre : '+prior;
  for(const [buttonId,status] of [['pause','pause'],['recruit','recruitment']])$(buttonId).onclick=()=>operation(ctx,()=>api(base+'/status','PATCH',{status}),{done:'État de la partie mis à jour.',current:()=>showParty(sp,id),button:$(buttonId)});
  $('launch').onclick=()=>operation(ctx,()=>api(base+'/launch','POST',{}),{done:'Ouverture de la partie enregistrée.',current:()=>showParty(sp,id),button:$('launch')});
  $('prepare').onclick=()=>operation(ctx,()=>api(base+'/prepare','POST',{}),{done:r=>r.status==='done'?'Préparation prête. Chaque joueur peut confirmer sa fiche.':'Préparation en cours.',current:()=>showParty(sp,id),button:$('prepare')});
  $('invite').onclick=()=>operation(ctx,()=>api(base+'/invitations','POST',{}),{done:'Invitation créée. Son code privé est disponible dans cette partie pendant cette session.',success:r=>partyInvitationResults.set(partyResultKey(ctx),r.code),current:r=>{$('code').textContent='Code privé à transmettre : '+r.code},button:$('invite')});
  bind('participant',b=>operation(ctx,()=>api(base+'/participants','PUT',{...b,role:'player',active:b.active==='true'}),{done:'Participation actualisée.'}));
}
document.querySelectorAll('[data-restore]').forEach(button=>button.onclick=()=>operation(ctx,()=>api(base+'/restore','POST',{saveId:button.dataset.restore}),{done:'Fiction reprise. Les permissions actuelles restent inchangées.',current:()=>showParty(sp,id),button}));
return ctx;}
"""+v[end:]
v=v.replace("async function adminPage(){const generation=++navigation;const d=", "async function adminPage(){const generation=++navigation;message('');space='';party='';$('context').textContent='Espace : aucun · Partie : aucune';const d=")
v=v.replace('<option value="suspended">Suspendre</option></select><select id="level-', '<option value="suspended">Suspendre</option><option value="activation" disabled>Activation attendue</option></select><select id="level-')
start=v.index("$('back').onclick=load;document.querySelectorAll('[data-user]')");end=v.index("\nload();",start)
v=v[:start]+"""const ctx=pageContext('administration des comptes');
const privateResult=adminPrivateResults.get(ctx.account);if(privateResult)$('private-code').textContent=privateResult;
function privateCode(label){return {done:label+' préparé. Son code est disponible dans cette administration pendant cette session.',success:r=>adminPrivateResults.set(ctx.account,label+' privé : '+r.code),current:r=>{$('private-code').textContent=label+' privé : '+r.code}}}
$('back').onclick=load;
for(const target of d.users){if(target.super)continue;$('status-'+target.id).value=target.status;$('level-'+target.id).value=target.level;}
document.querySelectorAll('[data-user]').forEach(button=>button.onclick=()=>{
  const target=d.users.find(u=>u.id===button.dataset.user),patch={};
  for(const field of ['status','level']){const value=$(field+'-'+target.id).value;if(value!==target[field])patch[field]=value;}
  if(!Object.keys(patch).length){message('Aucun changement de droits pour ce compte.');return}
  return operation(ctx,()=>api('/admin/users/'+target.id,'PATCH',patch),{done:'Droits du compte mis à jour.',current:adminPage,button});
});
document.querySelectorAll('[data-recover]').forEach(button=>button.onclick=()=>operation(ctx,()=>api('/admin/recovery/'+button.dataset.recover,'POST',{}),{...privateCode('Code de récupération'),button}));
document.querySelectorAll('[data-revoke]').forEach(button=>button.onclick=()=>operation(ctx,()=>api('/admin/invitations/'+button.dataset.revoke,'DELETE',{}),{done:'Invitation révoquée.',current:adminPage,button}));
bind('invite-global',b=>operation(ctx,()=>api('/admin/invitations','POST',{...b,hours:Number(b.hours)}),privateCode('Invitation globale')));
bind('prepare-account',b=>operation(ctx,()=>api('/admin/accounts','POST',{...b,hours:24}),privateCode('Activation')));
bind('gm',b=>operation(ctx,()=>api('/admin/parties/'+b.party+'/gm','PUT',{user:b.user,active:b.active==='true'}),{done:'Habilitation MJ actualisée.'}));
return ctx;}
"""+v[end:]
p.write_text(v)
