# Lot38 — Cadrage : géographie fonctionnelle (architecture minimale)

**Statut :** cadrage uniquement — **pas d’implémentation** tant que la réception lot37 (PR #42) n’est pas acceptée.  
**Dépend de :** invariants hiérarchie (`world_hierarchy_v1`, liens typés, expansions campagne).  
**Aucun appel payant / merge / déploiement.**

## Objectif

Composer des mécanismes spécialisés selon les **propriétés du cadre** (faits physiques, ressources, accès), sans traiter fantasy / ville moderne / habitat orbital comme catégories universelles.

## Chaîne causale à produire (tranche minimale)

```text
milieu physique
  → ressources & contraintes
    → implantation & infrastructures
      → voies de déplacement & accès (existing/proposed/validated)
        → activités & dépendances sociales
          → connaissances & possibilités d’action
```

Chaque nœud conserve : `id` stable, `localSeed`, `producerVersion`, `provenance`, `validationStatus`.  
Les faits **acceptés** (auteur / fonderie validée / campagne) priment sur tout complément procédural.

## Distinction génération vs importation

| Cas | Règle |
|---|---|
| Nouvelle région fictive | Algorithmes procéduraux OK ; provenance `procedural` |
| Région réelle / historique importée | Conserver sources, dates, provenance documentaire ; **ne jamais** présenter une invention procédurale comme fait documenté |

## Preuve d’acceptation (quand le lot sera ouvert)

1. Deux lieux, **mêmes ids et graine**, une seule contrainte pertinente changée → déplacements / ressources / activités diffèrent pour une raison explicable (`stale` puis ré-expansion).
2. Action libre de joueur exploitant la différence → sauvegarde → reprise ; effet issu du monde accepté + conséquences campagne.
3. Seconde génération à paramètres constants, noms masqués → diversité **structurelle**.

## Périmètre différé

Moteur géophysique lourd (relief continu, climats globaux, etc.) **sauf** s’il apporte une différence jouable vérifiable sur la chaîne ci-dessus.

## Points d’extension (réutiliser, ne pas forker)

- `prepare_global_structure` / `ensure_regional_structure` / `expand_playable_detail`
- `practicable_links` + validation spatiale
- `seal_reusable_world` / overlays campagne (`hierarchyExpansions`)
- `milieu_sketch` + pratiques ordinaires pour l’aval « activités → actions »

## Livrable initial recommandé (future PR)

Une seule tranche causale complète (ex. contrainte d’accès physique → mode de déplacement praticable → activité locale) branchée sur la hiérarchie, avec tests de preuve ci-dessus — sans atlas géophysique.
