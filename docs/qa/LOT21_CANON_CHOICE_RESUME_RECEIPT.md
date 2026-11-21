# Lot 21 — Reçu : recette canon → choix joueur → conséquences → reprise

**Verdict : séquence gratuite démontrée de bout en bout. Lot clôturé pour cette mission.**  
Aucune bascule bêta. Aucun appel fournisseur externe.

| Champ | Valeur |
|---|---|
| Exécuté (UTC) | 2026-11-21 (run pytest isolé) |
| Code testé | `/tmp/Talevyr` @ `5fa62066bce2c0c580972322f5c66dbe31604e4f` (main documentaire) + ce commit de recette |
| Candidat servi (bêta, non modifié) | `778d6d431f412b1c7b293e63694c1c644a022864` |
| Environnement | instance QA jetable — `DB_PATH` temporaire lot5, TestClient in-process + **sous-processus Python froid** pour la reprise |
| Preuve automatisée | `tests/test_lot21_canon_choice_resume_recipe.py` |
| Artefact JSON | `qa/runtime/lot21_recipe/lot21_canon_choice_resume_last.json` |
| Parties bêta | **7** (inchangé) |
| Stage `fd2f0cda-b251-4efe-bddf-b6bef2307e02` | non touché |
| Appels payants | **0** |

## Différences pertinentes vs candidat servi

Le code exercé est le `main` documentaire (`5fa62066…`, qui inclut déjà `778d6d4…` + reçus d’attestation). Aucune divergence moteur nécessaire pour cette scène : la recette s’appuie sur les chemins déjà présents (action joueur, conséquences canoniques, capacités, cadre durable MJ).

## État initial (préparation opérateur documentée)

Initialisation via API opérateur `POST …/canonical-consequences` (pas le choix évalué) :

| Fait | Portée | Contenu |
|---|---|---|
| `aster-paraph` | privé Alice | paraphe d’Aster faux |
| `parcel-lease` | privé Bob | parcelle déjà louée |
| `archive-door` | partagé | porte des archives `ajar` |
| `limited-help` | partagé, **`offered`** | aide ponctuelle Alice → PNJ (limites : aujourd’hui, sans entretien régulier) |

**Attendu avant choix :** Alice voit privé A + partagé + engagement `offered` ; Bob voit privé B + partagé + `offered` ; lecture croisée Alice→acteur Bob → **403**.

## Action joueur (chemin réel)

```
POST /api/play/sessions/{sid}/action
X-Table-Capability: <player Alice>
texte: J'accepte : je peux aider aujourd'hui, sans prendre en charge un entretien régulier.
expressionClass: roleplay_utterance
```

Fournisseur **simulé** (`monkeypatch` de `call_chat_provider`) renvoyant une prose PNJ + `<canonical_consequences>` `status=active` avec preuves d’acceptation. Contrôles métier, identité, persistance et idempotence restent réels.

## Conséquence observée

- Engagement `limited-help` : **`offered` → `active`** (pas `fulfilled`).
- Alice : `aster-paraph`, `archive-door`, `limited-help` (pas `parcel-lease`).
- Bob : `parcel-lease`, `archive-door`, `limited-help` (pas `aster-paraph`).
- Relecture croisée : **403**.
- Rejeu du même `X-Command-Id` : `authority.duplicate=true`, **0** appel fournisseur supplémentaire, **pas** de 3ᵉ événement `consequence_commitment`.

## Reprise

| Opération | Détail |
|---|---|
| Type | **Redémarrage de processus** : nouvel interpréteur Python chargeant le même `DB_PATH` |
| Non confondu avec | rechargement de page / restore save explicite |
| Résultat | `status=active` conservé ; `commitmentEventCount` inchangé (2) ; projections A/B inchangées |

## Contexte MJ assemblé (après reprise)

Chemin normal : `_durable_world_prompt_frame` + `_llm_user_prompt` + `build_role_context(role='gm_presenter')`.

Présents dans le cadre assemblé :

- choix / acceptation (évidence et `acceptedByActorIds`) ;
- statut canonique **`active`** ;
- limites `aujourd'hui` / `sans entretien régulier` ;
- distinction offer≠acceptance≠fulfillment rappelée par le cadre ;
- faits autorisés acteur (pas le privé de Bob injecté dans le cadre Alice).

**Limite de preuve :** donnée **persistée** et **présente dans le contexte assemblé**. Une réponse simulée ne prouve pas l’usage correct par un modèle réel.

## Transcription lisible

1. **Opérateur** prépare la scène (privés A/B, porte partagée, engagement `offered`).
2. **Alice** lit ses conséquences : voit son privé et l’offre ; **Bob** lit les siennes : autre privé, même porte et offre.
3. **Alice** accepte oralement l’aide limitée à la table.
4. Le moteur enregistre l’engagement **`active`** ; Alice et Bob voient le statut partagé ; les privés restent cloisonnés.
5. Rejeu de la même commande : rien ne se re-applique.
6. **Processus QA arrêté / relancé** (cold load) : même canon, même point de reprise.

## Défauts corrigés

Aucun défaut bloquant observé sur cette séquence : **pas de patch moteur** requis. Vérification ajoutée : le test de recette ci-dessus.

## Passage LLM réel préparé (non lancé)

| Paramètre | Valeur proposée |
|---|---|
| Scène | la même (après acceptation + reprise) |
| Rôle | `gm_presenter` |
| Modèle | `gpt-6-luna` (tier flex, comme les passes Lot21 antérieures) |
| Objectif | réaction au choix, respect du canon `active`, rappel des limites, sans déclarer `fulfilled` |
| Appels max | **1** |
| Tokens (ordre de grandeur) | entrée ≤ 8k, sortie ≤ 1k |
| Coût plafond à autoriser | **0,05 USD** (marge haute vs ~0,0005–0,001 observé / appel flex) |
| Condition | autorisation de financement applicable ; **ne pas lancer** sans OK |

## Clôture

Recette gratuite A→E (+ assemblage contexte MJ) satisfaite. Pas de nouvelle publication bêta dans cette mission.
