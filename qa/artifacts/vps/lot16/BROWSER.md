# Lot16 — observations navigateur réellement effectuées

Application figée **216a7ac37bc1b0a4876371e2b7359cb4bd37d6bb**, UI identique au commit9fbe9ca. Chromium exécuté sur le VPS vers l’instance isolée `https://localhost:18437`, certificat interne de test explicitement accepté. Aucune observation authentifiée extérieure n’est revendiquée. Alice et Bob sont deux comptes et deux contextes de navigateur distincts, pilotés par Codex, pas deux humains indépendants.

La recette utilise les véritables pages, cookies, autorités, admissions, consommateur, règles, stockage et moteur Docker. Aucun intercept de requête navigateur et aucun remplacement du moteur. Seul `send_once` du fournisseur simulé est suspendu par une barrière contrôlée. Les configurations, cookies et sorties complètes restent protégés sur le VPS sous `/var/lib/talevyr-lot16/stage/control`; aucune identité personnelle ni clé réelle utilisée.

## Parcours principal (`browser-main.json`)

| Contribution | Accusé durable mesuré | Attente / résultat observé |
|---|---:|---|
| Alice, parole en scène |201 /159ms|Traitement réellement suspendu chez le fournisseur simulé; résultat3553ms après réception.|
| Bob, parole en scène |201 /56ms|Reçu avant libération d’Alice, même révision de dépôt9; résultat3079ms après réception, identifiant natif conservé.|
| Bob, question privée libre |201 /59ms|Reçue pendant le blocage, réponse native privée après3343ms. Aucun contenu ni marqueur privé dans la projection d’Alice; détail de reçu interdit404 à Alice.|
| Bob, contribution annulée |201 /76ms|Bouton d’annulation utilisé avant dispatch; état annulé après142ms, conservé ensuite.|

Les délais sont ceux de cette recette, pas des seuils produit. Recevoir n’a pas été présenté comme résoudre. Navigation du portail disponible pendant le blocage. Bob recharge réellement sa page **avant** libération d’Alice : le panneau de reçus est visible alors que la section de scène native est encore masquée/en chargement (`nativeSceneHiddenWhileReceiptVisible=true`). Le panel suit le contrôle d’accès du compte et n’attend pas le RPC de résolution.

L’UI a été observée aux largeurs1280 et390, sans débordement horizontal ni erreur JavaScript. Les captures sélectionnées montrent attente, réponse privée et reconnexion. L’audience est annoncée avant envoi : parole/intention non confidentielle via la scène, ou question sur le savoir du personnage. Une question privée ne devient jamais une action secrète ou une parole publique de secours. Les contrôles de dés et de partage gardent leur parcours natif.

La question libre contenant « annotation privée16 » et un marqueur de recette retourne honnêtement le message natif « ne permettent pas de répondre ». **Elle ne démontre pas la pertinence de la recherche libre ni une restitution deV2.** Le booléen `bobPrivateAnswerUsesKnownVersion=false` est conservé. Le chemin natif par sujet explicite démontre séparémentV2 dans la recette API de l’intégrateur, puis son partage local autorisé. Aucune réponse n’a été forcée pour masquer cette limite.

## Après véritable redémarrage (`browser-after-restart.json`)

Le compagnon de recette a redémarré portail, consommateur et moteur Docker, avec changement de PID/heure de démarrage et conservation des données. Deux nouveaux contextes Chromium réutilisent leurs sessions synthétiques sauvegardées : les quatre textes, identités natives et états traitée/traitée/traitée/annulée sont retrouvés. Bureau et mobile contrôlés. Aucun POST ni dispatch par cette phase (`postPaths=[]`). Les cookies restent dans des fichiers privés600, hors Git.

## Défauts corrigés et limites de harnais

- Défaut UI réel corrigé avant qualification : placer les reçus dans `#table-play-section.hidden` aurait caché le suivi pendant le chargement d’une projection occupée. Le panneau est maintenant hors de cette section, avec liste bornée en hauteur. Régression DOM et rechargement réel sous barrière le couvrent.
- Les résultats d’une ancienne branche portent leur contexte, y compris lorsque la page cliente est elle-même ancienne : aucun bouton ni rafraîchissement automatique ne les présente comme un résultat de la branche courante. Régression DOM du drapeau serveur `historicalBranch`.
- Premier harnais : clic inconditionnel sur l’onglet Récit masqué au bureau; aucune contribution envoyée. Deuxième harnais : sélecteur non qualifié correspondant au `body` et au bouton après initialisation, interruption de capture. Ses quatre admissions déjà réussies ont été conservées, puis la barrière libérée; aucune donnée remise à zéro. Le passage final borné utilise de nouveaux identifiants explicites de recette. Ces deux erreurs ne sont pas des défauts applicatifs, ni une observation navigateur du refus d’énumération corrigé séparément côté serveur.
- Les premiers journaux sont conservés sous `/var/lib/talevyr-lot16/ui/`. La recette écrit désormais une progression incrémentale protégée, garde ses IDs et libère sa propre barrière même après une assertion échouée.

## Reproduction

Sur l’instance isolée préparée avec son fournisseur simulé :

```sh
node qa/lot16_browser.cjs /var/lib/talevyr-lot16/stage/control/browser-context.json main
# Redémarrage réel des seuls composants de recette, selon qa/lot16_stage_recipe.py.
node qa/lot16_browser.cjs /var/lib/talevyr-lot16/stage/control/browser-context.json after_restart
```

`main` est une recette qui dépose des contributions synthétiques explicites; ne pas la relancer pour une simple consultation. `after_restart` est une lecture seule. Aucun appel fournisseur payant.
