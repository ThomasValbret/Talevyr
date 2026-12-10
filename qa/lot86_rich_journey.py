"""Additional Chromium path; runs in the same isolated host harness as lot73."""
import json
import uuid
from pathlib import Path
from playwright.sync_api import expect

# Constants only. Do not import the supplier process or patch any engine code.
FACTION='Collectif du registre des Rives'
HISTORY='Les artisans ont créé un registre commun après une longue grève.'
HOOK='Les visiteurs peuvent consulter le registre commun sur demande.'
PLAN='Les ateliers proposent une journée de travail et de discussion.'
CAST='Le témoin accueille les visiteurs et explique les usages du registre.'
GM_FIRST='Le registre commun a été créé après une longue grève.'
GM_RESUME='La consultation du registre reste possible.'
NPC_LINE='Je peux vous expliquer les usages du registre commun.'


def live_diagnostic(j,party,state):
    from beta import finance
    root=Path(j.os.environ['TALEVYR_BETA_ROOT'])
    def lines(name):
        p=root/name
        return [json.loads(line) for line in p.read_text().splitlines()] if p.exists() else []
    # Synthetic runner only; report exact status codes and sizes, not narrative,
    # credentials, identifiers, private cast or raw exception payloads.
    reasons={'Requête ou sortie hors borne qualifiée.':'transport_wire_bound',
        'Envoi engagé, usage non établi ; réservation conservée. Aucun renvoi automatique.':'transport_uncertain',
        'Réponse conservée sans application : droits ou branche devenus incompatibles.':'transport_application_denied',
        'Plafond atteint : aucun envoi.':'transport_ceiling',
        'Sans financement : choisissez explicitement une délégation pour cette fonction.':'transport_no_grant',
        'Politique sélectionnée incompatible.':'transport_policy',
        'no_provider_configured':'no_provider_configured',
        'wrong_table_language':'wrong_table_language',
        'repeated_gm_reply':'repeated_gm_reply'}
    fault=state.get('runtimeFaultContainment') or {}
    events=fault.get('recentEvents') or fault.get('events') or []
    rows=finance.spend(party=party)['rows']
    print('LOT86 live diagnostic',json.dumps({
        'faults':[{'role':e.get('role'),'status':e.get('status'),'stage':e.get('stage'),
                   'reason':reasons.get(str(e.get('reason') or ''),'other')} for e in events[-8:]],
        'faultKeys':sorted(fault.keys()),
        'lastResolution':{k:(state.get('lastResolution') or {}).get(k) for k in ('phase','status','outcome')},
        'historyTail':[{'type':e.get('type'),'source':e.get('source')} for e in state.get('history',[])[-5:]],
        'attempts':[{'role':r['role_id'],'status':r['status'],'application':r['application'],
                     'usageKnown':r['input_tokens'] is not None} for r in rows],
        'sent':[{'phase':row['phase'],'wireBytes':row.get('wireBytes')} for row in lines('lot86-supplier.jsonl')],
        'rejected':lines('lot86-bound.jsonl'), 'supplierErrors':lines('lot86-errors.jsonl')
    }),flush=True)


def qualify(j,browser,a,space,second):
    from beta import finance
    j.space_page(a,space)
    f=a.locator('#world-preview')
    f.locator('[name=title]').fill('Rives des Tisserands 86')
    f.locator('[name=description]').fill('Deux bourgs vivent de leurs ateliers et des échanges fluviaux.')
    f.locator('[name=genre]').select_option('realistic')
    f.locator('[name=era]').select_option('industrial')
    f.locator('[name=complexityLevel]').select_option('medium')
    f.locator('[name=physicalEnvironment]').select_option('terrestrial')
    f.locator('[name=seed]').fill('7373')
    preview=j.click_request(a,'#world-preview button','/world-studio/preview')
    assert preview['generated']['record']['game']['milieuFacts']['physicalEnvironment']=='terrestrial'
    j.click_request(a,'#world-draft','/world-studio/publish-draft')
    workshop=j.click_request(a,'#world-workshop','/parties')['id']
    wb='/api/beta/spaces/'+space+'/parties/'+workshop
    j.request(a,'POST',wb+'/prepare',{},409)
    assert not finance.spend(party=workshop)['rows']
    credential=j.request(a,'POST','/api/beta/finance/connections',{
        'space':space,'provider':'openai','alias':'Qualification synthétique 86',
        'secret':'SYNTHETIC-LOT86-'+uuid.uuid4().hex,'ceilingUsd':'1'})['id']
    def grant(pb,roles):
        g=j.request(a,'POST',pb+'/financing',{'credentialId':credential,
            'roles':roles,'models':['gpt-6-luna'],'modes':['flex'],'ceilingUsd':'1',
            'requestId':uuid.uuid4().hex})['id']
        for role in roles:
            j.request(a,'PATCH',pb+'/financing',{'role':role,'grantId':g})
        return g
    wg=grant(wb,['world_foundry','creative_critique'])
    j.party_page(a,space,workshop)
    j.prepare(a,space,workshop)
    review=j.click_request(a,'#world-review',wb+'/world',method='GET')
    assert review['ready']
    doc=review['document'];seal=review['fingerprint']
    assert FACTION in {p['name'] for p in doc['institutions']}
    assert HISTORY in json.dumps(doc['categories']['history'],ensure_ascii=False)
    assert HOOK in json.dumps(doc['presentState'],ensure_ascii=False)
    assert doc['milieuFacts']['physicalEnvironment']=='terrestrial'
    published=j.click_request(a,'#world-publish','/world/publish')['record']['id']
    assert published.startswith('user_worldv_')
    j.check('rich_world_published',fingerprint=seal,places=len(doc['places']))
    # Actual public creation form; use the confirmed world, not a second draft.
    expect(a.locator('#party')).to_be_visible()
    a.locator('[data-path=avance]').click()
    form=a.locator('#party')
    form.locator('[name=name]').fill('Les Rives en jeu 86')
    form.locator('[name=humanPlayers]').fill('2')
    form.locator('[name=gmMode]').select_option('ai_gm')
    form.locator('[name=worldChoice]').select_option('manager_choice')
    form.locator('[name=worldId]').select_option(published)
    form.locator('[name=rulesetChoice]').select_option('manager_choice')
    form.locator('[name=rulesetId]').select_option('edge_2d6')
    form.locator('[name=castChoice]').select_option('manager_choice')
    form.locator('[name=castId]').select_option('noir_crew')
    form.locator('[name=gameTypes]').select_option(['social','exploration'])
    form.locator('[name=campaignMode]').select_option('campaign')
    form.locator('select[name=characterProvisionMode]:enabled').select_option('rules_explicit')
    form.locator('select[name=openingStyle]:enabled').select_option('social')
    form.locator('[name=seed]').fill('7374')
    # confirm() explicitly selects unclassed; request that rules contract in
    # the actual creation form, as in the procedural Chromium journey.
    customization={'characterOptions':{'classless':True,'skills':[{'id':'records','name':'Archives','stat':'wits'}],'actionSkills':{'search':'records'}}}
    form.locator('[name=ruleCustomization]').fill(json.dumps(customization))
    party=j.click_request(a,'#party button[type=submit], #party > button:not([type])','/parties')['id']
    pb='/api/beta/spaces/'+space+'/parties/'+party
    invitation=j.click_request(a,'#invite','/invitations')['code']
    b=j.login(browser,'qa73_bob',second,390)
    b.locator('#redeem [name=code]').fill(invitation)
    j.click_request(b,'#redeem button','/api/beta/redeem')
    j.request(a,'POST',pb+'/prepare',{},409)
    assert not finance.spend(party=party)['rows']
    pg=grant(pb,['scenario_plan','npc_and_cast','opening_frame','gm_presenter','npc_director','rules_arbiter'])
    # Confirm before calling the costly branches, not after.
    j.enter(a,space,party);j.enter(b,space,party)
    for p,label in ((a,'Alice'),(b,'Bob')):
        j.confirm(p,label+' a travaillé dans les archives des ateliers et souhaite comprendre les échanges locaux.')
    j.party_page(a,space,party)
    try:
        j.prepare(a,space,party)
    except AssertionError:
        # Internal read-only diagnostic on the isolated runner. Never dump
        # prompts, secrets, credentials, history or arbitrary exception text.
        _,failed_state=j.native_state(space,party)
        reasons={
            'Requête ou sortie hors borne qualifiée.':'transport_wire_bound',
            'Envoi engagé, usage non établi ; réservation conservée. Aucun renvoi automatique.':'transport_uncertain',
            'Réponse conservée sans application : droits ou branche devenus incompatibles.':'transport_application_denied',
            'Plafond atteint : aucun envoi.':'transport_ceiling',
            'Sans financement : choisissez explicitement une délégation pour cette fonction.':'transport_no_grant',
            'Politique sélectionnée incompatible.':'transport_policy',
            'scenario_prep_not_ready':'scenario_prep_not_ready',
            'provider_scenario_plan_too_thin':'provider_scenario_plan_too_thin',
            'provider_scenario_unknown_causal_thread_or_fact':'provider_scenario_unknown_causal_thread_or_fact',
        }
        failed={}
        for task,row in failed_state['asyncPreparation']['tasks'].items():
            if row.get('status')=='failed':
                reason=str(row.get('failureReason') or '')
                failed[task]=reasons.get(reason,reason if reason.startswith('open_situation_') and reason.isascii() and reason.replace('_','').isalnum() and len(reason)<80 else 'unclassified')
        rows=finance.spend(party=party)['rows']
        bound_log=Path(j.os.environ['TALEVYR_BETA_ROOT'])/'lot86-bound.jsonl'
        if bound_log.exists():
            print('LOT86 rejected envelope sizes',bound_log.read_text(),flush=True)
        print('LOT86 preparation diagnostic',json.dumps({'tasks':failed,'attempts':[
            {'role':r['role_id'],'status':r['status'],'application':r['application'],
             'usageKnown':r['input_tokens'] is not None} for r in rows]}),flush=True)
        raise
    j.click_request(a,'#launch','/launch')
    sid=j.live(a,space,party);assert j.live(b,space,party)==sid
    _,state=j.native_state(space,party)
    wp=state['worldPrep']
    assert len(state['actors']['humans'])==2
    for actor in state['actors']['humans']:
        assert actor['characterBuild']['roleId']=='unclassed'
        assert actor['rulesSheet']['actionSkills']['search']=='records'
    assert wp['worldContentFingerprint']==seal
    assert wp['acceptedScenario']['openSituation']['premise']==PLAN
    assert any(n.get('providerNpcHook')==CAST for n in state['actors']['npcs'])
    secrets=[n['providerSecret'] for n in state['actors']['npcs'] if n.get('providerSecret')]
    assert secrets
    for p in (a,b):
        view=j.own_view(p,pb,sid)
        assert not any(secret in json.dumps(view) for secret in secrets)
    j.check('rich_opening_live',fingerprint=seal,players=2)
    j.contribution(a,pb,'Bonjour. Quelle est l’histoire du registre des ateliers ?')
    _,played=j.native_state(space,party)
    if not any(GM_FIRST in e.get('text','') for e in played['history']):
        live_diagnostic(j,party,played)
    assert any(GM_FIRST in e.get('text','') for e in played['history'])
    # Use the same public contribution path with an explicit target ID,
    # from Chromium's authenticated HTTP client (not a native state edit).
    av=j.own_view(a,pb,sid)
    aid=av['view']['actorId']
    from branch_demo.table_round import _actor_locus
    actor=next(p for p in played['actors']['humans'] if p['id']==aid)
    npc=next(n for n in played['actors']['npcs'] if n.get('providerNpcHook')==CAST
             and _actor_locus(played,n)==_actor_locus(played,actor)
             and n.get('lifeStatus') not in ('dead','absent'))
    ident=uuid.uuid4().hex
    rec=j.request(a,'POST',pb+'/contributions',{'id':ident,'native':sid,'actorId':aid,'type':'scene',
        'text':'Bonjour, comment fonctionnent vos ateliers ?','revision':av['authority']['revision'],
        'payload':{'expressionMode':'roleplay_utterance','addressedToActorId':npc['id']},'audience':'table'},201)
    assert rec['status']=='received'
    def done():
        row=j.request(a,'GET',pb+'/contributions/'+ident)
        if row['status'] in {'needs_confirmation','uncertain','cancelled'}:raise AssertionError(('npc',row['status'],row.get('reason')))
        return row if row['status']=='done' else None
    j.until(done)
    _,played=j.native_state(space,party)
    if not any(NPC_LINE in e.get('text','') and e['type']=='npc' for e in played['history']):
        live_diagnostic(j,party,played)
    assert any(NPC_LINE in e.get('text','') and e['type']=='npc' for e in played['history'])
    before=finance.spend(party=party)
    # Save and restore with the actual browser controls.
    j.click_request(a,'#beta-save-game',pb+'/save',read_body=False)
    status=a.locator('#beta-save-status');expect(status).to_contain_text('Sauvegarde conservée.')
    save_id=status.get_attribute('data-save-id')
    assert save_id
    j.party_page(a,space,party)
    new=j.click_request(a,'[data-restore="'+save_id+'"]',pb+'/restore')['native']
    assert new!=sid
    _,restored=j.native_state(space,party)
    assert restored['history']==played['history']
    assert restored['worldPrep']['worldContentFingerprint']==seal
    assert j.live(a,space,party)==new and j.live(b,space,party)==new
    j.request(a,'GET',pb+'/engine/api/play/sessions/'+sid+'/view',status=409)
    assert finance.spend(party=party)==before
    j.contribution(a,pb,'Bonjour. Est-il possible de reprendre la visite du registre ?')
    _,resumed=j.native_state(space,party)
    if not any(GM_RESUME in e.get('text','') for e in resumed['history']):
        live_diagnostic(j,party,resumed)
    assert any(GM_RESUME in e.get('text','') for e in resumed['history'])
    assert resumed['worldPrep']['worldContentFingerprint']==seal
    # Match the independent sender's receipts to the actual durable transport.
    log=Path(j.os.environ['TALEVYR_BETA_ROOT'])/'lot86-supplier.jsonl'
    sent=[json.loads(line) for line in log.read_text().splitlines()]
    rows=finance.spend(party=workshop)['rows']+finance.spend(party=party)['rows']
    assert len(rows)==len(sent)
    assert all(r['simulation'] and r['status']=='completed' and r['application']=='eligible'
               and r['input_tokens']>0 and r['output_tokens']>0 and r['reservation'] is None for r in rows)
    phases=[r['phase'] for r in sent]
    for phase in ('world_foundry','creative_critique','scenario_plan','npc_and_cast','opening_frame'):
        assert phases.count(phase)==1,(phase,phases)
    assert phases.count('gm_presenter')>=2 and phases.count('npc_director')>=1
    assert {r['seal'] for r in sent if r['seal']}=={seal}
    assert phases.count('validation')==2
    assert all(r['simulation'] and 0 < r['wireBytes'] <= 64000 for r in sent)
    j.request(a,'DELETE','/api/beta/finance/grants/'+wg)
    j.request(a,'DELETE','/api/beta/finance/grants/'+pg)
    j.check('rich_restored_transport_ledger',fingerprint=seal,supplierCalls=len(sent),
            settledSyntheticAttempts=len(rows),phases=phases,realProviderCalls=0,grantsRevoked=True,
            maxWireBytes=max(r['wireBytes'] for r in sent))
    assert not j.errors,j.errors[:5]
    j.check('rich_browser_complete',desktop=1280,mobile=390)
