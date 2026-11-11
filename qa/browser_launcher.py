from __future__ import annotations

import json
import os
import socket
import subprocess
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

QA_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = QA_DIR.parent
LINUX_QA_DIR = QA_DIR / 'linux'
RUNTIME_DIR = QA_DIR / 'runtime'
STATE_FILE = RUNTIME_DIR / 'launcher-state.json'
DEFAULT_HOST = '127.0.0.1'
DEFAULT_PORT = 48765

_JOBS: dict[str, dict[str, Any]] = {}
_JOBS_LOCK = threading.Lock()
_NEXT_JOB = 1


def _json_bytes(payload: Any) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2).encode('utf-8')


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return None


def _pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
    except OSError:
        return False
    return True


def _http_ready(url: str, timeout: float = 0.45) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status < 500
    except Exception:
        return False


def _backend_status(port: int = 8000) -> dict[str, Any]:
    base = f'http://127.0.0.1:{port}'
    return {
        'port': port,
        'openapiReady': _http_ready(f'{base}/openapi.json'),
        'playUrl': f'{base}/play',
        'tableUrl': f'{base}/table',
        'managerUrl': f'{base}/play',
    }


def status_payload() -> dict[str, Any]:
    state = _read_json(STATE_FILE) or {}
    backend_port = int(state.get('backendPort') or 8000)
    frontend_port = int(state.get('frontendPort') or 5000)
    backend_pid = state.get('backendPid')
    frontend_pid = state.get('frontendPid')
    return {
        'projectRoot': str(PROJECT_ROOT),
        'qaDir': str(QA_DIR),
        'stateFile': str(STATE_FILE),
        'state': state,
        'backend': {
            **_backend_status(backend_port),
            'pid': backend_pid,
            'pidAlive': _pid_alive(backend_pid),
        },
        'frontend': {
            'port': frontend_port,
            'pid': frontend_pid,
            'pidAlive': _pid_alive(frontend_pid),
            'editorUrl': f'http://127.0.0.1:{frontend_port}',
        },
        'scripts': {
            'install': str(LINUX_QA_DIR / 'Install-LangSuite.sh'),
            'launch': str(LINUX_QA_DIR / 'Launch-LangSuite.sh'),
            'stop': str(LINUX_QA_DIR / 'Stop-LangSuite.sh'),
            'hardReset': str(LINUX_QA_DIR / 'HardReset-LangSuite.sh'),
            'emergencyNpmRepair': str(LINUX_QA_DIR / 'EmergencyNpmRepair-LangSuite.sh'),
            'uninstall': str(LINUX_QA_DIR / 'Uninstall-LangSuite.sh'),
        },
        'tkFallback': True,
        'surfaceModeDefault': 'jdr',
    }


def _new_job(action: str, command: list[str]) -> str:
    global _NEXT_JOB
    with _JOBS_LOCK:
        job_id = str(_NEXT_JOB)
        _NEXT_JOB += 1
        _JOBS[job_id] = {
            'id': job_id,
            'action': action,
            'command': command,
            'cwd': str(PROJECT_ROOT),
            'startedAt': time.time(),
            'finishedAt': None,
            'returnCode': None,
            'running': True,
            'lines': [],
        }
    return job_id


def _append_job_line(job_id: str, line: str) -> None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return
        job['lines'].append(line.rstrip('\n'))
        # Bound memory while preserving the recent operational trace.
        if len(job['lines']) > 1200:
            job['lines'] = job['lines'][-1200:]


def _finish_job(job_id: str, return_code: int | None) -> None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return
        job['returnCode'] = return_code
        job['running'] = False
        job['finishedAt'] = time.time()


def _run_job(job_id: str, command: list[str]) -> None:
    try:
        process = subprocess.Popen(
            command,
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        _append_job_line(job_id, f'$ {" ".join(command)}')
        assert process.stdout is not None
        for line in process.stdout:
            _append_job_line(job_id, line)
        _finish_job(job_id, process.wait())
    except Exception as exc:  # pragma: no cover - defensive UI path
        _append_job_line(job_id, f'Browser manager failed to run command: {exc!r}')
        _finish_job(job_id, 127)


def _script_command(script_name: str, *flags: str) -> list[str]:
    return ['bash', str(LINUX_QA_DIR / script_name), *flags]


def build_action_command(action: str, payload: dict[str, Any]) -> list[str]:
    surface_mode = str(payload.get('surfaceMode') or 'jdr')
    no_browser = bool(payload.get('noBrowser'))
    dry_run = bool(payload.get('dryRun'))
    flags: list[str] = []
    if action in {'install', 'launch'}:
        flags.extend(['--surface-mode', surface_mode])
    if action == 'launch' and no_browser:
        flags.append('--no-browser')
    if dry_run:
        flags.append('--dry-run')
    if action == 'install':
        return _script_command('Install-LangSuite.sh', *flags)
    if action == 'launch':
        return _script_command('Launch-LangSuite.sh', *flags)
    if action == 'stop':
        return _script_command('Stop-LangSuite.sh', *(['--dry-run'] if dry_run else []))
    if action == 'hard-reset':
        return _script_command('HardReset-LangSuite.sh', *(['--dry-run'] if dry_run else []))
    if action == 'npm-repair':
        return _script_command('EmergencyNpmRepair-LangSuite.sh', *(['--dry-run'] if dry_run else []))
    if action == 'uninstall':
        return _script_command('Uninstall-LangSuite.sh', *(['--dry-run'] if dry_run else []))
    if action == 'provider-doctor':
        python_exe = PROJECT_ROOT / '.venv' / 'bin' / 'python'
        executable = str(python_exe) if python_exe.exists() else (os.environ.get('PYTHON') or 'python3')
        return [executable, str(QA_DIR / 'provider_doctor.py')]
    raise ValueError(f'Unknown browser manager action: {action}')


def start_job(action: str, payload: dict[str, Any]) -> dict[str, Any]:
    command = build_action_command(action, payload)
    job_id = _new_job(action, command)
    thread = threading.Thread(target=_run_job, args=(job_id, command), daemon=True)
    thread.start()
    return {'jobId': job_id, 'action': action, 'command': command}


def job_payload(job_id: str | None = None) -> dict[str, Any]:
    with _JOBS_LOCK:
        if job_id:
            return {'job': _JOBS.get(job_id)}
        latest = list(_JOBS.values())[-12:]
        return {'jobs': latest}


HTML = r'''<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Graphwrite-RPG — console locale JDR</title>
  <style>
    :root { color-scheme: dark; --bg:#10131b; --panel:#171c28; --panel2:#20283a; --text:#eef2ff; --muted:#9aa7bd; --ok:#68d391; --warn:#f6ad55; --bad:#fc8181; --line:#2c354a; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif; background: radial-gradient(circle at top left,#1f2a44 0,#10131b 45%,#0b0d13 100%); color:var(--text); }
    header { padding:22px 26px 12px; border-bottom:1px solid var(--line); background:rgba(12,15,24,.72); position:sticky; top:0; backdrop-filter: blur(8px); z-index:2; }
    h1 { margin:0; font-size: 24px; letter-spacing:.2px; }
    .subtitle { color:var(--muted); margin-top:6px; }
    main { padding:22px 26px 40px; display:grid; grid-template-columns: minmax(280px, 430px) minmax(420px, 1fr); gap:18px; }
    section { background:linear-gradient(180deg,var(--panel),#121722); border:1px solid var(--line); border-radius:18px; padding:16px; box-shadow: 0 16px 50px rgba(0,0,0,.25); }
    h2 { font-size:16px; margin:0 0 12px; }
    .grid { display:grid; gap:10px; }
    .row { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:8px 0; border-bottom:1px solid rgba(255,255,255,.06); }
    .row:last-child { border-bottom:0; }
    .label { color:var(--muted); }
    .pill { border-radius:999px; padding:4px 9px; font-size:12px; background:var(--panel2); border:1px solid var(--line); }
    .ok { color:var(--ok); } .bad { color:var(--bad); } .warn { color:var(--warn); }
    button, a.button { border:1px solid var(--line); background:#263149; color:var(--text); padding:10px 12px; border-radius:12px; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; justify-content:center; gap:7px; font-weight:650; }
    button:hover, a.button:hover { background:#32405e; }
    button.primary { background:#365486; border-color:#4b6eaa; }
    button.danger { background:#4a2630; border-color:#733949; }
    button:disabled { opacity:.55; cursor:not-allowed; }
    .buttons { display:grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap:10px; }
    .wide { grid-column: 1 / -1; }
    label.check { display:flex; align-items:center; gap:8px; color:var(--muted); margin:10px 0; }
    select { background:#111827; color:var(--text); border:1px solid var(--line); border-radius:10px; padding:8px; }
    pre { min-height: 420px; max-height: 66vh; overflow:auto; white-space:pre-wrap; word-break:break-word; background:#070a10; border:1px solid #20283a; border-radius:14px; padding:14px; color:#dbe7ff; }
    .small { font-size:12px; color:var(--muted); }
    @media (max-width: 900px) { main { grid-template-columns:1fr; padding:14px; } header { padding:18px 14px 10px; } }
  </style>
</head>
<body>
<header>
  <h1>Graphwrite-RPG — console locale JDR</h1>
  <div class="subtitle">Fallback graphique navigateur sans Tkinter, sans Vite et sans npm pour le mode JDR.</div>
</header>
<main>
  <div class="grid">
    <section>
      <h2>État local</h2>
      <div id="status" class="grid"></div>
      <div class="small" id="root"></div>
    </section>
    <section>
      <h2>Actions</h2>
      <label class="check">Surface
        <select id="surface"><option value="jdr" selected>JDR backend-only</option><option value="editor">Editor complet</option></select>
      </label>
      <label class="check"><input type="checkbox" id="noBrowser" /> Ne pas ouvrir /play automatiquement au lancement</label>
      <label class="check"><input type="checkbox" id="dryRun" /> Dry-run</label>
      <div class="buttons">
        <button class="primary" onclick="runAction('install')">Installer / préparer</button>
        <button class="primary" onclick="runAction('launch')">Lancer</button>
        <button onclick="runAction('stop')">Arrêter</button>
        <button onclick="runAction('provider-doctor')">Provider Doctor</button>
        <button onclick="refresh()">Rafraîchir</button>
        <a class="button" id="playLink" target="_blank" href="http://127.0.0.1:8000/play">Ouvrir /play</a>
        <a class="button" id="tableLink" target="_blank" href="http://127.0.0.1:8000/table">Ouvrir /table</a>
        <button class="danger" onclick="runAction('hard-reset')">Hard reset</button>
        <button onclick="runAction('npm-repair')">Réparation npm</button>
      </div>
      <p class="small">Le mode JDR n’installe pas les dépendances frontend. Le mode editor garde le chemin npm/Vite explicite.</p>
    </section>
  </div>
  <section>
    <h2>Journal</h2>
    <pre id="log">Aucune action lancée.</pre>
  </section>
</main>
<script>
let currentJob = null;
function boolPill(ok, yes='prêt', no='absent') { return `<span class="pill ${ok?'ok':'bad'}">${ok?yes:no}</span>`; }
async function api(path, opts={}) { const r = await fetch(path, opts); if(!r.ok) throw new Error(await r.text()); return r.json(); }
async function refresh() {
  try {
    const s = await api('/api/status');
    document.getElementById('root').textContent = s.projectRoot;
    document.getElementById('playLink').href = s.backend.playUrl;
    document.getElementById('tableLink').href = s.backend.tableUrl;
    document.getElementById('status').innerHTML = `
      <div class="row"><span class="label">Backend HTTP</span>${boolPill(s.backend.openapiReady)}</div>
      <div class="row"><span class="label">Backend PID</span><span>${s.backend.pid || '—'} ${s.backend.pidAlive ? '<span class="ok">vivant</span>' : '<span class="warn">non suivi</span>'}</span></div>
      <div class="row"><span class="label">Mode</span><span class="pill">${s.state.surfaceMode || 'jdr'}</span></div>
      <div class="row"><span class="label">Port backend</span><span>${s.backend.port}</span></div>
      <div class="row"><span class="label">Fallback</span><span class="pill">navigateur local</span></div>
    `;
  } catch (e) { document.getElementById('status').innerHTML = `<div class="bad">${e.message}</div>`; }
}
async function runAction(action) {
  const payload = { action, surfaceMode: document.getElementById('surface').value, noBrowser: document.getElementById('noBrowser').checked, dryRun: document.getElementById('dryRun').checked };
  const started = await api('/api/run', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  currentJob = started.jobId;
  document.getElementById('log').textContent = `Action ${action} lancée…\n`;
  pollJob();
}
async function pollJob() {
  if (!currentJob) return;
  const data = await api('/api/jobs?id=' + encodeURIComponent(currentJob));
  const job = data.job;
  if (!job) return;
  document.getElementById('log').textContent = (job.lines || []).join('\n') + (job.running ? '\n\n… en cours' : `\n\nTerminé avec code ${job.returnCode}`);
  refresh();
  if (job.running) setTimeout(pollJob, 900);
}
refresh();
setInterval(refresh, 3000);
</script>
</body>
</html>'''


class BrowserManagerHandler(BaseHTTPRequestHandler):
    server_version = 'GraphwriteRPGManager/0.2.96'

    def _send(self, status: int, content: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_json(self, payload: Any, status: int = 200) -> None:
        self._send(status, _json_bytes(payload), 'application/json; charset=utf-8')

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        parsed = urlparse(self.path)
        if parsed.path == '/':
            self._send(200, HTML.encode('utf-8'), 'text/html; charset=utf-8')
            return
        if parsed.path == '/api/status':
            self._send_json(status_payload())
            return
        if parsed.path == '/api/jobs':
            job_id = parse_qs(parsed.query).get('id', [None])[0]
            self._send_json(job_payload(job_id))
            return
        self._send_json({'error': 'not_found'}, status=404)

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        parsed = urlparse(self.path)
        try:
            length = int(self.headers.get('Content-Length') or '0')
            raw = self.rfile.read(length) if length else b'{}'
            payload = json.loads(raw.decode('utf-8') or '{}')
        except Exception as exc:
            self._send_json({'error': f'invalid_json: {exc}'}, status=400)
            return
        if parsed.path == '/api/run':
            action = str(payload.get('action') or '')
            try:
                self._send_json(start_job(action, payload))
            except Exception as exc:
                self._send_json({'error': str(exc)}, status=400)
            return
        self._send_json({'error': 'not_found'}, status=404)

    def log_message(self, fmt: str, *args: Any) -> None:
        # Keep the terminal readable; command logs are visible in the browser UI.
        return


def _find_free_port(host: str, start_port: int, attempts: int = 20) -> int:
    for port in range(start_port, start_port + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((host, port))
            except OSError:
                continue
            return port
    raise RuntimeError(f'No free browser manager port found from {start_port}.')


def launch_browser_manager(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, *, open_browser: bool = True) -> None:
    actual_port = _find_free_port(host, port)
    url = f'http://{host}:{actual_port}/'
    print('Graphwrite-RPG browser manager fallback is active.')
    print(f'Project root: {PROJECT_ROOT}')
    print(f'Console: {url}')
    server = ThreadingHTTPServer((host, actual_port), BrowserManagerHandler)
    if open_browser:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nGraphwrite-RPG browser manager stopped.')
    finally:
        server.server_close()


if __name__ == '__main__':
    launch_browser_manager()
