"""Milieu sketch from accepted place facts — not from genre/era alone.

Separates:
- narrative genre / era (frame metadata)
- physical environment (breathable street vs vacuum habitat, etc.)
- social organisation (resource gate, family, artistic, customary…)

Procedural banks fill only missing dimensions and must not contradict
author or already-accepted facts. Algorithm version is stamped so sealed
worlds are not silently regenerated under a newer sketcher.
"""
from __future__ import annotations

import random
from copy import deepcopy
from typing import Any

MILIEU_SKETCH_VERSION = 'milieu_sketch_v2'

# Physical environment ids (kind). Legacy alias ``space`` == ``orbital_habitat``.
PHYSICAL_ORBITAL = 'orbital_habitat'
PHYSICAL_TERRESTRIAL = 'terrestrial'
PHYSICAL_BREATHABLE_URBAN = 'terrestrial_breathable'
PHYSICAL_INTIMATE = 'intimate_cultural'
PHYSICAL_UNDERSPECIFIED = 'underspecified'

_ORBITAL_TOKENS = (
    'orbital', 'orbit', 'habitat', 'airlock', 'sas', 'vacuum', 'vide extérieur',
    'pression', 'pressur', 'module', 'station spatiale', 'space habitat',
    'zero-g', 'zerog', 'décompress', 'decompress', 'hull', 'coque',
    'life support', 'cycle d’air', "cycle d'air", 'cycleur', 'radiatif',
    'anneau', 'spire', 'cycler', 'dock nine', 'voidfront', 'transhuman',
)
_BREATHABLE_TERRESTRIAL_TOKENS = (
    'terrestrial', 'breathable', 'respirable', 'street', 'street_level',
    'quartier', 'balcon', 'open air', 'air libre', 'music_district',
    'musical', 'rue', 'trottoir', 'agora',
)
_INTIMATE_TOKENS = (
    'familial', 'family', 'intimate', 'intime', 'atelier d’art', "atelier d'art",
    'musical circle', 'cercle musical', 'coutume', 'customary', 'foyer',
    'household rites', 'lien affectif', 'kinship', 'parentèle', 'chorale',
    'répétition', 'rehearsal',
)
_RESOURCE_GATE_TOKENS = (
    'alloue', 'allocation', 'registre', 'créneau', 'creneau', 'gué',
    'sas', 'airlock', 'contrôle', 'controle', 'ration', 'fenêtre de paiement',
    'tour de', 'tours de',
)


_BANKS: dict[str, dict[str, tuple[str, ...]]] = {
    PHYSICAL_ORBITAL: {
        'settlementReasons': (
            'un nœud de transfert où la latence et le ravitaillement forcent une halte durable',
            'un abri radiatif devenu habitat après une panne de cycleur',
            'une coopérative de maintenance ouverte sur un quai encore rentable',
        ),
        'livelihoods': (
            'relèves de cycle d’air et de pression',
            'réparation de modules et échange de pièces détachées',
            'jardin hydroponique et rationnement d’eau',
            'tenue de registres de transit et d’audiences',
        ),
        'exchanges': (
            'fenêtres de sas contre pièces et faveurs de créneau',
            'rations et tours de jardin contre main-d’œuvre',
            'crédits de registre et accès au conseil d’habitat',
        ),
        'resourceControls': (
            'le conseil d’habitat tient la liste des invitations et des créneaux',
            'la direction des docks ouvre ou ferme le cycle d’air',
            'la commune des jardins alloue l’eau et les tours de culture',
        ),
        'pastEvents': (
            'une panne de pression encore citée quand on négocie un créneau',
            'un déficit de rations qui a forcé des échanges de corvées entre modules',
            'une audience de conseil qui a scellé qui parle encore pour le quai',
        ),
        'occupations': (
            'technicien de sas', 'clerc du conseil', 'steward des rations',
            'mécanicien de modules', 'hôte du réfectoire', 'tenue de registre',
        ),
    },
    PHYSICAL_TERRESTRIAL: {
        'settlementReasons': (
            'un gué et un marché où les convois doivent s’arrêter',
            'une source et des terres labourables à l’abri du vent',
            'un carrefour de routes où la taxe et l’échange se croisent',
        ),
        'livelihoods': (
            'passage du gué et garde des approches',
            'marché, portage et tenue de comptes',
            'cultures, allotissements et échanges de corvées',
            'atelier, réparation et pièces pour les convois',
        ),
        'exchanges': (
            'droit de passage contre service ou monnaie',
            'récoltes et tours de jardin contre main-d’œuvre',
            'pièces, outils et dettes inscrites au registre',
        ),
        'resourceControls': (
            'la guilde du gué tient qui passe et quand',
            'le bureau des comptes ouvre la fenêtre de paiement',
            'la commune alloue l’eau et les lots',
        ),
        'pastEvents': (
            'une crue qui a déplacé le gué et les dettes',
            'une disette qui a imposé les échanges de corvées',
            'un jugement de marché encore cité pour les litiges',
        ),
        'occupations': (
            'gardien du gué', 'clerc du marché', 'jardinier alloti',
            'porteur', 'hôte de l’auberge', 'tenue de registre',
        ),
    },
    PHYSICAL_BREATHABLE_URBAN: {
        'settlementReasons': (
            'des rues respirables où le passage et la musique tiennent le quartier',
            'un îlot d’immeubles à air libre devenu lieu de rencontre',
            'un carrefour de balcons et d’ateliers encore habité',
        ),
        'livelihoods': (
            'spectacles de rue, répétitions et location de salles',
            'petit commerce d’étage et services de voisinage',
            'entretien des balcons, toits et passages communs',
            'cours de musique et échanges de faveurs entre voisins',
        ),
        'exchanges': (
            'créneaux de salle contre service ou monnaie',
            'faveurs de voisinage et prêts d’instruments',
            'partage de repas et de veilles entre foyers',
        ),
        'resourceControls': (
            '',  # often none — filled only when facts demand a gate
        ),
        'pastEvents': (
            'une nuit de musique qui a scellé qui ouvre encore la salle',
            'une dispute de balcon encore citée entre voisins',
            'un déménagement collectif qui a redistribué les ateliers',
        ),
        'occupations': (
            'musicien de rue', 'hôte de salle', 'voisin médiateur',
            'réparateur d’instruments', 'tenancier d’étage', 'enseignant local',
        ),
    },
    PHYSICAL_INTIMATE: {
        'settlementReasons': (
            'un foyer et des liens de parentèle qui tiennent le lieu',
            'un atelier partagé où l’affection et la coutume organisent la vie',
            'un cercle intime qui habite ensemble pour créer et se soutenir',
        ),
        'livelihoods': (
            'entretien du foyer et care entre proches',
            'pratique artistique partagée et répétitions',
            'coutumes et rites qui rythment la semaine',
            'échange de faveurs affectives et de savoir-faire',
        ),
        'exchanges': (
            'temps de présence contre aide concrète',
            'savoirs transmis dans la parentèle',
            'invitations et dettes de reconnaissance',
        ),
        'resourceControls': (
            '',
        ),
        'pastEvents': (
            'une rupture familiale encore citée à table',
            'une œuvre commune qui a lié les présents',
            'un deuil ou une fête qui a redessiné les rôles',
        ),
        'occupations': (
            'parent gardien', 'artiste du cercle', 'médiateur familial',
            'cuisinier du foyer', 'gardien de coutume', 'élève local',
        ),
    },
    PHYSICAL_UNDERSPECIFIED: {
        'settlementReasons': (
            'un arrêt utile où les gens ont fini par rester',
            'un abri et des échanges qui ont tenu dans la durée',
            'un carrefour d’intérêts locaux encore actif',
        ),
        'livelihoods': (
            'services locaux et entretien du site',
            'échanges de travail et de faveurs',
            'petite production et réparation',
            'accueil des passants et tenue de lieux communs',
        ),
        'exchanges': (
            'faveurs et services contre présence',
            'biens locaux et dettes légères',
            'informations et accès aux communs',
        ),
        'resourceControls': (
            '',
        ),
        'pastEvents': (
            'un incident local encore cité pour les décisions',
            'un accord de voisinage qui a tenu',
            'une pénurie passagère qui a changé les habitudes',
        ),
        'occupations': (
            'habitant', 'hôte local', 'réparateur',
            'courtier de faveurs', 'gardien de lieu', 'témoin local',
        ),
    },
}


def _pick(rng: random.Random, rows: tuple[str, ...] | list[str]) -> str:
    choices = [str(r) for r in rows if str(r).strip()]
    if not choices:
        return ''
    return str(rng.choice(choices))


def _blob_of(*parts: Any) -> str:
    bits: list[str] = []
    for part in parts:
        if isinstance(part, dict):
            for key in (
                'environment', 'physicalEnvironment', 'habitat', 'biome',
                'summary', 'name', 'landmark', 'pressure', 'function',
                'ordinaryUse', 'usage', 'activities', 'relations',
            ):
                val = part.get(key)
                if isinstance(val, (list, tuple)):
                    bits.extend(str(x) for x in val if str(x).strip())
                elif val:
                    bits.append(str(val))
            for tag in part.get('tags') or []:
                bits.append(str(tag))
            for res in part.get('resources') or []:
                bits.append(str(res if not isinstance(res, dict) else res.get('name') or res.get('label') or res))
            for act in part.get('activities') or []:
                bits.append(str(act if not isinstance(act, dict) else act.get('label') or act.get('name') or act))
        elif isinstance(part, (list, tuple)):
            bits.extend(str(x) for x in part if str(x).strip())
        elif part:
            bits.append(str(part))
    return ' '.join(bits).casefold()


def _score_tokens(blob: str, tokens: tuple[str, ...]) -> int:
    return sum(1 for tok in tokens if tok in blob)


def collect_accepted_facts(world_doc: dict[str, Any]) -> dict[str, Any]:
    """Harvest place / history / institution / relation facts that may govern the milieu."""
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict) and p.get('id')]
    institutions = [i for i in (world_doc.get('institutions') or []) if isinstance(i, dict)]
    history = (world_doc.get('categories') or {}).get('history') if isinstance(world_doc.get('categories'), dict) else {}
    history_entries = list((history or {}).get('entries') or []) if isinstance(history, dict) else []
    geography = (world_doc.get('categories') or {}).get('geography') if isinstance(world_doc.get('categories'), dict) else {}
    constraints = world_doc.get('constraints') if isinstance(world_doc.get('constraints'), dict) else {}
    creative = world_doc.get('creativeProvenance') if isinstance(world_doc.get('creativeProvenance'), dict) else {}
    authored_milieu = world_doc.get('milieuFacts') if isinstance(world_doc.get('milieuFacts'), dict) else {}
    pressure_bits: list[str] = []
    activities: list[str] = []
    relations: list[str] = []
    resources: list[str] = []
    dependencies: list[str] = []
    for place in places[:8]:
        pressure_bits.append(_blob_of(place))
        for act in place.get('activities') or []:
            activities.append(str(act if not isinstance(act, dict) else act.get('label') or act.get('name') or act))
        for rel in place.get('relations') or []:
            relations.append(str(rel if not isinstance(rel, dict) else rel.get('label') or rel.get('kind') or rel))
        for res in place.get('resources') or []:
            resources.append(str(res if not isinstance(res, dict) else res.get('name') or res.get('label') or res))
        for dep in place.get('dependsOn') or []:
            if isinstance(dep, dict):
                dependencies.append(str(dep.get('reason') or dep.get('name') or dep.get('kind') or ''))
    for row in history_entries[:6]:
        if isinstance(row, dict):
            pressure_bits.append(str(row.get('text') or row.get('summary') or row.get('label') or row.get('pressure') or ''))
        else:
            pressure_bits.append(str(row or ''))
    if isinstance(geography, dict):
        pressure_bits.append(str(geography.get('summary') or ''))
        for entry in list(geography.get('entries') or [])[:4]:
            pressure_bits.append(_blob_of(entry) if isinstance(entry, dict) else str(entry or ''))
    for inst in institutions[:6]:
        pressure_bits.append(_blob_of(inst))
        if inst.get('summary'):
            pressure_bits.append(str(inst.get('summary')))
    title = str(world_doc.get('title') or '')
    description = str(world_doc.get('description') or world_doc.get('summary') or '')
    pack_tags = list(constraints.get('tags') or []) + list(world_doc.get('sceneTags') or [])
    return {
        'places': places,
        'institutions': institutions,
        'historyEntries': history_entries,
        'pressureBits': [b for b in pressure_bits if str(b).strip()][:24],
        'activities': [a for a in activities if str(a).strip()][:12],
        'relations': [r for r in relations if str(r).strip()][:12],
        'resources': [r for r in resources if str(r).strip()][:12],
        'dependencies': [d for d in dependencies if str(d).strip()][:12],
        'authoredMilieu': authored_milieu,
        'creativeProvenance': creative,
        'title': title,
        'description': description,
        'packTags': pack_tags,
        'genre': str(constraints.get('genre') or world_doc.get('genre') or ''),
        'era': str(constraints.get('era') or ''),
        'blob': _blob_of(
            title, description, ' '.join(str(t) for t in pack_tags),
            *pressure_bits, *activities, *relations, *resources, *dependencies,
            authored_milieu,
        ),
    }


_KNOWN_PHYSICAL_IDS = {
    PHYSICAL_ORBITAL, 'space', PHYSICAL_TERRESTRIAL, PHYSICAL_BREATHABLE_URBAN,
    PHYSICAL_INTIMATE, PHYSICAL_UNDERSPECIFIED, 'underspecified',
}

_TIER_RANK = {
    'author': 3,
    'accepted_foundry': 2,
    'inferred': 1,
    'provisional_studio': 0,
    'lexical': 0,
    'unknown': 0,
}


def _normalize_physical_id(raw: str) -> str:
    val = str(raw or '').strip().casefold().replace(' ', '_')
    aliases = {
        'space': PHYSICAL_ORBITAL,
        'orbital': PHYSICAL_ORBITAL,
        'orbital_habitat': PHYSICAL_ORBITAL,
        'terrestrial_breathable': PHYSICAL_BREATHABLE_URBAN,
        'breathable': PHYSICAL_BREATHABLE_URBAN,
        'intimate_cultural': PHYSICAL_INTIMATE,
        'intimate': PHYSICAL_INTIMATE,
        'underspecified': PHYSICAL_UNDERSPECIFIED,
    }
    if val in aliases:
        return aliases[val]
    if val in _KNOWN_PHYSICAL_IDS:
        return val
    return ''


def _field_tier(milieu_facts: dict[str, Any], key: str) -> str:
    """author > accepted_foundry > provisional_studio > unknown."""
    prov = milieu_facts.get('fieldProvenance') if isinstance(milieu_facts.get('fieldProvenance'), dict) else {}
    row = prov.get(key) if isinstance(prov.get(key), dict) else {}
    tier = str(row.get('tier') or '').strip()
    if tier in _TIER_RANK:
        return tier
    src = str(milieu_facts.get('source') or '')
    if (
        milieu_facts.get('authorProvided')
        or src == 'author'
        or src.endswith('_authored')
        or src.startswith('test_authored')
        or src.startswith('author')
    ):
        return 'author'
    if src == 'provider_world_foundry':
        return 'accepted_foundry'
    if src.startswith('world_studio'):
        return 'provisional_studio'
    return 'unknown'


def _collect_explicit_physical(facts: dict[str, Any]) -> list[dict[str, Any]]:
    """Validated physical ids from place fields and milieuFacts — not lexical names."""
    rows: list[dict[str, Any]] = []
    authored = facts.get('authoredMilieu') if isinstance(facts.get('authoredMilieu'), dict) else {}
    for key in ('physicalEnvironment', 'environment'):
        nid = _normalize_physical_id(str(authored.get(key) or ''))
        if nid and nid not in {PHYSICAL_UNDERSPECIFIED, 'underspecified'}:
            rows.append({
                'kind': nid,
                'tier': _field_tier(authored, 'physicalEnvironment' if key == 'physicalEnvironment' else key),
                'ref': f'milieuFacts.{key}',
            })
    for place in facts.get('places') or []:
        if not isinstance(place, dict):
            continue
        pid = str(place.get('id') or '')
        for key in ('physicalEnvironment', 'environment'):
            raw = place.get(key)
            nid = _normalize_physical_id(str(raw or ''))
            if not nid or nid in {PHYSICAL_UNDERSPECIFIED, 'underspecified'}:
                continue
            # Exact id or enum-like value — not free prose containing the id as substring only.
            raw_l = str(raw or '').strip().casefold().replace(' ', '_')
            if raw_l != nid and raw_l not in {'space', 'orbital', 'breathable', 'intimate', 'terrestrial'}:
                # Allow short aliases only; long prose is lexical, not explicit.
                if len(str(raw or '').split()) > 3:
                    continue
            tier = 'author' if place.get('authorProvided') else 'accepted_foundry' if str(place.get('source') or '') == 'provider_world_foundry' else 'author'
            rows.append({'kind': nid, 'tier': tier, 'ref': f'place.{pid}.{key}'})
    return rows


def classify_physical_environment(facts: dict[str, Any]) -> dict[str, Any]:
    """Physical setting from accepted facts — genre/era alone never force orbital.

    Explicit validated physical ids prime over lexical name/description cues.
    Intimacy / activities feed social organisation, not physical environment.
    """
    authored = facts.get('authoredMilieu') if isinstance(facts.get('authoredMilieu'), dict) else {}
    explicit = _collect_explicit_physical(facts)
    # Lexical scores from names/summaries/tags — never override an explicit id.
    place_env_bits: list[str] = []
    for place in facts.get('places') or []:
        if not isinstance(place, dict):
            continue
        for key in ('name', 'landmark', 'summary'):
            if place.get(key):
                place_env_bits.append(str(place.get(key)))
        place_env_bits.extend(str(t) for t in (place.get('tags') or [])[:6])
    place_blob = ' '.join(place_env_bits).casefold()
    blob = str(facts.get('blob') or '')
    orbital = _score_tokens(place_blob or blob, _ORBITAL_TOKENS)
    breathable = _score_tokens(place_blob or blob, _BREATHABLE_TERRESTRIAL_TOKENS)
    intimate = _score_tokens(place_blob or blob, _INTIMATE_TOKENS)
    scores = {'orbital': orbital, 'breathable': breathable, 'intimate': intimate}
    base_meta = {
        'narrativeGenre': facts.get('genre') or '',
        'era': facts.get('era') or '',
        'scores': scores,
    }

    if explicit:
        # Highest tier wins; equal-tier disagreement stays identifiable.
        best_tier = max(_TIER_RANK.get(r['tier'], 0) for r in explicit)
        top = [r for r in explicit if _TIER_RANK.get(r['tier'], 0) == best_tier]
        kinds = list(dict.fromkeys(r['kind'] for r in top))
        if len(kinds) > 1:
            return {
                **base_meta,
                'kind': kinds[0],
                'confidence': 'explicit_conflict',
                'signals': [r['ref'] for r in top],
                'disagreement': {
                    'kinds': kinds,
                    'refs': [{'kind': r['kind'], 'tier': r['tier'], 'ref': r['ref']} for r in top],
                },
            }
        return {
            **base_meta,
            'kind': kinds[0],
            'confidence': 'explicit',
            'signals': [top[0]['ref']],
            'tier': top[0]['tier'],
        }

    signals: list[str] = []
    kind = ''
    confidence = 'underspecified'
    # Lexical physical only — intimacy is social, not a physical override.
    if breathable >= 2 and breathable >= orbital:
        kind = PHYSICAL_BREATHABLE_URBAN
        signals.append(f'breathable_tokens:{breathable}')
        confidence = 'lexical'
    elif orbital >= 2:
        kind = PHYSICAL_ORBITAL
        signals.append(f'orbital_tokens:{orbital}')
        confidence = 'lexical'
    elif breathable >= 1 and orbital == 0:
        kind = PHYSICAL_BREATHABLE_URBAN
        signals.append(f'breathable_tokens:{breathable}')
        confidence = 'lexical_weak'
    elif orbital == 1 and breathable == 0:
        kind = PHYSICAL_ORBITAL
        signals.append('orbital_token_weak')
        confidence = 'lexical_weak'
    elif any(t in (place_blob or blob) for t in ('gué', 'marché', 'source', 'carrefour', 'village', 'forêt', 'foret')):
        kind = PHYSICAL_TERRESTRIAL
        signals.append('terrestrial_settlement_tokens')
        confidence = 'lexical_weak'
    elif intimate >= 2:
        # No physical cue: an intimate community may still lack vacuum/street facts.
        kind = PHYSICAL_INTIMATE
        signals.append(f'intimate_tokens:{intimate}')
        confidence = 'lexical_weak'
    else:
        kind = PHYSICAL_UNDERSPECIFIED
        signals.append('no_physical_signal')
        confidence = 'underspecified'

    # Provisional studio physical hint only when lexical left underspecified.
    authored_phys = _normalize_physical_id(str(authored.get('physicalEnvironment') or ''))
    if (
        kind in {PHYSICAL_UNDERSPECIFIED, ''}
        and authored_phys
        and authored_phys not in {PHYSICAL_UNDERSPECIFIED, 'underspecified'}
        and _field_tier(authored, 'physicalEnvironment') != 'provisional_studio'
    ):
        return {
            **base_meta,
            'kind': authored_phys,
            'confidence': 'authored',
            'signals': ['milieuFacts.physicalEnvironment'],
            'tier': _field_tier(authored, 'physicalEnvironment'),
        }

    return {
        **base_meta,
        'kind': kind,
        'confidence': confidence,
        'signals': signals,
    }


def _extract_authored_dimension(facts: dict[str, Any], keys: tuple[str, ...]) -> tuple[str, str]:
    authored = facts.get('authoredMilieu') if isinstance(facts.get('authoredMilieu'), dict) else {}
    for key in keys:
        val = authored.get(key)
        if str(val or '').strip():
            return str(val).strip(), f'milieuFacts.{key}'
    # Place-level explicit fields.
    for place in facts.get('places') or []:
        if not isinstance(place, dict):
            continue
        for key in keys:
            val = place.get(key)
            if str(val or '').strip():
                return str(val).strip(), f"place.{place.get('id')}.{key}"
        for act in place.get('activities') or []:
            if isinstance(act, dict) and str(act.get('label') or act.get('name') or '').strip() and keys[0] in {'livelihood', 'activities'}:
                return str(act.get('label') or act.get('name')).strip(), f"place.{place.get('id')}.activities"
    # History beat as past event.
    if 'pastEvent' in keys or 'past' in keys:
        for row in facts.get('historyEntries') or []:
            text = (
                str(row.get('text') or row.get('summary') or row.get('label') or '')
                if isinstance(row, dict) else str(row or '')
            ).strip()
            if text:
                return text[:240], 'history.entry'
    # Institution summary as control when present.
    if 'resourceControl' in keys or 'control' in keys:
        for inst in facts.get('institutions') or []:
            if not isinstance(inst, dict):
                continue
            summary = str(inst.get('summary') or inst.get('agenda') or '').strip()
            if summary and _score_tokens(summary.casefold(), _RESOURCE_GATE_TOKENS):
                name = str(inst.get('name') or 'institution')
                return f'{name} — {summary[:160]}', f"institution.{inst.get('id')}"
        for dep in facts.get('dependencies') or []:
            if _score_tokens(str(dep).casefold(), _RESOURCE_GATE_TOKENS):
                return str(dep)[:240], 'place.dependsOn'
    if 'livelihood' in keys and facts.get('activities'):
        return str(facts['activities'][0])[:240], 'place.activities'
    if 'exchange' in keys and facts.get('relations'):
        return str(facts['relations'][0])[:240], 'place.relations'
    return '', ''


def social_organisation(facts: dict[str, Any], physical: dict[str, Any]) -> dict[str, Any]:
    """Social organisation varies independently of physical environment.

    Author and accepted foundry facts beat provisional studio defaults.
    """
    authored = facts.get('authoredMilieu') if isinstance(facts.get('authoredMilieu'), dict) else {}
    blob = str(facts.get('blob') or '')
    gate_score = _score_tokens(blob, _RESOURCE_GATE_TOKENS)
    intimate = _score_tokens(blob, _INTIMATE_TOKENS)
    kind = str(physical.get('kind') or '')

    if 'requiresResourceController' in authored:
        tier = _field_tier(authored, 'requiresResourceController')
        # Only provisional studio yields; author / foundry / explicit test facts win.
        if tier != 'provisional_studio':
            required = bool(authored.get('requiresResourceController'))
            mode = str(authored.get('socialOrganisation') or '')
            if not mode:
                if intimate >= 2 and not required:
                    mode = 'intimate_or_customary'
                else:
                    mode = 'resource_gate' if required else 'communal'
            return {
                'requiresResourceController': required,
                'mode': mode,
                'provenance': f'milieuFacts:{tier or "explicit"}',
                'tier': tier or 'author',
            }
        # Provisional studio value: keep as weak default, allow inference to override.

    # Explicit social organisation mode (author/foundry) without controller flag.
    social_mode = str(authored.get('socialOrganisation') or '').strip()
    if social_mode and _field_tier(authored, 'socialOrganisation') in {'author', 'accepted_foundry'}:
        required = bool(authored['requiresResourceController']) if 'requiresResourceController' in authored else (
            social_mode == 'resource_gate'
        )
        return {
            'requiresResourceController': required,
            'mode': social_mode,
            'provenance': f'milieuFacts:{_field_tier(authored, "socialOrganisation")}',
            'tier': _field_tier(authored, 'socialOrganisation'),
        }

    if intimate >= 2 and gate_score == 0:
        return {
            'requiresResourceController': False,
            'mode': 'intimate_or_customary',
            'provenance': 'inferred_from_facts',
            'tier': 'inferred',
        }
    if kind == PHYSICAL_BREATHABLE_URBAN and gate_score == 0 and intimate >= 1:
        return {
            'requiresResourceController': False,
            'mode': 'neighbourhood',
            'provenance': 'inferred_from_facts',
            'tier': 'inferred',
        }
    if gate_score >= 2 or facts.get('institutions'):
        return {
            'requiresResourceController': True,
            'mode': 'resource_gate',
            'provenance': 'inferred_from_facts',
            'tier': 'inferred',
        }
    # Orbital habitats usually have life-support gates; underspecified does not invent one.
    if kind == PHYSICAL_ORBITAL:
        # Provisional studio false must not block this physical default when no accepted fact exists.
        return {
            'requiresResourceController': True,
            'mode': 'resource_gate',
            'provenance': 'physical_default_orbital',
            'tier': 'inferred',
        }
    if kind == PHYSICAL_INTIMATE:
        return {
            'requiresResourceController': False,
            'mode': 'intimate_or_customary',
            'provenance': 'inferred_from_facts',
            'tier': 'inferred',
        }
    # Last resort: provisional studio flag if nothing else spoke.
    if 'requiresResourceController' in authored:
        required = bool(authored.get('requiresResourceController'))
        return {
            'requiresResourceController': required,
            'mode': str(authored.get('socialOrganisation') or ('resource_gate' if required else 'communal')),
            'provenance': 'milieuFacts:provisional_studio',
            'tier': 'provisional_studio',
        }
    return {
        'requiresResourceController': False,
        'mode': 'open_local',
        'provenance': 'default_no_gate',
        'tier': 'inferred',
    }


def build_milieu_sketch(
    world_doc: dict[str, Any],
    *,
    seed: int,
    language: str = 'fr',
) -> dict[str, Any]:
    """Explain settlement, livelihood, exchange, control, past — governed by accepted facts."""
    facts = collect_accepted_facts(world_doc)
    physical = classify_physical_environment(facts)
    kind = str(physical.get('kind') or PHYSICAL_UNDERSPECIFIED)
    # Provisional studio prose dimensions yield when explicit/lexical physical differs.
    authored = facts.get('authoredMilieu') if isinstance(facts.get('authoredMilieu'), dict) else {}
    if (
        _field_tier(authored, 'physicalEnvironment') == 'provisional_studio'
        and str(physical.get('confidence') or '') in {'explicit', 'lexical', 'lexical_weak'}
        and authored.get('physicalEnvironment')
        and _normalize_physical_id(str(authored.get('physicalEnvironment'))) != kind
    ):
        facts = dict(facts)
        # Only invalidate obsolete provisional dimensions, not accepted facts.
        independent = {'requiresResourceController', 'socialOrganisation'}
        metadata = {'source', 'authorProvided', 'fieldProvenance'}
        kept = {
            k: v for k, v in authored.items()
            if k not in metadata and (
                k in independent or _field_tier(authored, k) in {'author', 'accepted_foundry'}
            )
        }
        provenance_rows = authored.get('fieldProvenance')
        provenance_rows = provenance_rows if isinstance(provenance_rows, dict) else {}
        kept['fieldProvenance'] = {
            k: {**(provenance_rows.get(k) if isinstance(provenance_rows.get(k), dict) else {}),
                'tier': _field_tier(authored, k)}
            for k in kept
        }
        kept['source'] = 'world_studio_milieu_hints_overridden_by_place_facts'
        facts['authoredMilieu'] = kept
        authored = facts['authoredMilieu']
    social = social_organisation(facts, physical)
    # Legacy alias for callers expecting kind == 'space'.
    kind_alias = 'space' if kind == PHYSICAL_ORBITAL else kind
    bank = _BANKS.get(kind) or _BANKS[PHYSICAL_UNDERSPECIFIED]
    rng = random.Random(int(seed) ^ 0x4D494C49)
    places = facts.get('places') or []
    place_a = places[0] if places else {}
    place_name = str(place_a.get('name') or 'le site local')
    provenance: dict[str, str] = {
        'physicalEnvironment': ','.join(physical.get('signals') or []) or physical.get('confidence') or '',
        'socialOrganisation': str(social.get('provenance') or ''),
    }

    settlement, src = _extract_authored_dimension(facts, ('settlementReason', 'implantation', 'settlement'))
    if not settlement:
        settlement = _pick(rng, bank['settlementReasons'])
        provenance['settlementReason'] = 'procedural_bank'
    else:
        provenance['settlementReason'] = src

    livelihood, src = _extract_authored_dimension(facts, ('livelihood', 'activities', 'subsistance'))
    if not livelihood:
        livelihood = _pick(rng, bank['livelihoods'])
        provenance['livelihood'] = 'procedural_bank'
    else:
        provenance['livelihood'] = src

    exchange, src = _extract_authored_dimension(facts, ('exchange', 'exchanges', 'relations'))
    if not exchange:
        exchange = _pick(rng, bank['exchanges'])
        provenance['exchange'] = 'procedural_bank'
    else:
        provenance['exchange'] = src

    control, src = _extract_authored_dimension(facts, ('resourceControl', 'control', 'controle'))
    if not social.get('requiresResourceController'):
        control = ''
        provenance['resourceControl'] = 'omitted_no_controller'
    elif not control:
        control = _pick(rng, bank['resourceControls'])
        provenance['resourceControl'] = 'procedural_bank' if control else 'omitted_empty_bank'
    else:
        provenance['resourceControl'] = src

    past, src = _extract_authored_dimension(facts, ('pastEvent', 'past', 'history'))
    if not past:
        past = _pick(rng, bank['pastEvents'])
        provenance['pastEvent'] = 'procedural_bank'
    else:
        provenance['pastEvent'] = src

    lang = 'fr' if str(language or 'fr').lower().startswith('fr') else 'en'
    if lang == 'fr':
        settlement_t = (
            settlement if settlement.startswith('Les gens')
            else f'Les gens se sont établis à {place_name} parce que {settlement}.'
        )
        livelihood_t = livelihood if livelihood.startswith('Ils vivent') else f'Ils vivent surtout de : {livelihood}.'
        exchange_t = exchange if exchange.startswith('Ils échangent') else f'Ils échangent : {exchange}.'
        control_t = (
            '' if not control
            else (control if control.startswith('Ressource tenue') else f'Ressource tenue : {control}.')
        )
        past_t = past if past.startswith('Événement') else f'Événement encore cité : {past}.'
    else:
        settlement_t = settlement
        livelihood_t = livelihood
        exchange_t = exchange
        control_t = control
        past_t = past

    occupations = list(bank['occupations'])
    # Prefer authored occupation pool when present.
    authored = facts.get('authoredMilieu') if isinstance(facts.get('authoredMilieu'), dict) else {}
    if isinstance(authored.get('occupations'), list) and authored.get('occupations'):
        occupations = [str(x) for x in authored['occupations'] if str(x).strip()][:8]
        provenance['occupations'] = 'milieuFacts.occupations'

    return {
        'version': MILIEU_SKETCH_VERSION,
        'kind': kind_alias,
        'physicalEnvironment': kind,
        'narrativeGenre': physical.get('narrativeGenre') or facts.get('genre') or '',
        'era': physical.get('era') or facts.get('era') or '',
        'language': lang,
        'settlementReason': settlement_t,
        'livelihood': livelihood_t,
        'exchange': exchange_t,
        'resourceControl': control_t,
        'pastEvent': past_t,
        'requiresResourceController': bool(social.get('requiresResourceController')),
        'socialOrganisation': str(social.get('mode') or ''),
        'pressureHints': list(facts.get('pressureBits') or [])[:6],
        'occupationPool': occupations,
        'anchorPlaceId': str(place_a.get('id') or ''),
        'anchorPlaceName': place_name,
        'signalBlob': str(facts.get('blob') or '')[:400],
        'provenance': provenance,
        'physicalClassification': {
            'confidence': physical.get('confidence'),
            'signals': list(physical.get('signals') or []),
            'scores': physical.get('scores') or {},
            'tier': physical.get('tier'),
            'disagreement': physical.get('disagreement'),
        },
        'acceptedFactRefs': {
            'placeIds': [str(p.get('id')) for p in places[:6] if isinstance(p, dict)],
            'institutionIds': [str(i.get('id')) for i in (facts.get('institutions') or [])[:4] if isinstance(i, dict)],
            'activityCount': len(facts.get('activities') or []),
            'historyCount': len(facts.get('historyEntries') or []),
        },
    }


def bank_for_physical_environment(kind: str) -> dict[str, tuple[str, ...]]:
    """Procedural fill bank for a physical environment id (or legacy ``space``)."""
    key = PHYSICAL_ORBITAL if str(kind or '') in {'space', PHYSICAL_ORBITAL} else str(kind or '')
    return dict(_BANKS.get(key) or _BANKS[PHYSICAL_UNDERSPECIFIED])


def kind_is_space(milieu: dict[str, Any] | str) -> bool:
    if isinstance(milieu, dict):
        kind = str(milieu.get('physicalEnvironment') or milieu.get('kind') or '')
    else:
        kind = str(milieu or '')
    return kind in {'space', PHYSICAL_ORBITAL}


def fold_foundry_milieu_facts(
    world_doc: dict[str, Any],
    foundry: dict[str, Any] | None,
) -> dict[str, Any]:
    """Map validated foundry geography/pressure into place fields + optional milieuFacts.

    Reuses the same world document — no second source of truth.
    """
    doc = world_doc if isinstance(world_doc, dict) else {}
    if not isinstance(foundry, dict):
        return doc
    places = [p for p in (doc.get('places') or []) if isinstance(p, dict)]
    by_id = {str(p['id']): p for p in places if p.get('id')}
    for row in list(foundry.get('geography') or []):
        if not isinstance(row, dict):
            continue
        name = str(row.get('name') or row.get('label') or '').strip()
        ref = str(row.get('id') or row.get('placeId') or '').strip()
        matches = [p for p in places if name and str(p.get('name') or '').casefold() == name.casefold()]
        target = by_id.get(ref) if ref else (matches[0] if len(matches) == 1 else None)
        if target is None:
            continue
        physical_keys = ('physicalEnvironment', 'waterLevel', 'hydrology', 'riverAccess',
                         'pressureStatus', 'pressureDifferential', 'crossingInfrastructure',
                         'terrain', 'climate', 'elevationM', 'annualPrecipitationMm', 'meanTemperatureC')
        for key in physical_keys:
            value = row.get(key)
            if value not in (None, '', []) and target.get(key) in (None, '', []):
                # Respect authored values, including explicit False / zero.
                target[key] = deepcopy(value)
                target.setdefault('physicalFactProvenance', {})[key] = 'accepted_foundry'
        for key in ('economyInputs', 'demographyInputs'):
            if key in row and key not in target:
                target[key] = deepcopy(row[key])
                target.setdefault('physicalFactProvenance', {})[key] = 'accepted_foundry'
        env = row.get('environment') or row.get('physicalEnvironment') or row.get('habitat')
        if env and not target.get('environment'):
            target['environment'] = str(env)
            target.setdefault('source', 'provider_world_foundry')
        activities = row.get('activities') or row.get('livelihoods')
        if activities and not target.get('activities'):
            target['activities'] = list(activities)[:6]
        if row.get('relations') and not target.get('relations'):
            target['relations'] = list(row.get('relations') or [])[:6]
        tags = list(target.get('tags') or [])
        for hint in (row.get('tags') or [])[:4]:
            if str(hint) not in tags:
                tags.append(str(hint))
        # Pressure text may carry physical cues.
        pressure = str(row.get('pressure') or row.get('summary') or '')
        if pressure:
            low = pressure.casefold()
            if _score_tokens(low, _ORBITAL_TOKENS) and 'habitat' not in tags:
                tags.append('habitat')
            if _score_tokens(low, _BREATHABLE_TERRESTRIAL_TOKENS) and 'terrestrial' not in tags:
                tags.append('terrestrial')
        target['tags'] = tags[:10]
    # Optional top-level foundry milieu block (validated creative proposal).
    block = foundry.get('milieu') if isinstance(foundry.get('milieu'), dict) else {}
    if block:
        facts = doc.setdefault('milieuFacts', {})
        if isinstance(facts, dict):
            field_prov = facts.setdefault('fieldProvenance', {})
            if not isinstance(field_prov, dict):
                field_prov = {}
                facts['fieldProvenance'] = field_prov
            for key in (
                'physicalEnvironment', 'settlementReason', 'livelihood', 'exchange',
                'resourceControl', 'pastEvent', 'socialOrganisation',
                'requiresResourceController', 'occupations', 'waterLevel', 'hydrology',
                'riverAccess', 'pressureStatus', 'pressureDifferential', 'crossingInfrastructure',
            ):
                if key not in block:
                    continue
                existing_tier = _field_tier(facts, key) if key in facts else ''
                # Accepted foundry beats provisional studio; never overwrite author.
                if existing_tier == 'author' and key in facts:
                    continue
                if key not in facts or existing_tier in {'provisional_studio', 'unknown', ''}:
                    facts[key] = block[key]
                    field_prov[key] = {
                        'tier': 'accepted_foundry',
                        'source': 'provider_world_foundry',
                    }
            if str(facts.get('source') or '').startswith('world_studio') or not facts.get('source'):
                facts['source'] = 'provider_world_foundry'
    return doc
