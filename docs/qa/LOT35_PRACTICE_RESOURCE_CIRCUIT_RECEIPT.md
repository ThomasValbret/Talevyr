# Lot35 — Objet de la pratique jusqu’à la réponse publique

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Tête revue précédente :** `3867938`  
**Aucun appel payant. Aucun déploiement.**

## Correction

Le circuit perdait la ressource entre réforme et réponse (`La liste des passages…`).  
`_concrete_practice_difference` relit désormais `resourceSummary` / `whatMatters`.  
`consult_or_exercise` (« Je vais voir quand je peux arroser ») lit l’état courant : registre médié vs consultable ; attribution de tour et disponibilité restent distinctes. Réforme déjà en vigueur → même révision. Consultation → allocation intacte. `X-Command-Id` est rattaché à la décision.

## Paroles exactes (graine 3610)

**PJ :** Je vais voir quand je peux arroser

### Avant réforme
- **MJ :** L’allocation de l’eau et les tours de culture reste sous le contrôle de Combine de Spaillfies. Le registre n’est pas public : pour savoir quand vous pourrez en bénéficier, il faut passer par cette autorité. Aucun tour ne vous est attribué.
- **Fait :** Ressource tenue : la commune des jardins alloue l’eau et les tours de culture.
- **Peut :** passer par l’autorité pour un tour (`seek_authority_for_slot`)

### Après réforme
- **MJ :** Le registre d’allocation de l’eau et les tours de culture est consultable : tenue par Combine de Spaillfies à Baie Pourkpi ; objet : l’eau et les tours de culture ; tours et disponibilités selon les conditions propres à chaque attribution. Aucun tour ne vous y est attribué. Vous pouvez demander une attribution ou négocier, sans que la consultation seule change l’allocation.
- **Fait :** même ressource ; campagne : registre ouvert (`register_open`)
- **Peut :** demander une attribution / négocier (`request_attribution_or_negotiate`)

### En A2
- **MJ :** (même texte `register_readable` dès la première démarche pertinente)
- **Fait :** continuité campagne après `campaign/next-scenario`
- **Peut :** idem

B + autonome (même version) : même démarche → `mediated_access`.

Preuves : `qa/runtime/v282/lot35_player_excerpts.json`, `lot35_circulation.json`.

## Seconde pratique (noms masqués)

Même mécanisme « liste ouverte » sur une autre ressource → effet public distinct une fois les noms propres masqués.

## Frontière de simulation

| Moteur | Fournisseur (sim) |
|---|---|
| Ressource, accès, révision, consultation, actorId/commandId, texte public des actes population | Voix seule |

## Régressions

```text
pytest tests/test_lot35_practice_resource_circuit.py \
       tests/test_lot34_practice_campaign_play.py \
       tests/test_lot33_ordinary_practice_facts.py \
       tests/test_lot32_seek_arbitration_circuit.py \
       tests/test_lot31_seek_contact_and_layers.py -q
# 32 passed
```

## SHA testé

`f7e771828fd47bbd88505d1a96177112fe4b10ce` (poussé sur PR #41).
