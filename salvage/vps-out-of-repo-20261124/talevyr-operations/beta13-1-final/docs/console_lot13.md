# Console Talevyr

Le client est `talevyr_console.py`, autonome avec la bibliothèque standard Python. Les commandes utilisent la même API que la table. Le serveur arbitre les actions, les droits, les jets, les connaissances et les conséquences.

## Rejoindre une partie préparée

L’identifiant de partie est la valeur `session` dans le lien de table. La console peut demander un personnage disponible automatiquement. Utiliser `--actor IDENTIFIANT` pour choisir un personnage précis ; le serveur vérifie qu’il peut être attribué.

```bash
python3 talevyr_console.py --server https://recette.example.com --session IDENTIFIANT_PARTIE --gate-user operator --name Quentin
```

Le mot de passe d’accès privé HTTPS et le code de la table sont saisis sans écho. Ils ne doivent pas être ajoutés aux arguments de la commande. Pour une instance locale ou un tunnel SSH, utiliser `--server http://127.0.0.1:8765` sans `--gate-user`.

Le mode `--manager --actor IDENTIFIANT` demande le code hôte et autorise notamment la sauvegarde. Pour utiliser un jeton de table existant, fournir `TALEVYR_TABLE_TOKEN` dans l’environnement et préciser `--actor`. Le client ne conserve aucun jeton sur disque. HTTPS est exigé pour toute adresse distante ; les redirections HTTP sont refusées pour éviter de transmettre les identifiants à une autre adresse.

## Commandes

| Entrée | Effet |
| --- | --- |
| Phrase libre | Parole ou action envoyée au MJ par le circuit habituel |
| `/voir` | Vue autorisée et 30 dernières entrées visibles |
| `/fiche` | Fiche du personnage |
| `/sac` | Inventaire et équipement |
| `/savoirs` | Connaissances et réponses privées déjà obtenues |
| `/question texte` | Question au registre de connaissances du personnage |
| `/partager identifiant` | Partager une réponse privée existante |
| `/des` | Lancer l’unique jet demandé à ce personnage |
| `/des identifiant` | Choisir un jet parmi plusieurs demandes |
| `/fin` | Laisser la main selon les règles de scène |
| `/pause oui` ou `/pause non` | Demander la pause ou la reprise des initiatives IA |
| `/ia` | Demander une étape IA, soumise au rythme et aux autorisations du serveur |
| `/sauver nom` | Créer une sauvegarde, réservé à l’hôte ; la console reste dans la partie courante |
| `/suivre` | Écouter les événements et afficher les nouvelles entrées, Ctrl-C pour revenir à la saisie |
| `/aide`, `/quitter` | Aide et fermeture de la console |

Le jeu n’avance pas automatiquement pendant une simple écoute. En mode interactif, consulter `/voir` après une erreur avant de renvoyer une action. Un refus de concurrence peut être repris avec le même identifiant ; une coupure réseau après envoi n’est jamais traitée comme une invitation à rejouer aveuglément la commande.

## Tests et automatisation

`--command` exécute une commande puis termine. `--script fichier.txt` exécute les lignes dans l’ordre, ignore les lignes vides/commentaires `#` et s’arrête à la première erreur. Ces deux options sont exclusives. `--json` produit une ligne JSON par résultat, sans mise en page ; les champs de jetons et codes sont masqués.

```bash
python3 talevyr_console.py --server http://127.0.0.1:8000 --session IDENTIFIANT --actor ACTEUR --command /fiche --json
```

Pour un outil de test, les variables admises sont `TALEVYR_TABLE_TOKEN`, ou `TALEVYR_JOIN_CODE`, ou `TALEVYR_MANAGER_CODE` avec `--manager`. L’accès privé HTTPS peut recevoir `TALEVYR_GATE_USER` et `TALEVYR_GATE_PASSWORD`. Les renseigner par un mécanisme de secrets, pas dans un fichier de scénario ou un dépôt. La console ne demande aucune clé de fournisseur IA : celle-ci reste configurée sur le serveur.

Les scripts d’essai peuvent entraîner des appels IA facturés selon la partie. Ils ne simulent pas les joueurs ni les dés en contournant le moteur. Cette version ne fournit pas encore un gestionnaire complet de création de campagnes en console, un mode audio ou une interface graphique de terminal.
