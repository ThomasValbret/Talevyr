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

## Publication effectuée le17novembre

PR#16 fusionnée normalement, main fonctionnel `1246128a648b92b391b58162ccf04e26f3b731d3`. Application servie **bc8f08f4a194e13585f7e038f69efb3dced5ca0c** depuis `/opt/talevyr-beta-releases/bc8f08f4a194e13585f7e038f69efb3dced5ca0c`; image `sha256:af267326a4cf8125f183df29f0d4a04622a3c27ac7c4570fadfccced9ce01c91`. Portail PID1608164 (01:03:32UTC), transport PID1607976 (01:03:29UTC), deux moteurs sans réseau/clé et ressources web vérifiés séparément. DNS, proxy et certificat publics existants conservés.

Sauvegarde fraîche protégée : `/var/backups/talevyr/prompt13/sealed-20261117T010018Z-2424de9d`, intégrité de restauration vérifiée. Les11sessions(8+3), biographies/historiques/révisions,5comptes,4appartenances,7participations,7sauvegardes et les capacités du contrôle sont identiques au snapshot. Aucune délégation ou clé globale créée. Le compte personnel Quentin et son activation restent inchangés et n'ont pas été utilisés.

Premier préflight refusé : un test du transport n'avait pas isolé `store.ROOT` avant le démarrage TestClient. Il avait créé un fichier technique d'identité sous root dans le répertoire bêta. Cette écriture identifiée est conservée en preuve privée; le test utilise maintenant un répertoire temporaire,8contrôles réussissent sans modifier l'identité vivante. La maintenance est restée fermée; même candidat relancé après archivage de ce fichier, sans restauration de données ou de droits. Préflight final0erreur, prêt après0,706s.

Maintenance observée à01:00:18,497UTC; preuve de réouverture écrite à01:03:33,876UTC, soit environ195s. La sonde bornée180s s'est arrêtée avant la fin : ce dernier horaire est une borne provenant de la preuve locale, pas une mesure extérieure de disponibilité. La sauvegarde elle-même a pris2,567s. Les erreurs et temps transitoires sont conservés, pas effacés du bilan.

Après publication, Chromium sur le nom public avec HTTPS vérifié,1280et390px : connexion normale d'un compte synthétique déjà autorisé, portail, financement, ressources du bon SHA, zéro erreurJS; visiteur401pourfinance/régie, routes historiques404, organisateur403pourexportnarratif, aucun financement par défaut. Les quatre vues et la régie à deux instants sur les données réelles ont été exercées sur l'instance privée3bd1909, dont ces ressources sont identiques au candidat publié. L'outil web extérieur n'a pas pu joindre le domaine; aucun parcours authentifié extérieur indépendant n'est revendiqué.

Production historique PID235259 et recette historique PID628222 inchangées; configuration Caddy identique. Les recettes14 gardent leurs données : huit tentatives OpenAI connues,0,004484125USD estimés,0réservation et huit ACK; staging32tentatives simulées dont une réservation incertaine0,0049815USD conservée après crash. Toutes les délégations de recette sont révoquées. Ces montants ne sont ni une facture ni un crédit fournisseur disponible.

### Consultation privée des preuves réelles

La bêta expose `/finance` et, pour les MJ habilités/superadministrateur, `/regie?space=…&party=…`. L'organisation ou le financement n'habilite pas à la régie. Quentin utilise sa procédure d'activation existante pour son propre accès; aucune activation n'a été faite à sa place.

L'exemple réel reste volontairement séparé des parties publiées. Depuis un poste opérateur : `ssh -L 18435:127.0.0.1:18435 root@srv2084640.hstgr.cloud`, puis `https://localhost:18435/regie?space=68fd4526-48d4-49a5-b237-3eb2181bfb12&party=4fd7ba14-f7c4-4e58-a4c2-7b6428661eed`. L'identifiant d'espace et le compte synthétique se retrouvent dans les fichiers privés `/var/lib/talevyr-lot14/real/control/real-recipe-context.json` et `qa-accounts.json` (root0600); ne pas publier leur contenu. Ce HTTPS local utilise un certificat interne, distinct du certificat public valide de la bêta. Exports autonomes protégés : `regie-export.html` et `regie-export.json` dans le même répertoire. Leur consultation n'autorise aucune nouvelle inférence.

### Mise à jour et retour

Utiliser l'outillage qualifié de cette release : `deploy/beta/backup.py`, puis `deploy/beta/install.py SHA IMAGE` sous maintenance, jamais l'ancien installateur de l'archive13. Pas de copie du seul fichier SQLite en WAL. Le snapshot conserve contrôle, registre financier, fichiers de clés protégés, outbox et volumes. Une nouvelle publication réutilise les données actuelles; aucune ancienne sauvegarde de fiction ou d'autorité n'est restaurée automatiquement.

En cas de préflight refusé : conserver la maintenance, les données et engagements courants, diagnostiquer puis relancer un candidat qualifié sur ces données. Ne pas rouvrir une ancienne version sans garde financière. Un retour de code n'autorise pas un retour des droits, clés ou dépenses; préserver l'état postérieur avant toute restauration nécessitant une décision distincte.

Suite recommandée : indices canoniques et validation des propositions de lieux, puis contributions durables/audiences; résoudre les issues financières inconnues avec preuve d'usage avant libération. Aucun de ces chantiers n'a été lancé ici.
