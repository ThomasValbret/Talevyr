from __future__ import annotations

import ipaddress
import os
from collections.abc import Mapping
from urllib.parse import urlsplit

from fastapi import WebSocket

from core.schemas import GraphPayload


CUSTOM_CODE_TOOL_TYPES = frozenset({"python_function", "python_repl"})
HOST_MUTATION_TOOL_TYPES = frozenset({"fs_write_file", "fs_edit_file", "fs_apply_patch", "shell_command"})
CUSTOM_CODE_ENV = "LANGSUITE_ALLOW_UNSANDBOXED_CUSTOM_CODE"
HOST_MUTATION_ENV = "LANGSUITE_ALLOW_HOST_MUTATION"
ALLOWED_ORIGINS_ENV = "LANGSUITE_ALLOWED_ORIGINS"


class RuntimeAuthorizationError(PermissionError):
    def __init__(self, issues: list[dict[str, str]]):
        self.issues = issues
        first = issues[0] if issues else {}
        super().__init__(first.get("message") or "Runtime execution is not authorized by the server owner.")


def _env_enabled(name: str, environ: Mapping[str, str] | None = None) -> bool:
    source = os.environ if environ is None else environ
    return str(source.get(name, "")).strip().lower() in {"1", "true", "yes", "on"}


def _authorization_issue(entry_id: str, entry_type: str, code: str, message: str) -> dict[str, str]:
    return {"entryId": entry_id, "entryType": entry_type, "category": "server_authorization", "code": code, "message": message}


def _iter_tool_types(payload: GraphPayload) -> list[tuple[str, str]]:
    rows = []
    for tool in payload.tools or []:
        if isinstance(tool, dict):
            entry_id = tool.get("id") or tool.get("type") or "tool"
            entry_type = tool.get("type") or ""
        else:
            entry_id = getattr(tool, "id", None) or getattr(tool, "type", None) or "tool"
            entry_type = getattr(tool, "type", None) or ""
        rows.append((str(entry_id), str(entry_type)))
    return rows


def find_runtime_authorization_issues(payload: GraphPayload, *, environ: Mapping[str, str] | None = None) -> list[dict[str, str]]:
    """Keep server authorization outside client-authored GraphPayload data."""
    allow_custom_code = _env_enabled(CUSTOM_CODE_ENV, environ)
    allow_host_mutation = _env_enabled(HOST_MUTATION_ENV, environ)
    issues = []
    for entry_id, entry_type in _iter_tool_types(payload):
        if entry_type in CUSTOM_CODE_TOOL_TYPES and not allow_custom_code:
            issues.append(_authorization_issue(
                entry_id, entry_type, "unsandboxed_custom_code_disabled",
                f"Tool '{entry_id}' is blocked from in-app execution because custom Python runs in the backend process without an OS sandbox. "
                f"Compile/export remains available. A trusted local operator must set {CUSTOM_CODE_ENV}=1 before starting the backend to opt in.",
            ))
        if entry_type in HOST_MUTATION_TOOL_TYPES and not allow_host_mutation:
            issues.append(_authorization_issue(
                entry_id, entry_type, "host_mutation_runtime_disabled",
                f"Tool '{entry_id}' is blocked from in-app execution because it can modify or execute against the host. "
                f"Client-side arming is not authorization. A trusted local operator must set {HOST_MUTATION_ENV}=1 before starting the backend to opt in.",
            ))
    return issues


def assert_runtime_execution_authorized(payload: GraphPayload) -> None:
    issues = find_runtime_authorization_issues(payload)
    if issues:
        raise RuntimeAuthorizationError(issues)


def configured_allowed_origins(environ: Mapping[str, str] | None = None) -> set[str]:
    source = os.environ if environ is None else environ
    return {value.strip().rstrip("/") for value in str(source.get(ALLOWED_ORIGINS_ENV, "")).split(",") if value.strip()}


def _is_loopback_host(host: str | None) -> bool:
    normalized = str(host or "").strip().strip("[]").lower()
    if normalized in {"localhost", "testclient"}:
        return True
    try:
        return ipaddress.ip_address(normalized).is_loopback
    except ValueError:
        return False


def websocket_origin_allowed(origin: str | None, client_host: str | None, *, environ: Mapping[str, str] | None = None) -> bool:
    raw_origin = str(origin or "").strip().rstrip("/")
    if not raw_origin:
        return _is_loopback_host(client_host)
    if raw_origin in configured_allowed_origins(environ):
        return True
    try:
        parsed = urlsplit(raw_origin)
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and _is_loopback_host(parsed.hostname)


async def accept_trusted_websocket(websocket: WebSocket) -> bool:
    origin = websocket.headers.get("origin")
    client_host = websocket.client.host if websocket.client else None
    if not websocket_origin_allowed(origin, client_host):
        await websocket.close(code=1008, reason="WebSocket origin is not allowed")
        return False
    await websocket.accept()
    return True

