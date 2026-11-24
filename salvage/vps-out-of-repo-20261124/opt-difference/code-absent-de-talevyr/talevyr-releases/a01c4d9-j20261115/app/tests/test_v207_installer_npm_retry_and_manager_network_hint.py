from __future__ import annotations

from pathlib import Path
import importlib.util
import sys

ROOT = Path(__file__).resolve().parents[1]


def _load_module(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_linux_installer_has_npm_retry_and_network_hint() -> None:
    text = (ROOT / 'qa' / 'linux' / 'Install-LangSuite.sh').read_text(encoding='utf-8')
    assert 'install_frontend_dependencies_with_retry' in text
    assert 'npm cache verify' in text
    assert 'NPM_INSTALL_MAX_ATTEMPTS' in text
    assert '--fetch-retries' in text
    assert 'transient npm network errors' in text


def test_windows_installer_has_npm_retry_and_network_hint() -> None:
    text = (ROOT / 'qa' / 'windows' / 'Install-LangSuite.ps1').read_text(encoding='utf-8')
    assert 'Invoke-NpmDependencyInstallWithRetry' in text
    assert 'npm cache verify' in text
    assert '$NpmInstallMaxAttempts = 3' in text
    assert '--fetch-retries' in text
    assert 'transient npm network errors' in text


def test_manager_core_detects_transient_npm_network_failure_signatures() -> None:
    core = _load_module(ROOT / 'qa' / 'launcher_core.py', 'launcher_core_v207')
    assert core.looks_like_transient_npm_network_failure('npm ERR! code ECONNRESET') is True
    assert core.looks_like_transient_npm_network_failure('network request to https://registry.npmjs.org/foo failed') is True
    assert core.looks_like_transient_npm_network_failure('npm ERR! code EUSAGE lockfile out of sync') is False
