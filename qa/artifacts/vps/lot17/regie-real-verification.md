# Régie sur l’archive réelle de recette 17

Application effectivement servie sur l’instance isolée :
`3b1c5530327ee6a9edb458c2ca50347ae14b0f0f`, HTTPS loopback
`https://localhost:18438`. Ces observations viennent du VPS, pas d’un client
extérieur. Le compte superadministrateur est **synthétique** ; l’activation
personnelle de Quentin n’a pas été consultée ou utilisée.

## Lecture et mémoire

L’archive réelle contient 120 captures d’état totalisant **151 139 622 octets**,
avec une capture maximale de 1 518 440 octets ; 254 étapes au relevé, fichier
SQLite de 195 727 360 octets. Les valeurs peuvent ensuite augmenter avec la
recette parallèle ; les preuves portent sur leurs horaires enregistrés.

Deux lectures autorisées retournent respectivement les index de **181** et
**32** instants, chacune avec **un détail et deux captures seulement**, en
**0,91 s** et **0,65 s**. Le registre financier est strictement identique avant
et après cette fenêtre. PID **2859393**, aucun redémarrage, aucun OOM et limite
inchangée de **805 306 368 octets**. RSS du smoke : 177 860 → 178 908 KiB.

Le relevé cgroup distinct donne 254 410 752 octets utilisés et un pic depuis
le démarrage de 260 542 464 octets ; compteurs `oom` et `oom_kill` nuls. Ce pic
n’est pas présenté comme le pic d’une requête isolée.

## Navigateur et autorité

Chromium réel, sans interception de réponses, aux largeurs **1280** et
**390 px** :

- Connexion administrative synthétique normale et identité `/healthz` vérifiée.
- Consultation du scénario initial puis sélection d’un autre instant réel.
  Les deux états correspondent aux captures choisies, avec index de 181 instants.
- Téléchargements par les boutons de l’interface : JSON et HTML portent le bon
  instant, un détail, au plus deux captures et leur index.
- Ouverture du HTML autonome : un autre instant affiche « capturé non inclus
  dans cet export », sans requête réseau et sans export trompeur de cet état.
- Pas de débordement horizontal ni d’erreur JavaScript observés.
- Les comptes Alice (organisation et financement) et Bob (joueur) reçoivent
  les refus **403** sur la régie et les deux exports ; les pages de régie elles-mêmes
  sont aussi refusées. Ces contrôles ne passent pas par un accès narratif partagé.
- Les 24 requêtes de pages administratives observées ne comportent que les
  POST de connexion ; aucune requête de jeu ou de génération. Les contrôles
  d’exports utilisent aussi des GET authentifiés.

Pendant ce second passage, PID identique, zéro redémarrage et OOM absent ;
RSS 206 680 → 206 640 KiB. Les lectures et connexions n’ont déclenché aucun
appel fournisseur. L’évolution entre les relevés relève de l’activité parallèle
de la recette ; elle n’est pas assimilée à une hausse due à une lecture précise.

## Six exports examinables

`qa/lot17_exports.py --annotate` sélectionne six vrais instants distincts :
scénario initial, première conséquence examinée, sauvegarde avant interruption,
projection après reprise, retour d’engagement et dernière intervention de la
séquence alors présente. Il ajoute seulement des annotations de diagnostic,
produit six paires HTML/JSON ciblées et deux index de branche.

Les contenus restent privés sur le VPS :
`/var/lib/talevyr-lot17/stage/control/exports/selected17-2026-11-17T125810.7255630000/`.
Répertoire protégé et fichiers `0600`. Les empreintes, identifiants d’instants et
tailles sont versionnés dans `regie-targeted-exports.json`, sans copier les
exports narratifs dans Git ni les publier comme ressources statiques.

Le registre financier était strictement inchangé pendant cet export. Six refus
d’API narrative/exports ont été vérifiés pour les deux comptes sans droit MJ.
Les anciennes branches demeurent consultables même si la partie continue ensuite
sur une nouvelle branche.

Recettes reproductibles :

```sh
/opt/talevyr-beta-env/bin/python qa/lot17_exports.py --annotate
node qa/lot17_regie_browser.cjs
```

Ces recettes exigent les comptes synthétiques et captures privées de la recette
17. Elles ne déposent aucune clé, n’activent aucune délégation et n’effectuent
aucune commande de jeu. Les seules mutations sont les connexions légitimes et
les annotations explicitement demandées. Les services vivants de bêta et les
services historiques restent inchangés par ces contrôles.

Preuves : `regie-real-api-smoke.json`, `regie-real-archive.json`,
`regie-real-cgroup.json`, `regie-real-browser.json`, `regie-targeted-exports.json`.
Captures d’écran et téléchargements complets sous le répertoire privé de contrôle.
Coût supplémentaire de cette vérification : **0 USD**.
