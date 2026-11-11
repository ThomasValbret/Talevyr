# Graphwrite-RPG — passe v278

## Durable Provider Effects & Crash Replay Gate

### Mission

La v277 a corrigé les deux premiers P0 de l’audit : autorité et lost updates/idempotence de commande. La v278 traite le P0 suivant : **un appel provider ne doit plus être un effet éphémère impossible à distinguer après crash/retry**.

### Baseline

- entrée : Graphwrite-RPG v277 / `0.2.77` ;
- stratégie : migration additive, pas de réécriture du moteur ;
- cible : appels synchrones et streaming exécutés dans les commandes autoritatives ;
- non-cibles : mémoire, nouveau prompting MJ, hosted multiplayer, swarm, nouveau système de règles.

### Diagnostic de départ

La table `provider_effects` de v277 enregistrait essentiellement un effet de **pipeline de commande** (`ai_turn`, `intent_pipeline`, etc.). Elle ne possédait pas encore :

- l’identité de chaque appel modèle réel ;
- son request hash ;
- son résultat durable avant commit du moteur ;
- un mécanisme de replay ;
- une distinction entre appel terminé, appliqué, interrompu ou erreur déjà gérée par un fallback.

Ainsi, un crash après retour du modèle mais avant `_finish_command` imposait potentiellement un nouvel appel et une nouvelle réponse.

### Implémentation

#### 1. Provider effect runtime

Nouveau module :

```text
branch_demo/provider_effect_runtime.py
```

Il utilise un `ContextVar` ouvert par `execute_authoritative_command` et attribue un ordre stable aux appels modèle de la commande.

#### 2. Persistance avant application

Le résultat complet du provider ou la liste complète des événements d’un stream sont écrits en SQLite **avant** de revenir au moteur.

Si le moteur/process meurt ensuite, le retry restaure le snapshot v277 puis rejoue le résultat local exact.

#### 3. Sémantique de crash

- résultat durable : replay, pas de second appel ;
- appel encore `running` au crash : `interrupted`, puis nouvelle tentative ;
- erreur stream capturée puis fallback sync : `handled_failure`, afin que le retry reproduise le même chemin et rejoue le fallback réussi ;
- commande déjà commitée : déduplication v277 inchangée.

#### 4. Hash de requête

Le replay est interdit si le même slot reçoit des prompts/configurations différents. Les contenus de prompts sont hashés mais non stockés dans les métadonnées diagnostiques.

#### 5. Lease de processus

Les commandes et effets portent maintenant un owner de boot/process. Après restart, une commande de l’ancien processus est immédiatement considérée orpheline.

#### 6. Recovery explicite

Ajout :

```text
POST /api/play/sessions/{id}/authority/recover-stale
```

réservé à une capability opérateur.

### QA ajoutée

`tests/test_v278_durable_provider_effects.py` contient 6 scénarios :

1. crash après réponse sync durable ;
2. crash pendant appel provider ;
3. changement de prompt entre crash et retry ;
4. replay d’un stream complet ;
5. redaction diagnostique ;
6. stream failed → sync fallback → crash → replay exact du chemin.

Résultat ciblé :

```text
6 passed
```

Régression autorité v277 :

```text
5 passed
```

Suite historique JDR/launcher/privacy :

```text
103 passed
```

Smoke HTTP réel, exécuté séparément dans l’environnement de travail :

```text
status       ok
turns        5
sceneStatus  resolved
progress     4
clockTarget  4
```

Le harness de conteneur utilisé pendant cette passe tue les processus serveur de fond lorsqu’ils sont lancés tard dans une commande longue ; le release gate a donc été réordonné pour lancer son smoke HTTP avant les longues suites pytest. Les quatre composantes du gate ont été reproduites individuellement et sont vertes.

### Limite honnête

La propriété obtenue est :

> **exactly-once canonical application**.

Elle n’est pas :

> exactly-once remote provider invocation.

Si le processus meurt lorsque la requête distante est en vol et avant que Graphwrite-RPG n’ait enregistré une réponse, une nouvelle invocation peut être nécessaire. Sans protocole/idempotency key du provider, il est impossible de savoir localement si le fournisseur avait déjà terminé la première génération.

### Résultat architectural

Après v278, la chaîne critique devient :

```text
Command durable
  → provider effect slot durable
    → appel réseau hors transaction
      → résultat durable
        → moteur applique
          → revision commit
            → effect = applied(revision)
```

Graphwrite-RPG sait désormais distinguer :

- ce qu’il voulait demander ;
- ce qu’il a réellement demandé ;
- ce qui a échoué ;
- ce qui a été géré par fallback ;
- ce qui a répondu ;
- ce qui a été rejoué ;
- ce qui a finalement été appliqué au canon.

### Suite recommandée

La fondation permet maintenant d’attaquer la **clarification single-pass structurée** ou l’extraction progressive du `SessionKernel` sans que ces appels supplémentaires restent des effets réseau opaques.
