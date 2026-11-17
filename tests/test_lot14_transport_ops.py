"""Financial authority is quiesced and preserved by the existing bounded operations."""
import json, sqlite3, uuid
from pathlib import Path
from tests.test_beta_ops_13_1 import FakeRuntime, fixture, backup_case, install_case

PROVIDER='talevyr-beta-provider.service'


def test_backup_preserves_financial_authority_and_secret_store(tmp_path):
    parts=fixture(tmp_path);root=parts[0]
    with sqlite3.connect(root/'finance.sqlite') as c:
        c.execute('CREATE TABLE attempts(id TEXT,reserved_nusd INTEGER)')
        c.execute('INSERT INTO attempts VALUES (?,?)',('uncertain-attempt',1234567))
    (root/'finance-secrets').mkdir();key=str(uuid.uuid4());(root/'finance-secrets'/key).write_text('SYNTHETIC-ONLY')
    (root/'finance-cost-outbox').mkdir();(root/'finance-cost-outbox/run.pending.json').write_text('{"pending":true}')
    rt=FakeRuntime(parts[2]);rt.services[PROVIDER]=True
    proof=backup_case(tmp_path,rt,parts)
    assert proof['backupComplete'] and proof['status']=='ok'
    backup=Path(proof['backup'])
    with sqlite3.connect(backup/'control/finance.sqlite') as c:
        assert c.execute('SELECT * FROM attempts').fetchone()==('uncertain-attempt',1234567)
    assert (backup/'control/finance-secrets'/key).read_text()=='SYNTHETIC-ONLY'
    assert json.loads((backup/'control/finance-cost-outbox/run.pending.json').read_text())=={'pending':True}
    assert (backup/'control/finance-secrets'/key).stat().st_mode & 0o777==0o600
    calls=rt.calls
    assert calls.index(('systemctl','stop',PROVIDER))<calls.index(('systemctl','start',PROVIDER))
    assert calls.index(('systemctl','start',PROVIDER))<next(i for i,c in enumerate(calls) if c[:2]==('docker','start'))
    assert 'SYNTHETIC-ONLY' not in json.dumps(proof)


def test_failed_transport_restart_does_not_skip_engines_portal_or_timer(tmp_path):
    parts=fixture(tmp_path);rt=FakeRuntime(parts[2],failure=lambda a:a==['systemctl','start',PROVIDER]);rt.services[PROVIDER]=True
    proof=backup_case(tmp_path,rt,parts)
    assert proof['backupComplete'] and proof['status']=='degraded'
    assert PROVIDER in proof['recoveryRequired']
    assert all(rt.containers.values())
    assert rt.services['talevyr-beta.service'] and rt.services['talevyr-beta-controller.timer']


def test_install_starts_transport_before_engines_and_includes_failure_containment(tmp_path):
    proof,rt,parts=install_case(tmp_path)
    assert proof['status']=='ok'
    calls=rt.calls
    assert calls.index(('systemctl','start',PROVIDER))<next(i for i,c in enumerate(calls) if 'beta.controller' in c)
    assert proof['observedServices'][PROVIDER] is True
    assert (parts[0]/'transport').stat().st_mode & 0o777==0o750


def test_install_transport_failure_preserves_gate_and_data(tmp_path):
    proof,rt,parts=install_case(tmp_path,lambda a:a==['systemctl','start',PROVIDER])
    assert proof['status']=='maintenance' and not proof['writesReopened']
    assert (parts[0]/'maintenance').exists()
    assert not rt.services.get(PROVIDER) and not rt.services['talevyr-beta.service']
    assert not any('beta.controller' in c for c in rt.calls)
    assert not proof['dataRestored']
