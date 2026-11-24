"""Consumer participates in bounded beta quiescence and independent recovery."""
from test_beta_ops_13_1 import fixture,FakeRuntime,backup_case,install_case
from deploy.beta.ops_runtime import SERVICES,stop_order
WORKER='talevyr-beta-contributions.service'

def test_consumer_stopped_first_and_failed_restart_does_not_skip_others(tmp_path):
 parts=fixture(tmp_path);rt=FakeRuntime(parts[2],failure=lambda a:a==['systemctl','start',WORKER]);rt.services[WORKER]=True
 proof=backup_case(tmp_path,rt,parts)
 stops=[c for c in rt.calls if c[:2]==('systemctl','stop')]
 assert stops[0][-1]==WORKER and stop_order()[0]==WORKER
 assert proof['backupComplete'] and proof['status']=='degraded'
 assert WORKER in proof['recoveryRequired']
 assert rt.services['talevyr-beta.service'] and rt.services['talevyr-beta-controller.timer']
 assert all(rt.containers.values())

def test_consumer_failure_keeps_install_in_maintenance_without_restore(tmp_path):
 proof,rt,parts=install_case(tmp_path,lambda a:a==['systemctl','start',WORKER])
 assert proof['status']=='maintenance' and not proof['writesReopened']
 assert (parts[0]/'maintenance').exists() and not proof['dataRestored']
 assert not rt.services[WORKER] and not rt.services['talevyr-beta.service']
