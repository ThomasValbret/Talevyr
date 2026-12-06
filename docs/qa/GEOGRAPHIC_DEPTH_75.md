# Lot 75 — densification géographique, première tranche

Base: #74 fusionnée, e8fd8f6755229cd89c252d4b193795cc1ef8c0ca.

Le pipeline de préparation existant enrichit uniquement les nouveaux mondes
procéduraux, après l'établissement des pratiques, des populations et des comptes.
Chaque ancre habitée admissible reçoit un secteur local et 2/3/5/7/9 sites
fonctionnels selon le profil. Ces valeurs sont des cibles de préparation locale,
pas un plafond de conservation. Les identifiants dépendent du monde, de l'ancre
et de la fonction. Les sites ne créent ni population supplémentaire ni stock.
Ils font référence aux pratiques et comptes de leur ancre.

La relation d'inclusion ne vaut pas autorisation de passage. Seul un milieu
local explicitement respirable/pressurisé reçoit des liaisons ordinaires
internes; les autres restent des propositions non praticables. Pas de nouvelle
liaison entre deux ancres, donc pas de contournement des barrières existantes.
Les lieux auteur, dossiers historiques et mondes scellés ne sont pas densifiés
rétroactivement. Les nouveaux faits entrent dans le sceau; les anciens inputs
de fingerprint sont conservés.

Le contexte borné est transmis aux véritables constructeurs de requêtes via
generationContext (planification, casting, ouverture, critique) et le handoff
causal du MJ. Les informations de backstage ne deviennent pas des connaissances
des personnages. La fonderie initiale précède ces nouveaux sites: elle ne peut
pas être présentée comme les ayant déjà reçus.

Qualification: CI cumulative, tests de préparation, de hiérarchie, de références,
de conservation de la population, de sélection contextuelle, de persistance et
des constructeurs de requêtes. Les tests de déplacement complet depuis le portail,
de génération de quartiers réellement distinctifs par LLM, d'itinéraires
interrégionaux, de distribution des habitants entre sites et de comptes locaux
ne sont pas démontrés dans cette première tranche. La durée de 5 minutes est une
hypothèse fictionnelle locale, non une mesure géographique. Aucun appel IA payant
ni déploiement. Ne pas considérer le lot comme qualifié avant la CI.

## Correction de la première CI

Run 47603197669 : régressions antérieures et navigateur verts ; 3/4 tests du lot. Le test de reprise hachait le reçu initial au lieu du document scellé (contrat de retour différent en reprise). La nouvelle recette vérifie reçu, empreinte, version et égalité exacte du document persistant. La recette navigateur révélait aussi une absence de densification (8 lieux) : le préfixe réel des brouillons Studio publiés est `user_worlddraft_`, distinct de `user_world_`. Ce parcours est désormais admis, sans ouvrir les mondes déjà scellés `user_worldv_`. Les assertions de publication et de génération exigent désormais les sites réellement matérialisés, leur conservation et leur admission dans le contexte. Nouvelle CI requise.
