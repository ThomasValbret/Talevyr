# Lot 85 — parcours riche via le portail et conséquences

Base : lot 84, 030e8bd070dc90c79a34161018f55aac64c1fb56, deux jobs verts.

Nouvelle recette isolée : réemploi de la préparation réelle du lot 84, avec
ticks via le portail authentifié, sélections de financement synthétiques
réelles (sans transport payé), ouverture via le portail, deux comptes et
capacités natives, dialogue avec un PNJ enrichi, proposition d'engagement
personnel du MJ soumise au validateur canonique, perte du premier accusé
après exécution, récupération par reçu natif, absence de double dispatch,
second siège non engagé, sauvegarde puis restauration via le portail,
reconnexion aux capacités, rappel du même engagement non accompli,
conservation du sceau et aucune régénération.

Limites : bootstrap natif de fixture et association initiale du portail
comme lot58 ; la sélection de financement est réelle dans les bases de test
mais la configuration native financée est un raccord synthétique explicite.
RPC in-process, réponses fournisseur scriptées aux deux frontières, aucune
inférence externe ni facturation. La recette Chromium procédurale cumulative
et la recette native riche du lot84 restent distinctes et intégralement actives.
Le nouveau test ne démontre ni la qualité littéraire, ni le transport financé,
ni un parcours Chromium riche complet. Qualification CI requise.

Aucun déploiement, aucune fusion automatique.

Ordre de fusion : #84 puis #85. La PR #85 cible main pour déclencher la CI
existante, dont le filtre exclut les branches intermédiaires. Le reçu natif
autorisé doit être achevé, et le reçu du portail doit identifier la récupération
sans nouvel envoi.
