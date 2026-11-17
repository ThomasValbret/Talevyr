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



def financial_captures(space, party, branch, *, compact=False, run='', step='', references=()):
    """Read the authoritative attempts in place, never mirror or initialize them."""
    import sqlite3
    path = s.ROOT / 'finance.sqlite'
    if not path.exists():
        return []
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as c:
        c.row_factory = sqlite3.Row
        columns="a.id,a.run,a.step,a.sid,a.phase,a.status,a.bound,a.cost,a.started,a.ended,json_object('applicationSha',json_extract(a.payload,'$.applicationSha')) AS payload" if compact else 'a.*'
        rows = c.execute('SELECT '+columns+' FROM attempts a JOIN financial_context f ON f.attempt=a.id '
                         'WHERE f.space=? AND f.party=? AND f.native=? ORDER BY a.started,a.id',
                         (space, party, branch)).fetchall()
        captures = []
        for row in rows:
            record = dict(row)
            if compact:
                record['captureLoaded']=False
                if (not run or record['run']==run) and (record['step']==step or record['id'] in references):
                    record['payload']=c.execute('SELECT payload FROM attempts WHERE id=?',(record['id'],)).fetchone()[0]
                    record['captureLoaded']=True
            record['payload'] = json.loads(record['payload'])
            captures.append(record)
    return captures


def contribution_captures(space, party, branch):
    """Present control-plane lifecycle, never a reconstructed fictional instant.

    Called only inside the narrative-authorized bundle. Deliberately excludes
    dispatch envelopes, capabilities and private configuration references.
    """
    import sqlite3
    path=s.ROOT/'control.sqlite'
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as c:
        c.row_factory=sqlite3.Row
        if not c.execute("SELECT 1 FROM sqlite_master WHERE name='contributions'").fetchone():return []
        fields='id,native,user,actor,type,text,submitted_revision,requested_audience,decided_audience,received,updated,status,reason,native_command,dispatch_started,finished,observed_context'
        columns={row[1]for row in c.execute('PRAGMA table_info(contributions)')}
        for field in ('interpretation','supersedes','superseded_by'):
            if field in columns:fields+=','+field
        rows=[]
        for r in c.execute('SELECT '+fields+' FROM contributions WHERE space=? AND party=? AND native=? ORDER BY seq',(space,party,branch)):
            item=dict(r);observed=json.loads(item.pop('observed_context') or '{}');item['actorLabel']=str(observed.get('actorLabel') or 'non capturé')
            item['interpretation']=json.loads(item['interpretation']) if item.get('interpretation') else None
            rows.append(item)
        return rows


def merge_captures(data, attempts):
    data = {**data, 'steps': list(data.get('steps', []))}
    all_attempts = {x['id']: x for x in data.get('attempts', [])}
    all_attempts.update({x['id']: x for x in attempts})
    data['attempts'] = list(all_attempts.values())
    step_ids = {x['id'] for x in data['steps']}
    # Provider validation probes have a durable attempt but no fictional state
    # snapshot. They remain examinable without fabricating a historical world.
    for attempt in attempts:
        if attempt.get('step') and attempt['step'] not in step_ids:
            data['steps'].append({'id': attempt['step'], 'sid': attempt['sid'], 'run': attempt['run'],
                                  'kind': 'transport autoritaire — état historique non capturé',
                                  'started': attempt['started'], 'ended': attempt.get('ended'),
                                  'before_id': None, 'after_id': None,
                                  'captureLoaded':attempt.get('captureLoaded',True),
                                  'payload': {'attemptId': attempt['id'], 'capture': 'Requête/réponse du transport; aucun état fictionnel capturé pour cet instant.',
                                              'applicationSha': attempt['payload'].get('applicationSha', 'non capturé')}})
            step_ids.add(attempt['step'])
    data['steps'].sort(key=lambda x: (x.get('started') or '', x['id']))
    return data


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
    references = {x.get('payload', {}).get('attemptId') for x in steps}
    attempts = [x for x in data.get('attempts', []) if (not run or x.get('run') == run) and (not step or x.get('step') in ids or x.get('id') in references)]
    return {**{k: v for k, v in data.items() if k not in {'budget', 'steps', 'attempts', 'snapshots', 'annotations'}},
            'steps': steps, 'attempts': attempts, 'snapshots': snapshots,
            'annotations': [{**x, 'payload': clean_annotation_payload(x.get('payload', {}))}
                            for x in data.get('annotations', []) if x.get('step') in ids]}


def selected_instant(data,run='',step=''):
    """Compact server response: one detail and a lightweight complete index."""
    rows=[x for x in data.get('steps',[]) if not run or x.get('run')==run]
    selected=step or data.get('selectedStep') or (rows[-1]['id'] if rows else '')
    chosen=next((x for x in rows if x['id']==selected),None)
    if step and chosen is None:raise HTTPException(404,'Instant non capturé dans cette branche/exécution.')
    refs={chosen.get('payload',{}).get('attemptId')} if chosen else set()
    attempts=[x for x in data.get('attempts',[]) if chosen and (x.get('step')==selected or x['id'] in refs) and (not run or x.get('run')==run)]
    keys={chosen.get('before_id'),chosen.get('after_id')}-{None,''} if chosen else set()
    timeline=[{k:v for k,v in row.items() if k!='payload'}|{'payload':{k:v for k,v in row.get('payload',{}).items() if k in ('path','checkpoint','command','applicationSha','attemptId')}} for row in rows]
    return {**{k:v for k,v in data.items() if k not in ('steps','attempts','snapshots','annotations','budget')},
            'timeline':timeline,'selectedStep':chosen['id'] if chosen else '',
            'steps':[chosen] if chosen else [],'attempts':attempts,'attemptCount':sum(not run or a.get('run')==run for a in data.get('attempts',[])),
            'runs':sorted(set(data.get('runs',[]))|{a['run'] for a in data.get('attempts',[]) if a.get('run')}),
            'snapshots':{key:value for key,value in data.get('snapshots',{}).items() if key in keys},
            'annotations':[{**a,'payload':clean_annotation_payload(a.get('payload',{}))} for a in data.get('annotations',[]) if a.get('step')==selected],
            'exportScope':'Un instant détaillé et son index chronologique; les autres états capturés ne sont pas inclus dans cet export.'}




def clean_annotation_payload(payload):
    from branch_demo import regie
    return regie.clean({key: regie.clean_technical_error(value) if isinstance(value, str) else regie.clean(value)
                        for key, value in payload.items()})


def record_annotation(sid, body):
    """Private engine-side write, scoped to an already captured step/source."""
    import uuid
    from branch_demo import regie
    with regie.db() as c:
        if not c.execute('SELECT 1 FROM steps WHERE id=? AND sid=?', (body.step, sid)).fetchone():
            raise HTTPException(404, 'Instant non capturé dans cette branche.')
        key = uuid.uuid4().hex
        # Annotation fields are explicit technical diagnostics, unlike fictional
        # actor prose in snapshots. Scrub labelled access values before writing.
        payload = clean_annotation_payload(body.model_dump(exclude={'branch', 'step'}))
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
        if len(run)>200 or len(step)>160:raise HTTPException(422,'Filtre de capture invalide.')
        from urllib.parse import urlencode
        data = api.checked(api.backend(space, '/__beta/audit/' + chosen+'?'+urlencode({'compact':'true','run':run,'step':step})))
        latest, now_sources, _ = authorize(u, space, party, chosen)
        if not branch and latest['native'] != chosen:
            raise HTTPException(409, 'La branche courante a changé. Sélectionnez explicitement la branche historique.')
        from branch_demo.regie import clean
        compact=data.get('captureMode')=='selected_instant_v1'
        selected=step or data.get('selectedStep','')
        refs=tuple(x.get('payload',{}).get('attemptId') for x in data.get('steps',[]) if x['id']==selected and isinstance(x.get('payload',{}).get('attemptId'),str))
        attempts=financial_captures(space,party,chosen,compact=compact,run=run,step=selected,references=refs)
        merged=merge_captures(data,attempts)
        result = selected_instant(merged,run,step) if compact else select_bundle(merged,run,step)
        result['contributions']=contribution_captures(space,party,chosen)
        result['contributionNotice']='Journal durable de réception et état actuel du traitement, hors fiction. Ce panneau ne reconstruit pas un état fictionnel au point sélectionné; les commandes relient les captures natives et tentatives.'
        result['context'] = {'space': space, 'party': party, 'partyName': latest['name'],
                             'branch': chosen, 'currentBranch': latest['native'], 'branches': now_sources,
                             'run': run, 'step': result.get('selectedStep',step), 'historical': chosen != latest['native']}
        result['captureNotice'] = 'États historiques capturés uniquement. '+('Un seul instant est chargé; les autres restent consultables dans l’index. ' if compact else '')+'Aucune reconstruction depuis le présent.'
        result['browserObservation'] = 'Non attestée par ces captures serveur; consulter les preuves de recette distinctes.'
        final, _, _ = authorize(u, space, party, chosen)
        if not branch and final['native'] != chosen:
            raise HTTPException(409, 'La branche courante a changé pendant la lecture.')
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
