# Lot39 — Schéma : sociétés causales et histoire locale

**Version :** `causal_societies_v1`  
**Fournisseur technique :** `simulated_local_v1` (pas d’appel payant)

## Chaîne

```text
milieu & ressources
  → activités / moyens d’existence
    → dépendances collectives
      → pratiques & institutions (y compris informelles)
        → événements historiques
          → situation présente
            → connaissances & actions des personnages
```

## Couches ontologiques

| Couche | Sens |
|---|---|
| `material_existence` | Ce qui existe matériellement (environnement partagé, ressource, activité) |
| `rules_usages_institutions` | Règles, usages, institutions formelles ou informelles, responsabilités |
| `historical_events` | Ce qui est survenu (date, cause vérifiable, effets, témoins) |
| `interpretations_beliefs` | Ce que chaque habitant croit savoir (peut diverger) |

## Document `world.causalSocieties`

| Champ | Rôle |
|---|---|
| `sharedEnvironment` | Point de passage / ressource partagée (réutilise `causalGeography` si prêt) |
| `communities[]` | Collectivités : régime, livelihood, institution, pratique, responsabilités, affordances, membres |
| `relations[]` | Arêtes stables : `id`, `provenance`, `validFrom`/`validTo`, `dependsOn`, `layer` |
| `historicalEvents` | Baseline (vide) — les événements de jeu vivent en overlay campagne |

## Régimes (non exclusifs, non médiévaux obligatoires)

- `collective_stewardship` — assemblée / tours de garde / accord oral
- `contractual_exchange` — contrats de passage / teneur de termes

Aucune génération automatique de roi, guerre, faction hostile ou crise.

## Overlay campagne

`campaignContinuity.populationOverlays.causalSocieties` :

- `historicalJournal` — durable, jamais tronqué (survit remplacement de pratique / départ)
- `eventCache` — consultation bornée
- `practiceShifts` — effets institutionnels (`replaced`, `validTo`)
- `knowledgeByActor` — **liste** de souvenirs par acteur (jamais écrasée)
- `rumourTransmissions` — canaux explicites (provenance, date, déformation, `uncertainty`)
- `departures` — départs de région sans perte de mémoire/journal
- `initiatives` — actions joueur hors scénario

### Causes (39bis)

`cause.verificationStatus` ∈ `verified` | `unverified` | `disputed`.  
Un `ref` / `kind` renseigné **sans** évidence résolue reste `unverified`.  
`cause.verifiable` n’est qu’un alias déprécié de `status == verified`.

### Témoins

`witnessIds` = présents validés ou sources fiables (`present_ids` / `reliable_source_ids`).  
Les claims rejetés vont dans `rejectedWitnessClaims`.

### Droits lecteur

`project_society_knowledge_for_reader` / `society_knowledge_prompt_frame` : GM voit causes et statuts ; self voit ses souvenirs ; autre lecteur → vide.

## Empreinte

`world_content_fingerprint` inclut le baseline sociétés (régimes, pratiques, relations) ; les événements restent hors empreinte réutilisable.
