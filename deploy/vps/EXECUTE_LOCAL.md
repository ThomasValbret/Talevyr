# Exécution locale du 16 novembre

`execute_local.py` enveloppe le switch figé du lot J sans modifier l'application ni ses scripts. Il vérifie le manifeste, prend un verrou exclusif non bloquant dans le répertoire work du plan et ajoute `PrivateNetwork=yes` à la seule unité transitoire de stage. Le contrôleur entre dans cet espace pour l'ensemble du probe, y compris configure/login, puis revient au réseau hôte. La publication reste sur le listener préparé 127.0.0.1:8000. Aucune modification du proxy ou du pare-feu.

Le PID systemd peut être visible avant la création de son réseau privé : le contrôleur attend un inode réseau distinct avant toute connexion. Validation sur copie : stage complet, hôte incapable de joindre le stage, namespaces distincts, bootstrap normal, publication et refus d'un second contrôleur concurrent. Deux échecs de développement conservés dans le rapport : appel admin initialement hors namespace, puis course sur création du namespace; tous deux avant toute suspension production.

Commande de production : même plan et mêmes opérations du runbook, en invoquant ce contrôleur à la place de switch.py. Pas de `--control` en production. Le port de stage privé ne peut pas être visé par le tunnel hôte durant le bootstrap. Après publication, le tunnel vise 8000.
