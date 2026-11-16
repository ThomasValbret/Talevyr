# Prompt 11 — contrat avant appels

Base main 29d9b2599f909d7faf4352788510b579af6c112c. Production a01c4d9, PID 235259, inchangée.

Recette automatisée Codex, deux sièges humains configurés, un PJ IA, français, genre fantastique existant. Rythme choisi : préparation par étapes, attente acceptée 1800 s, timeout par envoi 180 s; jeu à la demande, attente acceptée 900 s, timeout par envoi 90 s. Ce choix ne définit aucun plafond produit. Échéance facultative, résultat tardif retenu pour examen, aucune progression fictionnelle par horloge. Pas de secours automatique Standard, de Batch, de nouveaux outils payants ou de comparaison systématique.

Luna via Chat Completions, service_tier=flex, reasoning_effort=none. Paramètres de structure et d'amorces : contrats réels du moteur, enrichissement des éléments validés; aucune aventure écrite en dur dans le runner. Phase modèle/effort/niveau/plafond/timeout enregistrés avant transport. Les politiques collectives utilisent PATCH generation-cost, capacité opérateur et commande/révision B; incluses dans config.generationCostPolicy et sauvegardes.

Documentation officielle lue le 16 novembre 2026 :
- https://developers.openai.com/api/docs/models/gpt-6-luna
- https://developers.openai.com/api/docs/pricing
- https://developers.openai.com/api/docs/guides/flex-processing
- https://developers.openai.com/api/docs/guides/prompt-caching
- https://developers.openai.com/api/docs/guides/reasoning
- https://developers.openai.com/api/docs/deprecations

USD/million, Standard : entrée .10, cache lu .01, cache écrit 30m .125 / 12h .25, sortie totale .50. Flex : entrée .05, cache lu .005, écrit 30m .0625 / 12h .125, sortie .25. Le raisonnement appartient à la sortie totale. GPT-5 nano n'est pas une dépendance de cette tranche.

Garde globale persistante avant chaque transport : estimation haute réglée + réservations sans usage + borne du prochain envoi <= 1 USD; 80 tentatives au plus. Borne entrée en octets UTF-8 + marge 4096, sortie maximale, au tarif Standard de cache écrit 12h pour l'entrée (conservateur). Aucun retry SDK : transport urllib sans retries. Une erreur/interruption sans usage garde sa réservation. Les estimations conservatrices ne sont pas une facture. L'usage brut et le niveau réellement servi sont conservés; cache écrit et durée non rapportés restent signalés.

Les snapshots canon et projections sont historiques, séparés de la mémoire. Les requêtes capturées sont celles du transport après assemblage, jamais un prompt reconstruit. Les résultats de scénario envisagés ne sont pas des faits réalisés. Aucune capture de raisonnement interne. Requêtes de régie : propriétaire uniquement, pas capacité joueur; rendu textContent et exports échappés. Annotations hors fiction. Lectures de régie ne chargent pas le moteur.

File Chiasme schema 2 et module qa/cost_telemetry.py repris de /opt/Talevyr-openai, commit expérimental 7b29935, sans reprendre le reste de cette branche. Tests source conservés et adaptations de métadonnées documentées dans le rapport final.
