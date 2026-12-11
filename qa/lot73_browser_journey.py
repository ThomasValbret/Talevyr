"""Lot 73: Chromium -> HTTPS portal -> real private UDS engine and worker.

GitHub hosted CI only. No fake browser routes, no inserted sessions, no paid
provider, no production deployment. The isolated host provisions accounts and
one space's transport; all game operations go through the public UI.
"""
from pathlib import Path
import contextlib
import faulthandler
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlparse, parse_qs

import httpx
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
RICH='--rich' in sys.argv
OUT=ROOT/('qa-lot86-receipt' if RICH else 'qa-lot73-receipt')
OUT.mkdir(exist_ok=True)
PROOF={'kind':'real_chromium_https_uds','sha':os.environ.get('GITHUB_SHA',''), 'providerMode':'procedural_human_gm','externalProviderCalls':0,'checks':[]}
def check(name,**data):
    PROOF['checks'].append({'step':name,**data})
    (OUT/'journey.json').write_text(json.dumps(PROOF,ensure_ascii=False,indent=2))
    print('PASS',name,json.dumps(data,ensure_ascii=False),flush=True)

if RICH:
    PROOF.update(providerMode='controlled_transport_synthetic_upstream',syntheticUpstream=True)

def until(fn,seconds=90):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        result=fn()
        if result:return result
        time.sleep(.25)
    raise AssertionError('Timed out waiting for '+str(fn.__name__))

def launch(args,env,log):
    return subprocess.Popen([sys.executable,*args],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)

def request(page, method, path, body=None, status=200):
    # Authenticated read/negative check through the real public portal.
    csrf=page.request.get(BASE+'/api/beta/me').json()['csrf']
    options={'headers':{'Origin':BASE,'X-Beta-CSRF':csrf,'Content-Type':'application/json'},'timeout':120000}
    if body is not None:options['data']=body
    res=page.request.fetch(BASE+path,method=method,**options)
    assert res.status==status,(method,path,res.status,status)
    return res.json()

def click_request(page, selector, suffix, *, method='POST',status=200,read_body=True):
    print('BEGIN browser request',selector,method,suffix.rsplit('/',1)[-1],flush=True)
    with page.expect_response(lambda r:r.url.split('?')[0].endswith(suffix) and r.request.method==method,timeout=60000) as captured:
        page.locator(selector).click(timeout=60000)
    r=captured.value
    if r.status!=status:
        # Do not let an unconsumed error body block the synchronous driver.
        raise AssertionError((selector,suffix,r.status,status))
    print('HTTP receipt',method,suffix.rsplit('/',1)[-1],r.status,flush=True)
    if not read_body:return
    data=r.json()
    print('JSON decoded',method,suffix.rsplit('/',1)[-1],flush=True)
    return data

def login(browser,name,password,width=1280):
    ctx=browser.new_context(ignore_https_errors=True,viewport={'width':width,'height':900})
    p=ctx.new_page()
    p.set_default_timeout(60000)
    # No synchronous modal callback: Chromium automatically dismisses unexpected dialogs.
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(BASE)
    p.locator('#login [name=name]').fill(name)
    p.locator('#login [name=password]').fill(password)
    click_request(p,'#login button','/api/beta/login')
    expect(p.locator('#logout')).to_be_visible()
    return p

def space_page(p,space):
    p.goto(BASE)
    p.locator('[data-space="'+space+'"]').click()
    expect(p.locator('#context')).to_contain_text('Rives73')
def party_page(p,space,party):
    space_page(p,space)
    p.locator('[data-party="'+party+'"]').click()
    expect(p.locator('#context')).not_to_contain_text('chargement')
def native_state(space,party):
    # Read-only verification against the real native operator endpoint via the
    # private bridge. No operator data, capabilities or secrets in receipts.
    with s.db() as c:
        row=dict(c.execute('SELECT native,op FROM parties WHERE id=?',(party,)).fetchone())
    headers={'X-Beta-Bridge':bridge,'X-Beta-Space':space,'X-Beta-Party':party,'X-Table-Capability':row['op']}
    with httpx.Client(transport=httpx.HTTPTransport(uds=str(sock)),base_url='http://engine',timeout=120) as client:
        res=client.get('/api/play/sessions/'+row['native'],headers=headers)
        assert res.status_code==200,res.status_code
        return row['native'],res.json()['state']
def prepare(p,space,party):
    # No forceComplete and no direct state writes.
    for _ in range(24):
        r=click_request(p,'#prepare','/parties/'+party+'/prepare')
        if r['status']=='done':return r
        assert not r.get('failedCount'),r.get('failedLabels')
        expect(p.locator('#prepare')).to_be_enabled()
    raise AssertionError('Preparation did not finish in 24 public ticks')
def enter(p,space,party):
    p.goto(BASE+'/play?space='+space+'&party='+party)
    expect(p.locator('#table-bio-edit')).to_be_visible(timeout=90000)
def confirm(p,bio):
    expect(p.locator('#sheet-role')).to_be_visible()
    p.locator('#sheet-role').select_option('unclassed')
    # A default unclassed sheet may already be selected. Explicit randomization
    # uses the actual preview/save routes, not a local replacement.
    expect(p.locator('#sheet-random')).to_be_enabled()
    click_request(p,'#sheet-random','/lobby/character/preview')
    click_request(p,'#sheet-save','/lobby/character/save')
    expect(p.locator('#sheet-status')).to_contain_text('Fiche enregistrée')
    p.locator('#table-bio-edit').fill(bio)
    click_request(p,'#mark-ready','/lobby/ready')
    expect(p.locator('#table-bio-status')).to_contain_text('prêt')
def live(p,space,party):
    p.goto(BASE+'/play?space='+space+'&party='+party)
    expect(p.locator('#beta-contributions')).to_be_visible(timeout=90000)
    expect(p.locator('#table-declaration-input')).to_be_enabled(timeout=90000)
    return parse_qs(urlparse(p.url).query)['session'][0]
def own_view(p,pb,sid):
    return request(p,'GET',pb+'/engine/api/play/sessions/'+sid+'/view')
def contribution(p,pb,text,kind='scene',expression='roleplay_utterance'):
    p.locator('#beta-contribution-mode').select_option(kind)
    if kind=='scene':p.locator('#table-expression-class').select_option(expression)
    p.locator('#table-declaration-input').fill(text)
    result=click_request(p,'#table-send-declaration',pb+'/contributions',status=201)
    assert result['text']==text and result['status']=='received'
    rid=result['id']
    def final():
        r=request(p,'GET',pb+'/contributions/'+rid)
        if r['status'] in {'needs_confirmation','uncertain','cancelled'}:
            raise AssertionError(('Contribution not processed',kind,r['status'],r.get('reason','')[:200]))
        return r if r['status']=='done' else None
    r=until(final)
    check('contribution_'+kind,expression=expression,receiptStatus=r['status'])
    return r

if __name__=='__main__':
    # Playwright's synchronous response.body() does not have a timeout.
    # Emit useful Python stacks rather than silently occupying the whole job.
    faulthandler.enable()
    faulthandler.dump_traceback_later(180,repeat=True)
    assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted','Hosted CI only'
    assert not Path('/data/game.sqlite').exists() and not Path('/run/secrets/bridge').exists()
    assert not os.environ.get('TALEVYR_PROVIDER_SOCKET')
    errors=[]
    with tempfile.TemporaryDirectory(prefix='talevyr73-') as tmp:
        tmp=Path(tmp);BASE='https://127.0.0.1:18473'
        os.environ.update(TALEVYR_BETA_ROOT=str(tmp/'control'),TALEVYR_BETA_SPACES=str(tmp/'spaces'),
                          TALEVYR_BETA_URL=BASE,TALEVYR_INFERENCE_PAUSED='1',
                          TALEVYR_APP_SHA=os.environ['GITHUB_SHA'],TALEVYR_SERVER_PROFILE='rpg')
        from beta import store as s
        s.init()
        owner,_=s.reserve_quentin(tmp/'activation')
        password=secrets.token_urlsafe(24);second=secrets.token_urlsafe(24)
        with s.db() as db:
            db.execute('UPDATE users SET synthetic=1 WHERE id=?',(owner['id'],))
            bob_id=s.uid()
            db.execute("INSERT INTO users(id,name,pwh,status,level,synthetic) VALUES (?,?,?,'active','player',1)",(bob_id,'qa73_bob',s.password(second)))
        bridge=secrets.token_urlsafe(64)
        Path('/run/secrets/bridge').write_text(bridge)
        Path('/run/secrets/bridge').chmod(0o600)
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1','-keyout',str(tmp/'key.pem'),'-out',str(tmp/'cert.pem')],check=True,capture_output=True)
        with contextlib.ExitStack() as stack:
            logs={k:stack.enter_context((tmp/(k+'.log')).open('w+')) for k in ('portal','engine','worker','transport')}
            def start(key,args,env):
                process=launch(args,env,logs[key])
                def stop():
                    if process.poll() is None:
                        process.terminate()
                        try:process.wait(timeout=10)
                        except subprocess.TimeoutExpired:process.kill();process.wait()
                stack.callback(stop)
                return process
            env=dict(os.environ)
            portal=start('portal',['-m','uvicorn','beta.app:app','--host','127.0.0.1','--port','18473','--ssl-keyfile',str(tmp/'key.pem'),'--ssl-certfile',str(tmp/'cert.pem'),'--no-access-log'],env)
            with httpx.Client(verify=False,timeout=5) as h:
                def up():
                    if portal.poll() is not None:raise AssertionError('portal exited')
                    try:return h.get(BASE+'/healthz').status_code==200
                    except httpx.HTTPError:return False
                until(up)
                res=h.post(BASE+'/api/beta/activate',headers={'Origin':BASE},json={'code':(tmp/'activation').read_text(),'password':password})
                assert res.status_code==200,res.status_code
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    a=login(browser,'quentin',password)
                    a.locator('#space [name=name]').fill('Rives73')
                    space=click_request(a,'#space button','/api/beta/spaces')['id']
                    root=s.SPACES_ROOT/space
                    (root/'run').mkdir(parents=True)
                    (root/'bridge').write_text(bridge)
                    sock=root/'run'/'engine.sock'
                    env['TALEVYR_SPACE_ID']=space
                    if RICH:
                        # The engine uses its production controlled-transport adapter.
                        # The separate transport process replaces only the remote sender.
                        provider_sock=tmp/'provider.sock'
                        env['TALEVYR_LOT86_SYNTHETIC']='1'
                        env['TALEVYR_PROVIDER_SOCKET']=str(provider_sock)
                        transport=start('transport',['-m','uvicorn','qa.lot86_supplier:app','--uds',str(provider_sock),'--no-access-log'],env)
                        def transport_up():
                            if transport.poll() is not None:raise AssertionError('transport exited')
                            return provider_sock.exists()
                        until(transport_up)
                    engine=start('engine',['-m','uvicorn','beta.engine_app:app','--uds',str(sock),'--no-access-log'],env)
                    def engine_up():
                        if engine.poll() is not None:raise AssertionError('engine exited')
                        try:
                            with httpx.Client(transport=httpx.HTTPTransport(uds=str(sock)),base_url='http://engine',timeout=3) as h:
                                return h.get('/api/play/catalog',headers={'X-Beta-Bridge':bridge}).status_code==200
                        except httpx.HTTPError:return False
                    until(engine_up)
                    # Only simulated host provisioning; no game state is seeded.
                    with s.db() as c:c.execute("UPDATE spaces SET status='ready' WHERE id=? AND status='queued'",(space,))
                    worker=start('worker',['-m','beta.contribution_worker'],env)
                    check('real_services_ready',providerPaused=not RICH,controlledTransport=RICH)
                    if RICH:
                        from qa.lot86_rich_journey import qualify
                        qualify(sys.modules[__name__],browser,a,space,second)
                        browser.close()
                        faulthandler.cancel_dump_traceback_later()
                        sys.exit(0)
                    space_page(a,space)
                    expect(a.locator('#world-preview [name=complexityLevel]')).to_be_visible()
                    a.locator('#world-preview [name=title]').fill('Rives des Tisserands 73')
                    a.locator('#world-preview [name=description]').fill('Deux bourgs vivent de leurs ateliers et des échanges fluviaux.')
                    a.locator('#world-preview [name=genre]').select_option('realistic')
                    a.locator('#world-preview [name=era]').select_option('industrial')
                    a.locator('#world-preview [name=complexityLevel]').select_option('medium')
                    a.locator('#world-preview [name=physicalEnvironment]').select_option('terrestrial')
                    a.locator('#world-preview [name=seed]').fill('7373')
                    preview=click_request(a,'#world-preview button','/world-studio/preview')
                    assert preview['generationKind']=='procedural'
                    assert preview['generated']['record']['game']['milieuFacts']['physicalEnvironment']=='terrestrial'
                    draft=click_request(a,'#world-draft','/world-studio/publish-draft')
                    assert draft['generated']==preview['generated']
                    check('studio_exact_preview',kind=preview['generationKind'])
                    workshop=click_request(a,'#world-workshop-local','/parties')['id']
                    expect(a.locator('#world-review')).to_be_visible()
                    prepare(a,space,workshop)
                    reviewed=click_request(a,'#world-review','/parties/'+workshop+'/world',method='GET')
                    assert reviewed['ready'] and reviewed['fingerprint']
                    doc=reviewed['document']
                    _,workshop_state=native_state(space,workshop)
                    assert workshop_state['seed']==7373
                    assert doc.get('places') and doc.get('characters') and doc.get('categories')
                    depth = doc.get('geographicDepth') or {}
                    assert depth.get('sitesPerAnchorTarget') == 5 and depth.get('sites'), 'Procedural workshop must materialize geographic depth'
                    assert len(doc['places']) > 8
                    site_ids = {r['placeId'] for r in depth['sites']}
                    assert site_ids <= {p['id'] for p in doc['places']}
                    assert not site_ids.intersection(p['id'] for p in (doc.get('inhabitedRegion') or {}).get('places', []))
                    assert doc['milieuFacts']['physicalEnvironment']=='terrestrial'
                    assert doc['milieuFacts']['fieldProvenance']['physicalEnvironment']['tier']=='author'
                    life=depth['siteLife']
                    network=doc['regionalNetwork']
                    assert {r['placeId'] for r in life['activities']}==site_ids
                    assert len({r['characterId'] for r in life['routines']})==len(life['routines'])
                    assert life['routines'], 'Explicit terrestrial world must prepare actual routines'
                    assert network['routes'], 'Explicit terrestrial workshop must generate a regional connection'
                    check('geography_and_life_prepared',activities=len(life['activities']),
                          routines=len(life['routines']),regionalRoutes=len(network['routes']),
                          economicAccounts=len(doc['economicModel']['accounts']),
                          tradeLinks=len(doc['economicModel']['tradeLinks']))
                    published=click_request(a,'#world-publish','/world/publish')['record']['id']
                    assert published.startswith('user_worldv_')
                    aggregate=(doc.get('inhabitedRegion') or {}).get('aggregate') or {}
                    check('world_prepared_and_published',version=reviewed['worldVersionId'],fingerprint=reviewed['fingerprint'],
                          places=len(doc['places']), geographicSites=len(site_ids),individualizedCharacters=len(doc['characters']),
                          inhabitedPlaces=len((doc.get('inhabitedRegion') or {}).get('places') or []),
                          populationEstimate=aggregate.get('totalMagnitudeEstimate'),complexity='medium')
                    expect(a.locator('#party')).to_be_visible()
                    a.locator('[data-path=avance]').click()
                    form=a.locator('#party')
                    form.locator('[name=name]').fill('Les Rives en jeu 73')
                    form.locator('[name=humanPlayers]').fill('2')
                    form.locator('[name=worldChoice]').select_option('manager_choice')
                    form.locator('[name=worldId]').select_option(published)
                    form.locator('[name=rulesetChoice]').select_option('manager_choice')
                    form.locator('[name=rulesetId]').select_option('edge_2d6')
                    form.locator('[name=castChoice]').select_option('manager_choice')
                    form.locator('[name=castId]').select_option('noir_crew')
                    form.locator('[name=gameTypes]').select_option(['social','exploration','investigation'])
                    form.locator('[name=campaignMode]').select_option('campaign')
                    form.locator('select[name=characterProvisionMode]:enabled').select_option('rules_explicit')
                    form.locator('[name=startingLevel]').fill('2')
                    form.locator('select[name=openingStyle]:enabled').select_option('social')
                    form.locator('[name=sessionDurationMinutes]').fill('90')
                    form.locator('[name=seed]').fill('7374')
                    customization={'characterOptions':{'classless':True,'skills':[{'id':'records','name':'Archives','stat':'wits'}],'actionSkills':{'search':'records'}},'modularResolution':{'strong':11,'mixed':8}}
                    form.locator('[name=ruleCustomization]').fill(json.dumps(customization))
                    a.locator('#save-draft').click()
                    form.locator('[name=name]').fill('Brouillon altéré')
                    form.locator('select[name=openingStyle]:enabled').select_option('crisis')
                    form.locator('select[name=characterProvisionMode]:enabled').select_option('gm_curated')
                    a.locator('#load-draft').click()
                    expect(form.locator('[name=name]')).to_have_value('Les Rives en jeu 73')
                    expect(form.locator('select[name=openingStyle]:enabled')).to_have_value('social')
                    expect(form.locator('select[name=characterProvisionMode]:enabled')).to_have_value('rules_explicit')
                    party=click_request(a,'#party button[type=submit], #party > button:not([type])','/parties')['id']
                    pb='/api/beta/spaces/'+space+'/parties/'+party
                    expect(a.locator('#invite')).to_be_visible()
                    invitation=click_request(a,'#invite','/invitations')['code']
                    b=login(browser,'qa73_bob',second,390)
                    b.locator('#redeem [name=code]').fill(invitation)
                    click_request(b,'#redeem button','/api/beta/redeem')
                    b.locator('[data-party="'+party+'"]').click()
                    expect(b.locator('#play')).to_be_visible()
                    assert b.locator('#prepare').count()==0
                    request(b,'POST',pb+'/prepare',{},403)
                    request(b,'GET',pb+'/world',status=403)
                    request(b,'GET','/api/beta/spaces/'+space+'/parties/'+workshop,status=403)
                    # Preparation may proceed while players confirm, but cannot open early.
                    request(a,'POST',pb+'/launch',{},409)
                    prepare(a,space,party)
                    _,before_sheets=native_state(space,party)
                    assert before_sheets['asyncPreparation']['status']=='done'
                    assert before_sheets['worldPrep']['worldContentFingerprint']==reviewed['fingerprint']
                    enter(a,space,party);enter(b,space,party)
                    for p,label in ((a,'Alice'),(b,'Bob')):
                        confirm(p,label+' a travaillé dans les archives des ateliers et souhaite comprendre les échanges locaux.')
                    party_page(a,space,party)
                    _,changed=native_state(space,party)
                    assert changed['asyncPreparation']['status']!='done'
                    assert changed['worldPrep']['worldContentFingerprint']==reviewed['fingerprint']
                    request(a,'POST',pb+'/launch',{},409)
                    check('confirmed_sheets_invalidate_dependent_preparation',worldPreserved=True,prematureLaunchDenied=409)
                    prepare(a,space,party)
                    _,reprepared=native_state(space,party)
                    assert reprepared['asyncPreparation']['status']=='done'
                    assert reprepared['worldPrep']['worldContentFingerprint']==reviewed['fingerprint']
                    from copy import deepcopy
                    for actor in reprepared['actors']['humans']:
                        assert actor['characterBuild']['roleId']=='unclassed'
                        assert actor['rulesSheet']['actionSkills']['search']=='records'
                    check('preparation_after_sheet_changes',worldPreserved=True,confirmedPlayers=2)
                    click_request(a,'#launch','/launch')
                    sid=live(a,space,party);assert live(b,space,party)==sid
                    sid2,state=native_state(space,party);assert sid==sid2
                    wp=state['worldPrep']
                    assert wp['worldContentFingerprint']==reviewed['fingerprint']
                    assert wp['reusableWorld']['geographicDepth'] == depth
                    assert wp['reusableWorld']['regionalNetwork'] == network
                    assert state['content']['world']['id']==published
                    assert state['config']['launchIntent']['gameTypes']==['investigation','social','exploration']
                    assert state['config']['launchIntent']['era']=='industrial'
                    assert state['config']['launchIntent']['worldComplexity']=='medium'
                    assert state['config']['campaignMode']=='campaign'
                    assert state['config']['sessionDurationMinutes']==90
                    assert wp.get('acceptedScenario')
                    humans=state['actors']['humans']
                    accepted_places={p['id']:p['name'] for p in doc['places']}
                    assert all(p.get('currentLocationId') in accepted_places and
                               p.get('currentLocation')==accepted_places[p['currentLocationId']] for p in humans)
                    check('canonical_opening_positions',players=len(humans),source='procedural_opening')
                    assert len(humans)==2 and len({x['id'] for x in humans})==2
                    for actor in humans:
                        assert actor['level']==2 and actor['characterBuild']['roleId']=='unclassed'
                        assert actor['rulesSheet']['actionSkills']['search']=='records'
                        assert actor['rulesSheet']['ruleGame']['modularResolution']=={'strong':11,'mixed':8}
                    check('published_world_used_in_play',worldFingerprint=wp['worldContentFingerprint'],scenarioAccepted=True,activities=state['config']['launchIntent']['gameTypes'],confirmedPlayers=2,customSkill='records')
                    # Real production prompt builders on the exact persisted state,
                    # in a separate read-only process. No call to a model.
                    code="""import json,sys
from branch_demo import engine
from branch_demo.creation_handoff import generation_context
s=json.load(sys.stdin)
ctx=generation_context(s)
# Lot90 deliberately isolates the world author from scene/scenario focus.
# All four roles must still share exactly the same accepted world and rules.
world_ctx=generation_context(s,world_only=True)
_,raw=engine._world_foundry_prompt_bundle(s)
foundry=json.loads(raw)['generationContext']
assert foundry==world_ctx,'World foundry must use its dedicated context'
assert foundry['geographicDepth']['focusIds']==[],'World foundry must not inherit scene focus'
assert {k:v for k,v in foundry.items() if k!='geographicDepth'}=={k:v for k,v in ctx.items() if k!='geographicDepth'},'World authority or mechanics diverged'
world=s['worldPrep']['reusableWorld']
sites={r['placeId'] for r in world['geographicDepth']['sites']}
depth=foundry['geographicDepth']
assert depth['storedSiteCount']==len(sites)
assert depth['locations'] and all(p['id'] in sites and 'activity' in p for p in depth['locations'])
assert depth['storedActivityCount']==len(world['geographicDepth']['siteLife']['activities'])
assert depth['storedRoutineCount']==len(world['geographicDepth']['siteLife']['routines'])
assert depth['regionalNetwork']['storedRouteCount']==len(world['regionalNetwork']['routes'])
assert depth['regionalNetwork']['routes']
from copy import deepcopy
changed=deepcopy(s)
changed.setdefault('scene',{}).update(locationId=next(iter(sorted(sites))),location='LOT90_SCENE_PROBE',objective='LOT90_SCENE_PROBE')
_,raw=engine._world_foundry_prompt_bundle(changed)
assert json.loads(raw)['generationContext']==foundry,'Scene changes must not affect world author context'
assert 'LOT90_SCENE_PROBE' not in raw
for builder in (engine._scenario_provider_prompt_bundle,engine._npc_cast_provider_prompt_bundle,engine._opening_frame_provider_prompt_bundle):
    _,raw=builder(s)
    assert json.loads(raw)['generationContext']==ctx,builder.__name__
_,raw=engine._scenario_provider_prompt_bundle(s)
req=json.loads(raw)
assert req['world']['places'] and req['causalThreads']
assert req['activityContract']['activities']==ctx['activities']
assert ctx['rules']['actionSkills']['search']=='records'
geo=ctx['geographicDepth']
assert geo['storedSiteCount']==len(s['worldPrep']['reusableWorld']['geographicDepth']['sites'])
assert geo['locations'] and all(p['id'] in {r['placeId'] for r in s['worldPrep']['reusableWorld']['geographicDepth']['sites']} for p in geo['locations'])
world=s['worldPrep']['reusableWorld']
assert geo['storedActivityCount']==len(world['geographicDepth']['siteLife']['activities'])
assert geo['storedRoutineCount']==len(world['geographicDepth']['siteLife']['routines'])
assert all('activity' in p for p in geo['locations'])
assert geo['regionalNetwork']['storedRouteCount']==len(world['regionalNetwork']['routes'])
assert geo['regionalNetwork']['routes']
from qa.full_generation_82_probe import qualify
travel=qualify(s)

print(json.dumps({'builders':4,'placesInRequest':len(req['world']['places']),'causalThreadsInRequest':len(req['causalThreads']),'geographicSitesStored':geo['storedSiteCount'],'geographicSitesInRequest':len(geo['locations']),'activities':geo['storedActivityCount'],'routines':geo['storedRoutineCount'],'regionalRoutes':geo['regionalNetwork']['storedRouteCount'],'isolatedTravelProbe':travel}))
"""
                    probe=subprocess.run([sys.executable,'-c',code],input=json.dumps(state),text=True,capture_output=True,cwd=ROOT,env={**env,'DB_PATH':str(tmp/'probe.sqlite')},timeout=120)
                    assert probe.returncode==0,probe.stderr[-1200:]
                    check('persisted_world_in_actual_prompt_builders',**json.loads(probe.stdout.strip().splitlines()[-1]))
                    av=own_view(a,pb,sid);bv=own_view(b,pb,sid)
                    with s.db() as c:
                        bindings=[dict(x) for x in c.execute('SELECT user,actor,seat FROM participants WHERE party=?',(party,))]
                    aa=next(x for x in bindings if x['user']==owner['id'])
                    bb=next(x for x in bindings if x['user']==bob_id)
                    assert aa['actor']!=bb['actor']
                    endpoint=pb+'/engine/api/play/sessions/'+sid
                    request(a,'GET',endpoint+'/gm-regie',status=403)
                    request(b,'GET',endpoint+'/gm-regie',status=403)
                    request(b,'POST',endpoint+'/lobby/bio',{'seatId':aa['seat'],'bio':'Forbidden'},403)
                    request(b,'POST',pb+'/restore',{'saveId':'forbidden'},403)
                    check('independent_accounts_and_authority',crossSeatDenied=403,organizerNotGM=403,playerRestoreDenied=403)
                    first=contribution(a,pb,'Je dis : « Les ateliers dépendent de ces échanges. Parlons aux habitants. »')
                    second_row=contribution(b,pb,'Je dis : « Je vous accompagne pour écouter leur point de vue. »')
                    # Invalid private input must remain a draft, not become a public action.
                    b.locator('#beta-contribution-mode').select_option('private_question')
                    invalid='Que sais-je de mon histoire personnelle ? MARQUEUR_PRIVE_73'
                    b.locator('#table-declaration-input').fill(invalid)
                    before_private=request(b,'GET',pb+'/contributions')['contributions']
                    b.locator('#table-send-declaration').click()
                    expect(b.locator('#beta-contribution-status')).to_contain_text('Ce mode attend une question')
                    expect(b.locator('#table-declaration-input')).to_have_value(invalid)
                    assert request(b,'GET',pb+'/contributions')['contributions']==before_private
                    check('invalid_private_draft_preserved',noDeposit=True)
                    private=contribution(b,pb,'Que sais-je de mon histoire personnelle (MARQUEUR_PRIVE_73) ?','private_question')
                    request(a,'GET',pb+'/contributions/'+private['id'],status=404)
                    assert 'MARQUEUR_PRIVE_73' not in json.dumps(own_view(a,pb,sid))
                    # A second real client uses the same portal account and
                    # contribution queue with normal TLS verification. No
                    # browser mock, native capability or direct engine write.
                    from talevyr_beta_console import BetaConsole
                    cli=BetaConsole(BASE,space,party,ca=str(tmp/'cert.pem'),emit=lambda _:None)
                    try:
                        view=cli.login('qa73_bob',second)
                        assert cli.actor==bv['view']['actorId'] and cli.ctx['native']==sid
                        assert view['view']['actorId']==cli.actor
                        cli_private=cli.submit('Que sais-je de mon histoire personnelle (CLI_PRIVE_88) ?',private=True)
                        assert cli_private['status']=='received'
                        def cli_done():
                            row=cli.receipt(cli_private['id'])
                            assert row['status'] not in {'needs_confirmation','uncertain','cancelled'},row['status']
                            return row if row['status']=='done' else None
                        cli_result=until(cli_done)
                        assert cli_result['result']['kind']=='private_answer'
                        assert cli_result['actorId']==cli.actor
                        request(a,'GET',pb+'/contributions/'+cli_private['id'],status=404)
                        assert 'CLI_PRIVE_88' not in json.dumps(own_view(a,pb,sid))
                    finally:cli.close()
                    check('beta_console_real_tls_queue',privateAnswer=True,crossSeatDenied=404)
                    # Roll through the actual dice control (a free roll is not an
                    # adjudicated action; record the distinction explicitly).
                    a.locator('[data-table-pane=dice]').click()
                    click_request(a,'[data-free-roll-formula="1d6"]','/table/free-roll-share')
                    check('real_browser_free_dice',mechanicalConsequence=False)
                    print('BEGIN checkpoint state read',flush=True)
                    _,saved_state=native_state(space,party)
                    check('checkpoint_state_read',worldFingerprint=saved_state['worldPrep']['worldContentFingerprint'])
                    # The application itself must consume and validate the JSON
                    # receipt. Do not fetch an otherwise discarded CDP body.
                    before_save_ids={x['id'] for x in request(a,'GET',pb)['saves']}
                    click_request(a,'#beta-save-game',pb+'/save',read_body=False)
                    status=a.locator('#beta-save-status')
                    expect(status).to_contain_text('Sauvegarde conservée.',timeout=30000)
                    save={'id':status.get_attribute('data-save-id',timeout=10000),
                          'slot':status.get_attribute('data-save-slot',timeout=10000)}
                    assert save['id'] and save['slot'] and save['id'] not in before_save_ids
                    check('save_receipt_consumed_by_browser',confirmed=True)
                    print('BEGIN durable save listing',flush=True)
                    listed=request(a,'GET',pb)['saves']
                    assert any(x['id']==save['id'] and x['slot']==save['slot'] for x in listed)
                    assert {x['id'] for x in listed}-before_save_ids=={save['id']}
                    check('save_receipt_persisted',listed=True)
                    # Desktop has simultaneous story and dice columns; only
                    # mobile has a visible Story tab. Exercise both layouts.
                    expect(a.locator('[data-table-pane=story]')).to_be_hidden()
                    expect(a.locator('#table-pane-story')).to_be_visible()
                    expect(a.locator('#table-pane-dice')).to_be_visible()
                    b.locator('[data-table-pane=dice]').click()
                    expect(b.locator('#table-pane-dice')).to_be_visible()
                    expect(b.locator('#table-pane-story')).to_be_hidden()
                    b.locator('[data-table-pane=story]').click()
                    expect(b.locator('#table-pane-story')).to_be_visible()
                    expect(b.locator('#table-pane-dice')).to_be_hidden()
                    check('responsive_story_dice_navigation',desktopSimultaneous=True,mobileSwitch=True)
                    post_save_text='Je dis : « Je souhaite consulter les archives demain. »'
                    contribution(a,pb,post_save_text,'scene','roleplay_utterance')
                    _,later=native_state(space,party)
                    assert later['history']!=saved_state['history']
                    assert any('Je souhaite consulter les archives demain' in e.get('text','') for e in later['history'])
                    assert not any('Je souhaite consulter les archives demain' in e.get('text','') for e in saved_state['history'])
                    check('post_save_fiction_changed',newUtterance=True)
                    party_page(a,space,party)
                    restored=click_request(a,'[data-restore="'+save['id']+'"]',pb+'/restore')
                    new_sid=restored['native'];assert new_sid!=sid
                    _,loaded=native_state(space,party)
                    assert loaded['history']==saved_state['history']
                    assert loaded['worldPrep']['worldContentFingerprint']==reviewed['fingerprint']
                    assert loaded['actors']['humans'][0]['rulesSheet']==saved_state['actors']['humans'][0]['rulesSheet']
                    assert loaded['worldPrep']['reusableWorld']['regionalNetwork']==network
                    assert loaded['worldPrep']['reusableWorld']['geographicDepth']['siteLife']==life
                    request(a,'GET',endpoint+'/view',status=409)
                    assert live(a,space,party)==new_sid and live(b,space,party)==new_sid
                    resumed_text='Je dis : « Reprenons notre discussion au sujet des ateliers. »'
                    contribution(b,pb,resumed_text,'scene','roleplay_utterance')
                    _,resumed_state=native_state(space,party)
                    assert any('Reprenons notre discussion au sujet des ateliers' in e.get('text','') for e in resumed_state['history'])
                    assert not any('Je souhaite consulter les archives demain' in e.get('text','') for e in resumed_state['history'])
                    check('restored_and_played_again',distinctBranch=True,historyRestored=True,worldFingerprintPreserved=True,oldBranchDenied=409)
                    for page,width in ((a,1280),(b,390)):
                        page.set_viewport_size({'width':width,'height':900})
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 3')
                    assert not errors,errors[:5]
                    check('browser_complete',desktop=1280,mobile=390,pageErrors=0)
                    browser.close()
                    faulthandler.cancel_dump_traceback_later()
            finally:
                # Keep only safe stage receipts. Server logs can contain
                # generated/private data and are intentionally not artifacts.
                if sys.exc_info()[0]:
                    for key,log in logs.items():
                        log.flush();log.seek(0)
                        # Log only exception class/last traceback line, not secrets.
                        lines=[l.strip() for l in log if 'Error:' in l or 'Exception:' in l]
                        if lines:print(key,'diagnostic',lines[-1][:400],flush=True)
