# Réparations et engagements — contrat canonique borné

Base89c63f5. Aucun appel fournisseur ; G2 non réessayée. Les quatre réponses originales de17 sont rejouées sans modification par `qa/world_consequence_diagnosis.py`. Elles n'émettaient aucun bloc de conséquence : le premier maillon manquant était la proposition structurée, pas un rejet du validateur. L'appui partiel n'est pas une réparation complète. Le jardinier sans identité stable proposait un entretien : ni acceptation ni accomplissement ne sont attestés.

## État matériel

Famille existante `location_state`, `consequenceId` stable du dispositif, `data.locationId` d'un lieu établi, `condition` explicite, `accessible` booléen facultatif et `transformations` textuelles. Un appel du moteur fournit `acting_actor_id` et `resolved_outcome` ; une phrase de réussite ne remplace pas cette autorité. Les issues success/accepted sont admises ; accepted désigne un arbitrage accepté et validé par le moteur, pas le simple freeform. Un résultat partial ne peut annoncer repaired/restored/functional/operational ni ouvrir un accès. Une accessibilité omise conserve l'ancienne valeur ; sans état précédent elle reste fausse, jamais implicitement vraie.

Les API opérateur explicitement autorisées conservent leur contrat existant. Aucun état historique n'est inféré ni migré. Un nouvel élément ou lieu suit sa voie de création/validation explicite, pas un faux identifiant dans une proposition de réparation.

## Engagement

Famille existante `commitment` ; états bornés des propositions : offered→active→fulfilled/broken. `active` signifie accepté, jamais accompli. Parties stables : `promisorActorId`, `beneficiaryActorIds`, `text`, `limits`, `conditions`, `fulfillmentCondition`/`breachCondition`. Une modification des termes exige une nouvelle offre explicite ; un groupe ne peut être engagé à la place des autres humains.

L'acceptation fournit `acceptedByActorIds` et les citations exactes `acceptanceEvidenceByActorId`. L'humain ne peut être que l'auteur courant : une offre personnelle affirmative telle que «Je peux aider aujourd’hui» est possible, sans formule magique. Question, négation ou délégation collective non autorisée ne deviennent pas une offre. L'acceptation d'un PNJ doit être positive et attribuée dans le récit publié. `offerText` conserve côté serveur la contribution humaine complète, y compris ses limites négatives ; `acceptedAtSeq` est serveur. Le fournisseur ne choisit ni ne réécrit ces champs.

L'accomplissement/rupture exige un événement canonique postérieur à l'acceptation, portant le fait correspondant à la condition. `data.evidenceEventIds` doit rencontrer la liste réellement autorisée fournie par le moteur. Un événement sans rapport, antérieur, privé pour une conséquence partagée, ou une simple phrase, ne suffit pas. Les versions historiques exactes sont consultées, pas un état reconstruit. Une assertion terminale identique ne crée pas un deuxième événement ni un deuxième effet relationnel ; changer un engagement conclu exige une revue explicite.

La règle relationnelle existante est conservée ; le coût élevé auto-déclaré par une proposition modèle ne multiplie pas son effet. Une rupture privée enregistrée par la voie opérateur n'est pas connue d'un bénéficiaire ignorant ; pas de réaction automatique de sa part.

## Consommateur commun

`canonical_requirement_met(state, requirement, actor_id='')` lit uniquement :

```json
{"family":"location_state","consequenceId":"dispositif","field":"condition","equals":"repaired"}
```

Familles/champs : location_state(condition,accessible), commitment(status). Comparaison primitive strictement typée ; pas d'expression ou chemin arbitraire. `knownByActorId` facultatif demande la version connue de cet acteur ; `$actor` désigne l'auteur fourni par le serveur. Sans ce champ, lecture de l'état objectif. La fonction ne bootstrappe pas la chronologie et ne modifie aucun état.

## Preuves et limites

`tests/test_world_consequences_contract.py` exerce réparation complète/partielle/refusée, permissions d'acceptation, parties/limites immuables, événements pertinents, idempotence, rupture privée, condition connue/objective et un second dispositif distinct. `tests/test_lot15_clues_knowledge.py` conserve les garanties de versions/audience. Les nouvelles propositions simulées structurées sont clairement distinctes des réponses originales rejouées ; elles ne prouvent pas qu'un fournisseur réel suivra le contrat. Aucun validateur universel de vérité sémantique n'est revendiqué.

Garde locale complémentaire : une négation personnelle («Je promets rien», «I offer nothing») ne constitue pas une offre. Une nouvelle acceptation attribuée à un PNJ explicitement situé ailleurs n'utilise pas la livraison technique à toute la table comme canal fictionnel. La garde ne prétend pas attester une co-localisation lorsque les positions sont inconnues ; elle ne réécrit aucun engagement ancien ni ses événements ultérieurs.

Une mise à jour de statut peut référencer les termes canoniques existants par son identité stable sans les répéter. Le minimum de forme est vérifié sur la fusion ancien+proposé, puis les gardes d'acceptation, immutabilité et événements s'appliquent normalement. Un statut seul ne crée jamais un nouvel engagement vide. Les propositions partagées ne fusionnent pas implicitement un prédécesseur privé : les termes/détails privés resteraient sinon exposés lors de la transition. Ces mises à jour passent par les voies privées explicitement autorisées ou le partage existant.
