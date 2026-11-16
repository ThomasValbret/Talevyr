"""Host-owner-only diagnostic API. No engine getters on read paths."""
import json, uuid
from pathlib import Path
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from branch_demo.admin import require_admin
from branch_demo import regie


def owner(x_admin_token: str = Header(default='',alias='X-Admin-Token')):
    try:
        if require_admin(x_admin_token).get('kind')!='owner':raise PermissionError()
    except PermissionError:raise HTTPException(403,'Accès propriétaire requis')
    if not regie.enabled():raise HTTPException(404,'Capture non activée')

router=APIRouter(prefix='/api/play/regie',dependencies=[Depends(owner)])
@router.get('')
def listing(sid: str='',run: str=''):return regie.bundle(sid,run)

@router.get('/export.json')
def export_json(sid: str='',run: str=''):return regie.bundle(sid,run)

@router.get('/export.html',response_class=HTMLResponse)
def export_html(sid: str='',run: str=''):
    data=json.dumps(regie.bundle(sid,run),ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    page=(Path(__file__).resolve().parent.parent/'branch_demo_static/regie.html').read_text()
    return page.replace('<!--EXPORT-->', '<script id="captured" type="application/json">'+data+'</script>')

class Annotation(BaseModel):
    observation: str=Field(max_length=4000)
    expected: str=Field(default='',max_length=4000)
    severity: str=Field(default='à reprendre',max_length=40)
    hypothesis: str=Field(default='',max_length=4000)
    evidence: str=Field(default='',max_length=2000)

@router.post('/steps/{step}/annotations')
def annotate(step: str, body: Annotation):
    with regie.db() as c:
        if not c.execute('SELECT 1 FROM steps WHERE id=?',(step,)).fetchone():raise HTTPException(404,'Étape non capturée')
        key=uuid.uuid4().hex;c.execute('INSERT INTO annotations VALUES (?,?,?,?)',(key,step,regie.utc(),json.dumps(regie.clean(body.model_dump()),ensure_ascii=False)))
    return {'id':key,'step':step}

@router.post('/attempts/{attempt}/cancel')
def cancel(attempt: str):
    with regie.db() as c:
        row=c.execute('SELECT status FROM attempts WHERE id=?',(attempt,)).fetchone()
        if not row:raise HTTPException(404,'Tentative non capturée')
        if row['status']!='reserved':raise HTTPException(409,'Tentative déjà terminée; aucune annulation rétroactive')
        c.execute('UPDATE attempts SET cancelled=1 WHERE id=?',(attempt,))
    return {'status':'annulation demandée; une réponse tardive sera conservée sans application'}
