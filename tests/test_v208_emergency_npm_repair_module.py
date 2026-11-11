from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_module(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _make_linux_fixture(tmp_path: Path) -> Path:
    repo = tmp_path / 'repo'
    shutil.copytree(ROOT / 'qa', repo / 'qa')
    for name in ['LangSuiteLauncher.py', 'LangSuiteLauncher.pyw', 'LangSuiteLauncher.sh', 'LangSuiteLauncher.bat', 'requirements.txt', 'main.py']:
        shutil.copy2(ROOT / name, repo / name)
    _write(repo / 'client' / 'package.json', '{"name":"langsuite-test"}')
    _write(repo / 'client' / 'package-lock.json', '{}')
    (repo / 'client' / 'node_modules').mkdir(parents=True, exist_ok=True)
    (repo / 'client' / 'dist').mkdir(parents=True, exist_ok=True)
    (repo / '.venv' / 'bin').mkdir(parents=True, exist_ok=True)
    python_real = shutil.which('python3') or shutil.which('python')
    assert python_real is not None
    os.symlink(python_real, repo / '.venv' / 'bin' / 'python')
    return repo


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env['HOME'] = str(cwd / 'fake_home')
    (cwd / 'fake_home').mkdir(parents=True, exist_ok=True)
    return subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True, check=True)


def test_linux_emergency_npm_repair_script_supports_user_scope_and_root_plan_in_dry_run() -> None:
    with tempfile.TemporaryDirectory() as td:
        repo = _make_linux_fixture(Path(td))
        qa_linux = repo / 'qa' / 'linux'
        result = _run([
            'bash', str(qa_linux / 'EmergencyNpmRepair-LangSuite.sh'),
            '--wipe-user-npm-state',
            '--reinstall-system-node-npm',
            '--dry-run',
        ], repo)
        assert ('Running in user scope only' in result.stdout) or ('Running with root privileges.' in result.stdout)
        assert ('Would reinstall system nodejs/npm packages through apt-get when run as root' in result.stdout) or ('Reinstalling system nodejs/npm packages through apt-get...' in result.stdout)
        assert 'Dry-run mode only described the npm repair plan.' in result.stdout


def test_windows_emergency_npm_repair_script_exposes_user_state_cleanup() -> None:
    text = (ROOT / 'qa' / 'windows' / 'EmergencyNpmRepair-LangSuite.ps1').read_text(encoding='utf-8')
    assert 'WipeUserNpmState' in text
    assert 'npm cache clean --force' in text
    assert 'Invoke-NpmDependencyInstallWithRetry' in text


def test_manager_core_builds_emergency_npm_repair_flags() -> None:
    core = _load_module(ROOT / 'qa' / 'launcher_core.py', 'launcher_core_v208')
    linux_flags = core.build_npm_repair_flags(
        wipe_user_npm_state=True,
        skip_frontend_build=False,
        reinstall_system_node_npm=True,
        dry_run=True,
        platform_name='linux',
    )
    assert '--wipe-user-npm-state' in linux_flags
    assert '--reinstall-system-node-npm' in linux_flags
    assert '--dry-run' in linux_flags

    windows_flags = core.build_npm_repair_flags(
        wipe_user_npm_state=True,
        skip_frontend_build=True,
        reinstall_system_node_npm=True,
        dry_run=True,
        platform_name='windows',
    )
    assert '-WipeUserNpmState' in windows_flags
    assert '-SkipFrontendBuild' in windows_flags
    assert '-ReinstallSystemNodeNpm' not in windows_flags
