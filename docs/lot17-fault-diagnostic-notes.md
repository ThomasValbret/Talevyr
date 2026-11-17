# Lot 17 — tentative non confirmée et conservation du diagnostic

## Observation conservée

La cinquième contribution réelle, une tentative de réparation sans jet imposé,
est revenue avec `technical_failure / unconfirmed_mutation` et un avis de
continuité minimale. Un premier échantillonnage prématuré n’avait pas encore
retrouvé sa tentative financière : cette inférence a ensuite été réfutée par le
registre autoritaire, qui l’avait bien conservée (voir la rectification ci-dessous).
Le reçu natif est un résultat conservé, pas la preuve d’une réparation réussie.

Provenance : SHA servi `04370178c3739c98033474b38a8961b5fd4f445c`, étape
`1e16ca1b8e2d4768a7c49dfa31acf990`, capture avant
`2d3a66a34e5d3bccb2be1b72be86eb608c96e6d4894e4fa41bb0d81c70ad2396`.
Les captures originales de cette recette restent privées et inchangées.

## Cause confirmée et correction

Le rollback conservait un alias `failed_state = state`, puis vidait `state`
avant de relire ses diagnostics. Cet alias désignait alors l’état antérieur
restauré : la cause nouvelle de la panne et les compteurs d’appels demandés
étaient perdus. Le correctif copie uniquement `runtimeFaultContainment` et
`generationCostRuntime` **avant** le rollback.

Les positions, horloges, budgets d’action, mémoires et effets de fiction sont
toujours restaurés. Les compteurs conservés concernent les demandes de
génération ; ils ne deviennent pas des factures. Le registre financier du
transport demeure l’autorité des dépenses et réservations.

La régression reproduit le défaut via un handler d’action natif authentifié et
un fournisseur externe simulé en panne. Elle garde la persistance des effets
fournisseur, les gardes et le rollback natifs. Avant correction, la nouvelle
cause disparaît. Après correction, elle est retrouvable sans déplacement,
progression ni consommation d’action inventés. Ce cas de déplacement est
distinct de la réparation qui a révélé le problème.

Commandes :

```sh
DB_PATH=/var/lib/talevyr-lot17/fault-test/game.sqlite \
TALEVYR_BETA_ROOT=/var/lib/talevyr-lot17/fault-test/control \
TALEVYR_REGIE_DB=/var/lib/talevyr-lot17/fault-test/diagnostics.sqlite \
TALEVYR_CREDENTIALS_FILE=/var/lib/talevyr-lot17/fault-test/no-credentials.json \
TALEVYR_INFERENCE_PAUSED=1 /opt/talevyr-beta-env/bin/python -m pytest \
 tests/test_lot17_fault_observability.py \
 tests/test_talevyr_vps_regressions.py::test_failed_move_has_one_service_notice_and_no_invented_consequence \
 tests/test_talevyr_vps_regressions.py::test_failed_loan_provider_restores_turn_and_does_not_leave_outcome_text \
 -q --tb=line
```

Trois tests réussis ; échec initial et résultat conservés sous
`qa/artifacts/vps/lot17/fault-observability-{before,after}.txt`.

## Hypothèses écartées et limite précise

Un replay du texte original et de sa capture avant, sur une nouvelle session
isolée créée par le handler public, construit une requête de 31 851 octets :
elle respecte la borne inchangée de 64 000 octets. Le transport privé réel,
l’authentification d’instance, la réservation, l’engagement et la finalisation
financiers fonctionnent. Seul `provider_transport.send_once` reçoit une doublure.
La tentative nouvelle est explicitement marquée **simulation**, dans un registre
copié et séparé ; elle n’est pas ajoutée aux dépenses de la campagne réelle.

Recette : `/opt/talevyr-beta-env/bin/python qa/lot17_replay_failed_action.py`.
Elle exige les captures privées du lot 17 aux chemins documentés et crée un
nouveau répertoire privé à chaque exécution. Elle ne lit ni ne copie le secret
fournisseur : les fichiers de connexion de sa copie contiennent seulement des
marqueurs synthétiques. Aucune écriture sur le stage source ni la bêta vivante.

Le défaut réseau original n’est **pas reproduit** par ce replay. Les bases de contrôle
et de finance ont été copiées après l’incident, indépendamment : ce replay
n’atteste pas leurs droits et engagements exacts à l’instant historique. La
cause du refus initial n’était donc pas attribuable par ce replay seul. Il n’existe pas de preuve justifiant
de modifier le contrat sémantique de réparation ou d’affaiblir la garde
financière. La correction de diagnostic permettra d’attribuer un nouvel
incident comparable au lieu de le masquer. L’identification ultérieure dans le
registre financier établit néanmoins la cause de cet incident précis.

Preuve expurgée : `qa/artifacts/vps/lot17/repair-transport-replay.json`.
Coût fournisseur réel de ces contrôles : **0 USD**.

## Rectification — cause financière attestée ultérieurement

La tentative réelle `81cee396377c4aad81a3eb7e715b0e04` correspond exactement à la
commande `contribution-c33ee12d0e82501d8a56b244fb7d7e4b`, à la fonction
`gm_presenter` et à l’étape capturée ci-dessus. Début :
`2026-11-17T11:05:43.128263+00:00` ; fin :
`2026-11-17T11:05:44.037718+00:00`.

L’erreur expurgée conservée est : « HTTP 429 — Quota ou limite de débit atteint
chez le fournisseur. » Son état est `uncertain`, son usage n’est pas connu et sa
réservation prudente de **0,009384 USD** reste détenue. Aucun montant de dépense
n’est inventé. La tentative d’origine ne doit être ni réémise ni libérée sur la
seule supposition qu’un HTTP 429 serait gratuit.

L’hypothèse d’une tentative financière absente est donc **réfutée**. Le défaut
applicatif confirmé est la perte du diagnostic dans le rollback de fiction ;
le registre financier avait correctement conservé l’erreur et l’engagement.
Le replay simulé réussi est compatible avec une indisponibilité distante
transitoire : il ne justifie aucun changement des gardes financières.

La preuve initiale `repair-transport-replay.json` est conservée comme trace de
la progression du diagnostic, avec son ancienne hypothèse ouverte. La preuve
complémentaire faisant foi pour la conclusion est
`qa/artifacts/vps/lot17/repair-refusal-confirmed.json`.
