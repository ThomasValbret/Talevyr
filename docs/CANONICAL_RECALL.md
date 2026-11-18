# Rappel fidèle des connaissances — recette ciblée

## Verdict

La cause du rappel faux est corrigée sur le candidat applicatif `326c567391208c073780382c856250fc78adb84e`. Le prompt final conversationnel inclut désormais les connaissances de l’acteur sélectionnées à partir de sa question, avant la limite de faits. Un appel OpenAI réel avec cette requête corrigée a restitué la ligne connue correctement. La vérification de la même question sur une branche conservant déjà l’ancienne réponse a été refusée par OpenAI avec HTTP 429; cette issue reste incertaine et sa réservation est conservée. Le correctif n’est donc pas publié et la variante contaminée n’est pas qualifiée par une réponse réelle.

## Cause et changement

La demande historique avait été classée comme contribution de conversation (`roleplay_utterance`). Le chemin exécuté était `branch_demo.engine._append_conversation_reaction`, qui appelait `canonical_temporal_prompt_frame` sans transmettre la demande. Le sélecteur historique ne pouvait donc pas remonter l’indice ancien. Le chemin de prompt d’action avait également besoin de transmettre son texte; le premier correctif l’avait fait, mais cela ne couvrait pas le cas observé.

`branch_demo/temporal_memory.py` classe maintenant les faits déjà filtrés par les connaissances autorisées de l’acteur, avec les ancres du message, avant la limite de cinq faits. Jusqu’à trois correspondances pertinentes sont retenues; les faits récents ne remplissent que les places restantes. La représentation conserve le contenu utile du document, sa nature, son libellé, sa version et sa provenance. La sérialisation des objets est déterministe. `branch_demo/engine.py` transmet le texte courant dans les chemins conversationnel et action. Aucun historique complet, cache parallèle ou savoir d’un autre acteur n’est ajouté.

Le texte de la source est traité comme le contenu d’un document, pas comme la vérité générale du monde. La réponse historique fausse reste un événement attribué et ne supplante pas la source connue. Aucune mutation canonique n’a été nécessaire au rappel.

## Tableau de preuve

| Étape | Observation | Conclusion |
|---|---|---|
| Historique `17a74ecb…` | La question de rappel a produit « six/quatre »; la requête réelle n’incluait ni la référence ni le texte correct, malgré leur présence dans le savoir autorisé. | Échec de sélection/assemblage confirmé; la réponse est conservée. |
| Premier appel réel `f892fb5e…` sur le commit `84163ad` | Réponse « deux/un »; requête de 13 348 caractères sans référence ni contenu du document. | Bonne réponse non probante: elle pouvait être devinée. Conservée comme telle. |
| Prévol déterministe du chemin réel | `gm_presenter` via `_append_conversation_reaction`; la question, la référence/version et le contenu deux/un sont présents dans le prompt final. Zéro transport et zéro mutation. Cadre: cinq faits maximum, trois événements maximum; prompt utilisateur 13 162 caractères. | Le raccordement conversationnel manquant est couvert. |
| Appel réel corrigé `e78d7017…` | `gpt-6-luna`, Flex; la requête de 13 872 caractères comprend la source et le contenu correct, pas la réponse erronée. Réponse conservée: deux journées promises, une accomplie; aucune équipe mise en cause. | Un rappel réel correct sur la configuration ciblée. |
| Branche contenant la réponse erronée, appel `d575a612…` | Reformulation naturelle; le prompt de 26 549 caractères contient la source correcte et l’ancienne réponse attribuée. OpenAI répond HTTP 429 (quota ou limite de débit); aucun usage ni texte de réponse disponible. | Pas de conclusion sur le comportement du modèle dans cette variation. L’appel n’a pas été rejoué. Aucun événement de fiction n’a été ajouté. |

Les empreintes de prompts et résumés expurgés sont dans [`reconstruction.json`](../qa/artifacts/vps/canonical-recall/reconstruction.json). Les requêtes/réponses intégrales, captures et identités de recette restent sous `/var/lib/talevyr-autonomous-gm/stage/control`, protégées sur le VPS.

## Tests et navigateur

- `tests/test_canonical_recall_prompt.py`: 6 tests passés, couvrant le rappel ancien, une reformulation, un témoin distinct, la version privée, l’ordre des clés, l’absence/ambiguïté et l’assemblage conversationnel final.
- Une sélection plus large de cinq modules a donné 33 passés et 8 échecs de fixture préexistante: deux routes du test v260 reçoivent maintenant le refus d’autorité `missing X-Table-Capability`; les fixtures restantes v281 tentent des métiers synthétiques non reconnus par le catalogue courant. Ces échecs n’ont pas été reclassés en défauts du rappel et aucun test d’autorité n’a été assoupli.
- Chromium authentifié a saisi le rappel corrigé à 390 px et observé l’état terminal à 1 280 et 390 px sans erreur navigateur. La carte de reçu présente le texte générique « contribution traitée »; l’outil de capture n’a pas isolé la réponse exacte dans le fil de scène. L’état enregistré et la réponse fournisseur sont conservés, mais l’affichage précis de cette phrase après actualisation du fil joueur n’est pas attesté.
- Un second essai Chromium, formulation différente sur la branche avec ancienne erreur, a terminé dans l’état d’indisponibilité. Le joueur a retrouvé le reçu et le texte, sans nouvel événement de fiction. Les deux observations ne sont pas présentées comme une expérience avec des joueurs humains indépendants.

## Coûts, télémetrie et état opérationnel

Nouvelle recette: deux tentatives terminées avec usage connu, estimation totale `0,00101311 USD`; une tentative HTTP 429 en état `uncertain`, borne réservée `0,010718 USD`, sans coût affirmé. Coût connu plus borne inconnue: `0,01173111 USD`, sous le sous-plafond de `0,10 USD`. Les 24 tentatives antérieures restent dans le registre, sans remise à zéro. La facture fournisseur n’a pas été vérifiée.

Le relais Chiasme existant a reçu un ACK durable pour les deux tentatives connues, après livraison de métadonnées financières uniquement. La tentative sans usage reste locale; elle n’a pas été exportée comme coût nul. Le compte et la délégation temporaires de cette recette ont été révoqués. Les unités de consommation et de transport fournisseur de la recette sont arrêtées. Le portail privé de consultation de la recette reste actif.

Le candidat figé `326c567…` a été exercé sur la recette isolée `/var/lib/talevyr-autonomous-gm/stage`, avec le transport existant. La bêta publique répond encore avec `45d605ff4d2b5d29ac189970cf4d305be4876add`; aucun déploiement de ce correctif n’a eu lieu. L’environnement de préparation utilise `gpt-6-luna` en mode Flex; modèle, mode et tarif ont été revérifiés le 18 novembre 2026 dans la [documentation du modèle](https://developers.openai.com/api/docs/models/gpt-6-luna), les [tarifs officiels](https://developers.openai.com/api/docs/pricing) et le [guide Flex](https://developers.openai.com/api/docs/guides/flex-processing). Cette vérification porte sur les deux résultats de cette recette seulement.

## Limites et suite

Le rappel correct réel sur la branche sans ancienne contradiction est acquis. Deux tentatives sur branche contaminée ont été refusées HTTP 429 et gardent chacune leur réservation inconnue; aucune n’a été rejouée. Le reçu de la réponse correcte conserve le texte, mais il est lié à une branche remplacée et son résultat n’apparaît pas dans le fil joueur courant après actualisation. La correction ne qualifie pas l’ensemble des mémoires, des modèles ou des campagnes longues.

Suite ciblée: rendre consultables les résultats historiques d’un reçu en indiquant explicitement sa branche et sans le réattribuer au canon courant. Une nouvelle tentative fournisseur n’est pas demandée pour clore cette qualification partielle.

## Qualification finale ciblée — 18 novembre 2026

Le worktree `codex/canonical-recall-20261118` a été repris sans modification préalable; le candidat applicatif reste `326c567391208c073780382c856250fc78adb84e` (base exacte `5e008221283b102f24aa8f1183042d5df7ad9253`). Aucun code applicatif n’a été changé pendant cette vérification.

### Fil joueur après actualisation

Le reçu correct `0179be1b-18ac-4b46-9fe0-9c70c7e0ae9c` est bien celui d’Alice et contient dans son résultat privé la réponse exacte « deux journées promises, une seule accomplie », sans attribuer de responsabilité. Il appartient à la branche `ca131735-fbaf-4636-a600-add2da7ea8b7`, désormais remplacée. Après rechargement complet, le navigateur de recette montre le texte original, le personnage et l’audience, puis « Branche antérieure : cet envoi ne sera pas réattribué à votre branche actuelle » et un résumé de résultat générique. Le fil courant ne montre pas la réponse correcte. L’API de vue de cette branche répond au refus prévu `409 branche remplacée`; aucun sélecteur normal ne permet d’ouvrir cette branche. Ce n’est pas une perte du reçu, et il ne faut pas injecter son résultat dans le canon courant. C’est une limite de consultation historique côté joueur; le critère d’affichage exact dans un fil joueur actualisé reste **non qualifié**.

Observations Chromium authentifiées, après rechargement, sur 1 280 px et 390 px : aucune erreur de page ni débordement horizontal. À 1 280 px, le reçu correct montre l’avertissement de branche historique et le résumé générique; à 390 px, la ligne du reçu est repliée et le fil courant conserve le texte de l’ancienne réponse fausse. Captures complètes protégées : `/var/lib/talevyr-autonomous-gm/stage/control/canonical-recall-postreload-1280.png`, `canonical-recall-postreload-390-open.png`; relevé : `canonical-recall-postreload.json`.

### Huit fixtures comparées

Les huit cas ont été rejoués dans des processus séparés sur la base exacte et le candidat, avec des copies temporaires des modules de test et des bases exclusivement sous `stage/control` : **8 échecs sur la base, les mêmes 8 sur le candidat**, mêmes assertions et mêmes motifs. Les deux tests v260 échouent avant leur assertion métier avec `401 missing X-Table-Capability`, car leurs appels directs ne fournissent pas la capacité désormais exigée. Les six tests v281 échouent pendant la création des personnages de fixture avec `ValueError: Métier du personnage non reconnu`; le catalogue ne reconnaît pas les métiers synthétiques de ces fixtures. Ce sont des incompatibilités de fixtures historiques, pas une régression du sélecteur, mais ces huit comportements restent non couverts par ces tests. Aucun contrôle d’autorité ni assertion n’a été modifié. Les sorties comparatives expurgées sont dans `qa/artifacts/vps/canonical-recall/fixture-comparison.json`; journaux complets privés sur le VPS.

### Variante indépendante après l’ancienne réponse

Une nouvelle délégation Alice→partie, limitée à `gm_presenter`, `gpt-6-luna`, Flex et 0,02 USD, a été créée par le parcours financier normal depuis la source de développement protégée déjà autorisée. La demande naturelle a été saisie dans Chromium à 1 280 px, sans nombres attendus ni identifiant technique. Le contrôle avant envoi et la requête finale effective (33 522 caractères, SHA-256 `0c24a2e2d48529ac6d0b639956ffd5b2a8a598bdb41cce7490d36eb89edb3775`) contenaient le document correct, sa provenance, et l’ancienne réponse six/quatre comme parole historique attribuée.

Une seule tentative nouvelle a été faite : `34c9707793ce45cda6790cfa782010d9`, sur la branche contaminée `c0ae3060-6700-455a-a3b9-198736b2adbd`. OpenAI a renvoyé HTTP 429 « quota ou limite de débit »; aucun corps de réponse ni usage n’est disponible. La ligne reste `uncertain` avec sa réservation de **0,01054650 USD**, sans nouvelle tentative. Le reçu `780e75c4-ffc2-4e5d-82c6-b9b9f5810471` est durable; le résultat visible est le message neutre d’indisponibilité, sans nouvel effet canonique. Après rechargement, le joueur voit toujours le message historique six/quatre et ce message neutre, pas une réponse correcte. La variante post-erreur est donc **non qualifiée côté réponse fournisseur**; le prompt final, lui, est correctement assemblé.

Les contrôles officiels consultés le 18 novembre confirment l’identifiant `gpt-6-luna`, le traitement Flex et les tarifs actuels publiés ([fiche modèle](https://developers.openai.com/api/docs/models/gpt-6-luna), [tarifs](https://developers.openai.com/api/docs/pricing), [Flex](https://developers.openai.com/api/docs/guides/flex-processing)). Le catalogue financier isolé n’autorisait que ce modèle et le rôle ci-dessus. Depuis les 24 tentatives historiques, la recette comporte maintenant 28 tentatives : deux nouvelles dépenses connues, et deux issues inconnues conservées. Les nouvelles dépenses estimées restent **0,00101311 USD**, les réservations inconnues **0,02126450 USD**, soit **0,02227761 USD sur 0,10 USD** pour ce prolongement. Les 24 tentatives antérieures sont préservées. La facture n’a pas été consultée. Les issues inconnues restent locales et n’ont pas été envoyées à Chiasme comme coût nul; les ACK antérieurs des tentatives connues restent inchangés.

La connexion et la délégation temporaires sont révoquées; les services isolés de transport et de consommation sont arrêtés, le portail privé de lecture reste actif. Aucune fusion, publication ou modification de la bêta n’a été faite : elle sert toujours `45d605ff4d2b5d29ac189970cf4d305be4876add`. Le candidat corrige la sélection/assemblage et une réponse réelle correcte est conservée sur la branche antérieure; le rendu du texte exact après actualisation et la réponse réelle en présence de l’erreur historique restent non qualifiés. La prochaine priorité distincte est de fournir une consultation explicitement historisée des résultats de contribution sans les réattribuer à la branche courante.
