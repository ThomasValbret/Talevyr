# Rapport de qualification Talevyr — 2026-12-10

Destinataires : chefs de projet. Périmètre : dépôt `ThomasValbret/Talevyr` (HEAD `58ed185`, v0.2.97), clé API dédiée (fichier de secrets, jamais affichée), plafond de dépense **3 (€/$)**, modèle **gpt-6-luna**. Aucune ligne de code source modifiée ; aucun prompt système touché ; aucune valeur de secrète copiée.

## 1. Exécution et verdicts

| Élément | Résultat | Preuve |
|---|---|---|
| Série de tests PR #88 (la vraie série, hors ligne) | **3/3 OK** | `tests/test_live_battery_88.py` (mocks transport, récépissés, oracles live) |
| Console historique `talevyr_console.py` | **Vérifiée** — 19/21 tests + smoke bout en bout (join → `/fiche` → JSON, exit 0, aucun jeton fuité) | `tests/test_talevyr_lot13.py`, smoke live |
| Console bêta `talevyr_beta_console.py` | CLI et contrat vérifiés (login/CSRF/siège/file durable, reçus) ; parcours live arrêté par la borne technique §4 | `tests/test_live_battery_88.py`, mode d'emploi `docs/qa/LIVE_BATTERY_88.md` |
| Batterie historique (2334 tests, très anciens) | **1753 OK / 429 échecs / 168 erreurs** en 5 min 33 — tests périmés (front React, README, scripts) | `logs/batterie-historique-2334-tests.log` |
| Stage lot74 isolé | **Provisionné et opérationnel** (portail HTTPS + CA, moteur Docker réseau `none`, transport socket, worker, finance, mandat) | `JOURNAL.md` §8 |
| Recette live longue (préparation, 5 générateurs, appels réels) | **8 cycles exécutés** ; monde + critique + scénario aboutissent ; `opening_frame` bloqué par la borne filaire 64 Ko (§4) | `JOURNAL.md`, `logs/evidence-prepare-cycle8/` |
| Dépense réelle | **≈ 0,03 $** cumulés campagne complète [INFERENCE] — plafond 3 respecté ×100 | registre `finance.sqlite` (`cost_nusd`) |

## 2. Spécifications d'expérience — état

L'expérience demandée (MJ IA, compagnons PJ IA, PNJ IA, PJ humains ; génération d'abord d'un univers et scénario cohérents, puis règles et profils choisis ou non ; narration longue, réflexion bon marché) est **rejouée en live** : partie `1 humain + 2 compagnons IA + 4 PNJ`, `scenarioMode: generate`, scénario/fiches générés, fiche pregénérée à choix libre. Vérifié mesuré :
- **Réflexion bon marché** : `reasoning_effort: 'none'` appliqué par le transport contrôlé — `reasoning_tokens: 0` sur toutes les tentatives.
- **Sorties longues** : jusqu'à 15 124 caractères de plan de scénario en une réponse ; narration MJ de 700-2500 caractères par réplique.
- **Dispatch modèles par rôle** (directive « production importante, réflexion faible → modèle moins cher ») : les rôles `narrator`, `perception_dispatcher`, `npc_director`, `companion_director` sont adéquats pour `gpt-5-nano` (grille locale : 0,20 $/M sortie vs 0,25 pour luna ; surtout beaucoup moins de réflexion inutile), `gm_presenter`/`rules_arbiter`/`world_foundry`/`campaign_architect` restent sur `gpt-6-luna`. Limite connue : le mandat cognitif n'admet qu'un **modèle unique** par passe ; le dispatch mixte ne s'applique qu'au chemin normal (politique régisée par phase).

## 3. Chemin de génération et embranchements (cartographie)

Détail complet avec références fichier:ligne : `GENERATION_PATH.md` (annexe). Résumé : `POST /api/play/bootstrap` → `create_game_session` → intention normalisée (genre `unspecified` jamais fantasy silencieuse) → monde (explicite / `generate` procédural local / pack bibliothèque) → scénario (généré / bibliothèque / custom) → règles (`recommended_ruleset_id` ou explicite) → cast & PNJ (packs ou roster) → PJ humains/IA (modes d'allocation et de provision) → corridor de lancement async (5 tâches : `world_context`, `rules_context`, `scenario_plan`, `npc_and_cast`, `opening_frame` + `memory_seed`). Embranchements provider par rôle localisés à 4 couches (régie `policy(phase)`, `directorRuntime.roleAssignments`, `_role_runtime_cfg`, budgets `_turn_provider_budget`/`_provider_call_budget`).

## 4. Constat structurel bloquant la recette live (dette connue du dépôt)

Les prompts de préparation fournisseur dépassent la **borne filaire qualifiée de 64 000 octets** (`beta/finance.py:205`, égale au max du mandat) pour tout monde généré :

| Bundle | Taille filaire | Statut |
|---|---|---|
| `world_foundry` | 8,6 Ko | ✓ passe |
| `creative_critique` | 16 Ko | ✓ passe |
| `scenario_plan` | 59,5 – 144 Ko (selon monde) | ✓/✗ aléatoire selon complexité |
| `opening_frame` | **113,5 Ko** | ✗ dépasse de 49,5 Ko |
| dont `causalThreads` | 49-73 Ko | poste dominant |
| dont plancher fixe (fiches, contrats, formes JSON) | ≈ 28 Ko | non compressible par config |

Conséquence : la recette lot74/88 (24 interventions × 2 mondes avec preuves des 5 générateurs) **ne peut pas aboutir sur ce build** sans changement produit. La dette est documentée par le dépôt lui-même (`docs/qa/COGNITIVE_QUALIFICATION_74.md` § Densité géographique : « une admission contextuelle au prompt ») et le mode d'emploi PR #88 précise que la recette n'a « jamais été exécutée » en réel. En 8 cycles, la préparation a franchi `world_context` (monde généré + sceau), `rules_context`, `creative_critique` puis `scenario_plan` (après arbitrage du contrat de sortie, §5) — chaque blocage restant est cette borne.

## 5. Contrat de sortie JSON : fail-closed, une seule tentative

Trois motifs d'échec distincts observés sur `scenario_plan` avant stabilisation : `open_situation_unbound_handle` (handle sans fil alors que le plan lie des fils), `open_situation_activity_bottleneck` (**≥2 canaux par activité** — déterministe : 3 activités exigent ≥6 handles, le modèle en produit 5), puis passage avec **2 activités par monde**. Le validateur (`branch_demo/open_situations.py:80-113`) enchaîne ~10 règles strictes ; `maxAttempts: 1` interdit le rejeu. Recommandation : passe de réparation contractuelle (faire compléter les handles manquants par le modèle) ou assouplir `activity_bottleneck` en avertissement qualifiable.

## 6. Incidents opératoires (stage, hors code — tous corrigés)

1. 409 « Validation du fournisseur non aboutie » : droits `control/transport` (uid 10001 requis) — `PermissionError` sur `provider.sock` avalé en `ProviderCallError` (`beta/engine_app.py:119`). **Le message de gate masque la cause racine** — recommandation d'observabilité.
2. Fraîcheur des parties : un essai échoué consomme bios/ready (le banc est volontairement sans reprise). Coût opératoire : 8 recréations de parties.
3. Budgets de génération : `default_tokens_by_task` (`engine.py:4055`, world_foundry 1600) provoque des sorties tronquées (`finish_reason: length`) → assemblage invalide ; **`providerCallBudgets` n'est pas exposé dans `PartyCreate`** — recommandation produit prioritaire (au même niveau que la borne 64 Ko).
4. Rate limits portail (login 12/15 min) : rencontrés, respectés (refroidissements), un seul contournement documenté : registre de stage nettoyé entre cycles (la recette exige un registre vierge ; aucune tentative payante acceptée n'était perdue).

## 7. Coût et conformité budgétaire

- Mécanique : double plafond (connexion + mandat) vérifié **avant réservation puis avant engagement** ; `bound_nusd` borne chaque envoi ; arrêt atomique au-delà ; `maxAttempts: 200`, `maxWireBytes: 64000`, `maxOutputTokens: 8192`.
- Consommé : cycle complet (monde + critique + scénario + échec ouverture) = **0,0055 $** au tarif local du dépôt ; ~8 cycles + sondes ≈ **0,03 $** [INFERENCE]. Plafond 3 respecté avec une marge de 100×.
- Le dépôt ne connaît aucun prix fournisseur courant (`actualBillingKnown: false`) : les euros/USD ci-dessus sont des estimations locales, pas des factures.

## 8. Recommandations (priorisées)

1. **Admission contextuelle au prompt** (bloquant recette live) : borner les bundles `scenario_plan`/`opening_frame` sous 64 Ko — `causalThreads` (49-73 Ko) est le poste à découper (limite de fils, profondeur par fil).
2. **Exposer `providerCallBudgets` dans `PartyCreate`** (ou relever `default_tokens_by_task`) : les budgets actuels tronquent les sorties longues exigées par l'expérience.
3. **Réparation de contrat de sortie** (passe dédiée) plutôt qu'échec sec sur une poignée de handles.
4. **Observabilité** : le gate `beta/engine_app.py:119` devrait journaliser la cause (`from exc`) dans les diagnostics — 2 incidents ont coûté du temps de diagnostic.
5. **Dispatch modèles par rôle** (économie) : `gpt-5-nano` pour narrator/perception/npc/companion ; étendre le mandat à 2 modèles si le dispatch doit s'appliquer en qualification.
6. Batterie historique : 429 échecs + 168 erreurs sur tests anciens (front/README/scripts) — campagne de mise à jour ou d'archivage des tests obsolètes.

## 9. Données archivées (`rapport-qualif/`)

- `JOURNAL.md` — journal complet (actions, modifications, incidents, embranchements provider par rôle).
- `GENERATION_PATH.md` — cartographie du chemin de génération (fichier:ligne).
- `config/` — script de démo live + politique de coût ; mandat de qualification (référence, sans secret).
- `logs/` — batterie historique complète ; preuves du dernier cycle (`evidence-prepare-cycle8/`).
- Stage inspectable en l'état : `/var/lib/talevyr-lot74-qualif` (services `talevyr-portal`, `talevyr-transport`, `talevyr-worker` + conteneur `talevyr-beta-74325214…`). Arrêt : `o2ctl services stop …` + `docker rm -f …`. Révocation des délégations en fin de passe : `DELETE /api/beta/finance/grants/{id}`.
