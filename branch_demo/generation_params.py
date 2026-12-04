"""WorldForge WF1 — generation parameters with per-field provenance.

Absent values stay ``unspecified`` rather than silently becoming fantasy/medieval.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any


GENERATION_PARAMS_VERSION = 'generation_params_v1'
UNSPECIFIED = 'unspecified'


def _field(value: Any, *, provenance: str, source: str = '') -> dict[str, Any]:
    raw = value if value not in (None, '') else UNSPECIFIED
    return {
        'value': raw,
        'provenance': provenance,  # author | pack | procedural | llm | inference | default_unspecified | explicit
        'source': str(source or provenance),
    }


def build_generation_params(
    *,
    genre: str = '',
    era: str = '',
    tech_level: str = '',
    magic_level: str = '',
    tone: str = '',
    spatial_extent: str = '',
    realism: str = '',
    historical_depth: str = '',
    social_complexity: str = '',
    detail_level: str = '',
    supernatural_rules: str = '',
    compute_budget: str = '',
    language: str = '',
    genre_provenance: str = '',
    extras: dict[str, Any] | None = None,
) -> dict[str, Any]:
    def resolve(val: str, prov_hint: str = '') -> dict[str, Any]:
        if str(val or '').strip() and _norm(val) != UNSPECIFIED:
            return _field(val, provenance=prov_hint or 'explicit')
        return _field(UNSPECIFIED, provenance='default_unspecified')

    params = {
        'version': GENERATION_PARAMS_VERSION,
        'genre': resolve(genre, genre_provenance),
        'era': resolve(era),
        'techLevel': resolve(tech_level),
        'magicLevel': resolve(magic_level),
        'tone': resolve(tone),
        'spatialExtent': resolve(spatial_extent or 'medium'),
        'realism': resolve(realism),
        'historicalDepth': resolve(historical_depth),
        'socialComplexity': resolve(social_complexity),
        'detailLevel': resolve(detail_level),
        'supernaturalRules': resolve(supernatural_rules),
        'computeBudget': resolve(compute_budget or 'balanced'),
        'language': resolve(language or 'fr'),
    }
    if extras:
        for key, row in extras.items():
            if isinstance(row, dict) and 'value' in row:
                params[str(key)] = deepcopy(row)
            else:
                params[str(key)] = resolve(str(row or ''))
    return params


def _norm(value: Any) -> str:
    return str(value or '').casefold().strip()


def is_unspecified(value: Any) -> bool:
    if isinstance(value, dict):
        return _norm(value.get('value')) in {'', UNSPECIFIED}
    return _norm(value) in {'', UNSPECIFIED}


def attach_generation_params(world_doc: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    doc = world_doc if isinstance(world_doc, dict) else {}
    doc['generationParams'] = deepcopy(params)
    return doc


def params_from_payload(payload: dict[str, Any] | None) -> dict[str, Any]:
    payload = payload if isinstance(payload, dict) else {}
    explicit = {
        str(x) for x in (payload.get('_explicitFields') or [])
    } if isinstance(payload.get('_explicitFields'), (list, tuple, set)) else set()

    def take(key: str, *aliases: str) -> tuple[str, str]:
        for k in (key, *aliases):
            if k in payload and str(payload.get(k) or '').strip():
                prov = 'explicit' if (not explicit or k in explicit or key in explicit) else 'inference'
                # If _explicitFields absent and value present, treat as explicit caller intent.
                if not explicit:
                    prov = 'explicit'
                return str(payload.get(k) or '').strip(), prov
        return '', 'default_unspecified'

    genre, gprov = take('genre', 'settingGenre')
    era, eprov = take('era')
    tech, tprov = take('techLevel', 'technology')
    magic, mprov = take('magicLevel', 'magic')
    tone, tonprov = take('tone')
    # Fantasy stack only when genre is an explicit known fantasy-like value — never as silent fill.
    params = build_generation_params(
        genre=genre,
        era=era,
        tech_level=tech,
        magic_level=magic,
        tone=tone,
        spatial_extent=str(payload.get('complexityLevel') or payload.get('extent') or ''),
        language=str(payload.get('language') or ''),
        genre_provenance=gprov,
        compute_budget=str(payload.get('generationProfile') or ''),
    )
    # Stamp more precise provenance when we know it.
    if gprov:
        params['genre']['provenance'] = gprov
    if eprov and not is_unspecified(params['era']):
        params['era']['provenance'] = eprov
    if tprov and not is_unspecified(params['techLevel']):
        params['techLevel']['provenance'] = tprov
    if mprov and not is_unspecified(params['magicLevel']):
        params['magicLevel']['provenance'] = mprov
    if tonprov and not is_unspecified(params['tone']):
        params['tone']['provenance'] = tonprov
    return params
