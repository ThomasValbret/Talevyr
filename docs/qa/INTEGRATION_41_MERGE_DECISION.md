# Décision d’intégration — PR #41 (lots 22–36)

**PR :** https://github.com/ThomasValbret/Talevyr/pull/41  
**Branche :** `feature/world-prep-priority-chain`  
**Base :** `main` (`1703631`)  
**Décision :** **GO — candidat prêt à fusionner après revue humaine**  
**Fusion automatique :** non (cette note ne merge pas).

## Candidat

| Rôle | SHA |
|---|---|
| Tête distante avant cette passe | `786df61` |
| Code lot36 qualifié | `25a6f15` |
| Candidat d’intégration (seal-resume + preuves) | `48f63e5fa7aa19dc87dafbaac2c1dc69e91dd792` |
| SHA exécuté (suite critique 41 passed + seal-resume) | `48f63e5fa7aa19dc87dafbaac2c1dc69e91dd792` |

## Périmètre examiné

- Diff cumulatif `origin/main...HEAD` : chaîne lots 22→36 (préparation monde, région jouable, peuplement, pratiques, couches reusable/campagne/scénario, milieu-from-facts).
- Worktrees : un seul checkout `/tmp/Talevyr` sur `feature/world-prep-priority-chain` ; pas de travail plus récent concurrent sur cette PR.
- Agents actifs : aucun autre worktree lot 37/41 détecté au moment de la décision.

## Défaut bloquant trouvé (et corrigé)

**Symptôme :** une sauvegarde / relecture historique pouvait rappeler `materialize_world_artifacts_for_session`, qui reconstruisait le monde au-dessus d’un `reusableWorld` déjà scellé (ex. `inhabited_region_v1` → `v2`, faits milieu perdus).

**Cause :** le chemin de reprise exigeait `present_state.accepted`. Les sceaux legacy / bootstrap posaient `reusableWorld` + empreinte sans marquer `present_state`.

**Correctif :**
1. `seal_reusable_world` marque `present_state` accepté.
2. `materialize` reprend dès qu’un monde scellé (version / empreinte) est présent, sans régénérer une région habitée déjà prête.
3. Un interlocuteur `knows_only` tamponné offre l’initiative (plus de `not_implemented` silencieux) ; « Je m’adresse à X et… » rebind le fil de conversation.

**Preuve :** `qa/runtime/v282/integration_41_historical_continuity.json` + `tests/test_integration_41_seal_resume.py`.

## Vérifications

| Contrôle | Résultat |
|---|---|
| Suite critique lots 22/23/31/35/36 | **41 passed** |
| Continuité historique (empreinte + algo v1 + marqueur milieu) | **ok**, reprise `resumed=true` |
| Isolation overlays campagne A ≠ B | **ok** |
| Anciennes sauvegardes lisibles (sceau sans `present_state.accepted`) | **ok** (réparation douce du step, contenu inchangé) |
| Appels payants / déploiement | **aucun** |

## Risques résiduels (non bloquants)

- Les tests qui scellent un monde puis comptaient sur une rematérialisation silencieuse vers le pack (`voidfront_*`) voient désormais le monde scellé conservé — comportement produit voulu ; le parcours lot35 public reste vert via adresse nommée au décideur.
- La qualification créative LLM réelle hors `sim` n’est pas rejouée ici (hors mandat).

## Décision argumentée

**Fusionner PR #41 vers `main` est recommandé** : la chaîne 22–36 est cohérente, le défaut de continuité historique est corrigé et prouvé, les régressions critiques passent.  
**Ne pas fusionner automatiquement** : laisser la revue humaine confirmer le SHA candidat poussé avec cette note.

## Après fusion

Enchaîner le **lot 37** (génération mondiale hiérarchique) sur une branche séparée, sans second moteur de monde.
