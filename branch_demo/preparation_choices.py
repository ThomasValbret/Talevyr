"""Explicit opt-in votes, completed before character editing and generation."""
from collections import Counter
from copy import deepcopy


def active_categories(state):
    phase = state.get('lobby', {}).get('phase')
    enabled = state.get('config', {}).get('setupVoteCategories', [])
    return [c for c, p in [('world', 'world_vote'), ('ruleset', 'rules_vote')] if c in enabled and phase == p]


def finish_vote(state, category):
    from branch_demo import engine as e
    from branch_demo.content import get_pack, build_inline_pack
    from branch_demo.language_policy import localize_catalog
    from branch_demo.launch_round import prepare_opening
    lobby = state['lobby']
    ballots = lobby.get('votes', {}).get(category, {})
    counts = Counter(ballots.values())
    if counts:
        # Stable tie breaking: no reroll when the page is refreshed.
        winner = sorted(counts, key=lambda key: (-counts[key], key))[0]
        pack = get_pack('worlds' if category == 'world' else 'rulesets', winner)
        state['content'][category] = e._pack_snapshot(pack)
        lobby['selected'][category + 'Id'] = winner
    enabled = state['config'].get('setupVoteCategories', [])
    phase = 'rules_vote' if category == 'world' and 'ruleset' in enabled else 'character_build'
    e._set_lobby_phase(state, phase)
    if phase != 'character_build':
        return

    def pack(kind):
        snapshot = state['content'][kind]
        try:
            return get_pack({'world':'worlds','scenario':'scenarios','ruleset':'rulesets','cast':'casts'}[kind], snapshot['id'])
        except KeyError:
            return build_inline_pack(kind, {'id':snapshot['id'], 'title':snapshot['title'], 'game':snapshot.get('gameSnapshot', {})}, fallback_id=snapshot['id'], fallback_title=snapshot['title'])

    world, scenario, rules = pack('world'), pack('scenario'), pack('ruleset')
    cfg = state['config']; language = cfg.get('language', 'fr')
    previous_frame=deepcopy(state.get('campaignFrame') or {})
    intent=cfg.get('launchIntent') or e.normalize_launch_intent(cfg)
    if 'world' in enabled and lobby.get('votes', {}).get('world'):
        intent=e.normalize_launch_intent({'gameTypes': intent.get('gameTypes'), 'scenarioMode': cfg.get('scenarioMode'), 'generationCostPolicy': cfg.get('generationCostPolicy'), 'humanPlayers': cfg.get('humanPlayers'), 'aiPlayers': cfg.get('aiPlayers'), '_explicitFields': []}, pack=world)
        cfg['launchIntent']=deepcopy(intent)
        state.setdefault('meta', {})['launchIntent']=deepcopy(intent)
    if previous_frame:
        from branch_demo.campaign_frame import default_pack
        for name in ('cast','scenario'):
            if previous_frame.get('components',{}).get(name,{}).get('source')=='compatible_default':
                chosen=default_pack('casts' if name=='cast' else 'scenarios',intent['settingGenre'],anchors=[world,rules])
                state['content'][name]=e._pack_snapshot(chosen)
                if name=='scenario':scenario=chosen
    if cfg.get('scenarioMode') == 'generate' and previous_frame.get('components',{}).get('scenario',{}).get('source')!='explicit':
        scenario = e.generate_scenario_from_minimal_intent(intent, world=world, ruleset_id=rules.id, seed=state['seed'], language=language)
        state['content']['scenario'] = e._pack_snapshot(scenario)
        lobby['selected']['scenarioId'] = scenario.id
    new_ids = {'world': world.id, 'ruleset': rules.id, 'scenario': scenario.id,
               'cast': state['content']['cast']['id']}
    inputs_changed = not previous_frame or any(
        previous_frame.get('components', {}).get(name, {}).get('id') != ident
        for name, ident in new_ids.items())
    if inputs_changed:
        catalog = e.char_rules.catalog(world, scenario, cfg)
        localize_catalog(catalog, language)
        actors = state['actors']
        for actor in actors.get('humans', []):
            confirmed_role = (actor.get('mechanicalChoiceConfirmation') or {}).get('roleId')
            if confirmed_role and confirmed_role not in {r['id'] for r in catalog['roles']}:
                raise ValueError('Ce cadre ne conserve pas le métier confirmé : choisissez un cadre compatible avant de poursuivre.')
        blueprint = e.char_rules.party_plan(catalog, len(actors['humans']), len(actors['aiPlayers']), cfg.get('imposedCharacters', False))
        confirmed = {a['id']: a['biography'] for a in actors.get('humans', [])
                     if a.get('mechanicalChoiceConfirmation') or any(
                         row.get('actorId') == a['id'] and row.get('seatId') in lobby.get('bioNotes', {})
                         for row in state.get('tableSync', {}).get('seatClaims', []))}
        state['actors'] = e.char_rules.cast(actors, rules, catalog, blueprint, cfg, state['seed'])
        for actor in state['actors'].get('humans', []):
            if actor['id'] in confirmed:
                actor['biography'] = confirmed[actor['id']]
        state['characterCatalog'], state['partyBlueprint'] = catalog, blueprint
        state['ruleSystem'] = e.rule_system_contract(rules.id, rules.game)
        prepared = e._prepare_scenario_state(world_pack=world, scenario_pack=scenario, seed=state['seed'])
        state['preparedScenario'] = e.integrate_party_into_prepared_scenario(prepared, state['actors'])
        if not previous_frame or previous_frame['components']['world']['id'] != world.id:
            state['scene'].update(location=(world.game.get('startingLocations') or [world.title])[0], progress=0, threat=0)
        state['openingSceneFrame'] = {}
        prepare_opening(state['scene'], state['preparedScenario'], cfg.get('openingStyle', 'standard'), language, state['seed'])
        e.char_service.refresh_party_contract(state)
    if previous_frame:
        from branch_demo.campaign_frame import accepted, invalidate_changed
        state['campaignFrame'] = accepted(cfg, intent, world, rules, pack('cast'), scenario, state['scene'], state['actors'])
        for name, row in previous_frame.get('components', {}).items():
            if row['id'] == state['campaignFrame']['components'][name]['id']:
                state['campaignFrame']['components'][name]['source'] = row['source']
        state['campaignFrame']['modeSource'] = previous_frame.get('modeSource', 'explicit')
        state['campaignFrame']['components'][category]['source'] = 'player_vote'
        invalidate_changed(state)
    else:
        # A legacy draft has no dependency receipts; preserve its historical vote contract.
        state['asyncPreparation'] = e._initial_async_preparation_state(staged_launch=True, speed=cfg.get('asyncPreparationSpeed', 'visible'))
    state.pop('runtimeTurnState', None)
    lobby['ready'] = {}
    e._refresh_runtime_systems(state)


def maybe_finish_vote(state):
    categories = active_categories(state)
    if not categories:
        return False
    category = categories[0]
    claims = state.get('tableSync', {}).get('seatClaims', [])
    seats = {c['seatId'] for c in claims if c.get('seatId')}
    expected = int(state.get('config', {}).get('humanPlayers') or 0)
    ballots = state['lobby'].get('votes', {}).get(category, {})
    if len(seats) < expected or not seats or not seats.issubset(ballots):
        return False
    finish_vote(state, category)
    return True
