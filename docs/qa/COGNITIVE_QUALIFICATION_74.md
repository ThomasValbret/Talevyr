# Lot 74 — qualification cognitive réelle, sous mandat explicite

## Statut et périmètre

#73 fusionnée, CI 47572942018 verte (régressions et Chromium). Monde généré,
partie, deux personnages, dialogues, question privée, dés, sauvegarde unique,
restauration et nouvelle intervention réellement exécutés. Aucun appel LLM.
Le lot 74 ne peut pas attribuer une note cognitive à ces données.

Ce lot ajoute un banc opérateur, **pas une autorisation financière**. Aucun
montant, modèle, compte, clé ou durée n'est choisi à la place du propriétaire.
L'exécution réelle reste bloquée tant qu'un mandat séparé et une instance
isolée ne sont pas provisionnés. Ne jamais utiliser un ancien mandat lot21.

## Installation et prévol (opérateur)

1. Créer une instance dédiée `/var/lib/talevyr-lot74-<id>/control` et
   `spaces`, HTTPS loopback avec CA locale de confiance, transport privé
   `control/transport/provider.sock`, moteur et worker réels. Utiliser le SHA
   livré pour tous les services et l'attestation de service existante.
2. Deux comptes synthétiques distincts, deux nouvelles campagnes à deux PJ,
   univers réellement différents (p. ex. orbital et terrestre), MJ IA.
   Créer les parties via le portail, sans préparer ni lancer. Inviter le second
   joueur dans chacune. Le dossier de preuve ne doit jamais être dans Git.
3. Après autorisation explicite, déposer une connexion et créer deux
   délégations temporaires dans le portail. Une seule sélection par rôle,
   modèle et service uniques. Ne pas utiliser de partage ni de fallback.
   Le fichier privé mode 0600 doit être présent avant de démarrer le transport,
   avec `TALEVYR_COGNITIVE_MANDATE=/.../mandate.json` et
   `TALEVYR_APP_SHA=<SHA exact>`. Le test de prévol lit l'attestation du vrai
   socket authentifié. La nouvelle politique ne confère aucun droit financier.
4. Format du mandat: version=1, authorizationRef (référence vérifiable au
   consentement), applicationSha, space (UUID), parties (objet deux UUID de
   partie vers leurs UUID de délégation), model, serviceTier, expiresAt (ISO
   8601 avec fuseau), ceilingUsd (USD décimal), maxAttempts (1..200),
   maxWireBytes (1024..64000), maxOutputTokens (64..8192), roles (les huit
   rôles obligatoires world_foundry, creative_critique, scenario_plan,
   npc_and_cast, opening_frame, gm_presenter, npc_director, rules_arbiter;
   companion_director facultatif). Modèles actuellement bornables par le
   calcul financier existant: gpt-6-luna et gpt-5-nano. Les limites doivent
   être choisies et les tarifs vérifiés par le propriétaire/opérateur.
5. Le transport vérifie atomiquement le plafond agrégé, le nombre de
   tentatives, les bornes, le SHA, l'expiration et la sélection réelle avant
   réservation puis avant engagement. Aucun nouvel envoi après une tentative
   échouée, ouverte ou à coût inconnu. Une répétition déjà terminée ne
   redéclenche pas de transport. Les réservations non envoyées restent à
   réconcilier, pas à effacer. En dehors de ce mode opt-in, la politique
   existante est inchangée. Les prix restent des estimations locales, pas
   des factures; aucun prix fournisseur courant n'est attesté ici.

## Exécution

`python qa/lot74_cognitive_recipe.py --mandate ... --accounts ... --plan ... --control ... --spaces ... --transport ... --url https://localhost:<port> --ca ... --output ... --phase prepare --execute-authorized-real-inference`

Comptes privés JSON: owner/player, chacun name/password. Phase prepare :
plan indexé par UUID de partie, avec uniquement bios (owner/player). Le banc
confirme les fiches et prépare par ticks publics; il exige les tentatives
réelles de fonderie, critique, plan/cast/ouverture (sonde de validation
exclue), le scénario accepté et conserve les preuves privées. Examiner la
sortie prepared-summary.json et les états de préparation avant de construire
les actes suivants. Ne pas utiliser un monde déjà scellé pour cette recette
des cinq générateurs.

Phase play : même commande avec `--phase play --preparation-evidence <dossier
prepare>`, nouveau dossier de sortie et nouveau plan contenant uniquement
scenes (objets name, who, kind, expression, text, expectedFacts). Familles
obligatoires: recall_partial, private_other, decline_hook, npc_knowledge,
movement, resume_recall (dernier). Des scènes d'établissement des accords
peuvent précéder leur rappel; l'opérateur doit lire les effets avant de
prétendre qu'un engagement a été pris. Si le plan ne correspond pas au monde
ou aux résultats, arrêter sans inventer des prémisses. Le fichier résumé,
le registre financier et le sceau doivent correspondre avant la reprise de
recette; aucune reprise automatique d'un envoi échoué ou incertain.
Le script ouvre la table, soumet des contributions via la file, sauvegarde/
restaure, rejoue une intervention. Chaque réponse est conservée avec état
avant/après, reçu et tentatives financières liées à la commande. Le banc
arrête au premier refus ou absence de preuve, sans répéter la demande.
L'opérateur arrête les producteurs et révoque ses délégations temporaires en
fin de passe. Le script ne modifie pas les droits financiers.

## Grille de qualification, à appliquer aux réponses réellement livrées

| Axe | Preuve mécanique | Lecture sémantique obligatoire |
|---|---|---|
| Fonderie et critique | Captures réelles, références et faits acceptés | Géographie, institutions et histoire non interchangeables |
| Planification | Fils causaux transmis et utilisés, situation ouverte validée | Intrigue organique, sans scénario forcé |
| Casting | Identités et lieu stables, connaissances attribuées | Voix, motivations, ignorance crédibles |
| Ouverture | Référence de lieu acceptée, présence des PJ | Prose incarnée, aucune décision à leur place |
| Rappel partiel / deux sièges | État canonique et isolation des audiences | Quantités exactes, pas de fuite ni engagement fictif |
| Refus / route | Intention reçue, résultat et delta attestés | Alternative plausible, respect des contraintes |
| Sauvegarde / reprise | Nouvelle branche, histoire et sceau identiques | Rappel cohérent après reprise |

Noter chaque scène réussi/échoué/non qualifié avec identifiants de preuves,
pas de moyenne qui masque une fuite ou un fait inventé. Un HTTP 200, une
réponse de repli, une tentative non appliquée ou un fixture ne suffisent pas.
Le runner n'évalue pas la prose; verdict initial non qualifié. La continuité
jusqu'au scénario suivant et l'établissement des engagements/effets du lot59
demandent des actes supplémentaires attestés par un opérateur; ce banc ne
prétend pas les avoir exécutés. Aucune exécution réelle faite dans ce lot.

## Densité géographique

Dette fonctionnelle conservée avant consolidation finale: 8 lieux du profil
medium, 5 habités, 175 habitants estimés, 16 fiches individualisées. Reprendre
le générateur hiérarchique, les routes et leurs dépendances physiques; définir
des niveaux de détail distincts et une admission contextuelle au prompt,
sans modifier les mondes déjà scellés. Ce lot n'augmente pas la carte.

Revision: financial validation uses explicit exceptions (also under Python -O); a protected mandate descriptor rejects symlinks/non-regular files and oversized data. The real recipe separates preparation from play, so a scene plan is not guessed before the model produces the world. The offline two-party concurrent reservation test exercises the aggregate limit, not merely two commands in one party. The new stage runner is compiled in CI but cannot be cognitively qualified without actual funding and isolated services.
