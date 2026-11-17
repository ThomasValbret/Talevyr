# Lot14 — financement par partie et régie

Base9df18386a70a0aaf75b34725bc1756e131a53742; branche `codex/lot14-financement`. Candidat publié prévu `bc8f08f4a194e13585f7e038f69efb3dced5ca0c`. Les preuves de parcours sur3bd1909 restent attribuables aux fichiers fonctionnels inchangés; bc8 ajoute uniquement la conservation de provenance SIMULATION lors d'une erreur sans réponse, vérifiée par régression ciblée. La publication effective est consignée séparément après préflight.

## Parcours et autorité

Depuis le portail, créer une partie (identifiant durable avant génération), ouvrir **Financement**, déposer sa connexion sous alias dans l'instance choisie, vérifier le récapitulatif puis consentir à une délégation. L'organisateur sélectionne explicitement délégation/modèle/mode pour chaque fonction. Le dépôt seul, la régie et une sauvegarde ne financent rien. Aucune clé globale ou autre financeur ne sert de secours. Une préparation sans financement attend une décision; une reprise explicite ne régénère que le travail inachevé.

| Profil | Financement et coûts | Régie narrative |
|---|---|---|
| Financeur membre de la partie | Ses connexions, consentements et dépenses; historique indépendant du partage joueur | Non, sauf habilitation MJ distincte |
| Organisateur | Organisation, moyens consentis et coûts de sa partie; aucune lecture de clé | Non |
| Joueur participant | Coûts de sa partie seulement si partage actif; peut consentir ses propres moyens | Non |
| MJ explicitement habilité | Droits financiers ordinaires de son compte | Sa partie, ses branches et instants capturés |
| Superadministrateur | Audit distinct; aucun financement personnel implicite | Audit autorisé, projection joueur inchangée |

Les contrôles portent aussi sur les appels directs, détails et exports; compte, appartenance, branche et habilitations sont relus aux retours sensibles. Le partage retiré efface les données de l'écran à réception du refus. Une restauration de fiction ne restaure pas les droits ou délégations révoqués. Une copie de partie n'hérite pas des financements.

## Tentatives, transport et reprise

`finance.sqlite` étend les mêmes `regie.attempts` avec un contexte1:1 en nano-USD. La transaction d'admission attache `control.sqlite` : droits, partie, branche, auteur, sélection et plafonds connexion/délégation sont vérifiés ensemble. Elle est fermée avant le réseau. Les moteurs Docker sont sans clé et `network=none`; un socket privé authentifie l'instance et rejoint le seul endpoint OpenAI texte fixé par le serveur. Aucun proxy fournisseur n'est exposé au navigateur.

| État | Sens financier |
|---|---|
| reserved | Borne retenue, absence d'envoi encore établie |
| engaged | Admission durable avant transport; un crash conserve l'engagement |
| completed | Réponse conservée; coût connu ou usage encore inconnu, distincts |
| uncertain | Erreur sans usage attesté; réservation conservée |
| not_sent | Absence d'envoi établie, réservation libérée; aucun coût fabriqué |

Le coût connu remplace la réservation de la même tentative. Toute nouvelle inférence reçoit une autre tentative. Une réponse perdue retrouve son reçu; un engagement incertain n'est pas renvoyé automatiquement. Une commande appartient à son auteur et à sa branche. `eligible` signifie réponse financièrement admissible; son application fictionnelle se vérifie dans les captures/validateurs canoniques, jamais dans le seul HTTP200. Un résultat tardif incompatible reste conservé sans application.

Tarifs datés, requête finale, borne et usage brut sont conservés. USD uniquement, modèle Luna et modes Flex/Standard sélectionnés explicitement; aucun outil payant. Voir les sources officielles et les paramètres dans [le contrat](LOT14_FINANCEMENT_CONTRACT.md). Les estimations ne sont pas des factures; l'entrée hors cache lu est estimée prudemment au tarif maximal d'écriture12h lorsque le détail manque. Le raisonnement est déjà inclus dans la sortie totale.

Les quatre vues de coûts et les dépenses personnelles lisent cette autorité. Les archives antérieures restent à leur source et sont fédérées par identifiant de tentative, sans duplication ni attribution inventée. Chiasme reçoit uniquement des métadonnées financières via l'outbox existante, avec ACK durable. Un usage inconnu reste local jusqu'à clarification : le remplacement distant d'un événement inconnu déjà acquitté n'est pas qualifié. La livraison réseau de l'outbox est explicite (`python -m beta.finance_telemetry --flush`, environnement protégé existant); les budgets ne dépendent pas de sa disponibilité.

## Régie utilisable

`/regie?space=UUID&party=UUID` propose branche, run et instant capturé; lien précis `#step-ID`, annotations et exports HTML autonome/JSON protégés. Les panneaux présentent scénario accepté, fiches, positions, objectifs, contributions, requêtes effectives, réponses, validations et différences canoniques. Les données longues sont dépliables. « Non capturé » remplace toute reconstruction historique incertaine. Temps réel, durée d'inférence, révision et temps fictionnel restent distincts. Les annotations techniques sont expurgées avant persistance; elles n'entrent pas dans les mémoires des personnages.

## Preuves et limites

Recettes : `qa/lot14_recipe.py` (deux vrais moteurs, fournisseur seul simulé), `qa/lot14_crash_recipe.py` (crash réel du transport isolé), `qa/lot14_real_recipe.py` (étapes OpenAI contrôlées), scripts navigateur `qa/lot14_*browser.cjs`. Données privées sous `/var/lib/talevyr-lot14/`, configurées avant import; aucune campagne historique copiée dans ces comptes. Exécuter ces recettes exige leur environnement isolé exact, pas les données publiées.

Les refus et échecs initiaux sont conservés : réponse de simulation ancienne rejetée par le validateur, réattribution de commande à un autre auteur, annotation technique contenant un cookie, débordements mobiles sur UUID/alias réels. Aucun validateur métier ou d'autorité n'a été affaibli. La préparation initiale pouvait valider un repli local pendant que la configuration IA attendait son financement : les workers et lectures bêta ne valident désormais plus ces étapes, seules les commandes explicites de préparation le font. Les checkpoints compatibles déjà validés sont préservés.

Recette réelle : une partie synthétique, six contributions pilotées par Codex, huit tentatives OpenAI Luna Flex, estimation haute0,004484125USD, aucune réservation restante, huit ACK Chiasme durables. La préparation réelle a réutilisé son plan et sa distribution procéduraux locaux; validation fournisseur et ouverture sont réelles, ainsi que les six réponses MJ. Le correctif d'attente de préparation est ensuite vérifié sur fournisseur simulé avec les trois phases réellement transportées. Ne pas présenter ce cas comme une conception complète de scénario réalisée par OpenAI sur le candidat final.

| Contribution | Observé | Verdict |
|---|---|---|
|1 : échange avec un PNJ présent | Réponse pertinente, sans effet mécanique revendiqué | Utilisable dans ce périmètre |
|2 : examen du passage | Informations narratives enregistrées; aucun indice structuré démontré | À compléter pour un usage mécanique des indices |
|3 : départ vers un trajet non référencé | Mutation non confirmée, position conservée | À reprendre; protection canonique conservée |
|4 : formulation de souhait de voyage | Aucune position modifiée | À reprendre; intention/formulation ambiguë |
|5 : intention déclarée de déplacement | Arrivée canonique à Gué des cendres, autres acteurs préservés | Utilisable |
|6 : réemploi d'information après reprise | Continuité au bon lieu, réponse et historique conservés | Utilisable; pas de nouvel effet mécanique revendiqué |

La cause précise du rejet3 est à départager à partir du validateur et de la proposition capturés; la cible proposée était un trajet non référencé. Aucune réussite n'a été forcée, aucun jet requis n'a été lancé automatiquement. Les captures privées permettent d'examiner ces défauts. La qualité narrative générale et la mémoire structurée des indices ne sont pas qualifiées.

Chromium observé depuis le VPS, bureau1280 et390px, sur HTTPS de recette local à certificat interne : consentement distinct, révocation, quatre vues, régie à deux instants/branche historique, jeu et position. Aucun parcours authentifié extérieur indépendant revendiqué. La bêta publique conserve son HTTPS existant; sa vérification post-publication est séparée. Pas de vente de crédits, fine-tuning, atelier enrichi ou ordonnanceur général.
