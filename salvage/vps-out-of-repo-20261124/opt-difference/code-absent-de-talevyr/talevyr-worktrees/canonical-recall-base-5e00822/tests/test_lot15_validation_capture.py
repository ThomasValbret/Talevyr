"""Request-local diagnostics survive fictional rollback, without claiming commit."""
import json
from fastapi import FastAPI
from fastapi.testclient import TestClient
from branch_demo import regie


def test_rejected_preview_captured_without_mutating_fiction(tmp_path, monkeypatch):
    monkeypatch.setenv('TALEVYR_REGIE_DB', str(tmp_path/'diagnostics.sqlite'))
    monkeypatch.setenv('DB_PATH', str(tmp_path/'absent-game.sqlite'))
    app=FastAPI()
    app.add_middleware(regie.CaptureMiddleware)
    @app.post('/api/play/sessions/synthetic/action')
    def action():
        regie.capture_validation(kind='state_changes_preview', decision='rejected',
            reason='Arrivée non établie. Authorization: Bearer SYNTHETIC_ACCESS_SECRET',
            proposal=[{'kind':'move','destination':'Moulin','evidence':'Vous partez.'}],
            context={'actor_id':'alice','action_text':'Je pars au Moulin.'})
        return {'status':'unconfirmed_mutation'}
    c=TestClient(app)
    assert c.post('/api/play/sessions/synthetic/action', json={'text':'Je pars au Moulin.'},headers={'X-Command-Id':'capture-reject'}).status_code==200
    with regie.db() as db:
        row=db.execute('SELECT * FROM steps').fetchone();payload=json.loads(row['payload'])
        assert payload['command']=='capture-reject'
        decision=payload['validations'][0]
        assert decision['decision']=='rejected' and decision['proposal'][0]['evidence']=='Vous partez.'
        assert 'SYNTHETIC_ACCESS_SECRET' not in row['payload']
        assert json.loads(db.execute('SELECT payload FROM snapshots WHERE id=?',(row['after_id'],)).fetchone()[0]) is None
        assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==0
    assert regie.CURRENT.get()=={}


def test_disabled_capture_does_not_create_diagnostics(tmp_path, monkeypatch):
    monkeypatch.delenv('TALEVYR_REGIE_DB', raising=False)
    rows=[];token=regie.CURRENT.set({'validations':rows})
    try:regie.capture_validation(kind='preview',decision='accepted_preview',reason='',proposal={})
    finally:regie.CURRENT.reset(token)
    assert rows==[]


def test_goal_requires_the_requested_actors_actual_clue_knowledge():
    from branch_demo.engine import _required_clue_known
    from branch_demo.canonical_consequences import apply_canonical_consequence
    s={'scene':{'location':'Salle'},'actors':{'humans':[{'id':'alice','name':'Alice'},{'id':'bob','name':'Bob'}],'npcs':[],'aiPlayers':[]}}
    required={'consequenceId':'sealed_record','actorId':'alice'}
    assert not _required_clue_known(s,required,'alice')
    apply_canonical_consequence(s,family='clue',consequence_id='sealed_record',visibility='actors',visible_actor_ids=['bob'],data={'label':'Document','text':'Version privée','informationKind':'document'})
    assert not _required_clue_known(s,required,'alice')
    assert _required_clue_known(s,{'consequenceId':'sealed_record','actorId':'bob'},'alice')
    # The act is a knowledge condition; it does not certify a document's truth.
    apply_canonical_consequence(s,family='clue',consequence_id='sealed_record',visibility='actors',visible_actor_ids=['alice'],data={'label':'Document','text':'Affirmation apprise','informationKind':'document'})
    assert _required_clue_known(s,required,'bob')
    assert not _required_clue_known(s,{'consequenceId':'missing'},'alice')


def test_search_progress_is_not_announced_as_unrecorded_clue_acquisition():
    from copy import deepcopy
    from types import SimpleNamespace
    from branch_demo.engine import _physical_resolution_translation
    s={'config':{'language':'fr'},'scene':{'location':'Salle','status':'active'},'actors':{'humans':[{'id':'alice','name':'Alice','inventory':[]}],'npcs':[],'aiPlayers':[]}}
    recap=_physical_resolution_translation(state=s,actor_name='Alice',action_text='J’examine le registre.',action_kind='search',actor_id='alice',target_actor_id='',resolution=SimpleNamespace(outcome='success'),total_progress=1,total_threat=0,scene=s['scene'],previous_status='active',pre_mutation_state=deepcopy(s))
    assert recap['outcomeClause']=='L’examen progresse, sans nouvelle acquisition enregistrée.'
    assert 'livre un indice' not in recap['summaryText']
