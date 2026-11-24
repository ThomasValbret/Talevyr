# v276 — Prompt-to-prompt de compréhension et répétition bornée

## Objectif

Ajouter au corridor `1 humain + PJ IA + MJ IA` un protocole qui empêche une
entrée incomprise de devenir malgré tout une action ou une réponse inventée.

## Réalisation

- chaîne réelle `juger la clarté → reformuler pour le destinataire` ;
- contexte de scène et contexte du PJ IA/MJ IA visé ;
- texte original public, interprétation contextualisée interne ;
- attente explicite et persistante avec répétition vers le même destinataire ;
- essais configurables de 1 à 8 ;
- vote humain `majority` ou `unanimous`, lié au siège ;
- passage automatique du tour au dernier échec ;
- retry autonome d’un PJ IA lorsqu’un MJ IA n’a pas compris son action ;
- carte de table avec question, essais restants et votes ;
- protection contre les relances MJ/PNJ, jets et passages manuels qui
  contourneraient la clarification ;
- parole hors tour incapable de figer le détenteur de l’initiative.

## Validation exécutée

Commande ciblée :

```text
python tests/test_v276_recipient_clarification_loop.py
```

Résultat : 5 scénarios réussis.

1. humain ambigu → demande d’un PJ IA → répétition claire → reformulation
   contextualisée → réponse du PJ IA ;
2. deux humains → majorité 2/2 → passage du tour bloqué ;
3. deux essais infructueux → passage automatique sans conséquence ;
4. PJ IA ambigu → demande du MJ IA → nouvelle génération plus précise → action
   IA réelle ;
5. contrat API, paramètres et interface présents.

Régression v275 exécutée avec le runner léger :

- corridor `humain → deux PJ IA` jusqu’au round 3 : réussi ;
- contrat documentaire v275 : réussi.

Contrôles statiques exécutés :

- compilation de tous les fichiers Python : réussie ;
- analyse syntaxique de `play.js` : réussie ;
- analyse syntaxique de `table.js` : réussie.

## Limite d’environnement

La porte pytest/FastAPI complète n’a pas été exécutée : l’environnement courant
ne contient ni `pytest` ni `fastapi`. Aucun test HTTP n’est donc déclaré comme
passé. Le test v276 travaille directement contre le moteur persistant réel et
le test statique vérifie le contrat de routage/UI.

