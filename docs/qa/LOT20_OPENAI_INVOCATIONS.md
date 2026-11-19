# Lot 20 — Analyse invocation par invocation (OpenAI)

Périmètre : pass OpenAI autorisé (plafond 3 USD), partie `9a9d5501…` / native `2a60352b…`, modèle **`gpt-6-luna`**, mode **`flex`**.

## Combien d’appels ?

| Périmètre | Nombre |
|---|---|
| **Appels OpenAI payants réussis (session autorisée)** | **6** |
| Dont préparation (validation + 3 tâches) | 4 |
| Dont jeu (après launch) | 2 |
| Tentatives Ollama antérieures sur le même stage (hors budget 3 €) | 2 complétées + ~10 `uncertain`/timeout — **0 USD distant** |

Coût estimé (barème finance flex, transport local) : **2,87125 USD** pour les 6 appels.

Sources : `supplier-real-openai.jsonl`, `finance.sqlite` (attempts `5c9b3ed7` … `339e41d1`), `openai-ephemeral/spend.json`, `history.json`.

---

## Tokens exacts par appel (usage OpenAI)

| # | Rôle | Prompt | cache_write | cached_read | Sortie | Total | Latence | USD est. | out/in |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | validation | 78 | 0 | 0 | 33 | 111 | 11,9 s | 0,018 | 42 % |
| 2 | scenario_plan | **3 754** | 3 751 | 0 | **1 910** | 5 664 | 63,5 s | 0,947 | 51 % |
| 3 | npc_and_cast | **2 793** | 2 790 | 0 | 331 | 3 124 | 16,7 s | 0,432 | 12 % |
| 4 | opening_frame | **5 039** | 5 036 | 0 | 567 | 5 606 | 21,5 s | 0,772 | 11 % |
| 5 | gm_presenter | **4 024** | 4 021 | 0 | **113** | 4 137 | 7,4 s | 0,531 | **2,8 %** |
| 6 | npc_director | 1 200 | 1 197 | 0 | 87 | 1 287 | 14,2 s | 0,172 | 7 % |
| | **Σ** | **16 888** | ≈16 795 | **0** | **3 041** | **19 929** | ≈135 s | **2,871** | — |

### Pourquoi ces chiffres sont absurdes

- **#5** : ~4 000 tokens de prompt pour **113** tokens de sortie (deux répliques de compagnons). Le contexte table est reserialisé presque entier pour un battement court.
- **#4** : 5 039 in / 567 out — l’ouverture coûte surtout en prompt, pas en rédaction.
- **Cache** : `cached_tokens=0` à chaque appel, alors que `cache_write_tokens ≈ prompt_tokens` : tout est réécrit, **rien n’est relu** → pas d’économie cache d’un appel à l’autre.
- Conséquence budget : **75 % du plafond** part en prep (#1–#4) ; un seul tour de jeu « social » (#5) coûte ~0,53 USD.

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

1. **Préparation = 75 % du budget** (appels 1–4 ≈ 2,17 USD) pour ouvrir une table.
2. **Jeu = 25 %** (appels 5–6 ≈ 0,70 USD) pour 2 interventions humaines.
3. L’appel 2 (`scenario_plan`, 1910 tokens out) domine ; les tours de jeu sont nettement plus légers.
4. Un tour « parler aux compagnons » a coûté **~0,53 USD** (gros prompt contexte) pour 113 tokens out — ratio prompt/réponse défavorable.

---

## Rappel Ollama (hors crédits OpenAI)

Avant la clé éphémère : sondes / tentatives `scenario_plan` via `qwen3:8b`, surtout en **timeout / uncertain**. Ces lignes existent dans `finance.sqlite` mais **ne sont pas** des appels OpenAI payants et ne comptent pas dans les **6** ci-dessus.

---

## Fichiers liés

- `qa/artifacts/vps/lot20-real-llm/openai-pass/supplier-real-openai.jsonl`
- `qa/artifacts/vps/lot20-real-llm/openai-pass/history.json`
- `qa/artifacts/vps/lot20-real-llm/openai-pass/proof.json`
- Stage live : `/var/lib/talevyr-lot20/stage/control/finance.sqlite`
