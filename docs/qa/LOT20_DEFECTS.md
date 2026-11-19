# Lot 20 — Inventaire des défauts

Légende : **P0** bloqueur / corruption ; **P1** défaut important ; **P2** qualité / UX.

---

## P0

### P0-1 — Partie coincée en `creating` après échec bootstrap

1. **Situation** : création avec `era` libre (« cité contemporaine voilée ») → 422 `ModuleLibraryEntry.themeHints`.
2. **Extrait** : `themeHints[2] ... got 'cité contemporaine voilée'`.
3. **Produit** : ligne `parties` avec `native=''`, `status=creating` ; message « Création de partie en cours; reprendre sa demande initiale… » ; la reprise rejoue le même setup cassé.
4. **Pourquoi** : impossible de jouer ni de corriger le setup via l’UI.
5. **Cause** : `themeHints` exige des identifiants Python ; `era` libre y est injecté (`world_studio`). Certitude : **haute**.
6. **Correctif** : slugifier via `_sid()` dans `world_studio.py` (fait). Reste ouvert : nettoyage / abandon explicite des parties `creating` orphelines.
7. **Après** : non rejoué en OpenAI (era déjà `veiled_city`) ; test unitaire `_sid` vert.

---

## P1

### P1-1 — Financement écrase le profil `rich` → budget prep « balanced »

1. **Situation** : partie AI (`ai_gm`, 2 compagnons) ; bootstrap pose `generationCostPolicy.profile=rich`.
2. **Extrait** : état après prepare OpenAI → `costProfile balanced`, `preGame.calls=3`.
3. **Produit** : budgets prep plus pauvres / comportement différent de l’intention rich ; contribue à la pression coût.
4. **Pourquoi** : les parties IA ne gardent pas le plafond de génération prévu.
5. **Cause** : `_configure_financed` faisait `generationCostPolicy={'phases': b['policy']}`. Certitude : **haute**.
6. **Correctif** : merge préservant `profile` / champs antérieurs (`beta/engine_app.py`). Test `test_lot20_financing_preserves_rich_profile.py`.
7. **Après** : test unitaire vert ; **pas** de second prepare OpenAI (budget).

### P1-2 — Moins de 3 PNJ significatifs

1. **Situation** : génération OpenAI Val des pèlerins.
2. **Extrait** : acteurs `Aster Quill`, `Marshal Thorn` seulement.
3. **Produit** : table sous-peuplée vs objectif ≥3 PNJ à intérêts divergents (un 3ᵉ informateur manque).
4. **Pourquoi** : moins de leviers sociaux / confrontation.
5. **Cause** : cast provider / quotas `npc_and_cast` ou projection cast. Certitude : **moyenne**.
6. **Correctif proposé** : contrainte minimale de cast (≥3 PNJ distincts roles) dans le validateur de préparation.
7. **Après** : ouvert.

### P1-3 — Nom du PJ écrasé par le patronyme d’un compagnon

1. **Situation** : bio lobby « Mira Solenne » ; historique affiche **Mira Fen** (Lyra Fen).
2. **Extrait** : `history` speaker `Mira Fen` + bio toujours Solenne.
3. **Produit** : confusion d’identité à la table.
4. **Pourquoi** : le joueur ne contrôle plus son nom affiché.
5. **Cause** : frame cast / `playerCharacterFrame` ou fusion onomastique. Certitude : **moyenne**.
6. **Correctif proposé** : ne jamais remplacer un nom humain confirmé en lobby par un patronyme de cast IA.
7. **Après** : ouvert.

### P1-4 — Reçu de contribution `receipt_without_response`

1. **Situation** : après tours 1–2, contribution `done`.
2. **Extrait** : `result: {kind: receipt_without_response, text: 'Résultat conservé; aucun texte de réponse disponible.'}` alors que `state.history` contient MJ/PNJ.
3. **Produit** : API/UI contribution ne montre pas la réponse ; le joueur doit lire ailleurs.
4. **Pourquoi** : mauvaise boucle de feedback.
5. **Cause** : projection résultat contribution vs history. Certitude : **haute** (repro).
6. **Correctif proposé** : attacher le delta `history` (ou résumé public) au reçu.
7. **Après** : ouvert.

### P1-5 — Ollama / `service_tier` non accordé → réponse non applicable

1. **Situation** : première validation Ollama.
2. **Extrait** : finance `applicationAllowed=False`, `service_tier=local`.
3. **Produit** : `ProviderCallError` / prepare 503.
4. **Cause** : grant modes = flex|default uniquement. Certitude : **haute**.
5. **Correctif** : transport Ollama annonce le tier demandé (fait).
6. **Après** : validation Ollama `allowed=True` observée ; génération longue toujours trop lente pour le timeout.

### P1-6 — Stop budget faux (compteur ×1000) + prompts hypertrophiés

1. **Situation** : harnais a stoppé à « 2,87 / 3 USD » après 2 tours.
2. **Chiffres réels finance** : **≈ 0,00287 USD** total (6 appels). Tarif $/M tokens, pas $/k.
3. **Pourquoi** : exploration coupée alors qu’il restait ~2,997 USD ; les prompts restent absurdes (#5 : 4024→113) même à bas prix.
4. **Cause** : bug transport `nusd/1e6` au lieu de `/1e9` (**haute**) ; bloat de contexte (**haute**).
5. **Correctif** : division `/1e9` dans `lot20_openai_transport.py` + `spend.json` recalibré. Reste : réduire le prompt joué.
6. **Après** : coûts corrigés dans les docs ; partie à reprendre sous le même plafond.

---

## P2

### P2-1 — Champ « log » absent de la vue ; narration dans `history`

Harness et éventuellement UI qui cherchent `log`/`transcript` voient une table vide. **Correctif harness** : lire `history`.

### P2-2 — Endpoint `/finance/connections/{id}/test` 404

Le dépôt reste « verified » via probe manuel ; le parcours UI de test n’est pas exposé ainsi sur ce SHA.

### P2-3 — Alternance 503 « Espace temporairement indisponible » pendant un prepare long

Le client doit rejouer le même `X-Command-Id` ; UX stressante mais données conservées.

---

## Synthèse correctifs / ouvert

| ID | Sévérité | État |
|---|---|---|
| P0-1 era/themeHints | P0 | **Corrigé** (slug) ; orphelins `creating` ouverts |
| P1-1 rich wiped | P1 | **Corrigé** + test |
| P1-2 PNJ < 3 | P1 | Ouvert |
| P1-3 Mira Fen | P1 | Ouvert |
| P1-4 receipt vide | P1 | Ouvert |
| P1-5 service_tier Ollama | P1 | **Corrigé** (transport) |
| P1-6 budget ×1000 | P1 | **Corrigé** (`/1e9`) ; prompt bloat reste P2 |
| P1-7 nano `reasoning_effort` | P1 | **Corrigé** (`minimal` + ALLOWED_MODELS + override modèle) |
| P2-* | P2 | Ouverts / partiels |

## Clôture opérationnelle (2026-11-19)

Passe Lot20 **terminée**. Stress arrêté ; contributions `waiting` annulées ; unités stage lot20 stoppées. Correctifs finance/regie/providers + rapport poussés sur `main`. Bêta : image moteur `35c2e934…` (nano + override modèle).
