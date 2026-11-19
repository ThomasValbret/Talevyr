# Requalification ciblée du rappel canonique

Base distante vérifiée : `5e008221283b102f24aa8f1183042d5df7ad9253`. Candidat de code de rappel : `326c567391208c073780382c856250fc78adb84e`. Complément local de reçu historique : `8d00724606dded667b49c99aa1032d3fdbdccc22` (puis ajout des fixtures dans `c957bb03caea2398d87ec57d2ea7f8281e6e387e`). La bêta n'a pas été vérifiée ni modifiée dans cette passe; le dernier relevé conservé indique `45d605f`.

## Cause et état de la correction

Dans la tentative historique `gm_presenter`, la question était traitée par `_append_conversation_reaction`, mais ce chemin appelait `canonical_temporal_prompt_frame` sans question courante. Le sélecteur basé seulement sur récence écartait l'ancien indice avant la limite de faits; en outre, la représentation générique de dictionnaire pouvait tronquer le contenu utile du document. Le prompt final ne contenait pas le texte documentaire, alors que le fait existait dans le canon et le savoir autorisé. C'est une cause d'assemblage/sélection confirmée, non une preuve d'incapacité du modèle.

Le candidat transmet la requête au sélecteur, filtre d'abord par connaissance autorisée, classe avant le plafond, réserve jusqu'à trois correspondances directement pertinentes et remplit les autres emplacements par récence. La représentation est déterministe et conserve texte, nature, libellé, version et provenance. Le cadre demeure borné : jusqu'à cinq faits et trois événements; sur le cas de référence le cadre mesuré faisait 3 606 caractères et le prompt final historique de prévol 13 162 caractères. Pas de mémoire parallèle ni d'injection du canon complet.

## Tableau de preuve

| Niveau | Observation | Verdict |
|---|---|---|
| Historique réel | La réponse six/quatre est conservée comme parole historique attribuée; le document canonique porte deux journées promises et une accomplie, sans équipe responsable. | Échec d'origine confirmé; la réponse erronée n'est pas promue en fait. |
| Prévol final déterministe | Le chemin conversationnel assemblé contient question, référence/version, contenu correct et provenance avant envoi. Zéro transport et zéro mutation. | Raccordement d'omission corrigé sur le candidat. |
| Réponse contrôlée | Le nouveau test fournit 2/1 au point de transport, vérifie le texte renvoyé au parcours conversationnel, confirme que la réponse contradictoire reste attribuée, exclut le savoir privé de Bob et vérifie qu'aucun fait/événement canonique nouveau n'est créé. | Comportement déterministe vérifié; simulation, pas preuve fournisseur. |
| Appel réel antérieur au candidat | Le rapport existant contient une réponse correcte réelle lorsque l'ancien contenu était absent du prompt. Elle est non probante seule pour la sélection, mais est compatible avec le nouveau prompt riche. | Observation réelle utile, pas requalification post-erreur. |
| Variante réelle post-erreur | La tentative conservée avec l'ancienne réponse dans la branche a reçu HTTP 429, classe `quota_or_rate_limit`, sans corps/usage. La réservation reste inconnue à 0,010718 USD. Une seconde tentative 429 déjà inscrite conserve aussi 0,01054650 USD. | Non qualifié côté réponse; aucun retry dans cette mission. Impossible de départager quota projet, limite débit ou capacité temporaire avec les preuves disponibles. |
| Consultation historique | Après rechargement antérieur, le reçu existait mais le joueur ne voyait qu'un résumé générique; la branche remplacée refusait légitimement la lecture de projection courante en 409. La lecture ne doit pas modifier le canon. | Lacune d'affichage démontrée dans le rapport; le candidat local projette désormais un résultat autorisé en lecture seule. |
| Test de projection du reçu | Test synthetic vérifie le résultat pour le propriétaire, marque la branche historique et la simulation, masque état natif/prompt/debug, refuse l'autre siège (404), et n'émet aucune action. | API/projection testée; rendu navigateur du nouveau code non qualifié. |

La projection `player_result` expose uniquement le texte de réponse sauvegardé (ou un état explicite sans réponse) et une provenance limitée. La branche historique est indiquée, aucune action d'ouverture ou d'actualisation de fiction n'est proposée, l'identifiant de branche ne peut pas la rendre courante. Le test ne prouve pas la bonne présentation visuelle après actualisation, restauration et changement de siège dans un navigateur. Les observations Chromium historiques ont constaté l'ancien résumé générique, pas le nouveau code.

Tests ciblés sur le candidat : 7 tests de prompt/rappel, dont le témoin contrôlé; ensemble rappel + 8 fixtures + projection historique = 19 passed; lot16/17 ciblé = 27 passed. Résultats détaillés dans `qa/artifacts/vps/lot18/canonical-recall-requalification.json`. Aucun appel fournisseur, aucune modification de registre financier, aucune nouvelle dépense. Les deux réservations inconnues historiques sont conservées.

**Verdict : qualification déterministe du chemin et de l'API de reçu historique acquise dans ce périmètre; qualification fournisseur de la variante contaminée et observation navigateur du nouveau rendu non acquises.** Pas de merge, publication ni redéploiement proposé avant ces deux éléments et revue des candidats.
