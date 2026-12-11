# Pilote indépendant de Talevyr : cinq prompts

Prototype de qualification, 11 décembre 2026. Python 3, bibliothèque standard, aucun appel réseau. Les dossiers A et B sont des propositions illustratives rédigées par ChatGPT dans une même intervention, structurées en cinq productions. Ils ne constituent pas une trace de dix appels indépendants. Le moteur historique n'est pas importé.

## Exécution

    cd experiments/creative-pilot
    python make_cases.py
    python pilot.py prompt 1 case_a.json --seed essai-1
    python pilot.py validate case_a.json
    python pilot.py validate case_b.json
    python -m unittest -v

Pour une vraie recette, créer un fichier JSON contenant seulement choices, produire le prompt 1, envoyer à un LLM, placer le résultat JSON sous rules, puis continuer avec les clés world, depth, scenario, gm. Conserver sorties brutes, identités des modèles et paramètres, puis renseigner players et checks avant validate. Pas de transmission automatique. La graine réordonne les choix et ajoute un nonce opaque, sans garantie de variation sémantique ni de reproduction du fournisseur.

Contrat exécutable volontairement D100 sous seuil, tables de caractéristiques/talents, liste ordonnée à choix unique, bonus et prérequis. Contrôle de références, sommes et invariants. Effets extraordinaires, jauges, objets, simulation, persistance de partie et dialogue ne sont pas exécutés. Pas de preuve de faisabilité de toutes les combinaisons de listes ni d'originalité littéraire. D20/D6 et autres schémas à comparer après preuve initiale. Les deux exemples sont des uchronies fictives, pas des sources historiques.


## Recette indépendante et reprenable (lot 93)

Le pilote propose désormais un parcours opérateur sans appels réseau implicites.
Le fichier `choices.json` contient directement l'objet des choix (pas un dossier
de partie). Chaque réponse doit être un objet JSON brut. Un reçu accepté
enregistre exactement le prompt et la réponse, leur empreinte, les métadonnées
déclarées et l'empreinte du reçu précédent. Une réponse invalide ne modifie pas
le dossier accepté. Conserver les réponses refusées à part pour l'analyse.

    python run_pilot.py init run-a choices.json --seed variation-a
    python run_pilot.py next run-a > request-1.txt

Envoyer ce texte à un fournisseur choisi, dans une nouvelle requête indépendante
et sans autre historique; enregistrer sa réponse brute dans response-1.json.

    python run_pilot.py accept run-a request-1.txt response-1.json --provider NOM --model MODELE
    python run_pilot.py status run-a
    python run_pilot.py next run-a > request-2.txt

Répéter jusqu'à cinq reçus. Réaliser une seconde génération avec les mêmes choix
et une autre graine. Ne pas modifier le run ou les reçus acceptés: créer un
nouveau run pour toute branche expérimentale. Le flag --synthetic marque
explicitement une fixture, jamais une preuve fournisseur.

    python run_pilot.py export run-a table.json > qualification-a.json

table.json contient players et checks selon les exemples du lot 91. Le validateur
exécute les fiches et les dés D100; aucun dialogue ni simulation d'objets à ce
stade. Le reçu n'est ni signé ni inviolable: les empreintes détectent les
modifications accidentelles, pas un auteur qui réécrit tous les reçus. Les
identités fournisseur sont déclaratives. N'y inscrire ni clé API ni secret.
Garder les dossiers contenant les sorties en dehors de Git par défaut.

Les tests du pilote sont exécutés séparément dans la CI normale, pas dans la
branche de récupération. Ils ne constituent pas une génération fournisseur
réelle. Aucune inférence payante réalisée par ce lot.


## Protocole d'auteur libre — lot 94

Le rapport live du 11 décembre montre que v1 confond la qualité créative, la conformité à un format et la compatibilité avec son petit exécuteur D100. Le système de règles est l'œuvre du LLM auteur, sous les seules contraintes explicites des joueurs. Le testeur ne doit pas lui substituer un système connu. Le protocole v1 et ses reçus restent inchangés et ne servent pas à certifier v2.

Nouveau parcours sans transport implicite, avec texte brut (Markdown, formules, tableaux, JSON ou autre document UTF-8 lisible au choix de l'auteur) :

    python free_pilot.py init run-free choices.json --seed free-a
    python free_pilot.py next run-free > request-1.txt

Envoyer la requête indépendamment au modèle choisi, conserver sa réponse exacte :

    python free_pilot.py capture run-free request-1.txt response-1.txt --provider NOM --model MODELE

Après le premier document, un contrôle indépendant est disponible :

    python free_pilot.py review-prompt run-free > review-request.txt
    python free_pilot.py review-capture run-free review-request.txt review-response.txt --provider NOM --model MODELE

Le vérificateur relève les incohérences et ambiguïtés et dérive ses tests des règles de l'auteur; il ne choisit pas leur remplacement. Son rapport ne modifie pas le livre de règles. Un changement de conception exige une nouvelle génération ou une révision explicitement acceptée, pas une réécriture silencieuse d'un reçu.

Poursuivre les quatre étapes suivantes avec next/capture, puis status. Le statut signale uniquement les documents capturés et l'existence éventuelle du rapport de revue. Un document non vide peut être mauvais: ce n'est ni une validation sémantique, ni un canon accepté, ni une mécanique exécutée. Le protocole conserve les entrées précédentes sous forme de documents, sans leur imposer une enveloppe JSON. L'assemblage de cinq documents est distinct de leur qualification. Garder les sorties hors Git par défaut.

Le compilateur et les contre-épreuves d'équivalence restent à construire à partir des mécanismes réellement générés; ils ne doivent pas conduire la création. Si un mécanisme n'est pas encore implémentable, déclarer la limite du moteur, pas une erreur du jeu. Aucun appel fournisseur dans les tests. Les tests de ce nouveau parcours sont découverts par la CI du pilote existante.

### Contrainte de consistance et libertés de l'auteur

Le prompt de création reprend le niveau de contrainte de l'exemple initial de Quentin (Gemini) : choisir la famille parmi D20/D100/D6 lorsque libre, avec priorité au choix explicite; règles générales actives/passives pour les objets et éléments, relations formalisées et ordre de création; une sélection par liste de création retenue; caractéristiques de base non nulles avec somme fixée; talents initialisés à zéro, relations et réserve éventuelle. Ces invariants sont conditionnels aux structures pertinentes : ils ne fixent ni le nombre d'éléments, ni leur valeur, ni les bonus, ni les formules de résolution, ni les critiques. Les autres étapes ne doivent pas inventer une règle différente. Le vérificateur doit évaluer la consistance du système conçu, pas sa ressemblance à un jeu connu. Le v2 de cette PR n'est pas encore une version publiée; les demandes de la première tête candidate ne doivent pas être mélangées à celles de ce correctif. Les reçus v1 restent inchangés.
