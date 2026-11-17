# Lot14 — financement par partie et régie autorisée

Contrat de préparation, issu du lot13.1. **Aucun financement réel ni dépôt de clé joueur n’est ouvert par ce document.** Les clés et délégations historiques ne deviennent pas des ressources partagées. Les plafonds, dépenses et réservations de recette déjà présents restent inchangés.

## Identités et deux actes distincts

Une clé possède un `credential_id` opaque, un `owner_user_id` stable, un fournisseur et un alias non secret. Déposer/remplacer le secret exige une session du propriétaire et sa protection de mutation. Le secret reste dans un stockage protégé hors fiction, diagnostics, HTML, URL, exports et volumes voisins; jamais d’identification par fragments de clé.

Le dépôt **ne finance rien**. Une seconde action explicite crée une délégation `grant_id` contenant : propriétaire, référence de clé, `space_id`/instance, `party_id` stable incluant sa préparation dédiée, rôles moteur autorisés, modèles et modes autorisés, plafond et devise, début, expiration facultative, état et révision de révocation. Le navigateur ne choisit ni chemin de secret, ni endpoint arbitraire, ni rôle supérieur aux droits du financeur. Une connexion doit appartenir à son déposant; l’organisation ou la régie n’autorise pas sa consommation.

Le propriétaire valide le montant, le périmètre et les rôles avant activation. Un organisateur peut demander un financement, sans utiliser une autre clé ni augmenter une délégation. Le gestionnaire joueur conserve son périmètre de jeu; financer ne donne aucun secret MJ. Aucun choix automatique de financeur, secours vers une clé globale ou budget commun implicite. En cas de plusieurs financements possibles, une politique explicite, persistée et montrée au financeur sélectionne la délégation; sinon l’envoi attend un choix.

## Réservation et transport

Chaque tentative reçoit avant transport un `attempt_id`, rattaché à compte financeur, clé/alias, délégation et sa révision, espace, partie/préparation, run, étape, commande/contribution, rôle, modèle/mode et devise. Le contexte autorisé est figé pour cette tentative et ne change pas avec le sélecteur d’espace.

L’autorité doit relire compte, droits actuels et délégation **au dernier point avant envoi**. Elle réserve atomiquement : dépenses estimées connues + réservations prudentes en cours/incertaines + borne du nouvel envoi ≤ plafonds applicables. Un même plafond partagé entre délégations/espaces doit être vérifié dans la même transaction que l’insertion de la tentative; pas de somme de lectures indépendantes. Devises différentes : pas d’addition sans conversion explicite; première tranche USD uniquement. Calcul avant arrondi; tarifs datés et compteurs bruts conservés.

Choix pour cette tranche : un transport contrôlé partagé réserve dans **une autorité `attempts` unique**, en étendant les fonctions et le schéma de `branch_demo.regie`, puis utilise les adaptateurs existants. Les moteurs restent sans clé et sans accès réseau direct. Les bases de diagnostic par espace ne peuvent pas, seules, garantir un plafond transversal : leur garde actuelle n’est pas présentée comme cette garantie. Le raccordement du store utilisé par `regie.db/begin_attempt/finish_attempt` doit être démontré avant ouverture; aucun deuxième registre de coûts ni compteur financier parallèle. Les archives historiques restent chez leur source; les vues peuvent fédérer leurs références et dédupliquer les mêmes `attempt_id`, sans recopier des dépenses.

Une consommation connue remplace la réservation de **la même ligne**, elle ne s’y ajoute pas. Une issue sans usage garde la réservation et le statut incertain; coût inconnu ≠ zéro. Échec facturé, rejet après consommation et résultat tardif restent comptés. Toute nouvelle inférence/retry, y compris SDK, reçoit une nouvelle tentative réservée; désactiver les retries cachés ou les intercepter à chaque transport. Un chargement de checkpoint, export ou renvoi Chiasme ne crée aucune tentative.

Révocation/expiration bloque les envois suivants et libère seulement les réservations prouvées non envoyées. Une requête déjà partie peut être facturée : garder son usage ou sa réservation; la révocation ne promet ni annulation fournisseur ni remboursement. Appliquer une réponse au jeu exige aussi les dépendances et droits de résolution actuels. Une restauration/copie conserve la provenance des coûts mais ne restaure ni clé, ni délégation, ni appartenance révoquée. Les financements restent hors checkpoints fictionnels.

## Dépenses du financeur et partage

Le propriétaire dispose d’une vue de **ses** tentatives : sous-total estimé, réservations, inconnus, historique couvert, délégation, partie, fonction, modèle, dates/fuseau et référence. Une autorisation financière permet cette comptabilité, pas les prompts, réponses narratives, noms cachés ou événements privés. Les quatre vues campagne utilisent les mêmes lignes autoritaires et leurs filtres; pas de facture inventée.

Le partage campagne avec les joueurs demeure un réglage distinct, révocable côté serveur. Il ne donne ni vue des autres financements personnels du propriétaire, ni régie. Le gestionnaire garde ses coûts de partie sans accéder à l’audit global. Les montants simulés restent identifiés séparément; API locale nulle ne signifie pas hébergement/calcul évalué.

La file Chiasme existante reste un débouché de ces tentatives, schema2, `project_id=talevyr`, `CHIASME_AI_COST_INGEST_URL` et `CHIASME_AI_COST_WRITE_TOKEN` par canal protégé. Réutiliser la file/outbox et les ACK durables, avec déduplication par identifiants; une panne n’empêche pas la garde ou la consultation locale. L’export de coûts n’expédie pas implicitement toute la fiction. Le raccordement bêta automatique n’est pas encore livré : le prompt11 emploie actuellement un export explicite de tentatives déjà enregistrées.

## Régie des nouvelles parties

Livrer une page privée reliée à une partie stable, un run et un instant/révision. Exposer un lignage compréhensible : préparation acceptée, checkpoint, branche jouée, restauration et branche consultée. Les projections historiques restent liées aux snapshots capturés; requête réelle après assemblage/réduction, réponse disponible, validations et différences canoniques ne sont jamais reconstruits depuis l’état courant. Afficher « non capturé » si nécessaire; temps réel, durée d’inférence, fiction et révision restent distincts.

La page, les détails, annotations et exports nécessitent un droit serveur superadministrateur ou MJ humain explicitement habilité pour cette partie. L’organisation et le financement seuls n’y donnent pas accès. Vérifier droits actuels et branche sélectionnée à la réponse; lecture/rafraîchissement ne joue aucune commande ni génération. Les annotations sont séparées de la fiction. Expurger les secrets techniques avant écriture, préserver la fiction autorisée, échapper les contenus au rendu.

État réel13.1 : l’API `beta.app.audit` est contrôlée par partie, habilitation MJ distincte et revérification après réponse. Elle ne constitue pas encore la page de régie des nouvelles parties. Le frontend de régie existant reste à raccorder à cette autorité et aux sources de lignage; ne pas réexposer l’ancienne capacité propriétaire globale au navigateur.

## Points d’extension vérifiés

| Contrat | Code actuel à prolonger |
|---|---|
| Compte/espace/partie, droits hors fiction | `beta/store.py` : users, memberships, gm, party_setup, party_sources, party_policy; nouveaux droits de délégation séparés |
| Exclusion, intention durable et branche | `beta/operations.py` : operation, reserve, prepare, finish; `beta/app.py` : proxy, save, restore, audit |
| Stockage/résolution de secrets | `branch_demo/provider_credentials.py` : save_credential, resolve_key, endpoint; mécanisme actuel local à une installation, **pas encore multiutilisateur** |
| Frontière d’envoi | `branch_demo/providers.py` : _post_json, _post_json_lines, _raw_post_json, _raw_post_json_lines; réservation avant chaque vrai transport, résolution de clé après autorisation |
| Tentative, garde et capture | `branch_demo/regie.py` : db, CURRENT, phase_call, begin_attempt, finish_attempt, clean_technical_error, bundle; garde actuelle limitée à la recette OpenAI/Luna, ne pas simplement la retirer |
| Comptabilité lisible et lignage | `branch_demo/ai_costs.py` : projection(source_ids=...), attach_dedicated; `beta.app.proxy` et party_sources vérifient le périmètre, sans copie de tentatives |
| Reprise sans dépense nouvelle | `branch_demo/engine.py` : _execute_preparation_checkpoint, save_game_session, load_game_slot; `db/database.py` : session_checkpoints immuables |
| Régie/exports | `beta.app.audit`, RPC privé moteur, `branch_demo/regie_routes.py`, `branch_demo_static/regie.html`; les routes historiques propriétaire ne sont pas une délégation portail |
| Acheminement Chiasme | `qa/cost_telemetry.py`, `scripts/ai_cost_queue_runner.py`; `qa/prompt11_telemetry.py` illustre le pont existant depuis attempts, sans relancer d’inférence |

## Recette obligatoire et arrêt

Utiliser deux comptes financeurs, deux espaces et des parties synthétiques; transports simulés d’abord. Prouver :

1. Dépôt sans délégation refusé à l’envoi; consentement exact, rôle/modèle/instance/partie, préparation, expiration et substitutions interdits; aucun secret dans traces/export/erreurs.
2. Deux réservations simultanées à travers les espaces sur un même plafond : une somme autorisée, jamais deux envois dépassant la borne. Doublon de requête et réponse perdue réconciliés par tentative; chaque retry réel nouvel identifiant. Inconnus et réservations après crash conservés.
3. Révocation avant transport, pendant attente et après transport : aucun nouvel envoi non autorisé, usages déjà consommés conservés, réponse obsolète non appliquée silencieusement.
4. Préparation dédiée, checkpoint réutilisé, sauvegarde/restauration/copie : zéro dépense nouvelle sans transport, aucune délégation réanimée, historique non dupliqué.
5. Financeur, organisateur, joueur et MJ : vues et exports strictement séparés; révocation du partage effective à la requête suivante; même périmètre graphique/tableau; indisponibilité Chiasme sans perte locale, ACK/doublon sans nouvelle dépense.
6. Navigateur : dépôt et consentement distincts, vue financeur, partie sans financement explicite, régie nouvelle partie à deux instants et sur branches après reprise; refus joueur/organisateur aux données MJ, lecture pure et captures absentes honnêtes.

L’ouverture réelle exige ensuite une clé et un budget **explicitement autorisés pour cette nouvelle recette**, une liste de modèles/prix vérifiée, le garde atomique prouvé et une politique d’egress du seul transport contrôlé. Les anciennes autorisations de recette ne financent pas ce lot. Arrêter après ces parcours : pas de vente de crédits, paiement, fine-tuning, atelier enrichi, benchmark général ni ordonnanceur universel.

## Décisions exécutables du lot14 (17 novembre 2026)

- `finance.sqlite` réutilise le schéma `regie.attempts`; `financial_context` est son extension 1:1 en nano-USD, pas un registre concurrent. Archives antérieures conservées à leur source. Secrets par connexion UUID dans `ROOT/finance-secrets/`, jamais montés dans un moteur.
- Transport UDS privé partagé, pont d'instance vérifié; moteurs `network=none`. Admission atomique sur les plafonds de connexion et de délégation dans une connexion SQLite attachant le contrôle des droits. Aucun verrou SQL pendant le réseau. La réservation n'est pas l'engagement; l'engagement est enregistré avant l'appel unique sans retry automatique.
- Une fonction sélectionne explicitement délégation, modèle et mode. Première tranche : OpenAI texte, `gpt-6-luna`, Flex ou Standard (`default`), aucun secours. Conception/distribution/ouverture : sortie plafonnée4096; jeu1200, paramètres de politique conservés. L'API réduit à8192 maximum et64Ko de requête texte; dépassement/paramètre non tarifé bloqué. La borne suppose chaque octet UTF-8 comme jeton, ajoute4096 de marge, entrée cache12h Standard .25USD/M et sortie .50USD/M. Elle ne compte aucune économie de cache. Ce plafond d'entrée évite le palier long contexte272K. Les usages sont des estimations conservatrices, pas une facture.
- Sources officielles vérifiées au lancement : [modèle](https://developers.openai.com/api/docs/models/gpt-6-luna), [tarifs](https://developers.openai.com/api/docs/pricing), [Flex](https://developers.openai.com/api/docs/guides/flex-processing). Luna suffit à cette démonstration économique; préparation et jeu gardent leurs politiques distinctes et leurs sélections persistantes, même lorsqu'ils utilisent ce même modèle. Méthodes : préparation par étapes et jeu à la demande; aucun ordonnanceur autonome ajouté.
- La partie stable est créée avant financement. Son mode MJ demandé est conservé; le moteur est initialisé sans génération payante. Le premier démarrage IA financé effectue une validation fournisseur réelle comptabilisée (fonction conception), puis applique les contrats existants de préparation. Une reprise explicite réenfile seulement les étapes inachevées; les checkpoints validés restent réutilisés. Attente produit facultative, timeout technique distinct, aucune fiction avancée par attente.
- Remplacer une clé révoque les délégations précédentes. La baisse du plafond augmente la révision et conserve les engagements. Révoquer libère seulement les lignes encore `reserved`, jamais `engaged`/`uncertain`. Les dépenses et droits restent hors sauvegarde de fiction.
- Chiasme : mêmes identifiants de tentative, enveloppes immuables et ACK existants. Les usages inconnus restent locaux avec leur réservation jusqu'à clarification; ils ne sont pas finalisés à distance car le contrat schema2 qualifié ne garantit pas l'upsert d'un inconnu déjà acquitté. Cette limite n'affecte ni les budgets ni les vues locales. Aucune fiction dans l'enveloppe financière.
