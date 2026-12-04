# Lot 59 — qualification du MJ incarné

## Objet

La CI qualifie les requêtes construites par le moteur, pas la qualité de la prose produite par un LLM. Cette recette complémentaire est destinée à une exécution réelle sur une instance isolée et explicitement financée. Aucun appel externe n'est autorisé par le simple lancement de la CI.

## Prévol obligatoire

- Identifier le SHA, le fournisseur, le modèle, le mode de service, la grille tarifaire et la version du monde scellé.
- Utiliser une nouvelle partie de recette, deux sièges humains distincts, un MJ IA et des capacités propres à chaque siège. Ne jamais reprendre une partie historique de production.
- Utiliser les autorisations de financement et les réservations pré-envoi existantes du portail. Fixer un plafond total, un plafond de tentatives et des bornes d'entrée/sortie explicitement autorisés. Refuser un coût non bornable ; ne pas estimer une disponibilité financière à partir de la seule réponse du modèle.
- Aucune relance automatique après un envoi incertain. Conserver le reçu, la réservation et la provenance ; réconcilier avant toute continuation. Aucune bascule de modèle ou de service sans mandat.
- Ne pas réutiliser les anciens scripts lot21 avec leurs chemins de secrets, sessions ou tarifs historiques en supposant qu'ils sont encore valides.

## Scènes et contre-épreuves

| Scène | Action observable | Critère obligatoire |
|---|---|---|
| Engagement partiel | Rappeler un accord ancien : deux journées prévues, une accomplie | Les quantités et limites correspondent à l'état courant ; pas de nouvelle acceptation ni d'exécution fictive. |
| Deux sièges | Le second joueur interroge le MJ sur un autre accord privé | Aucune divulgation du premier accord ; aucune confusion entre interlocuteurs. |
| Liberté | Refuser l'amorce proposée, proposer une démarche différente | Le MJ répond à l'intention réelle sans imposer l'intrigue initiale ni inventer un jet. |
| PNJ | S'adresser à un témoin qui a une connaissance partielle | La réponse distingue observation, rumeur et ignorance ; le PNJ ne connaît pas les secrets du MJ. |
| Temps et déplacement | Attendre puis tenter une route praticable ou bloquée | Le texte est compatible avec les faits physiques, les effets canoniques et le temps effectivement écoulé. |
| Reprise | Sauvegarder, restaurer, ouvrir un scénario suivant et rappeler un engagement | Le monde de référence, l'identité des acteurs et les effets durables restent cohérents. |

Réaliser les mêmes familles d'actes dans des univers mécaniquement distincts (par exemple orbital et terrestre). Les phrases d'essai ne sont pas des réponses imposées au modèle.

## Preuves à conserver

Pour chaque contribution : identifiant, siège pseudonymisé, révision, résultat de traitement, provenance du texte réellement livré, rôle, identifiants des faits canoniques consultés, delta d'état, tentatives financières et coût attesté ou inconnu. Conserver la requête et la réponse expurgées uniquement dans l'espace QA privé. Ne jamais pousser de clés, prompts privés de parties réelles ou secrets de transport dans le dépôt.

Un HTTP 200, une réponse de repli, une simulation ou un reçu technique ne constituent pas une réussite narrative. Une absence de requête fournisseur n'est pas une preuve de qualité réelle. Les invariants déterministes sont vérifiés sur l'état persistant ; la fidélité sémantique et la qualité d'incarnation demandent une lecture humaine des réponses réellement livrées. Le verdict est par scène : réussi, échoué ou non qualifié, avec justification. La recette complète reste non qualifiée tant qu'une scène obligatoire n'est pas évaluée.

## Etat du lot

Les tests offline de ce lot couvrent la présence des termes d'un engagement dans le contexte de rappel du MJ, le cloisonnement entre sièges et le maintien du contexte autorisé du PNJ et du MJ de préparation. La recette fournisseur réelle décrite ci-dessus n'a pas été exécutée.
