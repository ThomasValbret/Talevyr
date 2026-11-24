from pathlib import Path
p=Path('beta/portal.html');v=p.read_text()
v=v.replace("const partyInvitationResults=new Map(),adminPrivateResults=new Map();", "const partyInvitationResults=new Map(),adminPrivateResults=new Map(),restoreRequestIds=new Map();")
needle="function partyResultKey(ctx){return JSON.stringify([ctx.account,ctx.space,ctx.party])}\n"
new=needle+"""function restoreRequestKey(ctx,saveId){return 'talevyr:pending-restore:'+JSON.stringify([ctx.account,ctx.space,ctx.party,saveId])}
function restoreRequestId(key){
  let id=restoreRequestIds.get(key);try{id=id||sessionStorage.getItem(key)}catch(error){}
  if(!id||!/^[a-f0-9-]{36}$/.test(id))id=crypto.randomUUID();restoreRequestIds.set(key,id);try{sessionStorage.setItem(key,id)}catch(error){}return id;
}
function restoreConfirmed(key){restoreRequestIds.delete(key);try{sessionStorage.removeItem(key)}catch(error){}}
"""
assert needle in v;v=v.replace(needle,new,1)
v=v.replace('<select name="active"><option value="true">Active</option><option value="false">Révoquée</option></select><button>Appliquer</button></form><p>Membres :', '<select name="transition"><option value="grant">Accorder le rôle choisi</option><option value="revoke">Révoquer les droits de l’espace</option><option value="suspend">Suspendre temporairement</option><option value="resume">Reprendre une suspension</option></select><button>Appliquer</button><p>La suspension conserve les attributions et bloque l’accès jusqu’à une reprise explicite. La révocation retire aussi participations et habilitations MJ; une invitation joueur ne les rétablit pas.</p></form><p>Membres :')
v=v.replace("esc(label(x.role))+', '+x.active", "esc(label(x.role))+', '+esc(x.authorityState||x.status||(x.active?'actif':'inactif — statut non capturé'))")
v=v.replace("api('/spaces/'+id+'/members','PUT',{...b,active:b.active==='true'})", "api('/spaces/'+id+'/members','PUT',{user:b.user,role:b.role,transition:b.transition})")
old="document.querySelectorAll('[data-restore]').forEach(button=>button.onclick=()=>operation(ctx,()=>api(base+'/restore','POST',{saveId:button.dataset.restore}),{done:'Fiction reprise. Les permissions actuelles restent inchangées.',current:()=>showParty(sp,id),button}));"
new="""document.querySelectorAll('[data-restore]').forEach(button=>button.onclick=()=>{
  const key=restoreRequestKey(ctx,button.dataset.restore),commandId=restoreRequestId(key);
  return operation(ctx,()=>api(base+'/restore','POST',{saveId:button.dataset.restore,commandId}),{done:'Fiction reprise. Les permissions actuelles restent inchangées.',success:()=>restoreConfirmed(key),current:()=>showParty(sp,id),button});
});"""
assert old in v;v=v.replace(old,new,1)
p.write_text(v)
