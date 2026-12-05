"""Private Studio drafts and immutable reusable world packs.

The library, not the browser, owns the exact preview and accepted baseline.
A pack is a projection for bootstrap; publishedWorld.document is the canon.
No provider call, campaign overlay or player memory is published here.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path
from typing import Any

from branch_demo import content
from branch_demo.world_campaign_layers import (
    reusable_world_document, world_content_fingerprint, world_version_id,
)


def _bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _digest(value: Any) -> str:
    return hashlib.sha256(_bytes(value)).hexdigest()


def _atomic_new(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _bytes(value)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.tmp', delete=False) as f:
        temp = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        try:
            os.link(temp, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError('Collision avec une version immuable existante.')
    finally:
        temp.unlink(missing_ok=True)


def generate_preview(payload: dict, *, owner: str) -> dict:
    from branch_demo.world_studio import generate_world_frame
    generated = generate_world_frame(payload)
    ident = uuid.uuid4().hex
    _atomic_new(content.USER_LIBRARY_ROOT / '.world_previews' / (ident + '.json'),
                {'owner': owner, 'generated': generated})
    return {'previewId': ident, 'generated': generated, 'saved': None,
            'generationKind': 'documented_dossier' if generated.get('preview', {}).get('historicalMode') == 'documented' else 'procedural'}


def get_preview(ident: str, *, owner: str) -> dict:
    if not re.fullmatch(r'[a-f0-9]{32}', ident or ''):
        raise ValueError('Identifiant d’aperçu invalide.')
    path = content.USER_LIBRARY_ROOT / '.world_previews' / (ident + '.json')
    try:
        row = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise KeyError('Aperçu introuvable.') from None
    if row.get('owner') != owner:
        raise PermissionError('Cet aperçu appartient à un autre auteur.')
    return row['generated']


def _publish(record: dict, *, prefix: str) -> dict:
    payload = deepcopy(record)
    # The identifier is a function of the exact accepted content, not the title.
    ident = prefix + _digest(payload)[:48]
    payload['id'] = ident
    module = payload.get('module') or {}
    payload['module'] = {**module, 'id': 'module_' + ident}
    pack = content.build_inline_pack('world', payload, fallback_id=ident, fallback_title='Monde')
    serial = {**pack.raw, 'id': ident, 'kind': 'world', 'title': pack.title,
              'description': pack.description, 'module': pack.module.model_dump(), 'game': pack.game}
    _atomic_new(content.USER_LIBRARY_ROOT / 'worlds' / (ident + '.json'), serial)
    content.load_content_bank.cache_clear()
    return {'saved': True, 'kind': 'worlds', 'record': content.get_pack('worlds', ident).catalog_row()}


def publish_preview(ident: str, *, owner: str) -> dict:
    generated = get_preview(ident, owner=owner)
    saved = _publish(generated['record'], prefix='user_worlddraft_')
    return {'previewId': ident, 'generated': generated, 'saved': saved,
            'generationKind': 'documented_dossier' if generated.get('preview', {}).get('historicalMode') == 'documented' else 'procedural'}


def published_world_from_state(state: dict) -> dict | None:
    game = (((state.get('content') or {}).get('world') or {}).get('gameSnapshot') or {})
    envelope = game.get('publishedWorld')
    if envelope is None:
        return None
    if not isinstance(envelope, dict) or not isinstance(envelope.get('document'), dict):
        raise ValueError('Version mondiale publiée invalide.')
    doc = envelope['document']
    if (envelope.get('documentDigest') != _digest(doc)
            or envelope.get('fingerprint') != world_content_fingerprint(doc)
            or envelope.get('versionId') != world_version_id(doc)):
        raise ValueError('Intégrité de la version mondiale publiée non vérifiée.')
    return deepcopy(doc)


def publish_session_world(state: dict, *, expected_version: str) -> dict:
    from branch_demo.world_prep_contract import world_readiness
    store = state.get('worldPrep') or {}
    doc = reusable_world_document(state)
    task = ((state.get('asyncPreparation') or {}).get('tasks') or {}).get('world_context') or {}
    artifact = ((state.get('preparationArtifacts') or {}).get('tasks') or {}).get('world_context') or {}
    if not doc or task.get('status') != 'done' or not artifact.get('effectApplied'):
        raise ValueError('Le monde doit être accepté par la préparation avant publication.')
    version = world_version_id(doc)
    fp = world_content_fingerprint(doc)
    if version != expected_version or store.get('worldVersionId') != version or store.get('worldContentFingerprint') != fp:
        raise ValueError('La version affichée a changé ou son intégrité n’est pas vérifiée.')
    if not world_readiness(doc, extent=doc.get('extent') or 'medium')['ready']:
        raise ValueError('Le monde accepté ne satisfait pas le contrat de publication.')
    snapshot = (state.get('content') or {}).get('world') or {}
    game = deepcopy(snapshot.get('gameSnapshot') or {})
    # Do not expose the source session, its credentials or any play-time state.
    game.pop('publishedWorld', None)
    game['places'] = deepcopy(doc.get('places') or [])
    names = {p.get('name') for p in game['places'] if isinstance(p, dict)}
    starts = [p for p in game.get('startingLocations') or [] if isinstance(p, str) and p in names]
    game['startingLocations'] = starts or [p['name'] for p in game['places'][:2] if p.get('name')]
    game['frame'] = {**(game.get('frame') or {}), **{k: v for k,v in (doc.get('constraints') or {}).items() if k in ('genre','era','techLevel','magicLevel','tone','secrecy')},
                     'complexityLevel': doc.get('extent') or 'medium'}
    game['publishedWorld'] = {'versionId': version, 'fingerprint': fp,
                              'documentDigest': _digest(doc), 'document': deepcopy(doc)}
    return _publish({'title': doc.get('title') or snapshot.get('title') or 'Monde',
                     'description': snapshot.get('description') or '', 'game': game},
                    prefix='user_worldv_')


def world_review(state: dict) -> dict:
    doc = reusable_world_document(state)
    if not doc:
        return {'ready': False, 'worldVersionId': None}
    store = state.get('worldPrep') or {}
    artifact = ((state.get('preparationArtifacts') or {}).get('tasks') or {}).get('world_context') or {}
    task = ((state.get('asyncPreparation') or {}).get('tasks') or {}).get('world_context') or {}
    return {'ready': task.get('status') == 'done' and bool(artifact.get('effectApplied')),
            'worldVersionId': store.get('worldVersionId'), 'fingerprint': store.get('worldContentFingerprint'),
            'document': deepcopy(doc)}
