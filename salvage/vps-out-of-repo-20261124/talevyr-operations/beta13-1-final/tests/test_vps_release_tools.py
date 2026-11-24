import importlib.util,json,sqlite3
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('vps_tool',Path(__file__).resolve().parents[1]/'deploy/vps/release_tool.py')
tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)


def source(tmp_path):
 root=tmp_path/'source';root.mkdir();dbpath=root/'live.sqlite';conn=sqlite3.connect(dbpath)
 conn.execute('PRAGMA journal_mode=WAL');conn.execute('CREATE TABLE proof(value TEXT)');conn.execute("INSERT INTO proof VALUES('committed in WAL')");conn.commit()
 dirs={}
 for key in ('host_config','user_library','registry'):
  d=root/key;d.mkdir();dirs[key]=str(d)
 config=root/'source.json';config.write_text(json.dumps({'database':str(dbpath),**dirs}))
 return config,conn,dbpath


def test_online_backup_captures_committed_wal_without_checkpoint_and_restore_is_immutable(tmp_path):
 config,writer,dbpath=source(tmp_path)
 try:
  wal=Path(str(dbpath)+'-wal');assert wal.stat().st_size>0
  before=(tool.digest(dbpath),tool.digest(wal));backup=tmp_path/'backup';tool.backup(config,backup)
  assert (tool.digest(dbpath),tool.digest(wal))==before
  target=tmp_path/'restored';tool.restore(backup,target)
  path=target/'db/langgraph_builder.db'
  with sqlite3.connect('file:'+str(path)+'?mode=ro&immutable=1',uri=True) as db:assert db.execute('SELECT value FROM proof').fetchone()[0]=='committed in WAL'
  assert not Path(str(path)+'-wal').exists() and not Path(str(path)+'-shm').exists()
  manifest=json.loads((backup/'manifest.json').read_text());assert manifest['files']==tool.files(backup)
 finally:writer.close()


def test_changed_backup_rejected_before_destination_creation(tmp_path):
 config,writer,_=source(tmp_path)
 try:
  backup=tmp_path/'backup';tool.backup(config,backup)
  (backup/'db/langgraph_builder.db').write_bytes(b'tampered')
  with pytest.raises(AssertionError,match='Backup hash mismatch'):tool.restore(backup,tmp_path/'destination')
  assert not (tmp_path/'destination').exists()
 finally:writer.close()


def test_quiescent_claim_refused_if_source_service_active(tmp_path,monkeypatch):
 config,writer,_=source(tmp_path)
 try:
  value=json.loads(config.read_text());value['unit']='synthetic.service';config.write_text(json.dumps(value))
  class Active:returncode=0
  monkeypatch.setattr(tool.subprocess,'run',lambda *a,**kw:Active())
  with pytest.raises(AssertionError,match='still active'):tool.backup(config,tmp_path/'backup',True)
  assert not (tmp_path/'backup').exists()
 finally:writer.close()
