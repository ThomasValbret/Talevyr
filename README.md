# Récupération historique Talevyr — 11 décembre 2026

Base auditée : c663f620271bd5be85e4b4e2ac26eee49281eef0. 100 branches à l'inventaire initial, 99 secondaires. 77 têtes identiques à une PR fusionnée sur main, 10 ancêtres confirmés, 12 divergences. Les cinq PR WorldForge #46–50 ont été fermées après preuve d'ascendance. #90, #91 et #92 sont déjà fusionnées.

## Conservation
Cette branche ne contient ni moteur exécutable ni workflow ni tests collectables. Son premier parent est main à la date d'audit, et ses parents supplémentaires sont les neuf têtes historiques sélectionnées. Ce commit de récupération ne fusionne **pas** leurs arbres de code. Leur contenu et leurs preuves restent consultables par SHA avec `git show SHA:chemin` et leurs deltas par `git diff BASE...SHA`. Ne pas fusionner cette branche vers main.

Deux autres divergences sont déjà présentes à l'identique dans main (lot18-consolidation, lot19). Aucun portage de code historique vers main : les capacités centrales examinées y existent déjà; les variantes ou tests non qualifiés restent à disposition. En particulier, les sept tests de télémétrie absents sous leur ancien chemin et les fixtures temporelles doivent être réévalués face aux contrats actuels avant une éventuelle réintégration.

## Branche VPS à part
Le sous-arbre salvage contient 3183 fichiers dont 2799 blobs déjà présents dans main, 384 occurrences non identiques, dont 301 fichiers de code (pas 301 fonctionnalités). Des fichiers d'authentification contiennent des empreintes de mots de passe. Ne pas fusionner, ne pas réexposer ces données, ne pas considérer la suppression de la ref comme une purge de l'historique. Cette branche est exclue de l'archivage par parents et du script de nettoyage; une revue de sécurité et une sélection plus fine des variants sont nécessaires. Quatre scripts d'analyse sont conservés comme texte inerte, avec avertissement : l'inventaire ne filtre pas tous les secrets et compare.py supprime son dossier de sortie; ne pas exécuter sans adaptation ni copie de travail. Aucun fichier d'authentification copié.

## Nettoyage
`branch-audit.tsv` documente chacune des 100 branches. `prune-branches.py` est une procédure locale contrôlée, en lecture seule par défaut, réservée à un clone authentifié. Elle exige le même SHA de branche, vérifie que main descend de la base auditée et que les branches intégrées ou préservées sont réellement accessibles depuis main ou cette récupération. Elle refuse les têtes modifiées, les branches inconnues et la branche salvage; elle saute les PR intégrées par squash dont la tête ne serait pas accessible. L'option --apply procède par push atomique avec bail SHA explicite. Aucun git push sur main. Le connecteur utilisé pour l'audit ne propose pas la suppression de références; aucune suppression distante n'est attestée par ce document.

Les contrôles CI existants déclenchent sur main (push et PR vers main). Cet arbre ne contient aucun workflow ni fichier de test Python. Ne pas ouvrir de PR de récupération.
