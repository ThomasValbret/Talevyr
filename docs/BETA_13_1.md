# Bêta13.1 — consolidation bornée

Base main auditée et retrouvée `a0c553df5f3e367d2186983683242d9bf8d1e17b`; application publique avant changement6636788. Branche `codex/beta-13-1-consolidation`; candidat applicatif testé `e97c110f73c3dc888f675ca23db589563c4278de`, image `sha256:4d84fd5f150dbf7482ed0b0ba4b6c42f6810a192f5b129883fae3ab024a654cc`. Les commits de preuves suivants ne changent pas l’application. Compte/codes personnels Quentin non utilisés; aucune rotation générale.

## Reproductions et résultats

| Scénario | Avant, observé sur référence | Correction et résultat |
|---|---|---|
| A : coorganisateur/MJ retiré, invitation joueur | rôle organizer réactivé, organisation et audit200 | rôle joueur uniquement, anciens MJ et participations retirés,403 organisation/audit. Un organisateur toujours actif conserve ses droits actuels. |
| A : suspension | ancien booléen indistinct | `suspend` garde les attributions mais bloque tout accès; invitation409 non consommée; `resume` administratif explicite. `revoke` retire aussi participations/MJ; une nouvelle attribution ne les recrée pas. |
| B : administration | sélecteurs active/player et PATCH complet | valeurs réelles, PATCH partiel serveur et client; aucun changement sans modification, suspension conserve manager, changement de niveau laisse pending. |
| C : S→reprise→action→repriseS | la session du checkpoint est jouée; historiqueT0 passe de1 à6 entrées | payload et mémoire de checkpoint immuables; chaque nouvelle reprise crée sa propre session, même `resumeKey` retrouve son reçu; T0 identique après deux reprises, branches jouées conservées. |
| C : joueur arrivé aprèsT0 | ancienne association réutilisable sans preuve temporelle | associations capturées séparément au moment de sauvegarder; absent ou non attesté → attente409, aucun autre acteur attribué. |
| D : moteurA retardé | SQLite BEGIN IMMEDIATE bloque B et les préférences | transactions courtes, intentions persistantes et verrou par partie; B action≈0,017s, navigation≈0,013s, préférences≈0,010s sous retardA. |
| D : action suspendue avant transport puis restauration | pas de finalisation conditionnelle sur branche | droits/session relus et native vérifié au dernier passage;409 sans RPC vers l’ancienne branche. Une restauration concurrente d’un envoi déjà verrouillé reçoit409. |
| E : réponse d’invitationA après ouvertureB | codeA sousB; retours préparation/reprise naviguent versA; pause construit parfois un chemin mixte | contexte immuable compte/espace/partie/cycle; annonce de réussite attribuée àA, sans afficher son code ni remplacerB. Version publique dans le pied anonyme. |
| F : premier redémarrage Docker en échec | `finally` abandonne les reprises suivantes | chaque reprise essayée et observée, erreurs cumulées, queued sans conteneur préservé; arrêt partiel ne produit pas une sauvegarde prétendument cohérente. |
| F : installation déjà publique | exposition possible avant préflight final | maintenance persistante, suspension des producteurs vérifiée, remplacement puis identité attestée avant réouverture; échec explicite, données et lancement conservés. |
| G : exception contenant accès techniques | `str(error)` en DB, certains secrets opaques encore exportés | nettoyage technique avant persistance, type/cause utiles conservés; exports historiques nettoyés aussi. Fiction et mots de passe fictionnels ordinaires restent disponibles dans leur contexte narratif. |

Preuves dans `qa/artifacts/vps/prompt13-1/`. Les mesures D viennent de vrais handlers/SQLite avec transport moteur volontairement retardé. Les preuves UI utilisent Chromium et un transport explicitement simulé; elles ne servent pas de preuve d’autorité. La recette C et le staging emploient les véritables handlers RPG et deux vrais moteurs Docker, sans remplacer règles, sauvegarde, projection ou autorité.

## Mécanisme de reprise et issues perdues

`session_checkpoints` ajoute des payloads immuables empreintés et une mémoire distincte. Les sessions de référence et anciennes branches restent présentes. Chaque reprise copie le checkpoint dans une nouvelle session jouable; un identifiant de reprise réutilisé retrouve cette même session. Aucun choix, biographie ou histoire deT0 n’est reconstruit à partir d’une narration ultérieure.

Anciens slots sans payload immuable : `legacy_available_state_only`. Leur état actuellement disponible est copié et conservé; leur ancienT0, éventuellement déjà modifié, est inconnu. L’interface l’annonce. Les anciens slots sans preuve d’association utilisateur/siège ne sont pas réattribués automatiquement. Un participant absent deT0 reste en attente explicite; cette tranche ne livre pas de nouvel assistant de réassociation.

Les droits et associations courants restent dans control.sqlite, hors fiction. Le lignage des sessions d’une même partie reste une liste de sources pour les mêmes tentatives de coûts : aucune dépense historique dupliquée.

`party_operations` contient intention/source/reçu; `flock` par partie exclut l’I/O concurrente sans immobiliser SQLite ou les autres espaces. Le processus mort libère le verrou mais conserve l’intention incertaine. Commandes natives idempotentes, sauvegarde, reprise et rattachement par identifiant de compte utilisent leur même clé de reçu lors d’une réponse perdue. Les boutons de sauvegarde/reprise gardent l’identifiant tant que l’issue n’est pas confirmée. Une ancienne clé achevée ne publie pas une conséquence comme appartenant à une nouvelle branche.

Un ancien handler sans reçu natif idempotent n’est pas rejoué automatiquement après une issue incertaine. La partie concernée reste fermée aux nouvelles mutations tant que ce doute n’est pas résolu; les autres espaces continuent. Si l’auteur a été révoqué après réception native et avant finalisation, ne pas le réhabiliter pour débloquer la partie. Après revue des preuves, une CLI **root uniquement** peut reconnaître explicitement l’issue inconnue, sans rejouer/annuler, déplacer la branche, restaurer des droits ou modifier les dépenses :

```sh
python -m beta.reconcile --party UUID_PARTIE --source UUID_NATIVE --command IDENTIFIANT_EXACT --evidence REFERENCE_PRIVEE --acknowledge-unknown
```

Ces valeurs sont celles de l’intention concernée, à relever dans les preuves privées : cette commande générique n’est pas présentée comme une opération actuellement nécessaire. Elle refuse moteur encore actif et verrou vivant, conserve `reviewed_uncertain`, et interdit le rejeu ultérieur de cette ancienne clé. Elle ne promet pas une exécution fournisseur exactement une fois ni l’annulation d’un coût incertain.

## Recettes maintenues

```sh
/opt/talevyr-beta-env/bin/python -m pytest -q tests/test_beta_13_1.py tests/test_beta_13_1_transitions.py tests/test_beta_accounts.py tests/test_beta_ops_13_1.py tests/test_beta_reconcile_13_1.py tests/test_regie_error_redaction_13_1.py
/opt/talevyr-beta-env/bin/python -m pytest -q tests/test_prompt11_regie.py tests/test_prompt11_costs.py
/opt/talevyr-beta-env/bin/python qa/beta_snapshot_recipe.py /var/lib/talevyr-beta-13-1/nouvelle-recette-unique
node qa/beta_13_1_ui.cjs --out /var/lib/talevyr-beta-13-1/ui-nouvelle.json
```

59tests ciblés,20régie/coûts,6A/B et4JSF réussis; D réussit ses trois processus sur données isolées. Groupes Python dans des processus séparés, DB_PATH configuré avant import. Le staging réel reprend `qa/beta_13_1_stage.py` avec son propre contrôle/stockage/policy et ne touche aucune campagne publiée. Ressources bornées et image figée; ports moteurs non publiés, réseau none. Aucune dépense fournisseur dans cette passe.

## Publication et limites

La publication vise uniquement la bêta, après sauvegarde fraîche. Le nouveau `deploy/beta/install.py` exige le gate maintenance du candidat et vérifie propriétaire avant engagement. Sur l’ancien13, l’arrêt réel du portail constitue la suspension; le marqueur seul n’est pas présenté comme efficace sur l’ancien code. Préflight de l’instance servante, puis vérification séparée de chaque image/moteur et des ressources web.

En cas d’échec : conserver la maintenance et les données actuelles, corriger/rejouer le candidat qualifié. Ne pas réouvrir une13 writable qui réintroduirait la mutation des slots, et ne pas restaurer automatiquement un ancien contrôle d’accès. Une sauvegarde antérieure ne contient pas les écritures légitimes postérieures. Les versions et configurations antérieures sont conservées; retour sans perte via correction/relancement du code qualifié sur les données actuelles, ou maintenance si le défaut ne permet pas ce retour.

Pas d’ordonnanceur général, pas de tour universel, pas d’élargissement des scénarios fournisseurs. L’incident historique n’est ni confirmé ni infirmé par cette passe. Le financement reste fermé. Le contrat concret suivant est `docs/LOT14_FINANCEMENT_CONTRACT.md`; il inclut la page de régie autorisée des nouvelles parties, avec instant, sources et lignage. Le raccordement de cette page reste à faire : l’API d’audit ne constitue pas une page de consultation livrée.

## Exécution publiée et correctif d’outillage

PR applicative #14 fusionnée normalement : main applicatif `affac899a94ba833bb16fa5cc5ff198ca161b39a`. Bêta effectivement servie sur e97c110, portail PID1350241, deux moteurs RPG sur l’image4d84fd5...; module moteur et ressources vérifiés séparément. Identifiants, biographies et historiques des8+3sessions existantes, droits de comptes et tentatives/réservations de coûts conservés par comparaison avec la sauvegarde fraîche.

Sauvegarde quiescente `/var/backups/talevyr/prompt13/sealed-20261116T224438Z-0e2e2da0`, complète, vérifications d’intégrité et reprise de tous les composants réussies; arrêt/démarrage2,332s. Anciennes copies et données conservées.

Premier préflight de publication refusé : systemd avait rendu la main avant la nouvelle écriture du fichier d’identité. Le contrôle a lu l’ancienPID, a gardé la maintenance et arrêté le candidat **avant toute réouverture**. Même application immuable ensuite démarrée sous maintenance, attente du healthz de la bonne version, préflight strict et identité des deux moteurs vérifiés, puis réouverture le16novembre à22:49:07,232518UTC. Fenêtre d’indisponibilité observée depuis22:46:05,587740UTC :181,645s, distincte des2,332s de sauvegarde. Aucune restauration de données ou repli writable13 n’a été effectué.

L’installateur versionné attend désormais le préflight strict au plus30s, avec tentatives techniques bornées5s et observations transitoires séparées des erreurs finales. Deux échecs transitoires puis succès et un échec persistant sont testés : aucune identité n’est acceptée par défaut. Ce correctif concerne l’outillage, **pas** le SHA applicatif e97c110.61tests ciblés finaux réussis; dont15d’exploitation. La suite n’est pas relancée intégralement pour les seuls rapports.

Outillage corrigé figé : `/opt/talevyr-operations/beta13-1-final/` (SHA dans `.operations-sha`). Pour une future maintenance, utiliser ses `deploy/beta/backup.py` et `deploy/beta/install.py` avec l’interpréteur `/opt/talevyr-beta-env/bin/python`. L’installateur embarqué dans l’archive applicative e97c110 reste conservé pour provenance, mais présente la course de démarrage : ne pas le choisir pour une prochaine bascule.

```sh
sudo /opt/talevyr-beta-env/bin/python /opt/talevyr-operations/beta13-1-final/deploy/beta/backup.py
sudo /opt/talevyr-beta-env/bin/python /opt/talevyr-operations/beta13-1-final/deploy/beta/install.py e97c110f73c3dc888f675ca23db589563c4278de sha256:4d84fd5f150dbf7482ed0b0ba4b6c42f6810a192f5b129883fae3ab024a654cc
```

Ces commandes sont une procédure de maintenance future, pas une nouvelle action demandée maintenant. Toute reprise après échec conserve les écritures présentes. Ni sauvegarde ancienne ni autorisations anciennes ne sont restaurées automatiquement. Pour une panne backend commune, conserver la maintenance et les données; ne pas prétendre que l’ancien13 corrige ce défaut.

Après réouverture : Chromium réel depuis le VPS, DNS public/HTTPS, bureau et390px, connexion, espaces A/B, reprise et quatre vues de coûts fonctionnels sans erreursJS. Aucun parcours authentifié extérieur indépendant revendiqué. Les tests isolés tardifs A/B/E sont distincts de ces consultations publiques. Le staging propre13.1 est arrêté, ses deux conteneurs et volumes sont conservés.

Production historique PID235259 inchangé. Régie historique et site racine conservés. Aucun code ou mot de passe personnel Quentin utilisé; aucune rotation. Financement toujours fermé; zéro appel fournisseur payant ajouté. Dépenses simulées de test explicitement séparées des quinze tentatives historiques.
