# Lot 10 — corrections après la recette de jeu

Date : 2 novembre 2026. Base : archive complète du lot 9 livré, Graphwrite-RPG v297. Livraison complète destinée à une installation neuve.

## Diagnostic et corrections

| Problème relevé | Cause traitée | Comportement du lot 10 |
|---|---|---|
| Une question banale déclenche un jet social | Recherche de fragments comme `lie` dans « atelier », ou de verbes pourtant niés | Reconnaissance par mots entiers, formes françaises et anglaises explicites, traitement conservateur des négations. « Je demande… sans menacer » reste une conversation. |
| Une recherche ou une discussion ratée blesse le personnage | Les conséquences génériques de tout échec appliquaient des blessures et un déséquilibre | Les blessures automatiques sont limitées aux familles physiques prévues ; un échec social, de recherche ou de discrétion n’invente plus une blessure. Les effets explicites des règles restent applicables. |
| La santé reste pleine malgré les blessures | La fiche affichait une ressource indépendante du compteur de dégâts | Le compteur canonique de dégâts alimente la barre de santé, avec conversion proportionnelle à l’échelle du système. Une guérison est également reflétée. |
| Le MJ annule un succès ou remet le même verrou | Une résolution déjà lancée restait présentée comme une proposition modifiable | Un résultat de jet engagé est verrouillé pour l’arbitrage mécanique. Le contrat de narration demande son bénéfice concret et interdit de redemander le même test. |
| Un ancien scénario remplace la génération demandée | Un `scenarioId` restauré prenait priorité sur le mode explicite | La génération ignore cet ancien identifiant côté interface **et** côté serveur. Monde, règles et distribution peuvent rester des contraintes choisies. |
| Les biographies imposées restent interchangeables | La préparation du scénario ne réécrivait pas leur passé et leur motivation | Le même appel de préparation peut maintenant fournir des biographies et objectifs pour les personnages existants, en respectant leur profession et leurs objets. Les fiches mécaniques restent intactes et les textes des personnages humains libres ne sont pas écrasés. |
| Un indice raconté est introuvable dans Savoirs | La recherche n’indexait pas le récit visible et retenait des mots très courants | Les narrations MJ accessibles au personnage deviennent des pièces consultables, avec leur texte source. Les déclarations des joueurs et les messages techniques de secours ne deviennent pas des faits. |
| Une question biographique ramène une description sans rapport | Classement lexical trop permissif | Les questions de passé, de métier et de motivation ciblent d’abord les rubriques correspondantes. En l’absence de preuve, la réponse reste inconnue. |
| Le résultat du dé disparaît ou reste ancien | La réponse de commande filtrée ne portait pas les nombres ; l’interface dépendait d’un rafraîchissement concurrent | La réponse transporte le dernier jet public du personnage, filtré champ par champ. Elle prime sur une lecture périmée. Le résultat est retrouvé au rechargement. |
| Un clic sur le dé ou « Tour fini » semble perdu | Remplacement du bouton pendant le polling et abandon de la demande lorsque l’IA répond | Le bouton du dé reste stable si rien ne change. Les commandes d’un onglet sont mises en file, avec la révision attendue au moment de leur exécution. « Tour fini » attend la fin de la commande précédente et annonce son état. |
| La table indique une main réservée à l’IA en scène libre | Mélange des repères de tours stricts et de parole libre | « Parole ouverte » est affiché en scène libre ; une demande de jet reste visible sans faire croire que toute conversation est interdite. |
| Les outils et les boutons débordent | Plusieurs couches CSS contradictoires et des panneaux qui poussent le formulaire | Disposition consolidée, récit à largeur de lecture limitée, cinq onglets alignés, aides repliables, plateau compact, notifications sans déplacement du formulaire. Vérification sur quatre formats. |
| Les rôles hérités affichent encore Ollama ou un modèle vide | Copie périmée de la connexion principale | Héritage actualisé au lancement ; dans la régie, la référence est la connexion de la partie en cours, pas le brouillon de création. Les connexions secondaires explicites sont conservées. |
| Des lieux et professions générés restent en anglais | Noms des amorces locales non traduits | Vocabulaire français des amorces de mondes intégrées ; identifiants et noms saisis par l’utilisateur préservés. |

## Narration et compagnons

Le MJ reçoit, dans son appel existant, un contrat plus concret : répondre à l’action ou à la question, accorder le bénéfice d’une réussite, limiter l’échec à une conséquence pertinente, respecter les possessions et blessures, éviter les récapitulatifs répétitifs de pression et laisser de l’espace aux humains. La longueur demandée est généralement de 70 à 140 mots en un ou deux paragraphes. Ce sont des instructions de génération, pas une garantie stylistique absolue.

Les compagnons reçoivent une consigne d’initiative liée à leur métier et leur objectif : ne pas répéter une observation déjà faite, ne pas décider à la place d’un humain, ne pas résoudre toute la scène. Le simple fait que la menace dépasse la progression ne force plus le texte de secours vers une attaque. En français, le secours reste une proposition d’aide sobre.

Le rythme existant est conservé : temps de lecture après une réponse terminée, pause pendant la saisie, au plus une initiative par nouvelle impulsion humaine. Le bouton de passage de parole est corrigé pour fonctionner même lorsqu’une réponse IA était en cours. Une vérification graphique avec de vrais délais a confirmé qu’un compagnon attend la saisie, agit après passage de parole, puis laisse les humains intervenir.

Une réussite mécanique est désormais protégée après le lancer. Les exceptions de fiction et les décisions de règles restent possibles avant d’engager ce jet. L’échec ne signifie pas automatiquement une fin de partie : la narration doit proposer une continuation plausible. Ce lot ne remplace pas le moteur de règles par un nouveau système universel.

## Réemploi de l’existant et coût

Le lot conserve le moteur d’autorité des sessions, les commandes idempotentes et révisions, les droits par siège, les oppositions sociales, les règles et fiches dépendant du scénario, SQLite, la mémoire temporelle, les embeddings et le routage des rôles IA. Il n’ajoute ni seconde base de mémoire ni nouveau service obligatoire.

Les corrections de classification et de recherche dans les connaissances sont locales. Les biographies sont proposées dans l’appel de scénario déjà effectué ; les contrats narratifs enrichissent les prompts existants. Cela augmente un peu leur contenu, sans imposer un nouvel aller-retour LLM à chaque action. Les choix de petits modèles, de fournisseurs différents et de connexions partagées restent disponibles. Le filtrage du catalogue de modèles facilite le choix sans prétendre garantir la compatibilité de tous les modèles listés.

## Validation reproductible

`qa/run_lot10_checks.py` exécute 21 suites Python et 11 suites JavaScript dans des processus séparés. Ce découpage évite que les fixtures historiques, qui choisissent leur base au chargement, se mélangent. Les résultats de ce lot sont dans `qa/artifacts/lot10/results.json`, avec un journal par suite. Les résultats des lots précédents restent historiques.

Résultat de cette livraison : **289 tests Python et 72 tests JavaScript réussis, soit 361 contrôles automatisés dans ce périmètre**. La recette Chromium est comptée séparément : sept groupes de vérifications, quatre formats d’écran, aucune erreur JavaScript relevée pendant ce parcours.

Le périmètre comprend : intent/action, jets explicites, opposition humaine, annulation, autorité et confidentialité, rythme IA, mémoire privée, personnages et statistiques, workflow de préparation, connexions, règles de genre, reprise et lancement sans affichage Tk. Pour l’ancienne suite v108, seul le contrat de l’API de compatibilité est inclus : ses trois autres fixtures héritées étaient déjà défaillantes sur la base inchangée. Le lot ne revendique pas un passage de toutes les suites historiques du dépôt.

L’ancien test v287 qui qualifiait le jet d’« advisory » a été actualisé : le nouveau contrat protège volontairement la résolution après le lancer. Les autres contrôles de cette suite sont conservés.

Pour reproduire les vérifications, installer les dépendances de l’application ainsi que `pytest` et `jsdom`, puis exécuter :

```bash
python3 qa/run_lot10_checks.py
```

La recette graphique est indépendante et utilise Playwright avec Chromium :

```bash
node qa/lot10_browser_acceptance.cjs
```

Playwright et son navigateur sont des dépendances de **test**, pas de jeu. Si Chromium est fourni séparément, préciser son exécutable avec `TALEVYR_QA_CHROMIUM`. Le script lance et arrête son serveur local, utilise une base et une connexion fictive temporaires, puis enregistre ses métriques dans `qa/artifacts/lot10/browser.json`. Il ne contacte aucun fournisseur réel. Les images de contrôle restent dans un dossier temporaire ou dans celui indiqué par `TALEVYR_QA_SCREENSHOTS`.

Le parcours charge la vraie page, ses scripts et styles, crée la partie par le formulaire, effectue la préparation via les routes réelles, rejoint une fiche depuis un contexte navigateur distinct et la marque prête. Les délais de préparation sont accélérés par l’API opérateur pour la recette ; le rythme des compagnons, lui, est testé avec de vrais délais. Deux phrases ordinaires restent sans jet, une recherche attend un clic, les nombres sont contrôlés, l’indice est retrouvé en privé et le rechargement conserve le siège et le résultat.

Contrôle visuel et mesures : 1440 × 1000, 1280 × 800, 1024 × 768 et 390 × 844. Pas de débordement horizontal constaté ; les commandes tiennent dans la fenêtre sur les trois formats ordinateur. Sur mobile, la page défile : une table contenant le récit, le plateau et la saisie ne tient pas entièrement dans un seul écran.

## Limites et prochaine mesure utile

- La recette après correction simule uniquement le fournisseur externe. Elle valide le logiciel et l’interface, **pas une nouvelle performance narrative d’un modèle réel**. Aucun coût API réel n’a été engagé pour cette validation.
- La reconnaissance locale des intentions reste une aide déterministe avec un vocabulaire borné. Elle corrige les faux positifs constatés, sans comprendre toutes les phrases françaises ou anglaises. La clarification et les aides facultatives restent disponibles.
- Une narration libre peut encore contredire une réussite dans sa prose, même si elle ne peut plus réécrire l’arbitrage mécanique. La conformité des réponses doit donc encore être observée lors d’une partie avec un véritable fournisseur.
- Une biographie enrichie n’est appliquée que si le fournisseur renvoie un texte valide pour un personnage autorisé. Sinon, la fiche de départ est conservée. Aucune invention de nouveau personnage n’est acceptée par ce chemin.
- Savoirs reprend les preuves autorisées ; il ne produit pas automatiquement une encyclopédie complète ni toutes les inférences possibles. La qualité des entrées de lore à seuil de compétence dépend encore de ce que la préparation fournit.
- Aucun test audio humain, essai tactile sur appareil physique, ni validation graphique Firefox/Safari n’est revendiqué.

La prochaine mesure utile est une partie réelle prolongée sur cette version : diversité des ouvertures, coopération et désaccord des PNJ, bénéfice réel des réussites, nombre de répétitions, continuité des objets et coût par scène. Ces points demandent plusieurs réponses non simulées ; ils ne peuvent pas être déduits d’un compteur de tests verts.
