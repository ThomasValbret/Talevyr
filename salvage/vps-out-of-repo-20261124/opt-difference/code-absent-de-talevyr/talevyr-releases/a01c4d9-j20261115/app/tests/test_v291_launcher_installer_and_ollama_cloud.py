from __future__ import annotations

from pathlib import Path

import pytest

from branch_demo import providers
from branch_demo.content import list_local_first_provider_options
from branch_demo.slot_readiness import provider_scope_kind
from core.provider_contracts import (
    normalize_provider,
    provider_default_api_base_url,
    provider_default_api_key_env,
    provider_requires_api_key_env,
)
from qa.provider_doctor import provider_doctor_report, probe_provider

ROOT = Path(__file__).resolve().parents[1]


def test_ollama_cloud_contract_is_explicit_and_selectable():
    assert normalize_provider('ollama-cloud') == 'ollama_cloud'
    assert provider_default_api_base_url('ollama_cloud') == 'https://ollama.com/api'
    assert provider_default_api_key_env('ollama_cloud') == 'OLLAMA_API_KEY'
    assert provider_requires_api_key_env('ollama_cloud') is True
    assert provider_scope_kind('ollama_cloud') == 'cloud_api'
    rows = {row['value']: row for row in list_local_first_provider_options()}
    assert rows['ollama']['defaultBaseUrl'] == 'http://127.0.0.1:11434'
    assert rows['ollama_cloud']['defaultBaseUrl'] == 'https://ollama.com/api'
    assert rows['ollama_cloud']['defaultApiKeyEnv'] == 'OLLAMA_API_KEY'


def test_direct_ollama_cloud_sync_uses_cloud_endpoint_and_bearer(monkeypatch):
    seen = {}
    monkeypatch.setenv('OLLAMA_API_KEY', 'secret-test-key')

    def fake_post(url, payload, headers=None, timeout=12.0):
        seen.update(url=url, payload=payload, headers=headers or {}, timeout=timeout)
        return {'message': {'content': 'Bonjour depuis le cloud'}}

    monkeypatch.setattr(providers, '_post_json', fake_post)
    result = providers.call_chat_provider(
        provider='ollama_cloud', model='gpt-oss:120b', system_prompt='sys', user_prompt='usr', max_tokens=77
    )
    assert seen['url'] == 'https://ollama.com/api/chat'
    assert seen['headers']['Authorization'] == 'Bearer secret-test-key'
    assert seen['payload']['options']['num_predict'] == 77
    assert result['text'] == 'Bonjour depuis le cloud'
    assert result['baseUrl'] == 'https://ollama.com/api'


def test_direct_ollama_cloud_stream_uses_same_endpoint_and_auth(monkeypatch):
    seen = {}
    monkeypatch.setenv('OLLAMA_API_KEY', 'secret-test-key')

    def fake_lines(url, payload, headers=None, timeout=12.0):
        seen.update(url=url, payload=payload, headers=headers or {})
        yield '{"message":{"content":"Bon"},"done":false}'
        yield '{"message":{"content":"jour"},"done":true}'

    monkeypatch.setattr(providers, '_post_json_lines', fake_lines)
    events = list(providers.call_chat_provider_stream(
        provider='ollama_cloud', model='gpt-oss:120b', system_prompt='sys', user_prompt='usr'
    ))
    assert seen['url'] == 'https://ollama.com/api/chat'
    assert seen['headers']['Authorization'] == 'Bearer secret-test-key'
    assert ''.join(event.get('text', '') for event in events if event.get('type') == 'token') == 'Bonjour'


def test_ollama_cloud_without_key_fails_before_network(monkeypatch):
    monkeypatch.delenv('OLLAMA_API_KEY', raising=False)
    monkeypatch.setattr(providers, '_post_json', lambda *a, **k: pytest.fail('network should not be called'))
    with pytest.raises(providers.ProviderCallError, match='OLLAMA_API_KEY'):
        providers.call_chat_provider(provider='ollama_cloud', model='gpt-oss:120b', system_prompt='s', user_prompt='u')


def test_provider_doctor_reports_cloud_credential_truth_without_secret():
    row = probe_provider('ollama_cloud', env={}, network=False)
    assert row['status'] == 'blocked_missing_api_key'
    assert row['apiKeyEnv'] == 'OLLAMA_API_KEY'
    assert 'secret' not in str(row).lower()
    configured = probe_provider('ollama_cloud', env={'OLLAMA_API_KEY': 'dont-print-me'}, network=False)
    assert configured['status'] == 'configured_unprobed'
    assert 'dont-print-me' not in str(configured)
    report = provider_doctor_report(network=False, env={'OLLAMA_API_KEY': 'dont-print-me'}, providers=['ollama_cloud'])
    assert report['providers'][0]['ok'] is True


def test_graphwrite_canonical_launcher_installer_wrappers_exist_and_legacy_remains():
    expected = [
        ROOT / 'GraphwriteRPGLauncher.py',
        ROOT / 'GraphwriteRPGLauncher.sh',
        ROOT / 'Install-GraphwriteRPG.sh',
        ROOT / 'Launch-GraphwriteRPG.sh',
        ROOT / 'qa/linux/Install-GraphwriteRPG.sh',
        ROOT / 'qa/linux/Launch-GraphwriteRPG.sh',
        ROOT / 'qa/linux/Stop-GraphwriteRPG.sh',
        ROOT / 'qa/windows/Install-GraphwriteRPG.ps1',
        ROOT / 'qa/windows/Launch-GraphwriteRPG.ps1',
        ROOT / 'qa/windows/Stop-GraphwriteRPG.ps1',
        ROOT / 'Install-LangSuite.sh',
    ]
    assert all(path.exists() for path in expected)
    launcher = (ROOT / 'qa/launcher_core.py').read_text(encoding='utf-8')
    assert 'Provider Doctor' in launcher
    assert 'Install-GraphwriteRPG.ps1' in launcher
    assert 'Install-GraphwriteRPG.sh' in launcher


def test_linux_installer_runs_provider_doctor_and_uses_graphwrite_branding():
    text = (ROOT / 'qa/linux/Install-LangSuite.sh').read_text(encoding='utf-8')
    assert 'provider_doctor.py' in text
    assert 'GRAPHWRITE_PROVIDER_PROBE' in text
    assert 'Graphwrite-RPG install complete.' in text
    assert 'GraphwriteRPGLauncher.py' in text


def test_ollama_api_url_accepts_host_or_api_base_without_duplication():
    assert providers._ollama_api_url('http://127.0.0.1:11434', 'chat') == 'http://127.0.0.1:11434/api/chat'
    assert providers._ollama_api_url('https://ollama.com', 'chat') == 'https://ollama.com/api/chat'
    assert providers._ollama_api_url('https://ollama.com/api', 'chat') == 'https://ollama.com/api/chat'


def test_jdr_requirements_are_minimal_and_langchain_free():
    jdr = (ROOT / 'requirements-jdr.txt').read_text(encoding='utf-8').lower()
    assert 'fastapi' in jdr and 'uvicorn' in jdr
    assert 'langchain' not in jdr
    assert 'langgraph' not in jdr
    linux = (ROOT / 'qa/linux/Install-LangSuite.sh').read_text(encoding='utf-8')
    windows = (ROOT / 'qa/windows/Install-LangSuite.ps1').read_text(encoding='utf-8')
    assert 'requirements-jdr.txt' in linux
    assert 'requirements-jdr.txt' in windows
    assert '3, 11' in linux
    assert '3, 11' in windows


def test_jdr_main_import_does_not_require_langchain_or_langgraph():
    import subprocess, sys, textwrap
    code = textwrap.dedent('''
        import importlib.abc, sys
        class Block(importlib.abc.MetaPathFinder):
            def find_spec(self, fullname, path=None, target=None):
                if fullname.startswith(('langchain', 'langgraph')):
                    raise ModuleNotFoundError(fullname)
                return None
        sys.meta_path.insert(0, Block())
        import main
        print(main.app.title)
    ''')
    proc = subprocess.run([sys.executable, '-c', code], cwd=ROOT, text=True, capture_output=True, timeout=20)
    assert proc.returncode == 0, proc.stderr
    assert 'Graphwrite-RPG' in proc.stdout


def test_browser_manager_uses_canonical_graphwrite_scripts_and_provider_doctor():
    from qa.browser_launcher import build_action_command
    assert 'Install-LangSuite.sh' in ' '.join(build_action_command('install', {'surfaceMode': 'jdr'}))
    assert 'Launch-LangSuite.sh' in ' '.join(build_action_command('launch', {'surfaceMode': 'jdr'}))
    assert 'Stop-LangSuite.sh' in ' '.join(build_action_command('stop', {}))
    assert 'provider_doctor.py' in ' '.join(build_action_command('provider-doctor', {}))


def test_setup_provider_switch_resets_endpoint_and_key_defaults():
    text = (ROOT / 'branch_demo_static/play-assets/play.js').read_text(encoding='utf-8')
    assert "els.setupForm.baseUrl.value = row.defaultBaseUrl || '';" in text
    assert "els.setupForm.apiKeyEnv.value = row.defaultApiKeyEnv || '';" in text
    assert "value === 'ollama_cloud'" in text
    assert "p === 'ollama_cloud'" in text


def test_ollama_cloud_validation_uses_same_play_branch_adapter(monkeypatch):
    monkeypatch.setenv('OLLAMA_API_KEY', 'validation-key')
    seen = {}
    def fake_post(url, payload, headers=None, timeout=12.0):
        seen.update(url=url, headers=headers or {}, payload=payload)
        return {'message': {'content': 'Une arche de cuivre s’ouvre sur une ville noyée de brume.'}}
    monkeypatch.setattr(providers, '_post_json', fake_post)
    row = providers.validate_provider_for_ai_mj(provider='ollama_cloud', model='gpt-oss:120b')
    assert row['ok'] is True
    assert row['provider'] == 'ollama_cloud'
    assert seen['url'] == 'https://ollama.com/api/chat'
    assert seen['headers']['Authorization'] == 'Bearer validation-key'
    assert providers.provider_validation_token_matches(row['token'], provider='ollama_cloud', model='gpt-oss:120b')


def test_provider_doctor_cloud_model_list_probe_uses_api_tags_and_bearer(monkeypatch):
    import qa.provider_doctor as doctor
    seen = {}
    def fake_get(url, headers=None, timeout=2.5):
        seen.update(url=url, headers=headers or {})
        return {'models': [{'name': 'gpt-oss:120b'}]}
    monkeypatch.setattr(doctor, '_get_json', fake_get)
    row = doctor.probe_provider('ollama_cloud', env={'OLLAMA_API_KEY': 'doctor-key'}, network=True)
    assert row['status'] == 'reachable'
    assert row['modelCount'] == 1
    assert seen['url'] == 'https://ollama.com/api/tags'
    assert seen['headers']['Authorization'] == 'Bearer doctor-key'
    assert 'doctor-key' not in str(row)
