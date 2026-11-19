# Lot 20 — Analyse invocation par invocation (OpenAI)

Périmètre : pass OpenAI autorisé (plafond 3 USD), partie `9a9d5501…` / native `2a60352b…`, modèle **`gpt-6-luna`**, mode **`flex`**.

## Combien d’appels ?

| Périmètre | Nombre |
|---|---|
| **Appels OpenAI payants réussis (session autorisée)** | **6** |
| Dont préparation (validation + 3 tâches) | 4 |
| Dont jeu (après launch) | 2 |
| Tentatives Ollama antérieures sur le même stage (hors budget 3 €) | 2 complétées + ~10 `uncertain`/timeout — **0 USD distant** |

**Coût réel estimé (finance, nano-USD → USD)** : **≈ 0,00287 USD** (~0,29 centime) pour les 6 appels — **pas** 2,87 USD.

Erreur corrigée : le compteur `spend.json` du transport divisait les nano-USD par `1e6` au lieu de `1e9` (**×1000**). Les champs `cost` de `finance.sqlite` étaient déjà justes.

Tarif flex appliqué par Talevyr (par **million** de tokens) : entrée ~**0,125 $/M** (borne haute / cache-write 12h pour l’ordinaire non distingué), sortie **0,25 $/M**.  
(Le libellé `ratesAppliedUSDPerMillion.input: 0.05` dans le payload est incohérent avec la formule entière 125 nano/token → 0,125 $/M.)

Sources : `finance.sqlite` (attempts `5c9b3ed7` … `339e41d1`), `supplier-real-openai.jsonl`, `history.json`.

---

## Tokens exacts par appel (usage OpenAI)

| # | Rôle | Prompt | Sortie | Total | Latence | **USD** (finance) | out/in |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | validation | 78 | 33 | 111 | 11,9 s | **0,000018** | 42 % |
| 2 | scenario_plan | **3 754** | **1 910** | 5 664 | 63,5 s | **0,000947** | 51 % |
| 3 | npc_and_cast | **2 793** | 331 | 3 124 | 16,7 s | **0,000432** | 12 % |
| 4 | opening_frame | **5 039** | 567 | 5 606 | 21,5 s | **0,000772** | 11 % |
| 5 | gm_presenter | **4 024** | **113** | 4 137 | 7,4 s | **0,000531** | **2,8 %** |
| 6 | npc_director | 1 200 | 87 | 1 287 | 14,2 s | **0,000172** | 7 % |
| | **Σ** | **16 888** | **3 041** | **19 929** | ≈135 s | **≈ 0,00287** | — |

### Ce qui reste absurde (tokens, pas le prix)

- **#5** : ~4 000 tokens de prompt pour **113** tokens de sortie — gaspillage de contexte, même si ça ne coûte que ~0,05 centime au tarif $/M.
- **Cache** : `cached_tokens=0` partout, `cache_write ≈ prompt` : pas de réutilisation entre appels.
- Le stop « budget 3 € » du harnais était **faux** (seuil atteint sur le compteur ×1000). Il restait ~**2,997 USD** de plafond.

## Tableau déclencheur / objectif / résultat

| # | UTC | Déclencheur | Objectif | Résultat |
|---|---|---|---|---|
| 1 | 04:26:41 | `prepare` …`:provider-validation` | Sonde fournisseur | OK — graine FR ; `eligible` |
| 2 | 04:27:45 | même `prepare` / tâche `scenario_plan` | Plan de campagne JSON | OK — « La quittance aux deux encres » |
| 3 | 04:28:02 | même `prepare` / `npc_and_cast` | Affiner cast / PNJ | OK — Aster, Marshal (2 PNJ) |
| 4 | 04:28:24 | même `prepare` / `opening_frame` | Texte 1ʳᵉ scène | OK — Val des pèlerins |
| 5 | 04:28:34 | contribution tour 1 | `gm_presenter` | OK — MJ ventriloque Lyra + Tor |
| 6 | 04:28:51 | contribution tour 2 | `npc_director` | OK — réplique Aster |

---

## Détail des 6 invocations OpenAI

### Appel 1 — Validation fournisseur

- **Déclencheur** : premier `POST …/prepare` (`X-Command-Id: lot20o-prepare-main-0-c7280de3`), phase interne `:provider-validation`.
- **Objectif** : vérifier authentification + capacité de réponse avant toute génération de campagne (sonde courte, max 1024 tokens).
- **Prompt** : MJ IA, une phrase-graine d’ouverture en français, sans démarrer la partie.
- **Résultat** :  
  > Sous une pluie d’étoiles, la cité ferme ses portes : retrouverez-vous le messager disparu ou sauverez-vous le quartier condamné ?  
  Appliqué (`eligible`). N’entre pas dans le canon de la campagne finale (sonde jetable).

### Appel 2 — Architecture scénario (`scenario_plan`)

- **Déclencheur** : suite du même `prepare`, tâche async `scenario_plan`.
- **Objectif** : produire le plan JSON de lancement (`enrich_or_replace_scenario_plan_for_launch_preparation`) — fronts, hook visible, vérité cachée, etc.
- **Résultat** : plan retenu autour de **« La quittance aux deux encres »** (Val des pèlerins, quittance Veyre / Marais du miroir). Appel le plus cher (~33 % du budget total).

### Appel 3 — Distribution (`npc_and_cast`)

- **Déclencheur** : même `prepare`, tâche `npc_and_cast` (dépend du plan).
- **Objectif** : affiner PNJ / voix / hooks (`refine_npc_and_cast_for_launch_preparation`).
- **Résultat** : cast jouable — notamment **Aster Quill** (témoin/relieuse) et **Marshal Thorn** (pression) ; compagnons Lyra / Tor déjà cadrés. Seulement **2 PNJ** matérialisés en acteurs (défaut lot20).

### Appel 4 — Ouverture (`opening_frame`)

- **Déclencheur** : même `prepare`, tâche `opening_frame`.
- **Objectif** : texte d’ouverture + lieu + pression initiale pour la table.
- **Résultat** : scène salle commune, quittance sous feuille claire, Aster propose l’examen sans engagement. Texte repris comme 1ʳᵉ entrée `history` type `gm`. Préparation → `status=done` / launch `playable`.

### Appel 5 — MJ en jeu (`gm_presenter`)

- **Déclencheur** : contribution scène tour 1 — joueur : *« Je salue Lyra Fen et Tor Brand… »* (`contribution-559a6ae1…`).
- **Objectif** : narration / voix de table après l’intention joueur (présentateur MJ).
- **Résultat** : une seule réponse MJ qui fait parler **Lyra** puis **Tor** (faits établis vs incertains sur la quittance). Pas d’appel séparé `companion_director` sur ce tour — les compagnons sont ventriloqués par le MJ.

### Appel 6 — Directeur PNJ (`npc_director`)

- **Déclencheur** : contribution scène tour 2 — joueur interpelle Aster Quill (`contribution-bec63091…`).
- **Objectif** : une réplique courte in-character pour Aster.
- **Résultat** : réponse PNJ cohérente (achat papier déclassé, nom Veyre, refus de vendre à l’aveugle). Entrée `history` type `npc`.

---

## Ce qui n’a **pas** généré d’appel

| Attendu possible | Observation |
|---|---|
| `companion_director` dédié | Aucun attempt finance de ce rôle sur les 2 tours — compagnons via `gm_presenter` |
| `rules_arbiter` | Aucun (pas d’action à jet mécanique encore) |
| Tours 3+ | Stop budget (~0,13 USD restants) |
| Save / restore | Non atteint |

---

## Lecture coût / efficacité

1. **Coût total ≈ 0,29 ¢** — négligeable vs plafond 3 USD.
2. Répartition : prep (#1–#4) ≈ 75 % de ces 0,29 ¢ ; jeu (#5–#6) ≈ 25 %.
3. Le vrai problème n’est pas le tarif $/M, c’est le **volume de prompt** (surtout #4 et #5).
4. Suite de partie encore possible sous le même plafond (harnais à relancer avec spend corrigé).

---

## Rappel Ollama (hors crédits OpenAI)

Avant la clé éphémère : sondes / tentatives `scenario_plan` via `qwen3:8b`, surtout en **timeout / uncertain**. Ces lignes existent dans `finance.sqlite` mais **ne sont pas** des appels OpenAI payants et ne comptent pas dans les **6** ci-dessus.

---

## Fichiers liés

- `qa/artifacts/vps/lot20-real-llm/openai-pass/supplier-real-openai.jsonl`
- `qa/artifacts/vps/lot20-real-llm/openai-pass/history.json`
- `qa/artifacts/vps/lot20-real-llm/openai-pass/proof.json`
- Stage live : `/var/lib/talevyr-lot20/stage/control/finance.sqlite`
