# Lot 20 — Exploration LLM réelle

## Références

| Élément | Valeur |
|---|---|
| SHA fonctionnel testé / bêta | `38e5ea565969f5750fedfb1408c4ddc2a5628a04` |
| `main` documentaire | `e754937f9ead94e6875baed1272efd095d22a101` (non modifié) |
| Branche locale | `codex/lot20-real-llm-exploration` |
| Stage isolé | `/var/lib/talevyr-lot20/stage` (ports 18145 / 18445) |
| Bêta publique | **non modifiée** |

## Fournisseurs réellement utilisés

### Tentative Ollama (bloquée)

- Modèle : `qwen3:8b` local via transport `lot20_ollama_transport.py`
- Résultat : validation OK après correction `service_tier`, puis `scenario_plan` en timeout / `uncertain` / `blocked_recoverable`
- Dépense distante : **0**

### Pass OpenAI autorisé (plafond 3 €)

- Clé éphémère fournie par l’opérateur (valide quelques heures), stockée uniquement sous `/var/lib/talevyr-lot20/stage/control/openai-ephemeral/secret` (hors dépôt)
- Catalogue Talevyr : **`gpt-6-luna`** (seul modèle déléguable) ; mode prioritaire **`flex`**, `default` en secours
- `gpt-5-nano` est listé côté OpenAI et répond en flex, mais le catalogue finance bêta ne l’autorise pas ; non utilisé en jeu
- Transport : `qa/lot20_openai_transport.py` — plafond dur 3,00 USD estimés, **aucun retry 429**

## Campagne générée

- Espace : `ab838054-02e9-4de6-8eae-2ad387d7c7fc`
- Partie : `9a9d5501-3d54-4dec-bc05-a699ddd75f9b` / native `2a60352b-a4d9-443b-959c-f829aba9740c`
- Lieu d’ouverture : **Val des pèlerins**
- Accroche : quittance aux deux encres (famille Veyre / Marais du miroir)
- PJ humain : Mira (bio Solenne) — **nom affiché « Mira Fen »** (collision de nom avec la compagne)
- Compagnons IA : **Lyra Fen** (ranger), **Tor Brand** (fighter)
- PNJ : **Aster Quill** (témoin / relieuse), **Marshal Thorn** (pression) — **2 seulement** (objectif ≥3 non atteint)
- MJ : LLM réel (`gpt-6-luna` flex)

## Compteurs

| Métrique | Valeur |
|---|---|
| Tours humains | **2** (stop budget ; cible 20–30 non atteinte) |
| Appels OpenAI payants | **6** |
| Coût estimé (finance, $/M tokens) | **≈ 0,00287 USD** / plafond 3,00 (un compteur transport avait ×1000 par erreur) |
| Préparation | `done` 100 % après 2 ticks |
| Launch | `playable` |
| Save/restore phase F | non atteint (budget) |

### Interventions observées dans `state.history`

1. MJ — ouverture (quittance, Aster, salle commune)
2. Joueur — salut Lyra / Tor
3. MJ — réponses distinctes Lyra puis Tor (faits établis vs incertains)
4. Joueur — question à Aster
5. PNJ Aster — présentation motivée (pas un simple distributeur d’infos)

Les reçus de contribution API renvoient `receipt_without_response` alors que l’historique table contient bien le texte (défaut UX).

## Dépenses / usages

- Finance `cost` (juste) : **≈ 0,00287 USD**, 6 appels — tarif flex ~0,125 $/M in + 0,25 $/M out
- Ancien `spend.json` transport : 2,87 USD (**bug** division nano-USD / 1e6 au lieu de / 1e9) — corrigé
- Reliquat plafond réel : ≈ **2,997 USD** — la partie a été arrêtée à tort

## Correctifs locaux réalisés

1. Transport Ollama : annoncer `service_tier` flex/default (sinon finance refuse l’application)
2. Transport OpenAI + plafond 3 USD + journalisation
3. `beta/engine_app.py` : le financement **préserve** `generationCostPolicy.profile` (`rich`) au lieu de le remplacer par `{phases:…}` seul
4. `branch_demo/world_studio.py` : `themeHints` via `_sid()` pour éviter 422 sur `era` libre
5. Tests : `tests/test_lot20_financing_preserves_rich_profile.py` (3 verts)

## Second essai réel

**Non exécuté** : budget OpenAI épuisé à ~96 % après préparation + 2 tours. Les correctifs sont couverts par tests unitaires / revue de code, pas par une rejoue payante.

## Appréciation qualité

La génération OpenAI produit une ouverture **jouable et concrète** (objet, lieu, intérêts divergents Aster vs Marshal, compagnons différenciés). En revanche, avec 3 €, la **préparation consomme l’essentiel du budget** (~2,17 USD) et laisse trop peu pour une exploration longue. Le moteur reste fragile sur : nombre de PNJ, identité nominale du PJ, reçus de contribution vides, et (avant correctif) destruction du profil `rich`.

## Artifacts

`qa/artifacts/vps/lot20-real-llm/openai-pass/` (traces expurgées)  
`docs/qa/LOT20_DEFECTS.md`
