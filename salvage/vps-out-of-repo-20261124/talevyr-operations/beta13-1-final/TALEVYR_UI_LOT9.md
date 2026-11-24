# Lot 9 — formulaire de clé API et mode simple

Base : archive complète livrée du lot 8, SHA-256 `8dbcb667d9ef249ae3c980a3a616aeb8187ae974d0fac08e7915e94f942ad6d4`.

## Cause reproduite

Le lot 7 avait ajouté les choix automatiques de monde, règles, distribution et scénario avec une valeur vide. Le contrôle `/api/play/compatibility` continuait à traiter ces valeurs comme des identifiants de contenus existants. Il renvoyait `404 — Unknown content id`.

`loadCatalog()` attendait ce contrôle avant d’annoncer que les réglages étaient prêts. L’exception empêchait l’événement `talevyr:setup-ready` ; le module des connexions n’installait alors pas le sélecteur de clé et de modèle principal. Le formulaire historique restait affiché avec le nom de modèle libre, sans saisie de clé. Un chargement de bibliothèque de fiches lent ou défaillant pouvait également bloquer cette étape.

La reproduction HTTP du lot 8 a montré `ready: false`, l’erreur d’identifiant vide et l’absence de formulaire principal. Les anciens tests du widget simulaient un contrôle de compatibilité réussi ; ils masquaient donc cette régression. Les tests HTTP de la table ne traversaient pas la page `/play`.

Le mode simple accumulait aussi des options techniques et des règles de présentation dispersées. Le correctif regroupe ces contrôles explicitement dans un bloc Expert, au lieu de compter sur la position des champs dans une grille.

## Changements

| Élément | Correction |
|---|---|
| Compatibilité | Les valeurs vides représentent des choix automatiques. Les contenus réellement sélectionnés restent vérifiés ; un identifiant inconnu reste refusé. Une sélection incomplète n’affiche pas de score de compatibilité fictif. |
| Démarrage | Les réglages essentiels deviennent disponibles dès le chargement du catalogue. Bibliothèque de fiches et contrôle de compatibilité s’exécutent ensuite indépendamment. |
| Ordre des scripts | Un état explicite `setupReady` permet au module de connexion de démarrer aussi s’il est chargé après l’événement. Le simple fait d’avoir reçu le catalogue ne suffit plus à le lancer trop tôt. |
| Échecs secondaires | Un message apparaît dans le panneau concerné ; le formulaire de connexion reste utilisable. Les réponses de compatibilité arrivant en retard ne remplacent pas une sélection plus récente. |
| Connexion | Bouton explicite « Saisir une clé API », clé conservée par le stockage existant, adresse officielle automatique, catalogue des modèles et test du MJ. |
| Connexions restaurées | Le catalogue des modèles est chargé pour une clé disponible. La validation du MJ doit être renouvelée après restauration du brouillon. |
| Mode simple | Fournisseur, connexion, modèle et validation restent visibles. Les réglages de streaming, budget technique, clarification, rôles, température et mémoire sont regroupés en Expert. |
| Navigation | Le bouton de personnalisation ouvre le bloc Expert. Les liens de la liste de vérification ouvrent aussi les panneaux nécessaires, même s’ils sont masqués en mode simple. |
| Stockage navigateur | L’interdiction de `localStorage` n’empêche plus le chargement du catalogue et du formulaire. L’impossibilité d’enregistrer le brouillon reste signalée. |

Le moteur de jeu du lot 8, les fiches, les jets manuels, les oppositions humaines, les autorisations et les sauvegardes sont conservés. Aucun nouveau rôle IA ni fournisseur n’est ajouté par ce correctif.

## Vérification du parcours

`qa/test_lot9_setup_http_ui.cjs` démarre le vrai serveur applicatif, charge le HTML et les scripts par leurs URL de production, puis vérifie :

- choix automatiques et partiels, ainsi que refus d’un identifiant inexistant ;
- présence de la saisie de clé et du menu de modèles sur une page neuve ;
- absence des contrôles techniques en mode simple et ouverture explicite du mode Expert ;
- enregistrement d’une clé par HTTP, chargement des modèles, test du MJ et déverrouillage de la création ;
- partage de la connexion avec les embeddings ; changement vers Ollama sans clé résiduelle ;
- restauration des paramètres et du modèle après rechargement ;
- remplacement d’une clé incorrecte sans recommencer la configuration ;
- disponibilité du formulaire quand les contrôles facultatifs sont lents ou échouent ;
- chargement tardif du script de connexion et navigateur interdisant le stockage local.

Le serveur de test `qa/serve_lot9_setup_fixture.py` remplace uniquement le transport externe des modèles. Les routes de configuration, la validation, le stockage des clés et le HTML restent ceux de l’application. La base et le fichier de clés du test sont temporaires et supprimés. Ce serveur de test n’est jamais importé par le lanceur.

Les suites de régression sont exécutées par `qa/run_lot9_checks.py`, chacune dans un processus séparé. Les résultats et journaux sont dans `qa/artifacts/lot9`. Les anciens documents et journaux sont conservés comme historique.

Le périmètre de validation compte **327 tests réussis** (261 Python, 66 JavaScript). Le test historique d’interface v297 a été actualisé pour le nouveau titre du bloc IA. Le contrôle de compatibilité existant de v108 est inclus individuellement. Une exécution exploratoire de tout v108 a aussi retrouvé trois échecs sur le lot 8 inchangé : taille de distribution importée et réinitialisation partielle des modules de base de données. Ces échecs préexistants sont conservés dans `exploratory_v108_lot8.log` et `exploratory_v108_lot9.log` ; ils ne sont pas comptés comme réussites. Les suites actuelles des fiches et de l’autorité de session passent séparément. Ce décompte ne prétend pas couvrir tous les tests historiques du dépôt.

Limites : aucun fournisseur payant n’a été appelé ; jsdom vérifie le comportement du DOM et les règles de visibilité, pas le rendu graphique, les dimensions réelles ni le son. La qualité d’un scénario généré par un fournisseur réel n’a pas été réévaluée dans ce correctif.
