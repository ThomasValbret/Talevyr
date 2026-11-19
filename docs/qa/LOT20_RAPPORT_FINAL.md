# Lot 20 — Rapport final (exploration LLM réelle)

**Date de clôture :** 2026-11-19T07:47Z  
**Verdict :** passe exploratoire **terminée et clôturée**. Stage lot20 arrêté. Correctifs poussés vers `main`. Bêta mise à jour (même SHA `38e5ea5` + image moteur patchée).

## Synthèse exécutive

Exploration réelle (pas simulée) sur stage isolé avec OpenAI `gpt-6-luna` flex, puis politique multi-modèles (MJ luna / PNJ nano). La table a produit une campagne jouable (**Val des pèlerins**, quittance Veyre). Le stress agressif a exposé plusieurs P0/P1. Coût réel très bas (**≈ 0,011 USD** / 3,00) après correction du compteur ×1000.

## Références

| Élément | Valeur |
|---|---|
| SHA bêta / stage | `38e5ea565969f5750fedfb1408c4ddc2a5628a04` |
| Image moteur bêta (après Lot20) | `sha256:35c2e934eae3ed6a7b1042cd981975ef0713033e04845042508e5caa36730ed0` |
| Branche de travail | `codex/lot20-real-llm-exploration` → mergée dans `main` |
| Stage | `/var/lib/talevyr-lot20/stage` (ports 18145/18445) — **arrêté** |
| Partie | `9a9d5501-3d54-4dec-bc05-a699ddd75f9b` |
| Chronique exhaustive | `docs/qa/LOT20_CHRONIQUE_EXHAUSTIVE.md` (~1,3 Mo, prompts LLM inclus) |

## Campagne

- Lieu : Val des pèlerins  
- Accroche : quittance aux deux encres (Veyre / Marais du miroir)  
- PJ : Mira (affichée **Mira Fen** — collision onomastique)  
- Compagnons IA : Lyra Fen, Tor Brand  
- PNJ : Aster Quill, Marshal Thorn (**2** — objectif ≥3 non atteint)  
- Prep OpenAI : **2m 21,761s** (6 appels, 04:26:29 → 04:28:51 UTC)

## Compteurs finaux

| Métrique | Valeur |
|---|---|
| Tours scène (hors PROBE API) | ~21 `done` + 12 `waiting` annulés à la clôture |
| Entrées `history` | 65 |
| Appels OpenAI avec coût | 21 |
| Coût finance | **≈ 0,011067945 USD** |
| Plafond | 3,00 USD (reste ≈ 2,99) |
| Politique modèles (fin de passe) | MJ `gpt-6-luna` flex ; PNJ/compagnons/rules `gpt-5-nano` flex + `reasoning_effort=minimal` |

## Correctifs livrés (code)

1. **`beta/finance.py`** — catalogue multi-modèles (`gpt-6-luna`, `gpt-5-nano`, `gpt-5.4-nano`) + tarification `MODEL_RATES` (pas de facturation luna pour nano).  
2. **`branch_demo/regie.py`** — autorise nano ; `reasoning_effort=minimal` pour gpt-5* (sinon HTTP 400).  
3. **`branch_demo/providers.py`** — le modèle financé (`policy['model']`) est appliqué au payload (avant : seul le tier l’était).  
4. **`beta/engine_app.py`** — financement préserve `generationCostPolicy.profile` (`rich`).  
5. **`branch_demo/world_studio.py`** — `themeHints` via `_sid()` (évite 422 `creating`).  
6. **`qa/lot20_openai_transport.py`** — plafond 3 USD + coût nano-USD `/1e9` + estimation par famille de modèle.

## Défauts majeurs observés (détail : `LOT20_DEFECTS.md`)

| Code | Résumé | Statut |
|---|---|---|
| P0 | Partie `creating` orpheline (era libre) | corrigé code ; orphelines UI ouvertes |
| P0 | `stale_revision` acceptée (201) | ouvert |
| P0 | Contributions concurrentes même revision | ouvert |
| P1 | <3 PNJ | ouvert |
| P1 | Nom PJ → Mira Fen | ouvert |
| P1 | `receipt_without_response` | ouvert |
| P1 | Compteur spend ×1000 | **corrigé** |
| P1 | Nano `reasoning_effort=none` → 400 | **corrigé** |
| P1 | Stress bloqué multi-heures (waiting / timeout / jets) | clôturé (annulation opérateur) |
| P2 | Prompt bloat (milliers de tokens in) | ouvert |
| P2 | Invention PNJ nano / ton hors registre | ouvert |

## Qualité narrative (aperçu)

Ouverture concrète et jouable. Les compagnons différencient les faits. Aster répond de façon motivée. Sous stress : refus d’usurpation MJ OK ; vol/quittance avec jet ; ordres contradictoires non exécutés ; OOC state dump non fuité ; échecs nano puis OK après `minimal` ; plusieurs tours stuck en `waiting` (dés / opérations).

## Clôture opérationnelle

- Harness stress tué ; 12 contributions `waiting` → `cancelled`  
- Unités `talevyr-lot20-*` stoppées et désactivées ; container moteur lot20 supprimé  
- Bêta : services redémarrés ; 3 espaces moteur recreés sur image patchée ; healthz OK  

## Livrables docs

- `LOT20_RAPPORT_FINAL.md` (ce fichier)  
- `LOT20_CHRONIQUE_EXHAUSTIVE.md` (timeline + prompts mot à mot)  
- `LOT20_DEFECTS.md`, `LOT20_REAL_LLM_EXPLORATION.md`, `LOT20_OPENAI_INVOCATIONS.md`  
