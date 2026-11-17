"""Enrich the physical inventory with bounded provenance/proof relationships.
Pure reads of code, Git objects and metadata; no app imports or inference.
"""
import collections,datetime,hashlib,json,os,re,subprocess
from pathlib import Path
BASE=Path(__file__).resolve().parents[1];OUT=BASE/'qa/artifacts/vps/inventory-20261117';P=OUT/'manifest.json';x=json.loads(P.read_text());REPO=Path('/opt/Talevyr');REF=x['reference']['main'];env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}
def git(*args):return subprocess.run(['git','-C',str(REPO),'-c','core.fsmonitor=false','--no-pager',*args],env=env,capture_output=True)
def app(p):return p.startswith(('branch_demo/','branch_demo_content/','branch_demo_static/','beta/','api/','core/','client/','templates/','scripts/','deploy/'))or('/'not in p and Path(p).suffix in ['.py','.pyw','.sh','.bat','.cmd','.ps1'])or(p.startswith('db/')and Path(p).suffix=='.py')
def delta(a,b):
 r=git('diff','--name-only','--no-ext-diff','--no-textconv',a,b)
 if r.returncode:return {'complete':False}
 names=r.stdout.decode().splitlines();return {'complete':True,'applicationFiles':[n for n in names if app(n)],'recipesOrTests':[n for n in names if n.startswith(('qa/','tests/'))and Path(n).suffix in ['.py','.js','.cjs']],'otherCount':sum(not(app(n)or n.startswith(('qa/','tests/')))for n in names)}
def file_blob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
# Frozen J tooling: compare actual code/lock files against its own manifest,
# excluding private plans, active paths and other configuration entirely.
ops=[]
for root in Path('/opt/talevyr-operations').iterdir():
 if not root.is_dir():continue
 manifest=root/'manifest.json';rec={'path':str(root),'manifestPresent':manifest.is_file(),'actualCodeFiles':[]}
 if manifest.is_file():
  data=json.loads(manifest.read_text());rec['declaredReferences']={k:data[k]for k in ['git_sha','tooling_sha','scripts_tested_sha']if k in data}
  files=data.get('files',{})
  for name,digest in files.items()if isinstance(files,dict)else[]:
   q=root/name
   if q.suffix not in ['.py','.md','.lock']or not q.is_file():continue
   if isinstance(digest,dict):digest=digest.get('sha256')
   rec['actualCodeFiles'].append({'path':name,'manifestHashMatches':hashlib.sha256(q.read_bytes()).hexdigest()==digest})
 for q in root.glob('*.py'):
  # Match only source code against relevant Git objects; no plan/config hashed.
  target='deploy/vps/'+q.name;actual=file_blob(q);matching=[]
  for ref in [REF,*rec.get('declaredReferences',{}).values()]:
   rr=git('rev-parse',ref+':'+target)
   if rr.returncode==0 and rr.stdout.decode().strip()==actual:matching.append(ref)
  if not any(r['path']==q.name for r in rec['actualCodeFiles']):rec['actualCodeFiles'].append({'path':q.name,'manifestHashMatches':None})
  next(r for r in rec['actualCodeFiles']if r['path']==q.name)['matchingGitReferences']=matching
 ops.append(rec)
x['frozenTooling']=ops
# The historical final13.1 copy is intentionally mixed: its installer is the
# readiness correction, not the old installer shipped in the e97 application.
q=Path('/opt/talevyr-operations/beta13-1-final/deploy/beta/install.py');matches=[]
if q.is_file():
 actual=file_blob(q)
 for ref in git('rev-list','--all','--','deploy/beta/install.py').stdout.decode().splitlines():
  r=git('rev-parse',ref+':deploy/beta/install.py')
  if r.returncode==0 and r.stdout.decode().strip()==actual:matches.append(ref)
x['mixedToolingInstaller']={'path':str(q),'matchingGitRevisions':matches,'baseApplication':'e97c110f73c3dc888f675ca23db589563c4278de','scope':'Installer only; remainder compared separately. Not the current beta installer.'}
# Server release containers have a code archive, launcher, manifest and final-location venv.
x['serverReleaseManifests']=[]
for p in Path('/opt/talevyr-releases').glob('*/manifest.json'):
 d=json.loads(p.read_text());root=p.parent;ref=d.get('application_sha');tree=git('rev-parse',str(ref)+'^{tree}')
 r={'path':str(root),'applicationShaClaim':ref,'treeClaim':d.get('tree'),'treeMatchesGit':tree.returncode==0 and tree.stdout.decode().strip()==d.get('tree'),'pythonClaim':d.get('python'),'sourceArchiveMatchesManifest':(root/'source.tar').is_file()and hashlib.sha256((root/'source.tar').read_bytes()).hexdigest()==d.get('artifact_sha256'),'launcherMatchesManifest':(root/'release_runtime.py').is_file()and hashlib.sha256((root/'release_runtime.py').read_bytes()).hexdigest()==d.get('launcher_sha256'),'requirementsMatchesManifest':(root/'requirements.lock').is_file()and hashlib.sha256((root/'requirements.lock').read_bytes()).hexdigest()==d.get('requirements_sha256'),'sensitiveFilesNotExported':True}
 x['serverReleaseManifests'].append(r)
# Collect dependency versions from package metadata, never executing old Python.
for v in x['pythonEnvironments']:
 packages=[]
 for site in Path(v['path']).glob('lib/python*/site-packages'):
  for p in site.glob('*.dist-info/METADATA'):
   name=version=None
   for line in p.open(errors='replace'):
    if line.startswith('Name: '):name=line[6:].strip()
    if line.startswith('Version: '):version=line[9:].strip()
    if name and version:break
   if name and version:packages.append({'name':name,'version':version})
 v['installedVersionsFromMetadata']=sorted(packages,key=lambda r:r['name'].casefold())
 v['loadedDependenciesAttested']=False
# Additional Talevyr image tags discovered by Docker. Sizes are apparent and
# deliberately never summed; layers can be shared with other applications.
images={r['id']:r for r in x['storage']['dockerImages']}
listing=subprocess.run(['docker','image','ls','--no-trunc','--format','{{json .}}'],capture_output=True,text=True)
for line in listing.stdout.splitlines():
 d=json.loads(line)
 if'talevyr'not in d.get('Repository','').casefold():continue
 ident=d.get('ID')
 if ident in images:continue
 r=subprocess.run(['docker','image','inspect',ident],capture_output=True,text=True)
 if r.returncode:continue
 a=json.loads(r.stdout)[0];images[a['Id']]={'id':a['Id'],'sizeBytesApparent':a.get('Size'),'tags':a.get('RepoTags'),'layers':a.get('RootFS',{}).get('Layers',[]),'containersUsing':[]}
x['storage']['dockerImages']=list(images.values());counts=collections.Counter(v for r in images.values()for v in r['layers'])
x['storage']['dockerLayerReferences']={'uniqueLayerIds':len(counts),'layerIdsSharedByAtLeastTwoTalevyrImages':sum(c>1 for c in counts.values()),'imageCount':len(images),'additivePhysicalByteTotalNotEstablished':True}
# Public proxy routing, selected directives only; never export config contents.
proxy=[]
for p in [Path('/etc/caddy/Caddyfile')]:
 if not p.exists():continue
 content=p.read_text(errors='replace')
 for match in re.finditer(r'(?m)^([A-Za-z0-9_.-]*talevyr[A-Za-z0-9_.:-]*)\s*\{',content):
  start=match.end();depth=1;i=start
  while i<len(content)and depth:
   if content[i]=='{':depth+=1
   if content[i]=='}':depth-=1
   i+=1
  block=content[start:i];targets=re.findall(r'(?m)^\s*reverse_proxy\s+((?:127\.0\.0\.1|localhost):\d+)',block)
  proxy.append({'source':str(p),'publicHost':match.group(1),'loopbackBackends':targets,'authenticationNotInferredFromProxy':True})
x['proxyRoutes']=proxy
# Proof catalog: recorded evidence, not new executions. Conditions are explicit.
C=[]
def proof(id,ref,date,path,kind,provider,command,origin,surfaces,limits):
 C.append({'id':id,'testedReference':ref,'date':date,'evidence':path,'qualificationKinds':kind,'supplier':provider,'recipeOrSuite':command,'moduleOriginEvidence':origin,'surfaces':surfaces,'limits':limits,'executedInThisInventory':False})
proof('A','d0dfb11be332ff3257f98bdc37b4d77043ecb81d','2026-11-13','docs/coordination/VPS_STATUS.md; qa/artifacts/vps/lot-a-partial-after.json',['functional'],'simule','tests/test_talevyr_vps_regressions.py (69 annonces)','modules reportes /opt/Talevyr-lot-a','objectif acquisition partiel, canon possession, idempotence/reprise','Cas borne; pas qualif globale du moteur ni du reseau.')
proof('B','67690715c97e367c6bd94f44d35d491a7c26be37','2026-11-13','qa/artifacts/vps/2026-11-13-lot-b-authority.json',['functional','focused_authority'],'simule','tests/test_lot_b_rpg_authority_boundary.py','test_module_origins explicites dans preuve','profil RPG monte, HTTP/SSE/WS, autorite deux campagnes','Audit cible autorite; pas audit securite exhaustif ni preuve configuration publique actuelle.')
proof('J','1ddd1f555ac387c69b8995a0aefbd66e3b94125a','2026-11-15','qa/artifacts/vps/2026-11-15-lot-j-integration.json',['functional','focused_authority'],'simule','A+5B sur meme candidat','module_origins explicites','regression acquisition+routes profile RPG+save/restore','Ne qualifie pas exploitation complete.')
proof('D','ea3646ee5bb25de7fc66fc41d5746636161e7c95','2026-11-15','qa/artifacts/vps/lot-d/result.json; docs/coordination/VPS_STATUS.md',['functional'],'simule deterministe','qa/lot_d_recipe.py (3processus)','modules dans resultat','campagne neuve, erreur prevalidation, checkpoint durable, action/rejeu/reprise','Ouverture interrompue sans resultat reste incertaine; pas qualite fournisseur reel.')
proof('E','0e77795d864062fa9c586899b4d6af7e2324884c','2026-11-15','qa/artifacts/vps/lot-e/result.json',['functional'],'simule','qa/lot_e_recipe.py (6parcours+temoin)','variantes et sous-processus','fiche/vecu/choix et consequences persistantes','Pas benchmark ni qualite narrative reelle.')
proof('INT','6bacb307b84e04c48f169d747fd9a7cadb6bddeb','2026-11-15','qa/artifacts/vps/integration-2026-11-15/review.json',['functional','review'],'simule/preuves anterieures','revue A+B+D+E et controles modifies','SHA/arbre candidat et main compares','confiance sociale gardee, hostilite prioritaire, confiance negative, ignorant evenement; parents A/B/D/E','Qualification cumulative ciblee, pas deploiement.')
proof('F','2d5736e412859202600fd3feeab3c33053e20908','2026-11-15','qa/artifacts/vps/lot-f/result.json',['functional','browser'],'simule','qa/lot_f_recipe.py; 21JS+regressions A/B','modules dans resultat','HTTP/console/view.locations/Chromium bureau, sieges/audiences/reprise','Mobile non qualifie par cette preuve; ni fournisseurs reels.')
proof('JOPS','a01c4d9140fff3d9e6b718f477be28db13cf4400','2026-11-15','qa/artifacts/vps/lot-j-ops/result.json',['operations','functional'],'simule/bloque','copies restaurees, lancement fige, code rollback+restore ancienne copie','identites processus servants, dependances verrouillees','admin, donnees, autorite, locations, replay, restart, retour code et restauration avec perte','Repli b017 backend identique; ne corrige pas defaut backend commun. Pas acces public.')
proof('JREPLI','b01783db6bcdd07b6d3d269c9b5e7764325eddb1','2026-11-15','qa/artifacts/vps/lot-j-ops/result.json',['operations','functional'],'simule/bloque','rollback code et restauration ancienne copie','fallback_serving_process_identity explicite','repli sur donnees apres ecriture candidate et restauration avec perte','Backend identiquea01; pas remede a un defaut commun; perte explicite si restauration ancienne.')
proof('P10','a01c4d9140fff3d9e6b718f477be28db13cf4400','2026-11-16','qa/artifacts/vps/prompt10-20261116/result.json',['operations'],'bloque','bascule locale preparee, bootstrap legitime et lectures','process PID235259 + module_origins','service local et donnees preservees','Pas recette fournisseur ni acces Internet qualifie.')
proof('JTOOL','28474accae8a061fd1812a8610d120c00ebcadfb','2026-11-15','qa/artifacts/vps/lot-j-ops/result.json',['operations'],'simule/bloque','deploy/vps scripts fonctionnels testes et frozen manifests','scripts_tested_sha + actual code manifest hashes','sauvegarde SQLite, release, lancement, bascule/retour sur copies','Ne qualifie pas le backend du checkout-outillage. Configuration privee non exportee.')
proof('P10CTRL','5c41cb907b25d5b35c90f1b984fb122a062beaaf','2026-11-16','qa/artifacts/vps/prompt10-20261116/result.json',['operations'],'bloque','controller local/check + bascule locale preparee','controller_sha dans preuve','suspension, sauvegarde finale, bootstrap isole, acces/identites post-bascule','Backend releasea01 distinct du SHA outillage; chemin public non qualifie.')
proof('P11','bca14dd67ddf005d869450256d38ab94412a982a','2026-11-16','qa/artifacts/vps/prompt11/result.json; REPORT.md',['functional','browser'],'OpenAI reel + simulations identifiees','qa/prompt11 recettes; 12interventions','reference testee et instance dans resultat','regie/couts/permissions; campagne reelle','Defauts de cadre observes, pas qualite narrative generale; preuves historiques intactes.')
proof('P12','6463ad8e1afb9b922c5d90d7f714c90a69eedd7f','2026-11-16','qa/artifacts/vps/prompt12/result.json; REPORT.md',['functional','browser','operations'],'captures/simule,0nouveau payant','HTTPS public + cold recipe cadre + navigateur','SHA servi identifie, provenance modules vivants non attestee par present inventaire','DNS/TLS/proxy/regie/couts; cadre/choix/opening/BIO/reprise','Observation exterieure selon preuve; ne vaut pas audit securite. Incident historique auth absent: intrusion et absence intrusion non etablies.')
proof('P13','6636788bc567df5bce67db436a20ab1ec6a5e291','2026-11-16','qa/artifacts/vps/prompt13/result.json',['functional','browser','focused_authority','operations'],'simule','recettes portail, deux Docker+Chromium1440/390','modules et image dans resultat','comptes/invitations/espaces/jeu/reprise/collecte','Prototype ensuite consolide13.1. Pas BYOK complet ni deux humains/exterieur authentifie.')
proof('13.1','e97c110f73c3dc888f675ca23db589563c4278de','2026-11-16','docs/BETA_13_1.md; qa/artifacts/vps/prompt13-1/publication.json',['functional','browser','operations'],'simule','59cibles+regie/couts+A/B/D/F; installation controlee','identites portail/moteurs','readmission, PATCH, immutable checkpoint, concurrency, redaction, backup/reprise','Installateur archive e97 anterieur au correctif disponibilite; ne pas reutiliser pour publier actuel.')
proof('14','bc8f08f4a194e13585f7e038f69efb3dced5ca0c','2026-11-17','qa/artifacts/vps/lot14/result.json',['functional','focused_authority'],'simule puis OpenAI reel borne','finance14, transport, Docker, petite campagne reelle','testedApplicationSha explicite','reserves atomiques, delegation/revocation, lineage/couts/regie','Budget ancien conserve; pas benchmark/modeles supplementaires.')
proof('14FLOW','3bd1909d5b22481ccfb90a59cb517f0ac2e5afbf','2026-11-16/17','qa/artifacts/vps/lot14/result.json',['functional','browser'],'simule puis OpenAI reel borne','flowAndBrowserSha; deuxDocker et bureau/mobile','source differenciee du testedApplicationSha final','financement/jeu6contributions+reprise/regie','Delta final documente; pas preuve de tous fichiers de cette ancienne archive.')
proof('15','c40bf450f7c3197f3b793f8fe943d5d097c8b9b0','2026-11-17','docs/LOT15_INDICES.md; qa/artifacts/vps/lot15/publication.json',['functional','browser','operations'],'captures rejouees et simule','indices/versions/savoir, mouvement, Docker/Chromium1280/390','SHA servi et captures modules','indice utile, versions privees/partage, objectif, replay/reprise, deplacement','Pas nouvelle campagne fournisseur ni ontologie complete.')
proof('16','7521297fb703f6d2eb092331cb5a2aad26dd4c0d','2026-11-17','docs/LOT16_CONTRIBUTIONS.md; qa/artifacts/vps/lot16/publication.json',['functional','browser','operations'],'simule','reception durable+Docker/restarts+Chromium1280/390','identites portail/transport/consumer/moteurs','concurrence, recus/audience/question privee, initiative/rollhumain, idempotence','Resolutons serialisees, pas messagerie privee distante ni ordonnanceur general; sixfixturesv281 exception de base.')
proof('17','3b1c5530327ee6a9edb458c2ca50347ae14b0f0f','2026-11-17','docs/LOT17_QUALITE_CONTINUITE.md; qa/artifacts/vps/lot17/regressions.json; publication.json',['functional','browser','operations','review'],'32tentatives reelles,4preparations simulees clairement identifiees','156cibles+A2+B5+D3processus+JS; deux pilotes,27textes/1jet; regie151Mo','identites vivantes beta + fichiers code et image concordants','preparation/cadre, caches derives, intention obsolete, panne neutre, deplacement, regie instants; reprises','Qualite degradee sur accords trop narratifs/retour banc; rappel horsfenetre non qualifie; G2refusee/nonexecutee, usageinconnu2reste reserve.')
proof('UI2','fa833b28362978e21e09b0a6db16b6fc0547b9d7','2026-11-12','/opt/Talevyr-ui-pr/qa/artifacts/vps/2026-11-12-location-projection-pr.json',['functional','browser'],'simule/capture selon rapport','8JS et rendu lieux','reference de PR historique','projection position PJ/scene/dernier passage','F a repris elements utiles sur main; equivalence integrale de la branche non etablie.')
proof('OPENAI','7b29935da879520a4d596e1152490757d8cbaa89','2026-11-12','/opt/Talevyr-openai/qa/artifacts/vps/2026-11-12-chiasme-cost-queue.json',['telemetry'],'API collecte; pas nouvelle inference en inventaire','smoke schema2 ACK durables','provenance et recettes historiques','file de couts Chiasme, recus et liens prives','Historique non ancetre; pipeline actuel lot14 etendu, aucune equivalence fonctionnelle totale deduite des patchIDs.')
x['qualificationCatalog']=C
# Every location receives a classification, not the assertion "audited folder".
for r in x['locations']:
 path=r['path'];g=r.get('git');pc=r.get('physicalComparison');ref=g.get('head')if g else r.get('claimedReference');records=[]
 if ref:
  candidates=[]
  for p in C:
   d=delta(p['testedReference'],ref)
   if d.get('complete')and not d['applicationFiles']:candidates.append((len(d['recipesOrTests']),p,d))
  for _,p,d in sorted(candidates,key=lambda t:(t[0],t[1]['date']))[:3]:
   physical=r.get('physicalComparison')or(g or{}).get('comparisonToHead',{})
   local=physical.get('applicationChangeCount',0)+physical.get('applicationMissingCount',0)+physical.get('applicationAddedCount',0)
   records.append({'qualification':p['id'],'testedReference':p['testedReference'],'currentReference':ref,'referenceDelta':d,'physicalAppDifferences':local,'status':'contenu exact couvert dans le perimetre annonce'if not local else'couverture partielle','scope':'Application only; ignored data/config/dependencies not covered; distinctions in catalog remain binding'})
 associations={'/opt/Talevyr-regie':'P11','/opt/Talevyr-prompt12':'P12','/opt/Talevyr-beta':'P13','/opt/Talevyr-beta-13-1':'13.1','/opt/Talevyr-lot-j-ops':'JTOOL','/opt/Talevyr-cutover':'P10CTRL'}
 if not records and path in associations and ref:
  p=next(p for p in C if p['id']==associations[path]);d=delta(p['testedReference'],ref)
  records=[{'qualification':p['id'],'testedReference':p['testedReference'],'currentReference':ref,'referenceDelta':d,'status':'preuve historique sans equivalence actuelle complete','scope':'Known report linked to this checkout, but intervening application/tooling differences are explicit; no blanket qualification.'}]
 r['applicableProofs']=records or[{'status':'provenance identifiee sans preuve execution suffisante'if ref and(pc or g)else'non atteste','scope':'No exact qualified content linked in this bounded inventory; no semantic audit inferred.'}]
 if g:
  r['historyClassification']='integre par ascendance'if g['headIsAncestorOfMain']else'historique non ancetre; equivalence fonctionnelle complete non etablie'
  if not g['headIsAncestorOfMain']:
   r['historyNote']={'/opt/Talevyr-lot-a':'Correction acquisition reprise dans J avec helper autorite adapte; ne pas reintegrer automatiquement cette ancienne branche.','/opt/Talevyr-ui-pr':'F reprend le travail utile de la PR2; pas equivalence complete de cet ancien arbre.','/opt/Talevyr-gameplay':'Continuite/lieux/Ollama historiques et processus8001actif; equivalence complete avec main non etablie.','/opt/Talevyr-openai':'Telemetrie Chiasme historique; implementation actuelle prolongee par14, equivalence complete non etablie.'}.get(path,'Travail historique a examiner seulement si besoin cible.')
  r['uniqueContent']='Etat index/modes ou donnees/preuves ignores/non suivis a preserver; code suivi reconstruit depuis depot commun.'
  if g['untrackedCount']or g['ignoredEntriesCount']:r['decision']='donnees ou preuves uniques : preserver'
  elif not g['headIsAncestorOfMain']:r['decision']='travail unique : examiner ou recuperer'
  else:r['decision']='redondance demontree du code suivi : candidat a un archivage ulterieur'
 elif pc:
  exact=not(pc.get('applicationChangeCount',1)or pc.get('applicationMissingCount',1)or pc.get('applicationAddedCount',1))
  r['uniqueContent']='Copie applicative reconstituable depuis reference Git verifiee; donnees sensibles et fichiers hors reference non equivalents par defaut.'if exact else'Copie composite ou differente: code/config/preuves propres a examiner, aucun ancien code absorbe.'
  r['decision']='redondance demontree du code suivi : candidat a un archivage ulterieur'if exact else'travail unique : examiner ou recuperer'
 else:
  r['uniqueContent']='Donnees, environnements, dependances, traces ou outillage: unicite fonctionnelle non etablie; preserver.'
  r['decision']='indetermine : controle complementaire cible'
 active=any((u.get('type')=='systemd'and u.get('active')=='active')or u.get('type')=='process'or(u.get('type')=='docker-mount'and u.get('running'))for u in r['observedUsage'])
 if active:r['decision']='actif : conserver'
 if path.endswith(('b01783d-j20261115','b01783d-j20261115/app','b01783d-j20261115/venv')):r['decision']='repli documente : conserver'
 if path.startswith(('/var/lib/','/var/backups/')):r['decision']='actif : conserver'if active else'donnees ou preuves uniques : preserver'
 if r['decision'].startswith('redondance'):
  r['archiveConditions']={'why':'Physical tracked application equivalent to an available reference, or clean ancestor worktree; not a whole-directory equality claim.','keptReference':'Depot commun /opt/Talevyr/.git et reference '+str(ref),'preserveFirst':'Ignored/untracked data, private config, sqlite/WAL sets, captures, artifacts and dependencies must be separately preserved or proven redundant.','adaptDependencies':'Inspect every observed systemd path (including inactive units), process, Docker mount, deployment/rollback script and report path before moving anything. No action authorized by this inventory.','recoverableBytes':'non etabli'}
 if r['changedDuringInventory']['knownFilesChanged']:r['uncertainty']='Emplacement changeant pendant collecte; aucune conclusion definitive sur unicite ou abandon.'
 else:r['uncertainty']='Pas de changement detecte sur fichiers suivis entre sondes; absence de processus ne prouve pas abandon. Donnees sensibles non comparees.'
# Root meaning overrides warehouse-level generic labels.
for r in x['locations']:
 p=r['path']
 if p=='/opt/Talevyr':r['uniqueContent']='Depot Git commun;1501modifications indexees de mode et7autres (configuration/document/preuves/SQLitejournaux); .venv utilise par processus8001; donnees/logs locaux non compares.'
 if p=='/opt/Talevyr-lot-b':r['uniqueContent']='689non-suivis dont source/artefacts sousqa/runtime,4SQLite; leur equivalent ailleurs non etabli. Ne pas confondre B integre et ces fichiers.'
 if p=='/opt/talevyr-worktrees/world-consequences':r['decision']='actif : conserver';r['uniqueContent']='Chantier courant parent/agents: inventaire et consequences du monde; nouveaux fichiers/modifications attendus.'
 if p in ['/opt/talevyr-beta-releases','/opt/talevyr-releases','/opt/talevyr-recipes','/opt/talevyr-operations','/opt/talevyr-worktrees']:r['nature']=['racine regroupant releases/outillage/recettes/worktrees; voir enfants'];r['applicableProofs']=[{'status':'couverture partielle','scope':'Qualifications liees individuellement aux enfants; aucune qualification globale de la racine.'}]
 if p=='/opt/talevyr-beta-env':r['nature']=['environnement Python commun aux portails/transports/consommateurs beta et recettes']
 if p.startswith('/opt/talevyr-operations/'):r['nature']=['outillage exploitation/QA fige ou copie composite; voir rapprochements script/manifest']
 if p.startswith('/var/backups/'):r['nature']=['sauvegardes privees et manifestes; pas contenu metier exporte']
x['classificationUtc']=datetime.datetime.now(datetime.timezone.utc).isoformat();P.write_text(json.dumps(x,ensure_ascii=False,indent=2));print({'locations':len(x['locations']),'proofs':len(C),'qualifiedAppLocations':sum(any(a['status'].startswith('contenu exact')for a in r['applicableProofs'])for r in x['locations']),'opsRoots':len(ops),'images':len(images)})
