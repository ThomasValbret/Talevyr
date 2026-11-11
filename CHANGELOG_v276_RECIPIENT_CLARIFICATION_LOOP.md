# Table Vivante v276

## Added

- `recipient_clarification_policy_v1` et
  `recipient_clarification_runtime_v1` ;
- chaîne de prompts `CLARITY_GATE_STAGE_1` / `CLARITY_GATE_STAGE_2` ;
- répétition persistante vers PJ IA ou MJ IA ;
- vote humain lié au siège pour passer le tour ;
- paramètres de création : activation, nombre d’essais, majorité/unanimité ;
- carte de clarification sur `/table` ;
- tests moteur humain, PJ IA, MJ IA, vote et épuisement des essais.

## Changed

- version produit `0.2.76` ;
- état de session initial `table_vivante_rpg_v6` ;
- import de `branch_demo` rendu paresseux afin que le moteur reste testable sans
  charger FastAPI prématurément ;
- les actions acceptées sont arbitrées à partir de la reformulation interne,
  tandis que le transcript conserve le texte original.

## Guardrails

- aucune conséquence, dépense ou demande de jet avant compréhension ;
- impossible de relancer la conversation ou de passer manuellement pendant
  l’attente ;
- reformulation et contexte du destinataire retirés de la projection joueur ;
- une parole hors tour ne peut pas bloquer l’initiative courante.

