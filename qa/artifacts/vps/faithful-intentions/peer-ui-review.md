# Relecture bornée du candidat 6b7a9d1

Contrat revu : choix navigateur → réception durable → interprétation centrale → arbitrage moteur. Aucun module applicatif modifié par cette relecture. Aucune base ni service vivant consulté. Probes purs du classificateur dans `peer-ui-review.json`.

## Points confirmés par lecture

- UI transporte `expressionMode` et `expressionClass:auto`, sans classer le texte. Le draft conserve ce choix dans son contexte auteur/espace/partie/branche/personnage.
- `beta/contributions.py` interprète le texte déjà expurgé à l'admission, persiste décision et payload sous transaction courte. La précision reste `needs_confirmation` avant dispatch. La reprise utilise le mécanisme de succession explicite.
- Legacy conserve `legacy_non_attested` ; aucune provenance explicite inventée.
- Le moteur utilise le même interpréteur et refuse une classe préparée incompatible. Son arbitrage conserve les contrôles de règles : Action n'octroie pas une réussite. Le texte complet reste disponible, y compris les paroles.
- L'influence sociale conserve une cible mécanique lorsqu'elle était seulement adressée. La sélection Parole ne dispense pas de l'opposition sociale.
- Les questions de clarification et les extraits de reçu sont rendus comme texte, jamais HTML.

## Défauts reproduits dans le classificateur

1. **Question sociale traitée comme tentative.** « Que dois-je dire pour la convaincre ? » et « Comment pourrais-je procéder pour le convaincre ? » deviennent `declared_intent/ready` même en Parole. `social_aim` trouve `pour la convaincre` sur la forme non interrogative filtrée insuffisamment ; sa décision précède la garde de question. Attendu : réponse de connaissance/parole ou précision, sans tentative de persuasion immédiate.
2. **Citation pure en Action.** « « Je répare la vanne. » » demeure parole en Auto, mais Action produit `declared_intent/ready` avec citation comme intention. Le fallback explicite ne reconnaît pas qu'il ne reste aucune assertion hors citation. Attendu : précision avant tentative.
3. **Portée future sur plusieurs clauses.** « Demain, je répare la vanne puis je teste le mécanisme. » devient une tentative actuelle de test. Le marqueur futur est abandonné lors du passage à la clause après `puis`. Attendu : projet ou précision, pas test exécuté maintenant.
4. **Condition explicite en tête.** « Si tu apportes les pièces, je répare la vanne. » devient une tentative actuelle. L'ambiguïté reconnaît `si je`, pas cette condition d'autrui. Attendu : engagement/projet ou précision ; ce module ne doit pas accomplir un effet immédiat.

Les probes ne prouvent pas une mutation canonique erronée : parseurs et validateurs peuvent encore refuser les effets. Ils établissent néanmoins une interprétation de départ incorrecte, susceptible de produire une opposition, un jet ou une narration hors intention. Une correction bornée de ces contrats puis le rejeu de ces mêmes probes suffit ; aucun moteur général de compréhension n'est demandé.

Témoin conservé : « Je dis à Aster que je vais la convaincre. » reste parole en Auto et demande une précision en Action.

## Limites

Relecture statique et probes locaux, pas une nouvelle recette navigateur ou fournisseur. La protection de présence, l'idempotence moteur et les suites natives citées par l'intégrateur n'ont pas été rejouées dans cette relecture. Dépense : 0 USD.
