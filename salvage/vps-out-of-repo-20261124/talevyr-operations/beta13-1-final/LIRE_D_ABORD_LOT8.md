# Talevyr — lot 8 complet

Ce dossier contient l’application complète, reprise de l’archive livrée du lot 7. Il ne nécessite ni patch, ni ancien dossier. Les corrections de préparation, de fournisseurs, de fiches, d’actions libres et de plateau de dés des lots précédents sont incluses.

## Installation

1. Arrêtez l’ancien serveur.
2. Décompressez l’archive dans un nouveau dossier ; ne recopiez pas l’ancienne base de données.
3. Ouvrez un terminal dans `Talevyr-UI-Lot8`, puis lancez **sans sudo** :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Dans le gestionnaire navigateur, utilisez **Installer / préparer**, puis **Lancer**. Si le navigateur ne s’ouvre pas, utilisez l’adresse indiquée dans le terminal. La préparation se trouve normalement sur `http://127.0.0.1:8000/play`.

Python 3.11 ou supérieur est nécessaire. Les dépendances se téléchargent à l’installation ; les modèles locaux ne sont pas inclus. Aucun nouveau paquet de production n’a été ajouté. La base SQLite est initialisée automatiquement.

## Ce qui change à la table

**Une opposition sociale avec un joueur humain attend les deux participants.** Après le jet de la tentative, le premier résultat est conservé et la cible reçoit sa demande de défense. Le tour et les conséquences attendent son clic. Un rafraîchissement ne relance pas les dés. La défense d’un PNJ reste un jet secret géré par le moteur.

Les participants peuvent utiliser **Suspendre cette opposition**, ou **Tour fini**, pour clore l’attente sans conséquence mécanique. Les dés déjà lancés restent au journal ; l’annulation ne transforme pas le premier résultat en réussite. Les actions mécaniques suivantes attendent la fin ou la suspension de l’opposition. La parole et les questions privées restent disponibles.

**Un résultat social ne choisit pas les paroles du joueur.** Il ne dévoile pas automatiquement son secret, ne crée pas un engagement à sa place et ne réécrit pas sa loyauté. Le résultat des règles est annoncé ; le joueur décide de sa réponse. Les coûts et effets mécaniques prévus par les règles restent applicables lorsque les deux jets sont résolus.

**Les échanges peuvent se faire sans menu.** Une question comme « Où est la sortie ? » est traitée comme une parole. Une adresse comme « Ari Ash, tu viens avec moi ? » peut reconnaître le nom d’un personnage présent. Si le destinataire est humain, le logiciel lui laisse répondre : le MJ ne lui invente pas une réplique et ne sélectionne pas un PNJ pour le remplacer. En cas d’homonymie ou d’ambiguïté, les aides facultatives permettent toujours de préciser le destinataire.

**Le rythme est visible et réglable.** Le sélecteur propose 15, 45, 75 ou 120 secondes de lecture. Le choix normal reste 45 secondes ; une réponse longue peut justifier davantage. Le délai commence après réception de la réponse. Le statut précise si la table attend un jet, une clarification, la fin de la saisie, un tour humain ou le temps de lecture. Vous pouvez écrire pendant cette pause. Le réglage est partagé par la table et enregistré avec la partie ; un changement ne raccourcit pas silencieusement la pause déjà commencée.

## Fiabilité et confidentialité

- Un joueur ne peut plus lancer la demande d’un autre siège en fournissant son identifiant, imposer un résultat au serveur ou lancer un jet secret du MJ.
- Les réponses aux commandes et leurs répétitions ne renvoient plus l’état canonique complet aux joueurs. Les profils d’opposition cachés et les préparations restent côté MJ.
- Le plateau affiche le résultat de votre personnage, y compris lorsque la dernière résolution globale concerne l’autre participant.
- Les longues répliques de PNJ répétées à l’identique sont rejetées dans la limite de reprises déjà prévue. Un échec n’est pas remplacé par une parole inventée.
- L’ouverture initialise la pause des compagnons avant les premiers messages. Les actualisations reçues dans le désordre ne font plus reculer la révision connue du navigateur.

## Limites à connaître

Les tests utilisent des fournisseurs simulés ou un MJ humain. Aucun appel payant à un modèle réel n’a été effectué. Les parcours HTTP utilisent les vraies pages et scripts dans jsdom ; cela ne vérifie pas le rendu graphique ni le son dans Chrome. La qualité littéraire et le comportement sur une longue partie réelle restent à évaluer.

Ce lot ne termine pas l’arbitrage des actions secrètes entre groupes séparés, ni toutes les paraphrases possibles en langage naturel. Le contrôle de répétition repère des copies textuelles longues, pas toutes les reformulations d’une même idée. Deux actions simultanées qui modifient réellement la situation peuvent encore demander de relire puis renvoyer une déclaration ; le brouillon est conservé et le motif affiché.

- [Détail des changements et de leur validation](TALEVYR_UI_LOT8.md)
- Résultats automatisés : `qa/artifacts/lot8/results.json`
- Reproduction : `python3 qa/run_lot8_checks.py`, dans un environnement de développement avec les dépendances de l’application, pytest et jsdom accessible à Node.
