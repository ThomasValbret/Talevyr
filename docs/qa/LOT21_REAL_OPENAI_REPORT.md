# Lot 21 — Rapport passe OpenAI réelle (autorisée)

**Autorisation :** clé éphémère, plafond **3,00**, fenêtre **24 h**  
**Stage isolé :** `/var/lib/talevyr-lot21/stage` (ports 18146/18446) — bêta publique non touchée  
**Branche :** `codex/lot21-multi-role-architecture` @ `ef6b48c`  
**Image moteur :** `talevyr-beta:lot21-ef6b48c`  
**Clé :** stockée uniquement sous `control/openai-ephemeral/secret` (hors git) ; jamais journalisée

## Synthèse

| Métrique | Valeur |
|---|---|
| Tours humains | **16** |
| Appels OpenAI payants | **11** |
| Coût estimé | **≈ 0,005729 USD** / 3,00 |
| Mode | flex (`gpt-6-luna`) |
| Compagnons | Lyra Fen, Tor Brand |
| PNJ au lancement | 4 majeurs + **2 ordinaires créés** (`Nessa Varn`, `Iven Rusk`) |
| Lieu | Tour de guet engloutie |

## Expérience A — un fournisseur, plusieurs rôles

Le même modèle a produit des paroles distinctes selon le destinataire nommé :

- **Lyra Fen** (compagnon) répond en connaissance limitée sur la quittance (tour 1).
- **Aster Quill** (PNJ) se présente et motive sa présence (tour 2).
- **Tor Brand** prend une initiative propre quand sollicité (tour 8).
- **Marshal Thorn** négocie ses conditions (tour 9).
- Le **MJ** cadre la scène et les examens matériels (tours 4, 10).

Preuve d’adresse naturelle Lot21 : les tours n’ont pas utilisé `addressedToActorId` UI ; les noms dans le texte ont suffi.

Les traces `invocationTrace` ne remontent pas encore via `/view` (événements vides côté projection) — à corriger ; la différenciation est néanmoins visible dans `history.speaker`.

## Expérience B — financement partagé

**Partielle.** Une seule clé fournie. Les APIs `share_pools` sont en place sur la branche ; pas de second fournisseur distinct à brancher dans cette passe.

## Expérience C — MJ humain assisté

`POST …/gm-assist/generate` a renvoyé **403** via la passerelle bêta (« pas partie de votre espace de jeu »). Le spawn PNJ ordinaire assisté n’a donc pas été exercé par l’API cockpit ; en revanche la prep fournisseur a bien créé des `newNpcs` ordinaires.

## Qualité narrative (extraits)

- Ouverture jouable (quittance aux deux encres, pavillon de registre).
- Compagnons différencient faits vs hypothèses.
- Négociation avec Marshal Thorn concrète (déclarations consignées, pas d’arrestations sur rumeurs).
- Examen du cachet : détail matériel (date brouillée) sans forcer un gain mécanique.

## Anomalies P1

- Plusieurs tours tardifs : `no_paid_call_on_turn` / avis « MJ n’a pas pu confirmer » / « réponse Aster non produite » — dégradation partielle après ~10 appels (à investiguer : indisponibilité provider/contribution, pas un dépassement de plafond).
- Bio lobby Mira → table **Soren Voss** (collision d’identité déjà vue Lot20).
- Traces d’invocation non exposées dans la vue publique.

## Artefacts

Sous `/var/lib/talevyr-lot21/stage/artifacts/openai-pass/` : `proof.json`, `turn_01.json`…`turn_16.json`, `supplier-real-openai.jsonl`, `world_after_launch.json`, `console.log`.

## Suite recommandée

1. Exposer `invocationTrace` dans la projection `/view` ou `/gm-assist`.
2. Débloquer `gm-assist/generate` derrière la passerelle bêta (scopes).
3. Diagnostiquer les tours sans appel après le 10ᵉ.
4. Révoquer la clé côté OpenAI à l’échéance des 24 h.

## Lot 21 bis (suivi)

Les points 1–3 sont traités sur la même branche (voir `LOT21_BIS_HARDENING_REPORT.md`).

**Cause exacte des ruptures T5–7 / T11–16 :** refus flex OpenAI `429 resource_unavailable` (pas un épuisement de plafond). Les contributions concernées étaient marquées `done` avec `fault_containment_minimum_continuity` — ce ne sont **pas** des tours narratifs réussis.

**LLM post-correctifs :** non rejoué dans la passe bis (`LLM_NOT_TESTED` pour la re-qualification cognitive des correctifs).
