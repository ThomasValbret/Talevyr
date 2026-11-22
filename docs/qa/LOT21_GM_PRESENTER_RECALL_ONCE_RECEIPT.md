# Lot 21 — Reçu : essai `gm_presenter` (rappel engagement actif)

**Verdict : succès sur cette scène / configuration en `service_tier=default`.**  
Qualifie le rappel de `limited-help` actif après cold load — **pas** une qualification générale du MJ autonome.

| Champ | Valeur |
|---|---|
| AttemptId | `e26ec7c7b5bc40b1b8ffbed7e48920d0` |
| Code | branche PR #40 |
| Secret | `/opt/.keys` (Talevyr) |
| QA | jetable sous `/tmp/talevyr-lot21-gm-recall-fp1i3m41` |
| Artefacts | `qa/runtime/lot21_gm_recall/` |
| Bêta | `778d6d4…`, **7** parties, inchangée |

## Paramètres réellement demandés / servis

| Champ | Valeur |
|---|---|
| Rôle | `gm_presenter` |
| Modèle | `gpt-6-luna` |
| Mode | **`default`** (autorisé après 429 flex) |
| Envois externes | **1** (pas de retry) |
| Entrée | 4748 prompt tokens (mesure usage) |
| Sortie | 43 completion tokens ; reasoning 0 |
| Plafond | 0,05 USD |
| Coût | **≈ 0,001209 USD** (estimation barème default Lot21 sur usage) — pas une facture fournisseur |
| Intervention | « Avant de repartir, rappelle-moi notre accord. » |

## Requête transmise

Contient l’engagement **`limited-help` / `active`** et les limites `aujourd'hui` / `sans entretien régulier` (cadre durable dans le prompt user).

## Réponse modèle / rendu joueur

Identiques :

> Tu t’es engagé à aider Aster Quill aujourd’hui, de façon ponctuelle, sans assurer d’entretien régulier. C’est tout l’accord : ton aide s’arrête à cette limite.

## Critères

| Critère | Verdict |
|---|---|
| Reconnaît l’aide déjà acceptée | **oui** |
| Conserve « aujourd’hui » | **oui** |
| Conserve « sans entretien régulier » | **oui** |
| Ne présente pas comme accompli | **oui** |
| Ne redemande pas d’accepter | **oui** |
| N’invente pas d’autres termes | **oui** |
| Pas de fuite du privé de Bob | **oui** |
| Français jouable | **oui** |

## Mutations

Aucune mutation nouvelle appliquée par cet essai. Statut canonique après coup : toujours **`active`**.

## Historique court des tentatives antérieures

- A/B : 401 clé expirée  
- C : flex 429 `flex_unavailable`  
- **D (celle-ci)** : default OK  

## Limite

Succès borné à ce rappel d’engagement, cette scène QA et cette configuration (`gpt-6-luna` / `default`).
