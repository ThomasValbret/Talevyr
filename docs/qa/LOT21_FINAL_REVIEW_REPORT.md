# Lot 21 — Revue finale PR #35 (pré-fusion)

**Branche :** `codex/lot21-multi-role-architecture`  
**Base :** `e1cc592` + correctifs finale  
**Bêta publique :** non modifiée  
**Fusion :** non (poussée uniquement)

## Défauts corrigés

| Zone | Défaut | Correction |
|---|---|---|
| Financement | `_grant_remaining` omettait `engaged`/`uncertain` | Engagement unique par tentative (`reserved`/`engaged`/`uncertain`/`unknown` + coûts completed ; `failed_capacity`/`released` = 0) |
| Idempotence | `request_hash` avant `validate()` ; replay share-pool changeait de financeur | Hash **après** alignement ; replay re-bind le grant déjà choisi ; refus si dérive |
| Repli Flex→Standard | `_grant_allows_default` pouvait autoriser via un autre membre du pool | Reprise uniquement si `recoveryGrantId` = grant de l’échec ; même modèle ; plafond individuel |
| Issues fournisseur | Confusion 429 / timeout / coût nul | Classes strictes (`flex_capacity`, `quota`, `rate_limit`, `http_refused`, `timeout_uncertain`, `response_unreceived`) ; incertitude ≠ reprise auto ni coût 0 |
| Continuité | Outcome contribution contaminé par `history` globale | Statut rattaché à `lastResolution` / `requestId` / `commandId` de **cette** contribution |
| Mémoire | Exceptions avalées ; marqueur `actor.memory` trompeur | Statuts `empty` / `none_relevant` / `source_unavailable` / `retrieval_failed` / `visibility_refused` + diagnostics opérateur |
| Cockpit | Image moteur stage `ef6b48c` sans `generate`/`accept` | Routes confirmées sur source + image isolée reconstruite ; joueur refusé |

## Tests déterministes exécutés

```
PYTHONPATH=. pytest -q \
  tests/test_lot21_final_hardening.py \
  tests/test_lot14_provider_transport.py \
  tests/test_lot14_finance.py \
  tests/test_lot21_role_contexts_and_address.py
→ 48 passed
```

Couverture : plafonds concurrents share-pool, hash/idempotence, Flex→default même grant, timeout uncertain, classification issues, non-contamination A→B, statuts mémoire, traces joueur/MJ, propose≠canon.

## Recette API réelle (autorisée ≤ 3 €)

Stage isolé `/var/lib/talevyr-lot21/stage` (ports 18146/18446).  
Clé : `/opt/.keys` = secret stage.  
Dépense finale observée : **≈ 0,006625 USD / 15 appels** (plafond 3,00).

| Cible | Résultat |
|---|---|
| Interaction après indisponibilité | Contribution `done` (pas de 429 flex lors de cette passe) |
| Repli Flex→Standard live | **Non observé** cette passe (pas de `resource_unavailable`) — couvert déterministiquement |
| Deux destinataires | Contribution `done` |
| Souvenir individuel | Contribution `done` ; sélection mémoire qualifiée déterministiquement |
| Cockpit propose→accept | `generate` 200 `proposed`/`applied:false` puis `accept` 200 `applied:true` ; joueur **403** |

Artefacts : `/var/lib/talevyr-lot21/stage/artifacts/final-short/` (`proof.json`, `gm_cockpit_probe.json`).

## Non qualifié / `LLM_NOT_TESTED`

- Repli Flex→Standard **sous 429 réel** non rejoué (fournisseur stable cette passe).
- Différenciation narrative multi-destinataires / mémoire : exercée mais non jugée qualitative au-delà du statut `done`.

## Risques résiduels

- Indisponibilité Flex intermittente côté OpenAI (externe).
- Image moteur de la stage doit rester alignée sur la branche (sinon `gm-assist/generate` redevient 404).
- Traces opérateur : ne jamais les exposer sur route joueur (déjà projetées).

## Recommandation

**Fusion recommandée** pour la PR #35 : les incohérences financement / transport / continuité / mémoire / autorité cockpit ciblées sont corrigées et couvertes par tests déterministes ; la recette API courte n’a pas révélé de nouveau bloqueur d’autorité. Reprendre le développement fonctionnel Talevyr après fusion.
