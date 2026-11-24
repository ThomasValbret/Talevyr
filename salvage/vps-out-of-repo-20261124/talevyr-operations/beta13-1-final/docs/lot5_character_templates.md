# Modèles de personnages — contrat du lot 5

Le moteur assemble trois sources : le monde définit les possibilités, le scénario les spécialise, les règles définissent les nombres. L’hôte peut ensuite restreindre les professions proposées. Une fiche est compilée et validée côté serveur avant d’être utilisée.

## Configuration de partie

Ces champs appartiennent à la requête de création `/api/play/bootstrap` et à l’écran de paramètres :

| Champ | Valeurs | Effet |
| --- | --- | --- |
| `imposedCharacters` | booléen | Distribution imposée et édition joueur verrouillée |
| `startingLevel` | entier 1–10 | Niveau initial des PJ ; antagonistes générés à un niveau supplémentaire, plafonné à 10 |
| `characterAllocationMode` | `point_buy`, `random`, `fixed` | Répartition libre sous contraintes, hasard, ou allocation déterministe de métier |
| `allowedCharacterRoles` | liste facultative, 40 noms au maximum | Restreint les propositions ; conserve le détail d’une profession existante lorsque son nom ou identifiant correspond |
| `humanPlayers`, `aiPlayers` | 0–6 chacun | Nombre exact de fiches et d’emplacements de chaque type |

La distribution libre ou imposée est fixée à la création de la partie ; les anciens menus de gouvernance ne peuvent pas la changer ensuite.

Une profession ajoutée manuellement dans cette liste reçoit une mécanique générique déterministe. Pour spécifier précisément ses minimums, formation et capacités, utilisez le catalogue structuré du scénario. Le moteur ne prétend pas deviner tout un système de classe à partir de son nom.

## Catalogue du monde ou du scénario

Placez `characterOptions` dans le `game` du pack de monde ou de scénario. Les champs du scénario remplacent les champs homonymes du monde. Le générateur existant fournit déjà `archetypes` et `species` ; `professions` permet une définition plus précise.

```json
{
  "characterOptions": {
    "setting": "science_fiction",
    "attributeLabels": {"intelligence": "Analyse des systèmes"},
    "species": [
      {"id": "humain", "label": "Humain", "bonuses": {}}
    ],
    "professions": [
      {
        "id": "engineer",
        "label": "Ingénieur des systèmes",
        "primary": "wits",
        "secondary": "grit",
        "trainedSkills": ["special", "investigation"],
        "minimums": {"wits": 12},
        "species": ["humain"],
        "equipment": ["Terminal de maintenance", "Sonde de diagnostic"],
        "description": "Maintient les systèmes vitaux de la station.",
        "abilities": [
          {
            "id": "diagnostic",
            "name": "Diagnostic assisté",
            "skillId": "special",
            "kind": "technique",
            "bonus": 1,
            "cost": 1
          }
        ]
      }
    ],
    "skills": [
      {"id": "special", "name": "Maintenance des systèmes vitaux"}
    ]
  }
}
```

Cet exemple de minimum `wits: 12` correspond à une échelle d20. Dans un scénario 2d6, il faut un minimum de l’ordre de 1 ou 2 ; en d100, de 40, 50, etc. Les contraintes doivent être exprimées dans l’unité de la famille choisie. Un minimum impossible ou incompatible avec le budget est refusé.

Contextes disponibles : `fantasy`, `science_fiction`, `cyberpunk`, `realistic`, `gothic`, `steampunk`. Sans choix explicite, le monde et ses marqueurs servent à déterminer le contexte. La magie provient de `game.frame.magicLevel` ; une capacité de type `magic` est interdite quand ce niveau est `none`. Un monde fantastique peut donc rester sans magie.

Les identifiants de caractéristiques génériques sont `might`, `agility`, `grit`, `wits`, `presence`. Une contrainte peut viser un identifiant générique ou un identifiant natif de la famille, comme `intelligence`. Quand plusieurs attributs natifs représentent un même axe générique, l’alias vise le premier ; utilisez l’identifiant natif pour une contrainte précise.

Les origines peuvent accorder un bonus chiffré, positif ou négatif. Celui-ci doit respecter le pas de la famille ; le total reste dans ses bornes. La valeur de base est achetée avec le budget, le bonus apparaît séparément sur la fiche. Les minimums du métier et du scénario se combinent en conservant le plus exigeant.

## Compétences et actions

Les libellés peuvent changer selon le monde, mais le lot 5 utilise dix catégories communes. Cette correspondance rend les actions existantes compatibles avec les différentes fiches.

| Identifiant | Exemple SF | Exemple fantastique | Actions principales |
| --- | --- | --- | --- |
| `combat` | Combat et tir | Armes | `attack` |
| `athletics` | Mobilité | Athlétisme | `move`, `maneuver`, `climb` |
| `perception` | Capteurs et vigilance | Vigilance | `observe` |
| `investigation` | Sciences et diagnostic | Savoirs | `search`, `study`, `interact` |
| `stealth` | Infiltration | Discrétion | `sneak`, `feed` pour les règles qui le proposent |
| `social` | Diplomatie | Négociation | `parley`, `mislead`, `command` |
| `survival` | Survie en milieu hostile | Survie | `recover` |
| `resistance` | Résilience | Résistance | `defend`, `resist`, `protect` |
| `support` | Coordination | Entraide | `assist` |
| `special` | Systèmes et ingénierie | Arts du monde | `cast_power`, identifiant technique conservé pour l’expertise spéciale |

Un identifiant de compétence arbitraire ne devient pas automatiquement une nouvelle action. Pour aller au-delà de ces dix catégories, il faudra étendre le contrat et son résolveur. Un métier forme jusqu’à trois compétences ; son premier domaine reçoit l’atout passif. Ce bonus figure déjà dans la valeur affichée et ne doit pas être ajouté une deuxième fois.

## Échelles et progression

| Famille | Attributs | Base min–max | Pas | Budget niveau 1 | Points supplémentaires par niveau |
| --- | ---: | --- | ---: | ---: | ---: |
| d20 | 6 | 8–18 | 1 | 24 | 2 |
| d100 | 8 | 20–80 | 5 | 32 | 2 |
| Réserve d10 | 9 | 1–5 | 1 | 9 | 1 |
| 2d6 | 5 | −1–3 | 1 | 8 | 1 |
| d6 | 5 | 0–4 | 1 | 8 | 1 |

Un point achète un pas au-dessus de la valeur minimale : en d100, dépenser un point augmente une caractéristique de 5. La capacité totale des attributs limite le budget maximal. Les niveaux ne permettent jamais de dépasser les plafonds.

La compétence combine sa caractéristique native, sa formation et l’atout éventuel. En d20, la contribution de caractéristique est `floor((valeur − 10) / 2)`. En d100, la compétence fournit directement un pourcentage ; en réserve de d10, elle fournit un nombre de dés. En 2d6 et d6, elle fournit un modificateur. Chaque famille borne ses valeurs finales. Les jets utilisent les résolveurs du projet, pas une approximation commune à toutes les familles.

Un pack de règles personnalisé peut fournir `game.ruleContract.family` et `game.characterCreation` avec `min`, `max`, `step`, `budget`, `growth`, `primaryMin`, `secondaryMin`. Cela personnalise l’échelle et la création à l’intérieur des cinq familles prises en charge ; ce n’est pas un langage permettant d’exécuter du code arbitraire.

## Capacités actives

Chaque profession reçoit par défaut une technique de spécialisation ; elle peut définir jusqu’à quatre capacités. Les identifiants doivent être uniques. Le bonus vaut 1–2, ou 1–10 en d100 ; le coût vaut 1–3. La réserve `character_effort` vaut 2 au niveau 1, augmente d’un point tous les deux niveaux et plafonne à 6.

Le coût est payé à l’activation, puis le bonus attend un jet de la bonne compétence. Les actions d’un autre domaine ne le consomment pas. Deux capacités ne s’empilent pas. Une récupération avec résultat réussi, partiellement réussi ou automatique restitue un point, sans dépasser le maximum. Le MJ conserve la responsabilité de décider si cette récupération est possible dans la fiction.

Les effets du lot 5 sont volontairement bornés à un bonus de jet. Un texte comme « ressuscite tous les alliés » n’obtiendra pas cette mécanique par sa seule description. Les effets de soin, zone, durée ou transformation exigent un adaptateur supplémentaire.

## Personnages nécessaires au scénario

Ajoutez `game.characterRequirements` au scénario, ou le même champ dans `game.campaignFoundry` :

```json
[
  {
    "roleId": "engineer",
    "count": 1,
    "required": true,
    "name": "Ariane",
    "speciesId": "humain",
    "minimums": {"wits": 12},
    "publicBrief": "Votre équipe entretient les systèmes vitaux.",
    "privateHook": "Vous reconnaissez la signature du dernier diagnostic."
  }
]
```

Une exigence `required: true` réclame `imposedCharacters: true`. Trop d’exigences pour les sièges prévus produit une erreur. Les emplacements restants sont complétés avec des métiers disponibles, sans créer de PJ en surnombre. Les exigences sont affectées dans l’ordre : sièges humains d’abord, puis PJ IA. Le concepteur du scénario doit tenir compte de cet ordre s’il réserve un rôle à un humain.

`privateHook` est destiné au stockage privé de l’acteur, pas à sa biographie publique. La configuration complète du scénario contient des secrets : l’hôte ne doit pas la distribuer aux joueurs comme fiche de présentation. Les projections publiques du serveur filtrent ce champ.

Le fichier `examples/lot5_station_imposee.json` contient un exemple complet en SF avec deux métiers, deux noms, deux fiches imposées de niveau 2 et des règles 2d6. Il constitue le corps d’un POST JSON vers `/api/play/bootstrap`, serveur lancé. Il est également utilisé par les tests d’intégration.

## PNJ, compagnons et adversaires

Les PJ IA suivent le même catalogue que les humains. Pour les PNJ, le métier propre du personnage peut compléter localement le catalogue sans devenir un choix pour les joueurs. `characterTemplate` dans un PNJ peut préciser `primary`, `secondary`, `trainedSkills`, `minimums`, `equipment` et `abilities`, comme une profession. Son origine propre est conservée même lorsqu’elle ne fait pas partie des options de PJ.

Les adversaires explicitement présents dans le scénario sont conservés dans la distribution active même si la densité ordinaire de PNJ est basse, tant que les PNJ sont activés. Ils reçoivent une fiche complète. Le lot 5 ne crée pas un catalogue exhaustif de créatures ni de niveaux de difficulté de rencontre.

## Persistance et autorité

`characterBuild` conserve choix, allocation, niveau et révision ; `rulesSheet` contient les valeurs compilées. Les ressources de l’acteur sont la source de la projection `resourceTracks`. Les instantanés de packs sont gardés dans la sauvegarde pour retrouver les règles personnalisées.

Une édition de fiche exige le siège propriétaire et sa révision courante. L’activation d’une capacité passe par la commande de session avec droits, révision et identifiant d’idempotence. L’appel d’un acteur IA n’exécute pas une consigne libre du modèle : il recherche une capacité connue et vérifie action, compétence, réserve et absence de jet déjà en attente.

Une biographie est un élément narratif. Les statistiques, capacités et coûts restent ceux validés par le moteur, même si le texte libre prétend autre chose.
