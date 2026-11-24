"""Technical secrets are scrubbed before SQLite, fiction remains available to regie."""
import json
import pytest
from branch_demo import regie


def test_technical_error_redacted_before_persistence_and_export(tmp_path,monkeypatch):
    monkeypatch.setenv('TALEVYR_REGIE_DB',str(tmp_path/'diagnostics.sqlite'))
    monkeypatch.delenv('TALEVYR_INFERENCE_PAUSED',raising=False)
    attempt,_=regie.begin_attempt({'model':'gpt-6-luna','messages':[],'max_completion_tokens':64},'https://api.openai.com/v1/chat/completions',2)
    markers=['SYNTHETIC_AUTH_131','SYNTHETIC_BASIC_131','SYNTHETIC_CAP_131','SYNTHETIC_KEY_131','SYNTHETIC_COOKIE_131','SYNTHETIC_PASSWORD_131','SYNTHETIC_MANAGER_131','SYNTHETIC_BRIDGE_131']
    error=RuntimeError('Authorization: Bearer '+markers[0]+'\nProxy-Authorization: Basic '+markers[1]+'\nX-Table-Capability: '+markers[2]+'\napi_key='+markers[3]+'\nCookie: __Host-talevyr='+markers[4]+'; csrf=COOKIE_CSRF_PRIVATE\npassword="'+markers[5]+'"\nmanagerCode='+markers[6]+'\nX-Beta-Bridge: '+markers[7]+'\nLa porte de cuivre reste fermée. Le capitaine garde le secret.')
    regie.finish_attempt(attempt,error=error)
    with regie.db() as c:
        raw=c.execute('SELECT payload FROM attempts WHERE id=?',(attempt,)).fetchone()[0]
        snap=regie.put_snapshot(c,{'actors':{'npcs':[{'id':'npc_1','type':'npc','secret':'La trappe mène à la tour.'}]},'narration':'La porte de cuivre reste fermée.'})
        c.execute('INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?)',('step','simulation','party','POST',regie.utc(),regie.utc(),snap,snap,'{}'))
    for marker in markers+['COOKIE_CSRF_PRIVATE']:assert marker not in raw
    assert 'La porte de cuivre reste fermée.' in raw and 'Le capitaine garde le secret.' in raw
    exported=regie.bundle('party')
    full=regie.bundle()
    for marker in markers+['COOKIE_CSRF_PRIVATE']:assert marker not in json.dumps(full)
    assert 'La trappe mène à la tour.' in json.dumps(exported,ensure_ascii=False)
    assert full['attempts'][0]['payload']['errorType']=='RuntimeError'
    assert regie.budget()['attempts']==1 and regie.budget()['outstandingReservationsUSD']>0


@pytest.mark.parametrize('message',[
    "headers={'Authorization': 'Basic PRIVATE_BASIC_131', 'X-API-Key': 'PRIVATE_API_131'}",
    'https://user:PRIVATE_PASS_131@example.test/v1?api_key=PRIVATE_API_131&status=failed',
    'Set-Cookie: session=PRIVATE_COOKIE_131; Path=/; HttpOnly\nHTTP timeout',
    'OPENAI_API_KEY=PRIVATE_KEY_131 CHIASME_AI_COST_WRITE_TOKEN=PRIVATE_COST_131',
])
def test_serialized_access_fields_are_scrubbed_without_erasing_fiction(message):
    result=regie.clean_technical_error(RuntimeError(message))
    assert 'PRIVATE_' not in result
    assert regie.clean(result)==result
    assert regie.clean({'id':'n','type':'npc','secret':'Le complot reste caché.'})['secret']=='Le complot reste caché.'


def test_authorized_http_json_and_html_exports_do_not_reveal_error_credentials(tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'game.sqlite'))
    monkeypatch.setenv('TALEVYR_REGIE_DB',str(tmp_path/'diagnostics.sqlite'))
    monkeypatch.setenv('TALEVYR_SERVER_PROFILE','rpg')
    monkeypatch.delenv('TALEVYR_INFERENCE_PAUSED',raising=False)
    from db import database
    monkeypatch.setattr(database,'DB_PATH',tmp_path/'game.sqlite');database.init_db()
    from branch_demo.admin import configure_admin_password,login_admin
    from fastapi.testclient import TestClient
    from main import app
    configure_admin_password('synthetic-owner-13-1')
    owner=login_admin('synthetic-owner-13-1')['token']
    attempt,_=regie.begin_attempt({'model':'gpt-6-luna','messages':[],'max_completion_tokens':64},'https://api.openai.com/v1/chat/completions',2)
    regie.finish_attempt(attempt,error=RuntimeError('X-Table-Capability: PRIVATE_CAP_EXPORT_131\nOPENAI_API_KEY=PRIVATE_KEY_EXPORT_131\nLa porte de cuivre reste fermée.'))
    client=TestClient(app)
    for suffix in ['export.json','export.html']:
        assert client.get('/api/play/regie/'+suffix).status_code==403
        response=client.get('/api/play/regie/'+suffix,headers={'X-Admin-Token':owner})
        assert response.status_code==200
        assert 'PRIVATE_CAP_EXPORT_131' not in response.text and 'PRIVATE_KEY_EXPORT_131' not in response.text
        assert 'La porte de cuivre reste fermée.' in response.text


def test_opaque_access_label_scrub_does_not_erase_a_fictional_password():
    fiction={'id':'npc-password-keeper','type':'npc','secret':'Le sésame est password: cuivre et non argent.',
             'biography':'api_key: une expression gravée sur le coffre, pas un accès informatique.'}
    assert regie.clean(fiction)==fiction
    assert regie.clean('password: cuivre')=='password: cuivre'
    historical={'error':'X-Table-Capability: PRIVATE_OLD_CAP_131\nLa porte reste fermée.',
                'error_text':'api_key=PRIVATE_OLD_KEY_131', 'narration':'password: cuivre'}
    cleaned=regie.clean(historical)
    assert 'PRIVATE_' not in json.dumps(cleaned) and cleaned['narration']=='password: cuivre'
    assert 'La porte reste fermée.' in cleaned['error']
