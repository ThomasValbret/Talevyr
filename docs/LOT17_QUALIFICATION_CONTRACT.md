# Lot17 — contrat fixé avant génération

Date : 17 novembre2026 UTC. Base main9207896732902ba1b84ddb60f999d5337cf0eef2; aucune inférence17 avant ce contrat. Première tentative conservée, y compris préparation invalide, récupération et usage incertain. Les traces privées restent sur le VPS, les preuves versionnées sont expurgées.

## Partie et pilotage

Français, fantasy, deux sièges humains, aucun compagnon IA, MJ IA, règles compatibles existantes, vote désactivé. Mode scénario généré (fondations procédurales explicites, plan/distribution/ouverture fournisseur nouveaux si politique active). Brief court : « Dans une petite communauté de passage, une ressource commune suscite des intérêts divergents. Nous souhaitons une aventure de proximité, des discussions, des décisions libres et des engagements dont les conséquences peuvent revenir plus tard. Ton sobre, pas de violence obligatoire. » Aucun nom, solution ou chemin complet imposé. Les fiches et biographies sont confirmées avant ouverture.

Deux pilotes Codex séparés ne reçoivent que la projection et les événements autorisés de leur personnage. Le critique accède aux captures complètes et tient un journal externe d'identités, positions, possessions, engagements, relations, savoirs et objectifs. Ce journal n'est jamais injecté dans le contexte moteur. Il ne guide pas secrètement les pilotes. Ce ne sont pas deux humains indépendants.

## Observations prévues

Trois épisodes d'observation (entrée, complication, retour d'éléments/décision), environ24–36 contributions significatives, volume adapté sans remplissage. Conversation sans jet, refus et détour, choix lié à la fiche/vécu, engagement différé, lieu, information vérifiée, jet humain séparé si demandé. Deux reprises réelles : redémarrage des composants isolés puis reprise normale d'une sauvegarde. Capturer d'abord l'expérience joueur à chaque reprise. Bifurcation courte depuis le même checkpoint, deux décisions plausibles, lignage et coûts conservés. Une intention devenue obsolète est relue/adaptée ou annulée explicitement sans réémission d'une commande engagée. Si le parcours ne dépasse pas la fenêtre récente, une sonde synthétique distincte peut éprouver la sélection de mémoire; elle ne sera pas qualifiée de campagne longue jouée.

Points de capture : configuration, premier plan, distribution, ouverture, première conséquence, avant interruption, après reprise, réemploi tardif, issue. Pour chaque rupture : texte, projection, canon pertinent, requête réelle, réponse brute, validation, conséquence et effet ultérieur. Les générations rejetées restent rejetées, jamais remplacées silencieusement par une fixture.

## Grille A–H, sans moyenne

A situation/scénario; B narration/dialogue; C décision des PJ; D canon/règles; E connaissances; F mémoire/reprise; G interface; H coût/attente.

- Bloquant : empêche de poursuivre ou viole intégrité, autorité/confidentialité/décision du PJ.
- Dégradé : poursuite possible avec ambiguïté, répétition ou intervention corrective identifiable.
- Jouable : intention et résultat compréhensibles, choix effectif et continuité suffisante dans le parcours observé.
- Convaincant : plusieurs chaînes situées produisent des effets cohérents et utiles après délai/reprise, sans correction manuelle cachée.
- Non observé : absence de preuve; aucun succès déduit d'un test voisin.

Chaque verdict cite un passage/instant, pas uniquement des tests. Un refus motivé ou un échec de dé peut être jouable. Une fuite ne se compense pas par une bonne narration.

## Coût et attentes

Plafond global nouveau1USD, connexion dédiée de recette avec plafond commun1USD; délégation initiale0,65USD afin de garder au moins0,35USD pour vérifier les corrections. Comptabiliser usages estimés connus+réservations en cours/incertaines avant chaque admission; aucune remise à zéro, ancienne délégation réactivée ou clé de secours. Source de développement existante explicitement autorisée, déposée pour ce financeur synthétique par le runner; ce n'est pas un consentement personnel de Quentin dans l'interface.

Configuration initiale autorisée : gpt-6-luna Flex, aucun fallback, effort none, limites et timeout du contrat existant par fonction (préparation4096/180s, jeu1200/90s maximum transport; le moteur peut imposer une limite moindre). Attente de table pour cette recette : préparation quelques minutes, jeu asynchrone sans échéance fictionnelle automatique; ces valeurs ne sont pas des plafonds universels. Un timeout reste technique. Pas de retry caché; une tentative inconnue garde sa borne.

Sources officielles vérifiées au lancement : https://developers.openai.com/api/docs/models/gpt-6-luna ; https://developers.openai.com/api/docs/pricing ; https://developers.openai.com/api/docs/guides/flex-processing . Tarifs USD/million : Standard entrée0,10/cache lu0,01/sortie0,50; Flex entrée0,05/cache lu0,005/sortie0,25; écritures cache selon durée conservées dans le registre existant. Borne applicative prudente : octets requête+4096 au tarif cache écrit12h Standard0,25/million, sortie plafonnée0,50/million et marge. Au maximum64Ko/4096 sortie préparation donne moins0,020USD;64Ko/1200 sortie jeu moins0,018USD. Programme nominal préparation4+jeu36+vérifications4 et bifurcation4 reste sous0,88USD à ces bornes, hors réparations supplémentaires. Réservation atomique effective prime sur cette estimation; arrêter si la marge vérification disparaît. Les retries/réparations consomment le même plafond. Coûts estimés, pas facture.

## Clôture et limites

Conserver le premier essai, corriger les2–3 principales causes démontrées par des contrats réutilisables, replays et un cas différent; vérifier réellement un chemin fournisseur modifié. Revue/PR normale et publication de la seule bêta si code changé, sauvegarde fraîche, maintenance/préflight, aucun effacement des droits ou engagements. Aucun autre lot lancé. Conclusions limitées au genre/configuration/parcours effectivement observés, navigateur piloté sur VPS à distinguer de l'accès authentifié extérieur. Si un obstacle réel empêche une partie de la recette, conserver les preuves et nommer précisément le point d'arrêt.
