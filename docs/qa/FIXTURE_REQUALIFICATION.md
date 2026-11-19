# Requalification des huit fixtures temporelles

Base exacte : `5e008221283b102f24aa8f1183042d5df7ad9253`. Candidat applicatif rappel : `326c567391208c073780382c856250fc78adb84e`. Proposition QA base : `eebe1feee8d3477112f305be361f67e3530c96ab`. Proposition QA candidate, incluant le complément UI local et le contrôle de la liste rechargée : `5b4d48150e936c9b14d9dd8ec63b5a7939c44618`.

## Reproduction d'origine et adaptation

Le résultat rouge préexistant est conservé dans `qa/artifacts/vps/canonical-recall/fixture-comparison.json`: 0 succès / 8 échecs identiques sur base et candidat. Deux appels v260 n'avaient pas `X-Table-Capability` et s'arrêtaient en `401`; six tests v281 échouaient à la création d'un métier synthétique désormais rejeté. Les assertions métier n'avaient donc pas été exécutées.

Les seules adaptations apportées aux fixtures : créer l'identité de capacité depuis le bootstrap de test; conserver un contrôle négatif qui vérifie toujours le `401` sans capacité; envoyer identifiant de commande/révision pour les commandes mutantes; utiliser une réponse fournisseur simulée à la frontière transport des tests de conversation; établir explicitement la position du personnage dans le lieu accepté pour ce témoin; remplacer les métiers obsolètes par les valeurs reconnues du catalogue courant. Le contrôle de confidentialité de sync vérifie le contrat actuel, qui masque `conversationLoop` dans la projection non détaillée, tout en vérifiant le texte dans `turnLoop`. Les assertions d'autorité, de connaissance et de persistance n'ont pas été retirées.

## Matrice

| Fixture | Avant | Contrat actuel et adaptation | Base après | Candidat après |
|---|---|---|---|---|
| `test_v260_roleplay_utterance_gets_mj_and_npc_response_without_spending_turn` | 401 sans capacité, avant assertion | capacité de bootstrap; négatif sans capacité; commande/révision; transport simulé; vérifie échange, historique et budget de tour | passe | passe |
| `test_v260_manual_continue_endpoint_keeps_discussion_alive` | 401 sans capacité | mêmes contrôles d'autorité/idempotence; réponse simulée; position initiale explicitée | passe | passe |
| `test_v281_new_session_seeds_authoritative_timeline_and_current_facts` | métier inconnu avant assertion | métier de fixture conforme au catalogue courant | passe | passe |
| `test_v281_action_resolution_commits_event_and_versioned_scene_facts` | idem | même assertion d'événement/version, métier conforme | passe | passe |
| `test_v281_actor_prompt_uses_role_scoped_temporal_memory_without_peer_secret` | idem | métier conforme; l'assertion de secret du pair est conservée | passe | passe |
| `test_v281_private_utterance_is_temporally_visible_only_to_sender_and_recipient` | idem | métier conforme; audiences sender/destinataire conservées | passe | passe |
| `test_v281_player_view_exposes_only_own_temporal_projection` | idem | métier conforme; projection joueur non élargie | passe | passe |
| `test_v281_temporal_projection_survives_session_reload_without_provider_work` | idem | métier conforme; reprise sans nouvel appel | passe | passe |

Résultats exécutés séparément : base = 11 passed (les huit cas plus les trois tests supplémentaires des deux modules); candidat = mêmes 11 passed. La suite ciblée additionnelle du candidat — projection historique, fixtures et tests de rappel — donne 19 passed; les suites lot16/lot17 d'autorité et de récupération ciblées donnent 27 passed. Un avertissement de dépréciation Starlette/httpx seulement. Le contrôle `node --check` sur `table-contributions.js` réussit. Fournisseur simulé pour la partie v260; pas d'appel externe.

Commandes reproductibles (à exécuter depuis le worktree indiqué, avec l'interpréteur bêta) :

```sh
PYTHONPATH=/opt/talevyr-worktrees/canonical-recall-base-5e00822 /opt/talevyr-beta-env/bin/pytest -q tests/test_v260_living_conversation_reaction_loop.py tests/test_v281_canonical_timeline_and_temporal_beliefs.py
PYTHONPATH=/opt/talevyr-worktrees/lot18-fixtures-candidate-20261118 /opt/talevyr-beta-env/bin/pytest -q tests/test_v260_living_conversation_reaction_loop.py tests/test_v281_canonical_timeline_and_temporal_beliefs.py
PYTHONPATH=/opt/talevyr-worktrees/lot18-fixtures-candidate-20261118 /opt/talevyr-beta-env/bin/pytest -q tests/test_lot16_acceptance.py::test_historical_receipt_exposes_only_authorized_player_text tests/test_v260_living_conversation_reaction_loop.py tests/test_v281_canonical_timeline_and_temporal_beliefs.py tests/test_canonical_recall_prompt.py
```

Les fichiers de test définissent leurs bases avant imports sous `/tmp/talevyr-lot18-base` ou `/tmp/talevyr-lot18-candidate`; aucune base de production ou de bêta n'est référencée. Le redémarrage applicatif n'est pas nécessaire à ces tests.

Les preuves confirment les contrats exercés par ces tests; elles ne valent ni navigateur authentifié, ni campagne fournisseur. Les autres tests non exécutés ne sont pas réputés qualifiés. L'artefact résumé expurgé est `qa/artifacts/vps/lot18/fixture-requalification.json`.
