"""Render conservative Markdown from the expurgated physical manifest."""
import json,collections,os,re
from pathlib import Path
BASE=Path(__file__).resolve().parents[1];x=json.loads((BASE/'qa/artifacts/vps/inventory-20261117/manifest.json').read_text());REF=x['reference']['main'];rows=x['locations'];by={r['path']:r for r in rows}
for r in rows:
 try:s=Path(r['path']).lstat();r['ownerUid']=s.st_uid;r['ownerGid']=s.st_gid;r['mode']=oct(s.st_mode&0o7777)
 except OSError:r['physicalMetadataUnavailable']=True
roles={
'/opt/Talevyr':'Dépôt commun + checkout ancien + venv et données locales ; sessions Codex observées ; venv utilisé par8001.',
'/opt/Talevyr-gameplay':'Ancien travail continuité/lieux/Ollama ; serveur manuel8001 actif depuis le 11 novembre ; modules chargés non attestés.',
'/opt/Talevyr-openai':'Branche historique télémétrie Chiasme/schema2 ; aucun processus actif identifié.',
'/opt/Talevyr-ui-pr':'Ancienne PR2 lieux ; éléments repris/adaptés parF ; pas équivalence complète démontrée.',
'/opt/Talevyr-release':'Worktree Git historique, malgré son nom «release» ; ni release figée actuelle ni cwd du service actuel.',
'/opt/Talevyr-lot-a':'A acquisition ; branche non ancêtre, correction reprise dansJ avec adaptation autorité.',
'/opt/Talevyr-lot-b':'B frontière RPG ; histoire intégrée, mais689 fichiers non suivis ne le sont pas automatiquement.',
'/opt/Talevyr-lot-j':'Candidat commun A+B ; deux fichiers de recette non suivis (configuration d’autorité etSQLite).',
'/opt/Talevyr-lot-d':'D préparation durable/première action ; HEADfef6c5d, delta applicatif de preuve explicite dans manifeste.',
'/opt/Talevyr-lot-e':'E fiche/vécu/choix ; candidat relu cumulatif6bac.',
'/opt/Talevyr-lot-f':'F trois lieux communs web/console ; histoire intégrée.',
'/opt/Talevyr-lot-j-ops':'Sources et rapports de préparation exploitationJ ; outillage figé distinct dans/opt/talevyr-operations.',
'/opt/Talevyr-cutover':'Sources/rapport de bascule locale10 ; service historique utilise désormais la releasea01.',
'/opt/Talevyr-regie':'Worktree régie11 ; unitéprompt11 inactive mais la référence de lancement subsiste.',
'/opt/Talevyr-prompt12':'Worktree12 cadre/HTTPS ; recette publique sert une copie figée6463, pas ce worktree.',
'/opt/Talevyr-beta':'Worktree portail13 ; configuration privée de recette non suivie à préserver.',
'/opt/Talevyr-beta-13-1':'Consolidation13.1 et rapport ; bêta actuelle ne sert plus ce checkout.',
'/opt/Talevyr-lot14':'Financement/régie14 ; propres preuves, histoire intégrée.',
'/opt/Talevyr-lot15':'Indices/connaissances/mouvement15 ; propres preuves, histoire intégrée.',
'/opt/Talevyr-lot16':'Réception durable16 ; propres preuves, histoire intégrée.',
'/opt/Talevyr-lot17':'Scénario/continuité17 ; HEAD89c63f5, mêmes fichiers applicatifs que3b1 qualifié.',
'/opt/talevyr-beta-env':'Python 3.14.4 partagé par portails/transports/consommateurs bêta et recettes ;31 distributions observées.',
'/opt/talevyr-beta-releases':'27 copies sans Git en sous-dossiers, comparées réellement aux blobs Git ;3b1 sert bêta/recette17,3bd sert recettes14.',
'/opt/talevyr-releases':'Trois releases serveur(app+source.tar+manifest+venv final), dépôt de22 wheels ;a01 actif, b017 repli documenté.',
'/opt/talevyr-operations':'Neuf ensembles d’outillage/QA, certains avec manifestes ; copie13.1 composite et wrappers de simulations distincts.',
'/opt/talevyr-recipes':'Deux copies sans Git12 :6463 active,ba6 antérieure sans usage actif identifié.',
'/opt/talevyr-worktrees':'Nouvelle racine de regroupement ; un seul worktree créé, sans déplacer les précédents.',
'/opt/talevyr-worktrees/world-consequences':'Chantier courant : ce relevé puis conséquences du monde ; modifications concurrentes attendues et préservées.',
'/tmp/talevyr-mission':'Worktree externe découvert par Git ; HEAD détaché0434,41preuves/logs suivis modifiés, données ignorées. /tmp ne vaut pas dispensable.',
'/var/lib/talevyr-lot14':'Données/preuves des deux recettes14 encore actives + ancienne copie de code. Son manifest annoncebc8 mais11 fichiers applicatifs diffèrent : provenance complète NON attestée.',
'/var/lib/talevyr-lot17':'Données17,32tentatives réelles,2réservations inconnues, captures/exports privés ; portail/consumer/Docker actifs, transport arrêté. Aucun G2 réessayé.',
'/var/lib/talevyr-j-20261115':'Plans et données privées préparation/basculeJ ; découverts par runbook, conservés sans exporter les secrets.',
'/var/lib/talevyr-beta-spaces':'Volumes persistants des deux moteurs bêta courants ; ne pas comparer SQLite principal seul.',
'/var/lib/talevyr-beta':'Identités/comptes/droits/finances/transport bêta actuels ; contenu privé non exporté.',
'/var/lib/talevyr':'Données production historiquea01/production-v2 ; configuration et sauvegardes associées.',
'/var/lib/talevyr-prompt11':'Recette11 et copie12-review publique actuelle ; traces/coûts/exports historiques à préserver.',
'/var/backups/talevyr':'Jeux privés de préparation, bascule et bêta ; sous-lignes recouvrent cette taille, jamais à sommer.',
'/var/lib/talevyr-beta-restore-check':'Restaurations de contrôle de sauvegardes ; données sensibles, aucune équivalence logique globale établie.',
'/etc/talevyr':'Configuration privée de lancement historique ; contenu non exporté.',
'/etc/talevyr-beta':'Configuration d’image approuvée et lancement bêta ; contenu privé non exporté.',
}

def size(r):
 s=r['size'];return f"{s.get('logicalBytes',0)/2**20:.2f}/{s.get('allocatedBytes',0)/2**20:.2f}MiB"
def esc(s):return str(s).replace('|','/').replace('\n',' ')
def version(r):
 g=r.get('git');c=r.get('physicalComparison')
 if g:return g.get('head','?')[:10]+(' ; contenuHEAD'+('différent'if g.get('comparisonToHead',{}).get('applicationChangeCount')else'identique')+' ; '+g['branch'])
 if c:
  if not c.get('objectAvailable'):return 'Référence '+str(c.get('reference'))+' absente'
  return str(c['reference'])[:10]+f" :Δapp{c['applicationChangeCount']},−{c['applicationMissingCount']},+{c['applicationAddedCount']} ; {c['sensitiveNotHashed']}sens.noncomparés"
 if r['path'].endswith('/venv')or r['path']=='/opt/talevyr-beta-env':return 'Python 3.14.4 (métadonnées), pas déduction de modules chargés'
 return 'Mixte/voir enfants ou non attestée'
def local(r):
 g=r.get('git');c=r.get('physicalComparison')
 if g:return f"index {g['stagedCount']} (modes seuls {g.get('stagedModeOnlyCount',0)}) ; suivis modifiés {g['trackedUncommittedCount']} ; non suivis {g['untrackedCount']} ; entrées ignorées {g['ignoredEntriesCount']}"
 if c:return f"{c['differentTrackedNonSensitive']}fichiersdiff.,{c['missingTrackedNonSensitive']}absents ; horsréf.{c['newUntrackedCount']} ; configs/données réservées"
 return 'Métadonnées seulement ; fichiers sensibles non comparés'
def proof(r):
 return '; '.join(('EX['+p['qualification']+']'if p['status'].startswith('contenu exact')else'HIST['+p.get('qualification','?')+']'if p['status'].startswith('preuve historique')else'PARTIEL'if p['status']=='couverture partielle'else'PROV'if p['status'].startswith('provenance')else'NA')for p in r['applicableProofs'])
def usage(r):
 active=[u for u in r['observedUsage']if(u.get('type')=='systemd'and u.get('active')=='active')or u.get('type')=='process'or(u.get('type')=='docker-mount'and u.get('running'))]
 if active:return '; '.join((u.get('name')or u.get('unit')or u.get('container')or'process')+('PID'+str(u['pid'])if u.get('pid')else'')for u in active[:3])+(' ; autresvoirmanifeste'if len(active)>3 else'')
 return 'Références inactives seulement'if r['observedUsage']else'Aucun usage actif identifié'
def table(rs):
 a=['| Chemin | Nature | Volume logique/alloué | Version vérifiée | État local | Usage actuel | Contenu unique | Preuves applicables | Décision proposée | Incertitudes |','|---|---|---|---|---|---|---|---|---|---|']
 for r in rs:
  unique=r['uniqueContent'];uncertainty=r['uncertainty']
  if r['path']=='/opt/Talevyr':uncertainty='HEADmain local ancien ; source diffère dumain 89. Données/WAL non comparés. Modes≠correctifs source.'
  if r['path'].startswith('/opt/talevyr-beta-releases/'):uncertainty='Copies sensibles/horsréf. non équivalentes par défaut ; dépendances de lancement voirunités.'
  a.append('| '+' | '.join(esc(v)for v in [r['path'],'; '.join(r['nature']),size(r),version(r),local(r),roles.get(r['path'],usage(r)),unique,proof(r),r['decision'],uncertainty])+' |')
 return '\n'.join(a)

parts=[]
parts.append(f'''# Cartographie physique conservatoire du VPS Talevyr

Relevé initial : **{x['initialPhysicalSnapshot']['utc']}** ; collecte détaillée : **{x['startedUtc']}→{x['finishedUtc']}**, classification **{x['classificationUtc']}**. Toutes les heures sont UTC. Racine physique `/opt` parcourue avec `scandir/lstat` **avant** l’énumération Git. **26 entrées initiales**, toutes des dossiers, aucun lien/aucune archive Talevyr directement à cette racine ; puis **27 entrées** après création autorisée de `/opt/talevyr-worktrees/`. Un seul nouveau worktree : `/opt/talevyr-worktrees/world-consequences`, base 89c63f5, aucun clone massif ni déplacement des anciens dossiers.

**{len(rows)} emplacements décrits**, dont 23 racines Git (22 sous/opt et 1 sous/tmp),27 copies bêta sans Git,3 apps / 3 venvs de releases serveur,9 ensembles d’outillage,2 copies de recette12 et racines persistantes/configurations/sauvegardes découvertes. Les parent/enfant se recouvrent : ce nombre n’est ni un nombre de dépôts autonomes ni une somme de stockage.

Référence de comparaison : `origin/main` **{REF}**, récupérée une fois par l’intégrateur le 17 novembre avant le nouveau worktree. Le collecteur ne fait aucun fetch. Les objets manquants sont signalés, jamais remplacés silencieusement. Les emplacements historiques ne sont pas changés de branche ni mis à jour.

**Aucun nettoyage, déplacement, arrêt, redémarrage, lancement d’ancienne application, migration, réactivation fournisseur, import applicatif ou injection de code dans un processus dans ce volet.** Les seules écritures sont les scripts/documents/manifestes de cet inventaire et des métadonnées privées de relevé. Aucun secret, contenu de base d’authentification, session, capacité ou empreinte individuelle de secret n’est exporté. Budget fournisseur 0 USD ; G2 n’est ni relancée ni contournée.

## Résultat utile immédiatement

- `/opt/Talevyr` n’est pas le code actuellement servi par la bêta. Son `.git` est le dépôt commun ; HEAD local 1c39a10c est ancien. Ses **1508 changements indexés comprennent 1501 changements de mode seulement** et 7 autres (configuration/documentation/journaux/runtime). Le contenu de `branch_demo/engine.py` est identique au blob de son HEAD : ne pas appeler ces 1508 entrées un ensemble de correctifs source. Rien n’a été réinitialisé.
- Les autres dossiers `/opt/Talevyr-*` sont des **worktrees réellement rattachés** à ce dépôt commun, pas des clones autonomes supposés. Tous leurs HEAD/branches/index/états physiques sont établis individuellement. L’ancien nom `/opt/Talevyr-release` désigne lui aussi un worktree.
- Les releases sous `/opt/talevyr-beta-releases/<SHA>` sont des **copies sans Git**, comparées fichier par fichier aux blobs disponibles, sans faire confiance au nom ni à `.release-sha` seul. Le contenu applicatif des 27 copies correspond à la référence hors fichiers sensibles non comparés ; leurs données/configurations/caches horsGit ne deviennent pas équivalents pour autant.
- Des recettes restent actives :14(quatre services portail/transport,3moteurs,TLSlocal),17(portail/consommateur/Caddy,1moteur ; transport arrêté),12publique. Un **ancien serveur manuel8001** tourne depuis le 11 novembre dans `/opt/Talevyr-gameplay` avec `/opt/Talevyr/.venv`. Ne supprimer ni cet environnement ni ce worktree ; modules chargés de ce processus **non attestés**.
- `/var/lib/talevyr-lot14` contient aussi une ancienne copie de code : le manifeste y annoncebc8, mais **11 fichiers applicatifs diffèrent physiquement**. La présence de ce manifeste ne qualifie pas cette copie. Les conteneurs14 utilisent l’image58efd/source 3bd distincte.
- Des fichiers non suivis portent de vraies données de recette :689dansB, configurations d’autorité privées dans régie/bêta/prompt12, deuxfichiers dansJ,41 logs/preuves modifiés dans le worktree/tmp. Leur unicité/équivalence complète n’est pas établie ; préserver.

## Topologie active observée

```mermaid
flowchart LR
  G["/opt/Talevyr/.git commun"] --> W["23worktrees dont le nouveau regroupé"]
  B["Bêta portail+transport+consommateur"] --> R["/opt/talevyr-beta-releases/3b1c553…"]
  B --> E["/opt/talevyr-beta-env"]
  B --> D["/var/lib/talevyr-beta + beta-spaces"]
  H["Historique talevyr.service"] --> A["/opt/talevyr-releases/a01c4d9…/app + venv"]
  H --> HD["/var/lib/talevyr/production-v2"]
  P["Recette12 publique"] --> P12["/opt/talevyr-recipes/6463ad8-prompt12"]
  P --> A
  OLD["Serveur manuel127.0.0.1:8001"] --> GP["/opt/Talevyr-gameplay"]
  OLD --> VE["/opt/Talevyr/.venv"]
  T14["Recettes14 encore actives"] --> R14["release3bd1909 + /var/lib/talevyr-lot14"]
  T17["Recette17 consultable"] --> R
  T17 --> D17["/var/lib/talevyr-lot17"]
```

L’interpréteur, le cwd, une variableSHA et le HEAD sur disque sont des indices distincts. Les attestations de démarrage ne prouvent que leurs modules explicitement nommés ; aucune reconstitution de modules vivants par un nouvel import.

| Usage | Processus/écoute observés | Origine attestée | Données et dépendances |
|---|---|---|---|
| Bêta actuelle | portail 2909593,transport 2909410,consommateur 2909595 ;127.0.0.1:18130 ;2Docker | PID des3services et empreintes11/5/5modules,3b1c553 ; moteurs namespace PID 1 reliés aux hostPID Docker et engine.py dans leur rootfs | release3b1, venvbêta, `/var/lib/talevyr-beta`, volumesbeta-spaces ; Dockerrootfslectureseule/réseaunone, socketsprivés |
| Production historique | PID 235259,127.0.0.1:8000 | identitéPID 235259,a01c4d9,8 module_origins et empreintes concordantes | app+venv a01,production-v2 ; dépendances finales identifiées |
| Recette12 publique | PID628222,127.0.0.1:18032 | **Modules vivants non attestés** ; cwd/copie 6463exacte etvariableSHA concordent seulement comme indices | copie 6463,venva01,`/var/lib/talevyr-prompt11/prompt12-review` |
| Recettes14 | portails1575850/1575852 sur18134/18135,transports1579776/1575387,TLS1515272,3Docker | attestations desportails/transports3bd1909 et moteurs / image 58efd ; contextesstage/réeldistincts | `/var/lib/talevyr-lot14/stage` et`real`, beta-env ; ne pas confondre avec copie de code à la racinevarlib |
| Recette17 | portail 2859416,consommateur 2859417,Caddy 2645985 ;18138/18438 ;Docker 2859393 | attestations portail/consumer et moteur3b1 ; ancien fichier d’identité transport 2859327 **n’est pas un transport vivant** | `/var/lib/talevyr-lot17/stage` ; provider17inactif, captures/coûts réservés conservés |
| Ancien serveur manuel | PID1269655,main:app,127.0.0.1:8001,depuis11nov17:46:52UTC | **non attestée** ; ne pas inférer795ae21depuis le cwd | cwdgameplay,Pythonmain/.venv ; données effectives visibles seulement quandfd/configtraces les attestent |
| Développement courant | sessionsbash/node/Codex sous/opt/Talevyr et nouveau worktree | code en modification : qualification à rattacher au candidat final du voletB | aucun verrou supprimé ; aucune absence dePID ne signifie abandon |

Les32 unités Talevyr,leurs fragments/surcharges, interpréteurs et chemins utiles sont dans le manifeste expurgé. Les unités de namespace/basculeJ,13.1,15,16etprompt11 sont inactives ; leurs références disque subsistent. Le timer contrôleur bêta reste actif. Le collecteur n’a rien démarré ni arrêté.
''')
parts.append('## Tableau principal : toutes les entrées physiques directement sous/opt\n\nVolumes enMiB : **logique/alloué** ; mode/métadonnées et détails du calcul dans le manifeste. Les nombres ignorés sont des entrées Git(parfois un dossier entier), pas un nombre de fichiers récursif.\n\n'+table([r for r in rows if r['path']in x['topLevelPaths']]))
parts.append('''
## Lecture des preuves

`EX[id]` = contenu applicatif exact lié à la preuve, **uniquement dans son périmètre annoncé** ; ce n’est pas «dossier audité». `HIST[id]` = preuve historique avec différences applicatives/outillage encore présentes, équivalence complète non établie. `PARTIEL` = couverture d’enfants ou sous-ensemble. `PROV` = provenance identifiée sans preuve d’exécution suffisante reliée ici. `NA` = non attesté. Les champs sensibles, données ignorées, configurations et dépendances propres ne sont jamais inclus automatiquement dansEX.

Une qualification fonctionnelle, un contrôle navigateur, une répétition d’exploitation et un contrôle ciblé d’autorité sont quatre choses distinctes. **Aucun audit de sécurité exhaustif n’est revendiqué.** Les anciennes preuves ne sont pas relancées pour construire ce document.

| ID | Version/arbre testé disponible | Date | Nature et fournisseur | Recette/surfaces | Origine des modules | Limites |
|---|---|---|---|---|---|---|
''')
for p in x['qualificationCatalog']:
 parts.append('| '+' | '.join(esc(v)for v in [p['id'],p['testedReference'],p['date'],','.join(p['qualificationKinds'])+' ; '+p['supplier'],p['recipeOrSuite']+' ; '+p['surfaces'],p['moduleOriginEvidence'],p['limits']+' Source:'+p['evidence']])+' |')
parts.append('''
Les différences de références sont établies dans `applicableProofs.referenceDelta` par comparaison d’objets locaux, puis confrontées à la comparaison physique. Documentation seule, test/recette modifié et code applicatif sont comptés séparément. Pour les anciensworktrees régie11/prompt12/bêta13/13.1, les preuves sont reliées mais des écarts de code/outillage subsistent : pas de qualification globale déduite d’un rapport présent dans le dossier.

## Ascendance, équivalence et contenu unique

La référence main 89c63f5 contient par ascendance19des23HEADobservés (le nombre exact est dans le manifeste). Le chantier courant peut également dépasser cette référence de base. Les quatre exceptions historiques sont `/opt/Talevyr-lot-a`, `Talevyr-ui-pr`, `Talevyr-gameplay` et `Talevyr-openai`. A a été reprise dansJ avec adaptation du helper d’autorité ; F a repris les éléments utiles dePR2. La télémétrie actuelle prolonge l’ancienne brancheOpenAI. Cela **ne démontre pas une équivalence complète de ces anciens arbres** et ne demande aucun cherry-pick automatique. Les marques `--cherry-mark` sont conservées comme indices seulement.

- Le dépôt commun et les objets historiques sont stockés une seule fois dans`/opt/Talevyr/.git`. Chaque worktree garde son index/HEADet ses propres fichiers physiques. Un HEADancêtre ne couvre pas un fichier non suivi ni une modification locale.
- `/opt/Talevyr-lot-b` : sources/rapports/captures et4 SQLite sousqa/runtime parmi689non-suivis ; pas d’équivalence complète établie. Les configurations d’autorité privées non suivies des worktrees régie/bêta/prompt12etJ sont classées sans lire/empreinter leur contenu.
- `/tmp/talevyr-mission` :41preuves/logs suivis modifiés et1 log non suivi ; code applicatif conforme à0434, mais ces preuves actuelles ne sont pas couvertes par le simple HEAD. `/tmp` n’est pas un motif de suppression.
- Les trois copiesbaseline sousvarlib(15,16,17) ont leur code réellement comparé àf638249,8d5dcb7,f9a8f2c ; ce sont des replays historiques, pas des services qualifiés actuels.
- `/opt/talevyr-operations/beta13-1-final` n’est pas une copie exacte d’e97 : son installateur diffère. Son blob correspond à des versions Git identifiées dans`mixedToolingInstaller`; le reste est comparé séparément. **Ne pas réutiliser l’installateur ancien d’e97pour publier la bêtaactuelle.**
- Les wrappersQA15/16et17sousoperations ont un rôle de simulation/diagnostic et des provenances partielles ; ils ne doivent pas être absorbés dans l’application par leur seule présence. Les deux wrappers17ne justifient aucune réémissionG2.

## Stockage : mesures et doubles comptes
''')
parts.append(f"/opt dans ce périmètre : **{x['storage']['uniqueOptLogicalBytes']:,}octets logiques** et **{x['storage']['uniqueOptAllocatedBytes']:,}octets alloués** après déduplication globale `(device,inode)` ; méthode`lstat`, sans suivrelesliens. {x['storage']['hardlinkedInodesAcrossListedPaths']}inode de fichier à plusieurs chemins détecté parmi les racines /opt observées. Les parents/enfants des tableaux ne se somment pas. Les liens comptent leur propre entrée, jamais leur cible une seconde fois.\n")
parts.append('''
L’allocation est`st_blocks×512`, pas une promesse d’espace récupérable. Les fichiers clairsemés et l’arrondi aux blocs expliquent une partie des écarts ; les extents partagés/reflinks ne sont pas mesurés indépendamment. Le stockage communGit est déjà inclus unefois. Les archives peuvent contenir la seule version d’une preuve ou de données sensibles : aucun tri n’est effectué ici.

Les volumes persistants et jeux de sauvegarde sont décrits par métadonnées seulement. **Aucune égalité de bases actives n’est déduite du seul fichierSQLiteprincipal** ; WAL/SHM et l’activité font partie du jeu. Le relevé ne parcourt pas le métier de toutes les bases et ne publie aucune base d’authentification.
''')
st=x['storage']['dockerLayerReferences'];parts.append(f"Docker : **{st['imageCount']}images Talevyr identifiées**,{st['uniqueLayerIds']}identifiants de couches distincts dont{st['layerIdsSharedByAtLeastTwoTalevyrImages']}partagés entre plusieurs images. {sum(c['running']for c in x['containers'])}conteneurs actifs/{len(x['containers'])}observés. Les tailles apparentes d’images ne sont **jamais additionnées** auxdossiers ni présentées comme récupérables ; des couches sont aussi communes à d’autres applications. Le résuméDocker global est une mesure distincte, pas une autorisation de nettoyage.\n")
parts.append('''
## Sous-emplacements et emplacements externes découverts

Toutes les lignes ci-dessous proviennent des liens/métadonnéesGit, services/processus, montagesDocker ou procédures. Les chemins `/etc/talevyr*` sont des configurations, `/var/lib/*` des données/stages/preuves ou copies détectées, `/var/backups/talevyr` des sauvegardes. `/etc/caddy/Caddyfile` n’est exposé que par ses routes Talevyr sélectionnées, jamais son contenu brut. Les sous-lignes de sauvegarde recouvrent la taille de leurparent.

'''+table([r for r in rows if r['path']not in x['topLevelPaths']]))
parts.append('''
## Archivage éventuel : décisions préparées, aucune opération effectuée

Une décision «redondance démontrée du code suivi:candidatàunarchivageultérieur» signifie seulement que les fichiers applicatifs comparés sont reconstructibles depuis la référence Gitconservée, ou que le worktree propre correspond à un ancêtre conservé. **Elle ne signifie ni dossier supprimable ni taille récupérable.** Pour chaque candidat, `archiveConditions` indique la référence conservée et les préalables :

1. préserver séparément les données/configurations privées, WAL/SHM cohérents, fichiers ignorés/non suivis, preuves/captures/exports et dépendances ;
2. vérifier unités mêmeinactives, processus, montages, scripts de publication/repli/restauration et chemins de rapports avant tout déplacement ;
3. garder le dépôt commun et les objets référencés ; aucune suppression de worktree/objets/verrou, aucun stash/reset/prune/gc ;
4. prévoir un archivage autorisé distinct. Les releasesa01etb017et leursvenvs absolus restent respectivement actives/repli documenté ; aucun regroupement physique tenté.

Aucun candidat n’a été nettoyé ni déplacé. La présence d’un commitfusionné ou d’un rapport n’a jamais été utilisée comme critère suffisant.

## Inconnues bornées et suivi

- Origine exacte des modules vivants du serveur manuel8001et de la recette12 : **non attestée**. Les chemins, profils déclarés, disques et processus sont connus ; aucune injection/redémarrage n’a été utilisé pour lever cette limite.
- Équivalence complète des quatre branches historiques non ancêtres : non établie. Les reprises connues A/FetChiasme sont décrites ; pas de fusion automatique.
- Le code mélangé sousvarliblot14et certains wrappersQA ont une provenance partielle. Ils ne remplacent pas les artefacts qualifiés.
- Fichiers sensibles/données ignorées et ensembles de bases liés : équivalence logique non établie. Leur conservation est obligatoire.
- Le nouveau worktree change pendant la mission par construction ; les conclusions sur ses ajouts/volumes sont datées. Les autres absences de changement détecté ne prouvent pas abandon. Les accès enroot ont permis le relevé ; aucun emplacement inaccessible n’a été rencontré dans cettecollecte, les erreurs restent listées si elles surviennent.
- Ce document clôt l’inventaire conservatoire, pas un audit sémantique de toutes les anciennes versions. LevoletBdispose d’une base 89c63f5vérifiée dans le groupeworktrees ; son candidat final et sa publication se qualifient séparément. G2demeure refusée/nonacquise,0 USDd’inférence supplémentaire.

Reproduire le relevé passif : `python3 qa/vps_physical_inventory.py` puis `python3 qa/vps_inventory_report.py` puis `python3 qa/vps_inventory_markdown.py`. Sorties expurgées sous`qa/artifacts/vps/inventory-20261117/`; listes privées de cheminsGit et instantané initial sous`/var/lib/talevyr-inventory-20261117/`(rootseulement). Une nouvelle observation doit conserver l’ancienne et nommer seschangements ; pas defetchglobal des clones ni d’importd’anciennesapplications.
''')
# Immutable targeted additions preserve the initial observation rather than replacing it.
for dp in sorted((BASE/'qa/artifacts/vps/inventory-20261117').glob('delta-*.json')):
 d=json.loads(dp.read_text());parts.append('## Additif ciblé '+d['phase']+' — '+d['utc']+'\n\nLe relevé initial ci-dessus est conservé. Ces créations/démarrages/remplacements relèvent du **volet B autorisé**, pas de commandes de modification de l’inventaire. Aucun nouvel emplacement Talevyr directement à la racine de /opt : '+str(d['newTopLevelEntries'])+'. Périmètre complémentaire : nouvelles releases imbriquées et données/recette world ; les volumes ne se somment pas aux parents. Métadonnées : `qa/artifacts/vps/inventory-20261117/'+dp.name+'`.\n')
 parts.append('| Chemin | Nature | Volume logique/alloué | Version vérifiée | État local | Usage actuel | Contenu unique | Preuves applicables | Décision proposée | Incertitudes |\n|---|---|---|---|---|---|---|---|---|---|')
 for r in d['newLocations']:
  pc=r.get('physicalComparison');v=(pc.get('reference','?')+' ; '+str(len(pc.get('applicationDifferences',[])))+' différences app, '+(str(len(pc['applicationAdded']))if'applicationAdded'in pc else'non capturé')+' ajouts app')if pc else 'Données/configuration privées non comparées'
  refs=[u for u in d['units'] if str(u.get('WorkingDirectory','')).startswith(r['path']+'/')or u.get('WorkingDirectory')==r['path']]
  active=[u['unit']+' (PID '+str(u.get('MainPID'))+')'for u in refs if u.get('ActiveState')=='active']
  inactive=[u['unit']for u in refs if u.get('ActiveState')!='active']
  use=('Actifs : '+'; '.join(active))if active else('Docker world + données stage'if r['path'].startswith('/var/lib/')else'Aucun processus vivant identifié à cet instant')
  if inactive:use+=' ; dépendances configurées INACTIVES : '+'; '.join(inactive)
  unique='Source intermédiaire/finale ou données de recette à préserver'
  evidence='Provenance physique et identités seulement ; qualification produit distincte'
  if r['path'].endswith('8252c14fc2602f2cdfad89ab8e7ab624c90b88a1')and d.get('productPublicationProof'):
   evidence='Final825 seulement : équivalence applicative et publication attestées dans qa/artifacts/vps/world-consequences/publication.json ; pas qualification des intermédiaires'
  if r['path'].startswith('/var/backups/'):
   use=r['usage'];unique='Jeu privé de sauvegarde bêta ; sous-ensemble du parent déjà inventorié'
   evidence='Preuve opérationnelle de sauvegarde et backup-verification.json ; aucune lecture métier par l’inventaire'
  parts.append('| '+' | '.join(esc(val)for val in [r['path'],r['nature'],size(r),v,'Hors Git ; source comparée si objet disponible',use,unique,evidence,r['decision'],r['uncertainty']])+' |')
 served=[i for i in d['identities']if i['unit']=='talevyr-beta.service'];parts.append('\nBêta observée lors de cet additif : '+str(served[0].get('sha')if served else 'non attestée')+' ; PID '+str(served[0].get('pid')if served else '?')+'. **'+str(len(d['newRecipeContainers']))+' Docker world**, réseau/rootfs et montages sélectionnés dans la preuve. Les anciennes qualifications restent liées à leurs captures ; une identité saine n’est pas une preuve des deux chaînes causales. Références temporelles distinctes : état initial, staging en cours et publication finale. Aucun nouvel appel fournisseur par l’inventaire.\n')
published=sorted((BASE/'qa/artifacts/vps/inventory-20261117').glob('delta-published-*.json'))
if published:
 d=json.loads(published[-1].read_text());allpaths={r['path']for r in rows};extra={r['path']for r in d['newLocations']};backups={p for p in extra if p.startswith('/var/backups/')};maincount=len(allpaths|(extra-backups));detailed=len(allpaths|extra);copies=sum(Path(p).parent==Path('/opt/talevyr-beta-releases')for p in allpaths|extra)
 title='# Cartographie physique conservatoire du VPS Talevyr\n'
 summary='\n**Bilan final après publication** ('+d['utc']+') : **'+str(maincount)+' emplacements inventoriés hors nouveau sous-jeu de sauvegarde**, **'+str(detailed)+' chemins détaillés en incluant ce sous-jeu**, **'+str(len(d['topLevelNow']))+' entrées directement dans /opt**, **'+str(copies)+' copies bêta**. Les97emplacements initiaux et leurs observations restent datés et conservés ci-dessous. La bêta finale sert8252c14 ; main applicatif15f3d92 (équivalence attestée par la preuve produit), tandis que89c63f5reste la référence historique du premier relevé. Aucune nouvelle racine de lot ajoutée directement dans/opt.\n'
 parts[0]=parts[0].replace(title,title+summary,1)
 parts.append('## Précision sur le jeu de sauvegarde final\n\nLe relevé metadata à15:32constate34fichiers présents (manifest compris), alors que le manifest de création et la preuve d’exploitation listent37entrées. Les quatre entrées absentes sont les deuxWAL annoncés de0octet et deuxSHM de32768octets des copies de moteurs ; le manifest lui-même est hors de sa propre liste. Une inspection SQLite en lecture seule a ensuite recréé ces annexes (38fichiers observés), sans perte d’un fichier principal. La vérification ciblée du mainteneur confirme sixbases scellées et sixcopies restaurées intègres, toutes leurs lignes égales et les fichiers principaux conformes. Source : `qa/artifacts/vps/world-consequences/backup-verification.json`. Ce décompte physique transitoire ne démontre pas une perte de données ni une corruption ; l’inventaire ne réécrit pas la sauvegarde. Aucun nouveau stop ou rétablissement n’a été exécuté par cet inventaire.\n')
# Correct count rather than embedding assumptions in a report.
ancestor=sum((r.get('git')or{}).get('headIsAncestorOfMain',False)for r in rows);parts=[s.replace('ascendance19des23HEAD',f'ascendance{ancestor}des23HEAD')for s in parts]
rendered='\n\n'.join(parts);rendered=re.sub(r'(?m)(\|[^\n]*\|)\n(?:[ \t]*\n)+(?=\|)',r'\1\n',rendered)
(BASE/'docs/coordination/VPS_INVENTORY.md').write_text(rendered);(OUT:=(BASE/'qa/artifacts/vps/inventory-20261117/manifest.json')).write_text(json.dumps(x,ensure_ascii=False,indent=2));print({'document':str(BASE/'docs/coordination/VPS_INVENTORY.md'),'rows':len(rows),'topLevel':len(x['topLevelPaths']),'ancestors':ancestor})
