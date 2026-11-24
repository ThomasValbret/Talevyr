"""Local host settings API: secrets never enter game state or HTTP responses."""
from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr

from branch_demo import provider_credentials as credentials
from branch_demo.providers import ProviderCallError, list_provider_models, call_embedding_provider
from core.provider_contracts import known_providers, provider_default_api_base_url


def require_local_settings(request: Request, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    peer = request.client.host if request.client else ''
    try:
        local = ipaddress.ip_address(peer).is_loopback
    except ValueError:
        local = False
    # Custom header prevents cross-site HTML forms; Host rejects DNS rebinding.
    host = urlsplit(str(request.url)).hostname
    origin = request.headers.get('origin')
    origin_ok = not origin or origin.rstrip('/') == str(request.base_url).rstrip('/')
    if not local or host not in {'localhost', '127.0.0.1', '::1'} or not origin_ok or request.headers.get('X-Talevyr-Settings') != '1':
        raise HTTPException(403, 'Les clés se configurent depuis le navigateur local de l’hôte, sur localhost.')


router = APIRouter(prefix='/api/play/settings', dependencies=[Depends(require_local_settings)])


class Connection(BaseModel):
    provider: str = Field(max_length=80)
    baseUrl: str = Field(default='', max_length=2048)
    apiKeyEnv: str = Field(default='', max_length=256)


class CredentialInput(BaseModel):
    provider: str = Field(max_length=80)
    baseUrl: str = Field(default='', max_length=2048)
    label: str = Field(default='Clé principale', max_length=80)
    # SecretStr also redacts validation errors and reprs.
    secret: SecretStr


class EmbeddingProbe(Connection):
    model: str = Field(min_length=1, max_length=256)


@router.get('/credentials')
def get_credentials():
    try:
        return {'credentials': credentials.list_credentials(), 'environment': {p: credentials.key_available(p, provider_default_api_base_url(p)) for p in known_providers()}}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@router.post('/credentials')
def put_credential(body: CredentialInput):
    if body.provider not in known_providers():
        raise HTTPException(422, 'Fournisseur inconnu.')
    try:
        return credentials.save_credential(body.provider, body.baseUrl, body.label, body.secret.get_secret_value())
    except (ValueError, OSError) as exc:
        raise HTTPException(422, str(exc) if isinstance(exc, ValueError) else 'Enregistrement local de la clé impossible.') from None


@router.delete('/credentials/{credential_id}')
def remove_credential(credential_id: str):
    try:
        credentials.delete_credential(credential_id)
        return {'ok': True}
    except (ValueError, OSError):
        raise HTTPException(422, 'Suppression locale impossible.') from None


@router.post('/models')
def models(body: Connection):
    try:
        return {'models': list_provider_models(provider=body.provider, base_url=body.baseUrl, api_key_env=body.apiKeyEnv)}
    except (ValueError, ProviderCallError) as exc:
        raise HTTPException(422, str(exc)) from None


@router.post('/embedding-test')
def embedding_probe(body: EmbeddingProbe):
    try:
        vectors = call_embedding_provider(provider=body.provider, model=body.model, texts=['Une porte ancienne s’ouvre.'], base_url=body.baseUrl, api_key_env=body.apiKeyEnv)
        return {'ok': True, 'dimensions': len(vectors[0])}
    except (ValueError, ProviderCallError) as exc:
        raise HTTPException(422, str(exc)) from None
