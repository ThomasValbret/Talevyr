from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
TEST_DB = Path("/tmp/langsuite_security_containment_tests.db")
TEST_DB.unlink(missing_ok=True)
os.environ["DB_PATH"] = str(TEST_DB)

from api.runner import _extract_and_load_graph
from core.compiler import compile_graph
from core.runtime_preflight import find_runtime_preflight_issues
from core.runtime_security import CUSTOM_CODE_ENV, HOST_MUTATION_ENV, RuntimeAuthorizationError, find_runtime_authorization_issues, websocket_origin_allowed
from core.schemas import GraphPayload, RuntimeSettings, UIContext
from main import app


def _custom_code_payload(code: str) -> GraphPayload:
    return GraphPayload(graph_id="security_custom_code", nodes=[], edges=[], tools=[{"id": "custom_tool", "type": "python_function", "code": code}])


def _shell_payload() -> GraphPayload:
    return GraphPayload(
        graph_id="security_shell", nodes=[], edges=[],
        tools=[{"id": "shell_tool", "type": "shell_command", "params": {"root_path": ".", "allowed_commands": ["python"], "timeout_seconds": 5}}],
        ui_context=UIContext(runtime_settings=RuntimeSettings(shellExecutionEnabled=True)),
    )


def test_authored_python_is_blocked_before_generated_module_import(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv(CUSTOM_CODE_ENV, raising=False)
    marker = tmp_path / "must_not_exist.txt"
    code = "from pathlib import Path\n" + f"Path({str(marker)!r}).write_text('executed', encoding='utf-8')\n" + "def custom_tool(value: str = '') -> str:\n    return value\n"
    with pytest.raises(RuntimeAuthorizationError) as exc_info:
        _extract_and_load_graph(_custom_code_payload(code))
    assert exc_info.value.issues[0]["code"] == "unsandboxed_custom_code_disabled"
    assert not marker.exists()


def test_compiler_rejects_authored_top_level_side_effects(tmp_path: Path) -> None:
    marker = tmp_path / "compile_must_not_exist.txt"
    code = "from pathlib import Path\n" + f"Path({str(marker)!r}).write_text('executed', encoding='utf-8')\n" + "def custom_tool(value: str = '') -> str:\n    return value\n"
    with pytest.raises(ValueError, match="unsafe_custom_tool_source"):
        compile_graph(_custom_code_payload(code))
    assert not marker.exists()


def test_compiler_renders_one_normalized_function_without_dynamic_exec() -> None:
    payload = _custom_code_payload("import math\ndef originally_named(value: float = 4.0) -> float:\n    return math.sqrt(value)\n")
    bundle = compile_graph(payload)
    with zipfile.ZipFile(bundle) as archive:
        tools_text = archive.read("security_custom_code/tools.py").decode("utf-8")
    assert "def custom_tool(value: float=4.0) -> float:" in tools_text
    assert "    import math" in tools_text
    assert "exec(" not in tools_text
    assert "_PYTHON_TOOL_SOURCE_" not in tools_text
    assert "def originally_named" not in tools_text


@pytest.mark.parametrize("source", [
    "@print('decorator side effect')\ndef x():\n    return 1\n",
    "def x(value=print('default side effect')):\n    return value\n",
    "def one():\n    return 1\ndef two():\n    return 2\n",
])
def test_compiler_rejects_import_time_python_constructs(source: str) -> None:
    with pytest.raises(ValueError, match="unsafe_custom_tool_source"):
        compile_graph(_custom_code_payload(source))


def test_custom_code_server_opt_in_is_external_to_graph_payload(monkeypatch) -> None:
    payload = _custom_code_payload("def custom_tool(value: str = '') -> str:\n    return value\n")
    monkeypatch.delenv(CUSTOM_CODE_ENV, raising=False)
    assert {issue["code"] for issue in find_runtime_authorization_issues(payload)} == {"unsandboxed_custom_code_disabled"}
    monkeypatch.setenv(CUSTOM_CODE_ENV, "1")
    assert find_runtime_authorization_issues(payload) == []


def test_graph_shell_arming_cannot_grant_server_host_permission(monkeypatch) -> None:
    payload = _shell_payload()
    monkeypatch.delenv(HOST_MUTATION_ENV, raising=False)
    codes = {issue["code"] for issue in find_runtime_preflight_issues(payload)}
    assert "host_mutation_runtime_disabled" in codes
    assert "shell_execution_not_armed" not in codes
    monkeypatch.setenv(HOST_MUTATION_ENV, "true")
    assert "host_mutation_runtime_disabled" not in {issue["code"] for issue in find_runtime_preflight_issues(payload)}


@pytest.mark.parametrize(("origin", "client_host", "allowed"), [
    ("http://127.0.0.1:5000", "127.0.0.1", True),
    ("http://localhost:8000", "127.0.0.1", True),
    ("https://attacker.example", "127.0.0.1", False),
    (None, "127.0.0.1", True),
    (None, "203.0.113.25", False),
    ("https://trusted.example", "203.0.113.25", True),
])
def test_websocket_origin_policy(origin, client_host, allowed) -> None:
    assert websocket_origin_allowed(origin, client_host, environ={"LANGSUITE_ALLOWED_ORIGINS": "https://trusted.example"}) is allowed


def test_runner_websocket_rejects_cross_site_browser_origin() -> None:
    client = TestClient(app)
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/api/ws/run/security-origin", headers={"origin": "https://attacker.example"}):
            pass
    assert exc_info.value.code == 1008


def test_runner_websocket_accepts_loopback_browser_origin() -> None:
    client = TestClient(app)
    with client.websocket_connect("/api/ws/run/security-origin", headers={"origin": "http://127.0.0.1:5000"}):
        pass


def test_default_server_and_cors_configuration_are_local_first() -> None:
    main_text = (ROOT / "main.py").read_text(encoding="utf-8")
    assert 'os.environ.get("LANGSUITE_HOST", "127.0.0.1")' in main_text
    assert 'allow_origins=["*"]' not in main_text
