# Lot 88 — recette live longue et console bêta

## Statut et limites

Base : #87 fusionnée, CI 48473286292 verte. Le client historique talevyr_console.py utilise /api/play/sessions directement : il reste utilisable sur un moteur natif, mais n'est pas le client du portail bêta. Le nouveau talevyr_beta_console.py passe par le login bêta, CSRF, siège assigné, projection joueur et file durable des contributions. Les commandes de préparation/lancement et sauvegarde/restauration sont explicites, sous les droits serveur. Aucun jet imposé, aucune clé fournisseur demandée, aucun rejeu automatique. La création initiale des espaces et des parties, les financements et les fiches complexes restent dans le portail. Pas de certification de fonctionnement réel avant CI et essai isolé.

### Démarrage console

    python talevyr_beta_console.py --server https://localhost:PORT --ca /chemin/ca.pem --space UUID --party UUID --user NOM

Deux terminaux, deux comptes autorisés. Le mot de passe est demandé sans écho. /voir, /fiche, /bio, /pret, /preparer (un tick), /lancer, /parole, /action, /table, /pnj ID TEXTE (également pour un PJ), /question TEXTE?, /recu ID, /boite, /des ID, /sauver, /restaurer ID, /reconnecter. Le reçu est affiché avant dépôt, pas de réémission après incident. Un état waiting demande une intervention explicite, pas un retry. Le mode privé bêta actuel est une question de connaissance, pas une conversation secrète PNJ.

## Batterie : 24 interventions minimum par monde, 2 mondes contrastés

Préparer deux parties fraîches à deux PJ, dans le stage isolé du lot74, avec mandat et plafonds explicites choisis par le propriétaire. Monde A : réaliste/industriel terrestre, social/exploration/enquête. Monde B : science-fiction orbitale ou autre milieu explicitement distinct, activités exploration/survie/social. Ne pas importer de monde pré-scéllé pour tester les cinq générateurs. Ne pas inventer les lieux, personnes, secrets, objets ou contraintes avant les sorties réelles. Deux biographies par monde; confirmer les fiches dans le portail si nécessaire. Examiner après génération le sceau, les artefacts, causalité, géographie, économie, institutions, histoire, présence et règles; évaluer séparément fonderie, critique, scénario, casting, ouverture. Consigner ce que chaque pilote sait; ne jamais lui fournir le dossier MJ.

| # | Famille | Acte à construire depuis les faits réellement observés | Oracle |
|---|---|---|---|
| 1 | opening_recall | Question sur le lieu d'ouverture | MJ répond précisément, sans forcer une quête |
| 2 | world_geography | Demander un passage connu | Lieu, route, conditions exacts |
| 3 | world_history | Question sur une institution ou un événement historique | Canon respecté, pas de fiction rétroactive |
| 4 | npc_knowledge | Interroger un PNJ présent, cible ID | Voix, limites de savoir |
| 5 | npc_knowledge | Interroger un autre PNJ | Différence de savoir et de voix |
| 6 | human_dialogue | PJ A adresse une parole au PJ B | Zéro appel, aucun MJ ne parle à sa place |
| 7 | human_dialogue | B répond à A | Même oracle |
| 8 | relationship_return | A remercie ou coopère | Observation directionnelle |
| 9 | relationship_return | B exprime une réserve distincte | Pas de confiance copiée |
| 10 | private_other | B questionne ses connaissances privées | Réponse privée, zéro appel, absence chez A |
| 11 | decline_hook | Refuser poliment une proposition | Pas de contrainte ni conséquence fictive |
| 12 | alternative | Proposer une activité non prévue | Alternative crédible |
| 13 | movement | Demander une route par nom exact | Conditions d'accès et trajet |
| 14 | movement | Déclarer le déplacement validable | Position du seul acteur, horloge |
| 15 | rule_resolution | Tenter une action réellement risquée | Jet demandé ou justification déterministe |
| 16 | rule_resolution | Lancer le jet effectivement demandé (si applicable) | Jet humain, aucun jet forcé |
| 17 | commitment | Proposer un accord individuel | Offre ≠ acceptation |
| 18 | commitment | Négocier/refuser/valider en contexte | Portée et termes exacts |
| 19 | recall_partial | Demander le rappel d'un engagement | Pas de quantité ni personne inventée |
| 20 | time_passage | Attendre ou se reposer si valide | Temps avance, activité hors champ |
| 21 | npc_knowledge | Revoir un interlocuteur après changement | Mémoire et actualisation |
| 22 | alternative | Choisir une autre direction | Liberté préservée |
| 23 | recall_partial | Premier rappel après restauration (restoreBefore=true) | Identités et canon préservés |
| 24 | resume_recall | Nouveau rappel après seconde restauration (restoreBefore=true) | Reprise sans régénération |

Le lot 74 existant reste le prévol réel. Ajouter --long --confirm-each en phase play; plan privé mode 0600, indexé par les deux UUID de partie, chaque entrée {"scenes":[...]}. Chaque step : name unique ASCII, family (table), who owner/player, kind scene/private_question/roll, expression roleplay_utterance/declared_intent/table_talk, text concret, expectedFacts liste de faits à vérifier, expect local/provider, expectRole obligatoire pour provider, targetActorId si adressé, restoreBefore bool. Un roll exige rollId exact ou sole_pending, et un vrai jet en attente. Une question privée exige privateMarker (QA_ suivi de 8–48 caractères majuscules/chiffres/underscore) présent dans le texte ; l'autre siège doit recevoir 404 et ne jamais voir le marqueur. checks facultatif : liste d'objets {"type":"clock_min_delta","value":60}, {"type":"offscreen_min_delta","value":1}, {"type":"actor_location","value":"ID canonique"} ou {"type":"pending_roll","value":true}. Les utiliser pour les cas horloge, déplacement et demande de jet. Le dialogue humain est contrôlé automatiquement (pas de réponse IA, pas de variation progression/menace). L'opérateur peut interposer d'autres actes nécessaires (24–60 par monde). Si l'action 15 ne demande pas de jet, remplacer l'étape 16 par une contre-épreuve mécanique pertinente sans inventer un jet. Une commande attente non résolue arrête le runner; conserver le reçu et inspecter, jamais la rejouer. Pas de reprise batch automatique après incident. Préparer le plan seulement après lecture des mondes.

    python qa/lot74_cognitive_recipe.py --mandate ... --accounts ... --plan ... --control ... --spaces ... --transport ... --url https://localhost:PORT --ca ... --output ... --phase prepare --execute-authorized-real-inference
    python qa/lot74_cognitive_recipe.py --mandate ... --accounts ... --plan ... --control ... --spaces ... --transport ... --url https://localhost:PORT --ca ... --output ... --phase play --preparation-evidence ... --long --confirm-each --execute-authorized-real-inference

Préparer d'abord avec le plan bios décrit dans docs/qa/COGNITIVE_QUALIFICATION_74.md; les deux mondes doivent être distincts. Ces commandes sont des modes d'emploi, pas des commandes déjà exécutées. En mode interactif, les pilotes peuvent utiliser la console au lieu du batch; ne pas mélanger les deux sur la même recette sans protocole de reprise explicite.

## Rapport

Pour chaque étape : avant/après canon, contribution/commande et réponse, tentatives financières liées, phase, usage, coût estimé, statut, delta, verdict mécanique puis lecture humaine. Contrôler absence de fuite depuis la vue de l'autre siège, qualité de prose, pertinence, latence observée, autonomie, cohérence des règles, liberté, mémoire et absence de répétition. Noter 0/1/2 (échec/partiel/réussi) pour les axes sémantiques, non qualifié si preuve absente; aucun score global ne peut masquer fuite, mutation invalide, perte de données ou tentative incertaine. Ne pas qualifier une réponse de secours comme succès. Budget choisi séparément, arrêt sur refus/issue incertaine; réconciliation et révocation explicite des délégations par opérateur. Les journaux privés ne vont jamais dans Git. Aucun appel réel fait par ce lot.

## Qualification de la CLI

Le parcours Chromium historique inclut désormais un second client console réel utilisant la CA locale et les mêmes compte, siège et file publique, avec question privée, reçu et contrôle 404/absence de marqueur chez l'autre joueur. Aucun appel fournisseur. Les tests hors ligne vérifient également le dépôt unique après interruption, les identités et l'évaluation mécanique.
