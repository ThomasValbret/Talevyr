"""Launcher startup failures must not require a working display to test."""
import builtins
import sys
import types

import pytest

from qa import launcher_core as launcher


@pytest.fixture(autouse=True)
def ordinary_user(monkeypatch):
    monkeypatch.delenv('SUDO_USER', raising=False)


def fake_tk(monkeypatch, constructor):
    module = types.ModuleType('tkinter')
    module.TclError = type('TclError', (Exception,), {})
    module.Tk = constructor(module.TclError)
    module.ttk = types.ModuleType('tkinter.ttk')
    monkeypatch.setitem(sys.modules, 'tkinter', module)
    return module


@pytest.mark.parametrize('message', ['couldn\'t connect to display ":0"', 'no display name and no $DISPLAY environment variable'])
def test_display_failure_uses_browser_fallback(monkeypatch, message):
    def constructor(error):
        def fail():
            raise error(message)
        return fail
    fake_tk(monkeypatch, constructor)
    seen = []
    monkeypatch.setattr(launcher, 'launch_headless_help', lambda platform, **kw: seen.append((platform, kw)))
    launcher.launch_gui('linux')
    assert seen == [('linux', {'reason': message})]


def test_missing_tk_still_uses_original_fallback(monkeypatch):
    original_import = builtins.__import__
    def importing(name, *args, **kwargs):
        if name == 'tkinter':
            raise ModuleNotFoundError("No module named 'tkinter'", name='tkinter')
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', importing)
    seen = []
    monkeypatch.setattr(launcher, 'launch_headless_help', lambda platform, **kw: seen.append(platform))
    launcher.launch_gui('linux')
    assert seen == ['linux']


def test_unrelated_startup_error_is_not_masked(monkeypatch):
    def constructor(_):
        def fail():
            raise RuntimeError('unrelated failure')
        return fail
    fake_tk(monkeypatch, constructor)
    monkeypatch.setattr(launcher, 'launch_headless_help', lambda *a, **kw: pytest.fail('wrong fallback'))
    with pytest.raises(RuntimeError, match='unrelated failure'):
        launcher.launch_gui('linux')


def test_sudo_invocation_stops_before_starting_any_manager(monkeypatch, capsys):
    monkeypatch.setenv('SUDO_USER', 'test-user')
    monkeypatch.setattr(launcher.os, 'geteuid', lambda: 0, raising=False)
    fake_tk(monkeypatch, lambda _: lambda: pytest.fail('must not create a window as sudo'))
    monkeypatch.setattr(launcher, 'launch_headless_help', lambda *a, **kw: pytest.fail('must not start browser as sudo'))
    with pytest.raises(SystemExit) as result:
        launcher.launch_gui('linux')
    assert result.value.code == 2
    assert 'sans sudo' in capsys.readouterr().err


def test_missing_display_reports_cause_and_invokes_existing_browser_manager(monkeypatch, capsys):
    from qa import browser_launcher
    calls = []
    monkeypatch.setattr(browser_launcher, 'launch_browser_manager', lambda: calls.append(True))
    launcher.launch_headless_help('linux', reason='display unavailable')
    assert calls == [True]
    assert 'display unavailable' in capsys.readouterr().out


def test_browser_failure_leaves_terminal_commands_available(monkeypatch, capsys):
    from qa import browser_launcher
    def fail():
        raise OSError('port unavailable')
    monkeypatch.setattr(browser_launcher, 'launch_browser_manager', fail)
    launcher.launch_headless_help('linux', reason='display unavailable')
    output = capsys.readouterr().out
    assert 'port unavailable' in output
    assert 'bash qa/linux/Launch-LangSuite.sh --surface-mode jdr' in output
