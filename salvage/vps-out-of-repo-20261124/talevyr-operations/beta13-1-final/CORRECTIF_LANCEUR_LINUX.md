# Correctif du lanceur Linux — 31 octobre 2026

La trace `tkinter.TclError: couldn't connect to display ":0"` survient à la création de la fenêtre Tkinter, avant le démarrage du serveur Talevyr. Le lanceur gérait l’absence du module Tkinter, mais pas l’échec de connexion à l’affichage. Le lancement avec `sudo` peut également rendre l’affichage de la session utilisateur inaccessible.

## Démarrer immédiatement, même avec l’archive initiale du lot 2

Depuis le dossier du projet, sans `sudo` :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Garder le terminal ouvert. Si le navigateur ne s’ouvre pas, ouvrir l’adresse affichée après `Console:`. Le gestionnaire utilise normalement le port 48765, ou un port suivant s’il est occupé. Choisir **Installer / préparer** si les dépendances ne sont pas encore installées, attendre la fin, puis **Lancer** et **Ouvrir /play**.

## Correctif inclus dans cette révision

- `qa/launcher_core.py` intercepte `tk.TclError` lors de `tk.Tk()` et utilise le gestionnaire navigateur existant sous Linux.
- La cause de l’échec graphique est affichée dans le terminal.
- Le lancement du gestionnaire Python via `sudo` s’arrête avec une commande à relancer dans la session utilisateur.
- Les erreurs étrangères à Tkinter ne sont pas masquées.

Pour corriger une copie déjà extraite du lot 2, remplacer uniquement son fichier `qa/launcher_core.py` par celui de cette archive révisée. Les données et sauvegardes ne sont pas modifiées par ce remplacement. Le patch global `TALEVYR_UI_LOT2.patch` reste destiné à la base du lot 1, pas à une copie déjà modifiée du lot 2.

## Vérification

14 tests ciblés passent : erreurs d’affichage simulées (DISPLAY absent et affichage inaccessible), Tkinter absent, invocation via sudo, secours navigateur, échec du secours, et contrats des lanceurs existants.

```bash
python -m pytest -q tests/test_launcher_display_fallback.py tests/test_v272_native_tkinter_launcher_restore.py tests/test_v266_browser_manager_launcher_fallback.py
```

Ces tests reproduisent les branches d’erreur sans ouvrir de serveur ni lancer d’installation. Ils ont été exécutés sous Python 3.12 dans l’environnement de développement ; ils ne constituent pas une exécution sur le Chromebook de l’utilisateur.
