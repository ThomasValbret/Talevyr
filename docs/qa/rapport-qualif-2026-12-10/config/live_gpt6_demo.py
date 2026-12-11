import json, os, socket, subprocess, sys, time
from urllib import request, error
key = os.environ.get('OPENAI_API_KEY', '')  # fournie par le mécanisme de secrets de l'opérateur
assert key, 'clé Talevyr absente'
tmp = '/tmp/talevyr-live'; os.makedirs(tmp, exist_ok=True)
with socket.socket() as s:
    s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
env = {**os.environ, 'OPENAI_API_KEY': key, 'DB_PATH': tmp + '/fresh.db',
       'TALEVYR_CREDENTIALS_FILE': tmp + '/credentials.json', 'GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY': '0'}
log = open(tmp + '/server.log', 'w+')
srv = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'main:app', '--host', '127.0.0.1', '--port', str(port), '--no-access-log'],
                       cwd=os.getcwd(), env=env, stdout=log, stderr=subprocess.STDOUT)
base = f'http://127.0.0.1:{port}'
# Coût : zéro réflexion préparatoire (génération locale), narration longue, bornes dures par tour/round.
cost_policy = {'profile': 'custom',
               'preGame': {'providerTasks': [], 'maxCalls': 0, 'maxRequestedTokens': 0},
               'canonicalization': {'mode': 'deterministic_only'},
               'live': {'maxCallsPerTurn': 4, 'maxCallsPerRound': 8, 'maxRequestedTokensPerTurn': 5200,
                        'maxProviderAttemptsPerRole': 1,
                        'roleMaxTokens': {'gm_presenter': 2200, 'narrator': 1200, 'npc_director': 900,
                                          'companion_director': 900, 'rules_arbiter': 320}}}
view = {}
try:
    for _ in range(200):
        try:
            request.urlopen(base + '/healthz', timeout=1); break
        except error.URLError: time.sleep(0.1)
    val_body = {'provider': 'openai', 'model': 'gpt-6-luna', 'baseUrl': '',
                'apiKeyEnv': 'OPENAI_API_KEY', 'temperature': 0.2, 'worldSeed': 'mystere, pression, choix visible'}
    val_req = request.Request(base + '/api/play/provider/validate', data=json.dumps(val_body).encode(),
                              headers={'Content-Type': 'application/json'})
    try:
        with request.urlopen(val_req, timeout=120) as r:
            validated = json.load(r)
    except error.HTTPError as e:
        print('VALIDATION HTTP', e.code, e.read().decode()[:600]); raise SystemExit(1)
    token = str(validated.get('token') or validated.get('validationToken') or '')
    assert token, validated
    print('validation fournisseur OK')
    body = {'humanPlayers': 1, 'aiPlayers': 2, 'npcEnabled': True, 'gmMode': 'ai_gm', 'stagedLaunch': False,
            'managerCode': 'live-manager', 'joinCode': 'live-join', 'seed': 4242,
            'language': 'fr', 'waitForPlayers': False,
            'provider': 'openai', 'model': 'gpt-6-luna', 'apiKeyEnv': 'OPENAI_API_KEY',
            'providerValidationToken': token,
            'generationCostPolicy': cost_policy,
            'scenarioMode': 'generate', 'worldComplexity': 'major', 'settingGenre': 'fantasy',
            'characterProvisionMode': 'pregenerated_optional',
            'campaignName': 'Table Talevyr — démo live'}
    req = request.Request(base + '/api/play/bootstrap', data=json.dumps(body).encode(),
                          headers={'Content-Type': 'application/json'})
    try:
        with request.urlopen(req, timeout=300) as r:
            created = json.load(r)
    except error.HTTPError as e:
        print('BOOTSTRAP HTTP', e.code, e.read().decode()[:600]); raise SystemExit(1)
    sid = created['sessionId']
    actors = created['state']['actors']
    print(f"bootstrap OK, session {sid} | PJ humains={len(actors.get('humans') or [])} "
          f"compagnons IA={len(actors.get('aiPlayers') or [])} PNJ={len(actors.get('npcs') or [])}")
    actor = actors['humans'][0]['id']
    sys.path.insert(0, os.getcwd())
    from talevyr_console import TableClient
    client = TableClient(base, sid, actor)
    client.join('Alice', 'live-join')
    token_env = {**env, 'TALEVYR_TABLE_TOKEN': client.token}
    def console(*args, timeout=300):
        run = subprocess.run([sys.executable, 'talevyr_console.py', '--server', base, '--session', sid,
                              '--actor', actor, *args], cwd=os.getcwd(),
                             env=token_env, capture_output=True, text=True, timeout=timeout)
        assert run.returncode == 0, run.stderr[:500]
        return json.loads(run.stdout)
    sheet = console('--command', '/fiche', '--json')['character']
    print(f"fiche proposée : {sheet.get('name')} — {sheet.get('archetype')} (pregénérée, choix libre)")
    t0 = time.monotonic()
    console('--command', 'Je regarde autour de moi et je présente mon groupe.', '--json')
    for _ in range(2):
        try:
            console('--command', '/ia', '--json')
        except AssertionError as exc:
            print('étape IA refusée :', str(exc)[:120])
        time.sleep(20)
        view = console('--command', '/voir', '--json')
        hist = (view.get('state') or {}).get('history') or []
        if any('conversation_provider' in str(h.get('source') or '') for h in hist):
            break
    print(f'échange narratif en {time.monotonic()-t0:.0f}s')
    hist = (view.get('state') or {}).get('history') or []
    print(f'--- fil narratif : {len(hist)} entrées ---')
    for h in hist[-10:]:
        text = str(h.get('text') or h.get('content') or '')
        print(f"[{h.get('speaker') or h.get('role')}] src={h.get('source')} len={len(text)} :: {text[:220]}...")
    total = sum(len(str(h.get('text') or h.get('content') or '')) for h in hist)
    sources = sorted({str(h.get('source')) for h in hist if h.get('source')})
    print(f'volume narratif total : {total} caractères | sources : {sources}')
finally:
    srv.terminate(); srv.wait(timeout=15); log.close()
    tail = open(tmp + '/server.log').read()[-1500:]
    if 'Traceback' in tail:
        print('--- server.log tail ---'); print(tail)
