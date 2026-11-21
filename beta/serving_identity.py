"""Authorized serving-process attestation for beta portal and transport.

Identity files are published only when TALEVYR_BETA_PUBLISH_IDENTITY=1, which
systemd sets on the long-running units. Imports, TestClient, admin CLIs and
one-shot scripts therefore cannot overwrite the live attestation.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

PUBLISH_ENV = 'TALEVYR_BETA_PUBLISH_IDENTITY'

PORTAL_MODULE_RELATIVE = (
    'beta/app.py',
    'beta/store.py',
    'beta/operations.py',
    'beta/serving_identity.py',
    'beta/game_bridge.js',
    'beta/portal.html',
    'beta/finance.py',
    'beta/finance.html',
    'beta/finance_ui.js',
    'beta/regie_portal.py',
    'beta/regie.html',
    'beta/contributions.py',
    'beta/contribution_worker.py',
    'beta/contribution_context.py',
    'branch_demo_static/play-assets/table-contributions.js',
)


def publish_authorized() -> bool:
    return os.environ.get(PUBLISH_ENV) == '1'


def atomic_write_json(path: Path, payload: dict, *, mode: int = 0o600) -> None:
    """Replace path atomically; keep the attestation file owner-private."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    raw = json.dumps(payload, separators=(',', ':'), ensure_ascii=False).encode()
    tmp = path.with_name(f'.{path.name}.{os.getpid()}.tmp')
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, 'O_NOFOLLOW'):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(tmp), flags, mode)
    try:
        os.write(fd, raw)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(tmp, mode)
    os.replace(tmp, path)
    os.chmod(path, mode)


def portal_modules(code_root: Path) -> dict[str, str]:
    root = Path(code_root).resolve()
    modules = {}
    for relative in PORTAL_MODULE_RELATIVE:
        file = (root / relative).resolve()
        modules[str(file)] = hashlib.sha256(file.read_bytes()).hexdigest()
    return modules


def build_portal_identity(*, code_root: Path, sha: str | None = None, pid: int | None = None) -> dict:
    return {
        'pid': os.getpid() if pid is None else int(pid),
        'sha': os.environ.get('TALEVYR_APP_SHA', 'development') if sha is None else sha,
        'modules': portal_modules(code_root),
    }


def publish_portal_identity(*, root: Path, code_root: Path) -> bool:
    if not publish_authorized():
        return False
    atomic_write_json(Path(root) / 'identity.json', build_portal_identity(code_root=code_root))
    return True


def build_transport_identity(*, code_root: Path | None = None, sha: str | None = None, pid: int | None = None) -> dict:
    source = Path(__file__).resolve().with_name('provider_transport.py')
    from beta import finance, store
    from branch_demo import regie, providers
    modules = {
        str(Path(m.__file__).resolve()): hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
        for m in (finance, store, regie, providers)
    }
    modules[str(source)] = hashlib.sha256(source.read_bytes()).hexdigest()
    return {
        'pid': os.getpid() if pid is None else int(pid),
        'sha': os.environ.get('TALEVYR_APP_SHA', 'development') if sha is None else sha,
        'module': str(source),
        'moduleSha256': modules[str(source)],
        'modules': modules,
        'endpoint': 'openai-text-only',
        'retries': 0,
    }


def publish_transport_identity(*, transport_root: Path) -> bool:
    if not publish_authorized():
        return False
    root = Path(transport_root)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    atomic_write_json(root / 'identity.json', build_transport_identity())
    return True


def assert_portal_identity(identity: dict, *, pid: int, release: Path) -> None:
    """Same contract as beta.preflight for the portal attestation."""
    release = Path(release).resolve()
    assert identity['pid'] == pid
    assert Path('/proc/' + str(pid) + '/cwd').resolve() == release
    assert identity['sha'] == release.name
    for file, digest in identity['modules'].items():
        assert Path(file).resolve().is_relative_to(release)
        assert hashlib.sha256(Path(file).read_bytes()).hexdigest() == digest
