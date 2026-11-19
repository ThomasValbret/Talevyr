"""Non-regression: beta unit templates must tolerate absent historical paths."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / 'deploy' / 'beta'
UNITS = (
    'talevyr-beta.service',
    'talevyr-beta-provider.service',
    'talevyr-beta-contributions.service',
)
HISTORICAL = (
    '/opt/Talevyr',
    '/opt/Talevyr-release',
    '/var/lib/talevyr/production-v2',
    '/var/lib/talevyr-prompt11',
)
DROPIN = DEPLOY / 'systemd-dropins' / '10-optional-inaccessible.conf'


def _inaccessible_line(text: str) -> str:
    for line in text.splitlines():
        if line.startswith('InaccessiblePaths='):
            return line
    raise AssertionError('InaccessiblePaths missing')


def test_unit_templates_mark_historical_paths_optional():
    for name in UNITS:
        line = _inaccessible_line((DEPLOY / name).read_text())
        tokens = line.split('=', 1)[1].split()
        assert '/var/run/docker.sock' in tokens
        assert '-/var/run/docker.sock' not in tokens
        for path in HISTORICAL:
            assert f'-{path}' in tokens, f'{name} must use optional -{path}'
            assert path not in tokens, f'{name} must not require bare {path}'


def test_dropin_clears_then_sets_optional_inaccessible_paths():
    text = DROPIN.read_text()
    lines = [ln for ln in text.splitlines() if ln.startswith('InaccessiblePaths=')]
    assert len(lines) >= 2
    assert lines[0] == 'InaccessiblePaths='
    final_tokens = lines[-1].split('=', 1)[1].split()
    assert '/var/run/docker.sock' in final_tokens
    assert '-/var/run/docker.sock' not in final_tokens
    for path in HISTORICAL:
        assert f'-{path}' in final_tokens
        assert path not in final_tokens


def test_install_py_reinstalls_namespace_dropins():
    source = (DEPLOY / 'install.py').read_text()
    assert 'systemd-dropins/10-optional-inaccessible.conf' in source
    assert 'namespaceDropinsInstalled' in source
    assert "name + '.d'" in source
    assert '10-optional-inaccessible.conf' in source
