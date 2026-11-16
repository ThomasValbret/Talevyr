"""Party-scoped narrative diagnostics, separate from organization and funding.

Reads use captured snapshots only. Native source identifiers are checked against
control-plane lineage; current identity/GM authority is checked again after I/O.
"""
import json
from pathlib import Path
from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from beta import store as s

class Annotation(BaseModel):
    model_config = ConfigDict(extra='forbid')
    branch: str = Field(min_length=1, max_length=160)
    step: str = Field(min_length=1, max_length=160)
    observation: str = Field(min_length=1, max_length=4000)
    expected: str = Field(default='', max_length=4000)
    severity: str = Field(default='à reprendre', max_length=40)
    hypothesis: str = Field(default='', max_length=4000)
    evidence: str = Field(default='', max_length=2000)


def authorize(u, space, party, branch=''):
    with s.db() as c:
        fresh = s.current(c, u)
        s.active(fresh)
        p = c.execute('SELECT * FROM parties WHERE id=? AND space=?', (party, space)).fetchone()
        if not p:
            raise HTTPException(404, 'Partie introuvable.')
        if not fresh['super']:
            s.membership(c, u, space)
            if not c.execute('SELECT 1 FROM gm WHERE party=? AND user=? AND active=1', (party, u['id'])).fetchone():
                raise HTTPException(403, 'Habilitation MJ distincte requise. Organisation et financement ne donnent pas accès à la régie.')
        sources = {x[0] for x in c.execute('SELECT native FROM party_sources WHERE party=?', (party,))}
        sources.add(p['native'])
        chosen = branch or p['native']
        if chosen not in sources:
            raise HTTPException(403, 'Branche extérieure à cette partie.')
        return dict(p), sorted(sources), chosen


def select_bundle(data, run='', step=''):
    """Filter captured records and their exact snapshots, never read live fiction."""
    steps = [x for x in data.get('steps', []) if not run or x.get('run') == run]
    if step:
        steps = [x for x in steps if x['id'] == step]
        if not steps:
            raise HTTPException(404, 'Instant non capturé dans cette branche/exécution.')
    ids = {x['id'] for x in steps}
    snapshots = {key: data.get('snapshots', {}).get(key, {'capture': 'non capturé'})
                 for x in steps for key in (x.get('before_id'), x.get('after_id')) if key}
    attempts = [x for x in data.get('attempts', []) if (not run or x.get('run') == run) and (not step or x.get('step') in ids)]
    return {**{k: v for k, v in data.items() if k not in {'budget', 'steps', 'attempts', 'snapshots', 'annotations'}},
            'steps': steps, 'attempts': attempts, 'snapshots': snapshots,
            'annotations': [x for x in data.get('annotations', []) if x.get('step') in ids]}



def record_annotation(sid, body):
    """Private engine-side write, scoped to an already captured step/source."""
    import uuid
    from branch_demo import regie
    with regie.db() as c:
        if not c.execute('SELECT 1 FROM steps WHERE id=? AND sid=?', (body.step, sid)).fetchone():
            raise HTTPException(404, 'Instant non capturé dans cette branche.')
        key = uuid.uuid4().hex
        payload = regie.clean(body.model_dump(exclude={'branch', 'step'}))
        c.execute('INSERT INTO annotations VALUES (?,?,?,?)',
                  (key, body.step, regie.utc(), json.dumps(payload, ensure_ascii=False)))
    return {'id': key, 'step': body.step, 'branch': sid}


def page(data=None):
    text = (Path(__file__).parent / 'regie.html').read_text()
    if data is not None:
        embedded = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
        text = text.replace('<!--CAPTURE-->', '<script id="captured" type="application/json">' + embedded + '</script>')
    return text


def install(api):
    if getattr(api.app.state, 'party_regie_installed', False):
        return
    api.app.state.party_regie_installed = True

    def bundle(req, space, party, branch='', run='', step=''):
        u = api.user(req)
        p, sources, chosen = authorize(u, space, party, branch)
        data = api.checked(api.backend(space, '/__beta/audit/' + chosen))
        latest, now_sources, _ = authorize(u, space, party, chosen)
        if not branch and latest['native'] != chosen:
            raise HTTPException(409, 'La branche courante a changé. Sélectionnez explicitement la branche historique.')
        from branch_demo.regie import clean
        result = select_bundle(data, run, step)
        result['context'] = {'space': space, 'party': party, 'partyName': latest['name'],
                             'branch': chosen, 'currentBranch': latest['native'], 'branches': now_sources,
                             'run': run, 'step': step, 'historical': chosen != latest['native']}
        result['captureNotice'] = 'États historiques capturés uniquement. Une absence signifie non capturé; aucune reconstruction depuis le présent.'
        result['browserObservation'] = 'Non attestée par ces captures serveur; consulter les preuves de recette distinctes.'
        return clean(result)

    @api.app.get('/regie', response_class=HTMLResponse)
    def regie_page(req: Request, space: str, party: str):
        authorize(api.user(req), space, party)
        return HTMLResponse(page())

    @api.app.get('/api/beta/spaces/{space}/parties/{party}/regie')
    def regie_data(req: Request, space: str, party: str, branch: str='', run: str='', step: str=''):
        return bundle(req, space, party, branch, run, step)

    @api.app.get('/api/beta/spaces/{space}/parties/{party}/regie/export.json')
    def export_json(req: Request, space: str, party: str, branch: str='', run: str='', step: str=''):
        return JSONResponse(bundle(req, space, party, branch, run, step), headers={'Content-Disposition': 'attachment; filename="talevyr-regie.json"'})

    @api.app.get('/api/beta/spaces/{space}/parties/{party}/regie/export.html', response_class=HTMLResponse)
    def export_html(req: Request, space: str, party: str, branch: str='', run: str='', step: str=''):
        return HTMLResponse(page(bundle(req, space, party, branch, run, step)), headers={'Content-Disposition': 'attachment; filename="talevyr-regie.html"'})

    @api.app.post('/api/beta/spaces/{space}/parties/{party}/regie/annotations')
    def annotate(req: Request, space: str, party: str, body: Annotation):
        u = api.user(req)
        authorize(u, space, party, body.branch)
        data = api.checked(api.backend(space, '/__beta/audit/' + body.branch + '/annotations', 'POST',
                                       body.model_dump(exclude={'branch'})))
        authorize(u, space, party, body.branch)
        return data
