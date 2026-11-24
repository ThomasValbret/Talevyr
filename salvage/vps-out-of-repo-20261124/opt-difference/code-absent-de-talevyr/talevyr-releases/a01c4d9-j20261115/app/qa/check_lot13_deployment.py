"""Static checks only. Docker/Caddy execution is a separate acceptance step."""
import json
from pathlib import Path
import shutil
import subprocess
import yaml

ROOT = Path(__file__).resolve().parents[1]
config = yaml.safe_load((ROOT / 'deploy/server/compose.yaml').read_text())
app, gateway = config['services']['app'], config['services']['gateway']
assert app['restart'] == gateway['restart'] == 'unless-stopped'
assert app['network_mode'] == gateway['network_mode'] == 'host'
assert 'ports' not in app and app['read_only'] is True
assert app['environment']['GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY'] == '0'
assert len(app['volumes']) == 3
dockerfile = (ROOT / 'deploy/server/Dockerfile').read_text()
assert '"127.0.0.1"' in dockerfile and '"--workers", "1"' in dockerfile
assert 'USER 10001:10001' in dockerfile
caddy = (ROOT / 'deploy/server/Caddyfile').read_text()
assert 'basic_auth {' in caddy and '{$TALEVYR_GATE_HASH}' in caddy
assert 'header_up Host {$TALEVYR_DOMAIN}' in caddy
assert 'header_up -Authorization' in caddy and 'flush_interval -1' in caddy
subprocess.run(['bash', '-n', str(ROOT / 'deploy/server/manage.sh')], check=True)
result = {'staticConfigChecks': 'passed', 'dockerAvailable': bool(shutil.which('docker')),
          'dockerDeploymentExecuted': False, 'httpsCertificateIssued': False,
          'note': 'Structure and shell syntax checked; no dedicated host/domain supplied.'}
out = ROOT / 'qa/artifacts/lot13'; out.mkdir(parents=True, exist_ok=True)
(out / 'deployment-checks.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result))
