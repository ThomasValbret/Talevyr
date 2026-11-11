# v274 — Un humain, plusieurs PJ IA, MJ IA

Le mode solo humain est désormais un contrat produit explicite.

Configuration prise en charge et testée :

- `humanPlayers: 1`
- `aiPlayers: 2` dans le corridor fournisseur (la plage backend reste 0 à 6)
- `gmMode: ai_gm`
- un seul siège humain à rejoindre
- PJ IA automatiques dans l'ordre des tours
- MJ IA validé par fournisseur
- progression jusqu'au deuxième round

L'interface de création explique désormais que les PJ IA sont distincts du MJ IA.
Le mode multijoueur humain reste disponible ; ce changement n'impose pas une limite
globale d'un seul humain, il garantit le fonctionnement du mode solo demandé.

Validation :

- tests ciblés v271 + v274 : `4 passed`
- porte de release JDR : `96 passed`
- smoke HTTP : scène résolue en 5 tours et sauvegarde distincte créée
