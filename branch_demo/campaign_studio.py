from __future__ import annotations

import random
import re
from typing import Any

from branch_demo.content import PackRecord, build_inline_pack

SAFE_RE = re.compile(r'[^a-z0-9_\-]+')

CAMPAIGN_OPTIONS = {
    'skeletonType': ['investigation', 'heist', 'frontier_expedition', 'occult_descent', 'warband', 'survival', 'court_intrigue'],
    'revelationPace': ['slow', 'steady', 'sharp'],
    'difficulty': ['forgiving', 'standard', 'realistic'],
    'partyBond': ['shared_contract', 'fragile_alliance', 'family', 'cell', 'crew'],
    'mysteryOpacity': ['public_hook_hidden_truth', 'fog_of_war', 'mostly_open'],
    'prepDepth': ['light', 'table_ready', 'deep'],
    'twistBudget': ['low', 'medium', 'high'],
    'complexityLevel': ['minimal', 'basic', 'medium', 'major', 'extended'],
    'characterAuthorshipMode': ['player_authored_only', 'ai_assisted_partial', 'ai_assisted_background_only', 'ai_full_biography', 'hybrid_prompted'],
    'characterProvisionMode': ['player_selected', 'pregenerated_optional', 'pregenerated_imposed', 'gm_curated'],
    'partyKnowledgeMode': ['auto', 'strangers', 'thin_acquaintance', 'linked_histories', 'shared_history', 'imposed_ties'],
    'secretObjectiveMode': ['none', 'optional_private', 'curated_private', 'mixed'],
    'parameterAuthorityMode': ['random', 'player_vote', 'manager_choice', 'hybrid'],
    'tableStyleMode': ['auto', 'heroic_adventure', 'mystery_pressure', 'mythic_horror', 'intrigue_web', 'survival_pressure', 'mission_ensemble'],
    'secretRevealMode': ['none', 'staged', 'player_timed', 'gm_curated'],
    'privateBriefingMode': ['none', 'light', 'standard', 'dense'],
    'relationshipDramaMode': ['none', 'light', 'standard', 'loaded'],
    'simpleCharacterProfile': ['custom', 'cooperative_open', 'loaded_histories', 'intrigue_secrets', 'paranoia_pressure', 'last_one_standing'],
    'personalHistoryMode': ['disabled', 'optional', 'enabled'],
    'personalHistoryIntensity': ['light', 'standard', 'deep'],
    'adversityMode': ['disabled', 'optional', 'always'],
    'adversityIntensity': ['light', 'standard', 'heavy', 'extreme'],
    'adversityScope': ['isolated', 'crossed', 'factional', 'last_one_standing'],
    'playerBiographySubmissionMode': ['disabled', 'notes_only', 'partial_background', 'full_biography'],
}

CAMPAIGN_COMPLEXITY_BLUEPRINTS: dict[str, dict[str, int | str]] = {
    'minimal': {'beats': 3, 'fronts': 2, 'routes': 2, 'templates': 2, 'npcs': 2, 'twists': 1},
    'basic': {'beats': 4, 'fronts': 2, 'routes': 3, 'templates': 3, 'npcs': 3, 'twists': 1},
    'medium': {'beats': 5, 'fronts': 3, 'routes': 4, 'templates': 4, 'npcs': 4, 'twists': 2},
    'major': {'beats': 6, 'fronts': 4, 'routes': 5, 'templates': 5, 'npcs': 5, 'twists': 3},
    'extended': {'beats': 7, 'fronts': 5, 'routes': 6, 'templates': 6, 'npcs': 6, 'twists': 4},
}


def _sid(text: str) -> str:
    cleaned = SAFE_RE.sub('_', str(text or '').lower()).strip('_')
    return cleaned[:64] or 'campaign_frame'


def campaign_options() -> dict[str, Any]:
    return {'options': CAMPAIGN_OPTIONS, 'complexityBlueprints': CAMPAIGN_COMPLEXITY_BLUEPRINTS}


def _complexity_profile(level: str) -> dict[str, Any]:
    return dict(CAMPAIGN_COMPLEXITY_BLUEPRINTS.get(level) or CAMPAIGN_COMPLEXITY_BLUEPRINTS['medium'])


def _world_foundry(world: PackRecord | None) -> dict[str, Any]:
    if not world:
        return {}
    return (world.game or {}).get('worldFoundry') if isinstance((world.game or {}).get('worldFoundry'), dict) else {}


def _narrative_beats(*, skeleton: str, visible_hook: str, hidden_truth: str, fronts: list[dict[str, Any]], stakes: str, revelation: str, twist_budget: str) -> list[dict[str, Any]]:
    front_name = str((fronts[0] or {}).get('name') or 'the pressure front') if fronts else 'the pressure front'
    beat_twist = {'low': 0, 'medium': 1, 'high': 2}.get(twist_budget, 1)
    return [
        {'name': 'Opening pressure', 'purpose': visible_hook, 'twistCap': 0, 'failureRedirect': 'Advance pressure instead of stalling the table.'},
        {'name': 'First contradiction', 'purpose': f"Show that {front_name} benefits from confusion or delay.", 'twistCap': min(1, beat_twist), 'failureRedirect': 'Route failure into witness fallout or debt.'},
        {'name': 'Midpoint turn', 'purpose': f"Reframe the table around stakes={stakes} and the hidden truth.", 'twistCap': beat_twist, 'failureRedirect': 'Reveal cost before revealing certainty.'},
        {'name': 'Pressure convergence', 'purpose': f"Let the fronts converge under a {revelation.replace('_', ' ')} pace.", 'twistCap': beat_twist, 'failureRedirect': 'Trade success for escalation, not for blankness.'},
        {'name': 'Final choice', 'purpose': hidden_truth, 'twistCap': 0, 'failureRedirect': 'Offer an exit with scars rather than a dead end.'},
    ]


def _situation_patterns(*, skeleton: str, visible_hook: str, stakes: str, faction: dict[str, Any], region: dict[str, Any], style_mode: str = '') -> list[dict[str, Any]]:
    """Offer the live AI GM distinct, world-bound situation shapes to adapt."""
    if style_mode == 'intrigue_web':
        skeleton = 'court_intrigue'
    if skeleton == 'investigation' or style_mode == 'mystery_pressure':
        patterns = [
            ('conflicting_witnesses', 'Deux témoins concordent sur le fait mais divergent sur qui a pu agir.', 'crédibilité et protection', 'temps avant que leurs versions soient publiées', 'entretiens séparés; comparaison de traces; protection négociée', 'témoignage exploitable avec une source encore incertaine'),
            ('contested_access', 'Un registre utile existe, mais deux autorités peuvent légalement en contrôler l’accès.', 'preuve contre légitimité', 'risque de faire disparaître ou fuiter le dossier', 'demander un mandat; négocier un accès; chercher une copie latérale', 'accès consenti, dette institutionnelle ou preuve partielle'),
            ('material_chain', 'Une trace matérielle relie le lieu à un trajet, sans identifier encore son auteur.', 'préserver la chaîne de preuve', 'le site est utilisé et la trace peut se dégrader', 'expertise; reconstitution; suivi discret', 'chaîne crédible ou découverte gagnée au prix d’une exposition'),
            ('public_leak', 'Un fragment vrai circule déjà mêlé à une accusation impossible à vérifier.', 'vérité et réputation', 'la rumeur devance la vérification', 'corroborer; corriger publiquement; retrouver la source', 'information rectifiée ou réputation engagée avant certitude'),
            ('beneficiary_bargain', f"Un bénéficiaire propose un accès lié à {stakes}, en échange d’un cadrage qui l’arrange.", 'accès contre indépendance', 'la fenêtre de négociation se referme avec la publication de « {visible_hook[:90]} »', 'négocier; refuser et suivre une autre piste; accepter sans garantir la conclusion', 'accord limité, piste indépendante ou dette clairement assumée'),
        ]
    elif skeleton == 'court_intrigue':
        patterns = [
            ('reciprocal_obligations', 'Deux maisons réclament des promesses incompatibles avant de soutenir la même décision.', 'loyauté et autonomie', 'une séance publique va rendre le refus visible', 'audience privée; médiation; contre-proposition publique', 'accord borné ou rupture assumée'),
            ('gift_with_terms', 'Un avantage réel est offert, mais son coût futur n’est pas encore fixé.', 'faveur contre dépendance', 'le don sera annoncé avant que ses conditions soient clarifiées', 'accepter avec limites; faire préciser; décliner sans humilier', 'dette explicitée, relation préservée ou influence refusée'),
            ('public_private_split', 'La version officielle protège une personne tandis qu’un témoin demande une réparation privée.', 'justice et stabilité', 'la prochaine déclaration officielle peut rendre les deux voies incompatibles', 'négocier une réparation; documenter; rendre le différend public', 'réparation, preuve protégée ou coût politique'),
            ('coalition_price', f"{faction.get('name') or 'Une faction'} offre son soutien si {region.get('name') or 'la région'} accepte une condition contestée.", 'solidarité contre indépendance', 'les alliés attendent une réponse mais aucune action n’est encore irréversible', 'construire une coalition; isoler la condition; chercher un autre garant', 'soutien conditionnel, compromis ou autre alliance'),
            ('misread_signal', 'Un geste de protocole peut être une marque de respect ou une mise à l’épreuve, selon qui en confirme le sens.', 'dignité et interprétation', 'une réponse trop rapide fixera publiquement une lecture contestable', 'demander le sens; répondre par un geste; vérifier discrètement', 'intention clarifiée ou malentendu qui reste réparable'),
        ]
    else:
        patterns = [
            ('resource_bottleneck', 'Une ressource commune devient disponible sous une contrainte nouvelle.', 'répartition et confiance', 'la disponibilité baisse au rythme déjà établi par la fiction', 'réparer; partager; trouver une source de rechange', 'ressource sauvée, dette ou perte répartie'),
            ('route_choice', 'Deux itinéraires restent praticables mais exposent à des risques différents.', 'temps contre sécurité', 'un changement du monde rend l’itinéraire connu moins fiable', 'reconnaître; négocier un passage; s’engager sur une route', 'choix informé et conséquence propre au trajet'),
            ('local_disagreement', 'Des acteurs locaux veulent des issues différentes au même problème concret.', 'besoin immédiat et conséquence à long terme', 'la relation change si personne ne reconnaît le désaccord', 'écouter séparément; proposer un échange; agir sans arbitrer leur conflit', 'accord partiel, relation modifiée ou problème laissé ouvert'),
            ('trace_with_history', 'Un détail du lieu porte une conséquence d’une décision antérieure, sans dicter son interprétation.', 'mémoire et usage présent', 'la trace s’altère ou change de valeur par l’usage', 'examiner; demander à un témoin; réutiliser ou préserver', 'fait confirmé, usage changé ou question ouverte'),
            ('factional_move', f"{faction.get('name') or 'Une faction'} met en œuvre un objectif déjà établi, visible par un effet local.", 'objectif factionnel et autonomie des habitants', 'le mouvement suit son horloge connue, pas une échéance inventée', 'observer; parler à l’acteur concerné; contrer ou laisser faire', 'initiative adverse accomplie; réponse laissée aux joueurs'),
        ]
    return [
        {'id': key, 'conflict': conflict, 'stakes': stake, 'pressure': pressure, 'approaches': approaches, 'possibleResolutionShape': ending}
        for key, conflict, stake, pressure, approaches, ending in patterns
    ]


def _hidden_architecture(*, chosen_faction: dict[str, Any], chosen_region: dict[str, Any], hidden_truth: str, exits: list[str]) -> dict[str, Any]:
    return {
        'publicMask': f"The visible problem is framed as a local crisis inside {chosen_region.get('name') or 'the current district'}.",
        'trueMover': chosen_faction.get('name') or 'Unknown patron',
        'latentCatastrophe': f"If ignored, the pressure in {chosen_region.get('name') or 'the current district'} becomes structural rather than episodic.",
        'misreadVectors': [
            'The first obvious culprit is not the origin point.',
            'A witness may be truthful but incomplete.',
            'A logistical failure may be carrying a political intention.',
        ],
        'exitLogic': exits[:3],
        'truthCore': hidden_truth,
    }


def _scenario_axes(*, skeleton: str, revelation: str, difficulty: str, party_bond: str, mystery_opacity: str, prep_depth: str, twist_budget: str, stakes: str) -> dict[str, Any]:
    return {
        'skeletonType': skeleton,
        'revelationPace': revelation,
        'difficulty': difficulty,
        'partyBond': party_bond,
        'mysteryOpacity': mystery_opacity,
        'prepDepth': prep_depth,
        'twistBudget': twist_budget,
        'stakes': stakes,
        'resolutionStyle': 'costed_choice' if difficulty == 'realistic' else 'heroic_resolution',
        'surpriseDiscipline': 'bounded_twists',
    }


def _campaign_critique_lane(*, scenario_axes: dict[str, Any], fronts: list[dict[str, Any]], beats: list[dict[str, Any]], hidden_architecture: dict[str, Any], routes: list[dict[str, Any]], entry_frames: list[dict[str, Any]], lead_web: list[dict[str, Any]], twist_budget: str, complexity_level: str) -> dict[str, Any]:
    strengths = [
        f"The campaign already holds {len(fronts)} active fronts before live improvisation starts.",
        f"{len(beats)} narrative beats provide paced escalation and recovery anchors.",
        f"{len(lead_web)} early leads give players more than one way to approach the opening.",
        f"Exit logic is explicit through {len(routes)} contingency routes rather than hidden in one rail.",
    ]
    risks = [
        'A hidden truth can feel arbitrary if the reveal ladder moves faster than the players can form working theories.',
        'Too many parallel fronts can blur dramatic focus for light local models.',
        'If every opening lead collapses into the same answer, the table will feel railroaded even if the lore looks rich.',
        'A twist budget that exceeds the table mood can turn suspense into abstraction.',
        'If the opening assumes trust too early, the pleasure of discovering companions can vanish before play starts.',
    ]
    contradiction_risks = [
        f"Resolution style={scenario_axes.get('resolutionStyle')} must still fit the selected difficulty={scenario_axes.get('difficulty')}.",
        'If a beat changes the culprit, motive, and stakes at once, the table may feel gaslit rather than surprised.',
        f"The true mover {hidden_architecture.get('trueMover') or 'behind the curtain'} should stay downstream of earlier clues, not appear from nowhere.",
        f"Entry frames ({len(entry_frames)}) and leads ({len(lead_web)}) should preserve at least one plausible stranger-first opener unless party bond explicitly says otherwise.",
    ]
    rescue_moves = [
        f"When the table stalls, advance {fronts[0].get('name')} instead of introducing a brand new villain." if fronts else 'Advance an existing pressure instead of introducing a brand new villain.',
        f"If a reveal lands flat, jump to beat '{beats[1].get('name')}' through a costed consequence rather than a lore dump." if len(beats) > 1 else 'If a reveal lands flat, route through a consequence rather than a lore dump.',
        'If players break the intended lane, pay them with a route, rumor, witness, or debt — not a dead end.',
    ]
    return {
        'strengths': strengths[:3],
        'risks': risks[:3],
        'contradictionRisks': contradiction_risks[:3],
        'rescueMoves': rescue_moves[:3],
        'confidence': 'high' if complexity_level in {'major', 'extended'} else ('medium' if complexity_level == 'medium' else 'bounded'),
        'twistBudget': twist_budget,
    }


def _campaign_state_vectors(*, fronts: list[dict[str, Any]], reveal_schedule: list[dict[str, Any]], pressure_forecast: list[dict[str, Any]], hidden_architecture: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    if fronts:
        rows.append({'name': 'front_heat', 'state': fronts[0].get('pressure') or 'rising', 'source': fronts[0].get('name') or ''})
    if pressure_forecast:
        rows.append({'name': 'forecast_window', 'state': pressure_forecast[0].get('window') or 'short', 'source': pressure_forecast[0].get('front') or ''})
    if reveal_schedule:
        rows.append({'name': 'reveal_visibility', 'state': reveal_schedule[0].get('visibility') or 'gm', 'source': reveal_schedule[0].get('beat') or ''})
    rows.append({'name': 'true_mover_shadow', 'state': 'hidden', 'source': hidden_architecture.get('trueMover') or ''})
    return rows


def _entry_frames(*, world_foundry: dict[str, Any], skeleton: str, visible_hook: str, party_bond: str, mystery_opacity: str, difficulty: str, count: int) -> list[dict[str, Any]]:
    affordances = [row for row in (world_foundry.get('meetingAffordances') or []) if isinstance(row, dict)]
    classes = {
        'investigation': 'shared_witness',
        'heist': 'contract_queue',
        'frontier_expedition': 'transit_overlap',
        'occult_descent': 'night_contact',
        'warband': 'muster',
        'survival': 'contained_crisis',
        'court_intrigue': 'official_contact',
    }
    target = classes.get(skeleton, 'shared_witness')
    filtered = [row for row in affordances if row.get('kind') == target]
    pool = list(filtered)
    if len(pool) < max(2, count):
        for row in affordances:
            if row not in pool:
                pool.append(row)
            if len(pool) >= max(2, count):
                break
    if not pool:
        pool = affordances
    if not pool:
        pool = [{'kind': 'shared_witness', 'site': 'neutral hall', 'region': 'neutral district', 'institution': 'local institution', 'playerFacingUse': 'Strangers witness the same rupture from different motives.', 'gmUse': 'Keep the characters separate until the first rupture makes collaboration useful.', 'knowledgeDefault': 'strangers'}]
    rows: list[dict[str, Any]] = []
    stay_reason = {
        'investigation': 'Each actor now needs the truth for different reasons, so walking away becomes costly.',
        'heist': 'A shared breach leaves no one cleanly outside the fallout.',
        'frontier_expedition': 'Distance and attrition reward cooperation before trust fully exists.',
        'occult_descent': 'The first revelation marks everyone present, even if they do not admit it yet.',
        'warband': 'Operational pressure forces cooperation even when personalities clash.',
        'survival': 'Refusing cooperation simply raises the cost of staying alive.',
        'court_intrigue': 'Public politeness hides private leverage; no one can leave without consequence.',
    }.get(skeleton, 'The first rupture ties the group together before trust is established.')
    for idx, affordance in enumerate(pool[:max(2, count)]):
        rows.append({
            'id': f"entry_{idx + 1}",
            'kind': affordance.get('kind') or 'shared_witness',
            'site': affordance.get('site') or 'shared location',
            'region': affordance.get('region') or 'current district',
            'playerFacingFrame': f"{affordance.get('site') or 'A shared place'}: {affordance.get('playerFacingUse') or visible_hook}",
            'gmFrame': f"{affordance.get('gmUse') or ''} Visible hook: {visible_hook}",
            'knowledgeMode': 'known_allies' if party_bond in {'family', 'cell'} else ('partial_history' if party_bond in {'crew', 'shared_contract'} else str(affordance.get('knowledgeDefault') or 'strangers')),
            'stayReason': stay_reason,
            'discoveryPleasure': 'Let first impressions be partial and potentially misleading before motives are revealed.',
            'familiarityDefault': 'low' if mystery_opacity != 'mostly_open' else 'mixed',
            'difficultyPressure': difficulty,
        })
    return rows[:max(2, count)]


def _lead_web(*, visible_hook: str, chosen_region: dict[str, Any], chosen_faction: dict[str, Any], fronts: list[dict[str, Any]], routes: list[dict[str, Any]], scene_templates: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    seeds = [
        ('witness_chain', f"Someone in {chosen_region.get('name') or 'the district'} saw the wrong thing and now wants protection.", 'social'),
        ('site_anomaly', f"The problem leaves a physical trace around {chosen_region.get('landmark') or 'the site'}.", 'physical'),
        ('faction_pressure', f"{chosen_faction.get('name') or 'A local faction'} reacts before the table understands why.", 'political'),
        ('resource_gap', 'Supplies, access, or transit begin failing in a way that points toward motive.', 'logistical'),
        ('rumor_market', 'Conflicting stories spread faster than verified facts.', 'informational'),
        ('secondary_victim', 'A second target appears and changes the urgency of the opening.', 'dramatic'),
    ]
    rows = []
    for idx, (kind, player_view, lane) in enumerate(seeds[:max(3, count)], start=1):
        route = routes[(idx - 1) % len(routes)] if routes else {'name': 'contingency', 'guidance': 'Advance an existing front.'}
        template = scene_templates[(idx - 1) % len(scene_templates)] if scene_templates else {'name': 'Pressure scene'}
        front = fronts[(idx - 1) % len(fronts)] if fronts else {'name': 'Structural pressure', 'drive': 'hold leverage'}
        rows.append({
            'id': f"lead_{idx}",
            'kind': kind,
            'playerView': player_view,
            'surfaceQuestion': visible_hook,
            'hiddenMeaning': f"This lead really expresses {front.get('name')} and should route into {route.get('name')} if followed far enough.",
            'lane': lane,
            'sceneAnchor': template.get('name') or 'Pressure scene',
            'routeHint': route.get('guidance') or '',
            'front': front.get('name') or '',
            'escalationIfIgnored': front.get('escalation') or front.get('drive') or 'pressure rises',
        })
    return rows[:max(3, count)]


def _lane_matrix(*, entry_frames: list[dict[str, Any]], lead_web: list[dict[str, Any]], routes: list[dict[str, Any]], beats: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    rows = []
    for idx, lead in enumerate(lead_web[:max(3, count)], start=1):
        route = routes[(idx - 1) % len(routes)] if routes else {'name': 'Contingency', 'guidance': 'Advance an existing pressure.'}
        beat = beats[min(idx, len(beats) - 1)] if beats else {'name': 'Midpoint turn'}
        entry = entry_frames[(idx - 1) % len(entry_frames)] if entry_frames else {'site': 'shared place'}
        rows.append({
            'lane': f"lane_{idx}",
            'entry': entry.get('site') or 'shared place',
            'lead': lead.get('id') or '',
            'midpointBeat': beat.get('name') or '',
            'route': route.get('name') or '',
            'fallback': route.get('guidance') or '',
            'playerFacingPromise': lead.get('playerView') or '',
        })
    return rows[:max(3, count)]


def _table_style_profile(*, world_foundry: dict[str, Any], skeleton: str, party_bond: str, mystery_opacity: str, explicit_mode: str = '', world_frame: dict[str, Any] | None = None) -> dict[str, Any]:
    world_frame = world_frame if isinstance(world_frame, dict) else (world_foundry.get('frame') if isinstance(world_foundry.get('frame'), dict) else {})
    genre = str(world_frame.get('genre') or '')
    horror_mode = str(world_frame.get('horrorMode') or '')
    tone = str(world_frame.get('tone') or '')
    secrecy = str(world_frame.get('secrecy') or '')
    if explicit_mode and explicit_mode != 'auto':
        mode = explicit_mode
    elif genre == 'mythos_horror' or horror_mode in {'cosmic', 'psychological'} or skeleton == 'occult_descent':
        mode = 'mythic_horror'
    elif skeleton == 'court_intrigue' or secrecy in {'hidden_orders', 'state_secrets'}:
        mode = 'intrigue_web'
    elif skeleton == 'survival' or tone == 'survival':
        mode = 'survival_pressure'
    elif skeleton in {'heist', 'warband', 'frontier_expedition'} or genre in {'transhuman_scifi', 'grim_scifi'}:
        mode = 'mission_ensemble'
    elif skeleton == 'investigation' or mystery_opacity == 'fog_of_war':
        mode = 'mystery_pressure'
    else:
        mode = 'heroic_adventure'

    shared_history = 'shared_history' if party_bond in {'family', 'cell'} else 'linked_histories'
    profiles: dict[str, dict[str, Any]] = {
        'heroic_adventure': {
            'mode': 'heroic_adventure',
            'styleStatement': 'Adventure-first play where public goals and player authorship usually matter more than private asymmetry.',
            'recommendedProvisionMode': 'player_selected',
            'recommendedAuthorshipMode': 'player_authored_only',
            'recommendedKnowledgeMode': 'thin_acquaintance' if party_bond not in {'family', 'cell'} else 'shared_history',
            'recommendedSecretObjectiveMode': 'optional_private',
            'recommendedSecretRevealMode': 'player_timed',
            'recommendedPrivateBriefingMode': 'light',
            'recommendedRelationshipDramaMode': 'light',
            'sheetImpositionFit': 'low',
            'asymmetryLoad': 'light',
            'secretUse': 'Use secrets as spice, side quests, or oath pressure rather than as the default engine of group play.',
            'briefingUse': 'Keep private briefings short and actionable so players still own most of the roleplay build.',
            'relationshipUse': 'Let party bonds grow through quests and hard choices more than through hidden dossiers.',
            'playerAgencyNote': 'Strong fit when players want to create their own heroes, choose stats freely, and discover chemistry during play.',
            'overrideRule': 'Recommendations only: the GM or the table may still enable denser secrecy or imposed sheets deliberately.',
        },
        'mystery_pressure': {
            'mode': 'mystery_pressure',
            'styleStatement': 'Investigation-led play where clues, partial knowledge, and limited private pressure support the main inquiry.',
            'recommendedProvisionMode': 'pregenerated_optional',
            'recommendedAuthorshipMode': 'ai_assisted_partial',
            'recommendedKnowledgeMode': 'thin_acquaintance',
            'recommendedSecretObjectiveMode': 'optional_private',
            'recommendedSecretRevealMode': 'staged',
            'recommendedPrivateBriefingMode': 'standard',
            'recommendedRelationshipDramaMode': 'standard',
            'sheetImpositionFit': 'medium',
            'asymmetryLoad': 'medium',
            'secretUse': 'Private information should sharpen suspicion and deduction without eclipsing clue play.',
            'briefingUse': 'Give each player one angle, one concern, and one way to recognize that the case touches them personally.',
            'relationshipUse': 'Relations should produce witness-trust tension, not immediate party collapse.',
            'playerAgencyNote': 'Good middle ground when players choose broad character concepts but want scenario bite quickly.',
            'overrideRule': 'Dense briefings and imposed sheets remain possible, but are not assumed.',
        },
        'mythic_horror': {
            'mode': 'mythic_horror',
            'styleStatement': 'Asymmetrical horror play where witness burden, contamination, secrecy, and doomed intimacy can matter more than tactical openness.',
            'recommendedProvisionMode': 'pregenerated_optional',
            'recommendedAuthorshipMode': 'ai_assisted_background_only',
            'recommendedKnowledgeMode': 'linked_histories' if party_bond not in {'family', 'cell'} else 'shared_history',
            'recommendedSecretObjectiveMode': 'curated_private',
            'recommendedSecretRevealMode': 'staged',
            'recommendedPrivateBriefingMode': 'dense',
            'recommendedRelationshipDramaMode': 'loaded',
            'sheetImpositionFit': 'high',
            'asymmetryLoad': 'high',
            'secretUse': 'Secrets are a major dramatic engine; private truths should emerge through fear, contradiction, and compromised trust.',
            'briefingUse': 'Dense private handouts are especially appropriate when the scenario depends on witness trauma, occult contamination, or hidden debts.',
            'relationshipUse': 'Relationships should carry guilt, prior knowledge, and fear of speaking too clearly too soon.',
            'playerAgencyNote': 'Still a choice: the table may reject imposed sheets and keep only partial asymmetry.',
            'overrideRule': 'Do not mistake this profile for a rule that every horror table must use dense secrets.',
        },
        'intrigue_web': {
            'mode': 'intrigue_web',
            'styleStatement': 'Factional and courtly play where reputation, leverage, and hidden loyalties sustain long-term interpersonal pressure.',
            'recommendedProvisionMode': 'pregenerated_optional',
            'recommendedAuthorshipMode': 'ai_assisted_background_only',
            'recommendedKnowledgeMode': shared_history,
            'recommendedSecretObjectiveMode': 'curated_private',
            'recommendedSecretRevealMode': 'gm_curated',
            'recommendedPrivateBriefingMode': 'dense',
            'recommendedRelationshipDramaMode': 'loaded',
            'sheetImpositionFit': 'high',
            'asymmetryLoad': 'high',
            'secretUse': 'Hidden agendas should create leverage webs, not random betrayal for its own sake.',
            'briefingUse': 'Private briefings should state obligations, leverage, and public masks with precision.',
            'relationshipUse': 'Relationships are long-arc engines here: alliances bend, cool, fracture, and recombine over status pressure.',
            'playerAgencyNote': 'Excellent fit for pre-tied casts and curated secrets, but still compatible with player-authored nobles or agents.',
            'overrideRule': 'If the table wants open politics instead of hidden agendas, dial the secrecy down manually.',
        },
        'survival_pressure': {
            'mode': 'survival_pressure',
            'styleStatement': 'Endurance-first play where logistics, attrition, and hard necessity keep the group together more than elaborate hidden biographies.',
            'recommendedProvisionMode': 'player_selected',
            'recommendedAuthorshipMode': 'ai_assisted_partial',
            'recommendedKnowledgeMode': 'thin_acquaintance',
            'recommendedSecretObjectiveMode': 'optional_private',
            'recommendedSecretRevealMode': 'none',
            'recommendedPrivateBriefingMode': 'light',
            'recommendedRelationshipDramaMode': 'standard',
            'sheetImpositionFit': 'low',
            'asymmetryLoad': 'light',
            'secretUse': 'Do not overload survival play with too many hidden agendas unless mistrust itself is the scenario.',
            'briefingUse': 'Briefings should emphasize immediate pressure, scarce resources, and one private limit or duty.',
            'relationshipUse': 'Relationships should test endurance, sacrifice, and distribution of risk more than layered deception.',
            'playerAgencyNote': 'Strong fit when players want to improvise who their survivors become under stress.',
            'overrideRule': 'Private agendas may exist, but attrition remains the primary engine.',
        },
        'mission_ensemble': {
            'mode': 'mission_ensemble',
            'styleStatement': 'Crew, squad, or expedition play where competence roles and mission pressure structure the group more than occult asymmetry.',
            'recommendedProvisionMode': 'player_selected',
            'recommendedAuthorshipMode': 'ai_assisted_partial',
            'recommendedKnowledgeMode': 'linked_histories' if party_bond in {'crew', 'shared_contract', 'cell'} else 'thin_acquaintance',
            'recommendedSecretObjectiveMode': 'optional_private',
            'recommendedSecretRevealMode': 'player_timed',
            'recommendedPrivateBriefingMode': 'light',
            'recommendedRelationshipDramaMode': 'standard',
            'sheetImpositionFit': 'medium',
            'asymmetryLoad': 'medium',
            'secretUse': 'Private motives can exist, but the shared mission should remain the main spine.',
            'briefingUse': 'Use short role briefs, operational constraints, and one fault line rather than dense hidden dossiers.',
            'relationshipUse': 'Let procedure, chain of command, and mission failure shape ties across time.',
            'playerAgencyNote': 'Useful for expeditionary fantasy crews, military SF teams, or heist ensembles that still want some personal pressure.',
            'overrideRule': 'If the table wants an intrigue-heavy crew, override the defaults and raise asymmetry deliberately.',
        },
    }
    profile = dict(profiles.get(mode) or profiles['heroic_adventure'])
    profile['genre'] = genre
    profile['horrorMode'] = horror_mode
    profile['partyBond'] = party_bond
    profile['mysteryOpacity'] = mystery_opacity
    profile['defaultsAreRecommendations'] = True
    return profile


def _player_discovery_model(*, entry_frames: list[dict[str, Any]], party_bond: str, mystery_opacity: str) -> dict[str, Any]:
    default_mode = 'shared_history' if party_bond in {'family', 'cell'} else ('thin_acquaintance' if party_bond in {'crew', 'shared_contract'} else 'strangers_first')
    return {
        'defaultMode': default_mode,
        'privacyRule': 'Players know their own motive fully, reveal biography voluntarily, and learn others through play unless explicit links say otherwise.',
        'tableDiscoveryRule': 'The table should discover companions through action, pressure, and conversation rather than preload every tie in the opener.',
        'opacityFit': mystery_opacity,
        'entryKnowledgeModes': [str(row.get('knowledgeMode') or 'strangers') for row in entry_frames[:4]],
    }


def _simple_character_profiles(style_mode: str) -> dict[str, dict[str, Any]]:
    return {
        'custom': {},
        'cooperative_open': {
            'characterProvisionMode': 'player_selected',
            'characterAuthorshipMode': 'player_authored_only',
            'partyKnowledgeMode': 'thin_acquaintance',
            'secretObjectiveMode': 'none',
            'secretRevealMode': 'none',
            'privateBriefingMode': 'light',
            'relationshipDramaMode': 'light',
            'personalHistoryMode': 'optional',
            'personalHistoryIntensity': 'light',
            'adversityMode': 'disabled',
            'adversityIntensity': 'light',
            'adversityScope': 'isolated',
            'playerBiographySubmissionMode': 'full_biography',
        },
        'loaded_histories': {
            'characterProvisionMode': 'pregenerated_optional',
            'characterAuthorshipMode': 'ai_assisted_background_only',
            'partyKnowledgeMode': 'linked_histories',
            'secretObjectiveMode': 'optional_private',
            'secretRevealMode': 'staged',
            'privateBriefingMode': 'standard',
            'relationshipDramaMode': 'standard',
            'personalHistoryMode': 'enabled',
            'personalHistoryIntensity': 'standard',
            'adversityMode': 'optional',
            'adversityIntensity': 'light',
            'adversityScope': 'crossed',
            'playerBiographySubmissionMode': 'partial_background',
        },
        'intrigue_secrets': {
            'characterProvisionMode': 'pregenerated_optional',
            'characterAuthorshipMode': 'ai_assisted_partial',
            'partyKnowledgeMode': 'linked_histories',
            'secretObjectiveMode': 'curated_private',
            'secretRevealMode': 'staged',
            'privateBriefingMode': 'dense',
            'relationshipDramaMode': 'loaded',
            'personalHistoryMode': 'enabled',
            'personalHistoryIntensity': 'standard',
            'adversityMode': 'always',
            'adversityIntensity': 'standard',
            'adversityScope': 'crossed',
            'playerBiographySubmissionMode': 'partial_background',
        },
        'paranoia_pressure': {
            'characterProvisionMode': 'pregenerated_imposed',
            'characterAuthorshipMode': 'ai_full_biography',
            'partyKnowledgeMode': 'imposed_ties',
            'secretObjectiveMode': 'curated_private',
            'secretRevealMode': 'gm_curated',
            'privateBriefingMode': 'dense',
            'relationshipDramaMode': 'loaded',
            'personalHistoryMode': 'enabled',
            'personalHistoryIntensity': 'deep',
            'adversityMode': 'always',
            'adversityIntensity': 'heavy',
            'adversityScope': 'factional',
            'playerBiographySubmissionMode': 'notes_only',
        },
        'last_one_standing': {
            'characterProvisionMode': 'pregenerated_imposed',
            'characterAuthorshipMode': 'ai_full_biography',
            'partyKnowledgeMode': 'imposed_ties',
            'secretObjectiveMode': 'curated_private',
            'secretRevealMode': 'gm_curated',
            'privateBriefingMode': 'dense',
            'relationshipDramaMode': 'loaded',
            'personalHistoryMode': 'enabled',
            'personalHistoryIntensity': 'deep',
            'adversityMode': 'always',
            'adversityIntensity': 'extreme',
            'adversityScope': 'last_one_standing',
            'playerBiographySubmissionMode': 'notes_only',
        },
    }


def _default_simple_character_profile(style_mode: str) -> str:
    return {
        'heroic_adventure': 'cooperative_open',
        'mystery_pressure': 'loaded_histories',
        'mythic_horror': 'loaded_histories',
        'intrigue_web': 'intrigue_secrets',
        'survival_pressure': 'paranoia_pressure',
        'mission_ensemble': 'loaded_histories',
    }.get(style_mode, 'cooperative_open')


def _biography_submission_policy(*, authorship_mode: str, provision_mode: str, personal_history_mode: str, submission_mode: str) -> dict[str, Any]:
    resolved = submission_mode or 'full_biography'
    if personal_history_mode == 'disabled':
        resolved = 'disabled'
    elif provision_mode in {'pregenerated_imposed', 'gm_curated'} and authorship_mode in {'ai_full_biography', 'ai_assisted_background_only'}:
        resolved = submission_mode or 'notes_only'
    elif authorship_mode in {'hybrid_prompted', 'ai_assisted_partial', 'ai_assisted_background_only'}:
        resolved = submission_mode or 'partial_background'
    elif authorship_mode == 'player_authored_only':
        resolved = submission_mode or 'full_biography'
    limits = {
        'disabled': {'maxChars': 0, 'allowed': False, 'guidance': 'Player-written biography text is disabled for this setup.'},
        'notes_only': {'maxChars': 280, 'allowed': True, 'guidance': 'Players may add short notes, corrections, or emphasis without replacing the prepared history.'},
        'partial_background': {'maxChars': 1200, 'allowed': True, 'guidance': 'Players may write selected background components that fit the validated frame.'},
        'full_biography': {'maxChars': 4000, 'allowed': True, 'guidance': 'Players may write or replace a full biography within the validated campaign frame.'},
    }
    meta = dict(limits.get(resolved) or limits['full_biography'])
    meta.update({
        'mode': resolved,
        'validatedBeforeWrite': True,
        'required': resolved == 'full_biography' and authorship_mode == 'player_authored_only',
    })
    return meta


def _personal_history_model(*, style_mode: str, personal_history_mode: str, personal_history_intensity: str, biography_submission_policy: dict[str, Any]) -> dict[str, Any]:
    intensity = personal_history_intensity or ('light' if personal_history_mode == 'optional' else 'standard')
    return {
        'mode': personal_history_mode,
        'intensity': intensity,
        'styleMode': style_mode,
        'enabled': personal_history_mode != 'disabled',
        'principle': {
            'disabled': 'Personal backstory is intentionally left open so the scenario bites mainly through present pressure, role, and play at the table.',
            'optional': 'Personal history exists as support material, but the table can keep it light and mostly discover characters through present action.',
            'enabled': 'Personal history is part of the playable structure and should visibly connect the PC to world pressure, obligations, and discovery.',
        }.get(personal_history_mode, 'Personal history is available as a structured play aid.'),
        'intensityMeaning': {
            'light': 'Use one or two past anchors, not a full dossier.',
            'standard': 'Use several linked anchors: origin, tie, wound, debt, and motive.',
            'deep': 'Use dense backstory with formative events, layered motives, and stronger scenario bite.',
        }.get(intensity, 'Use several linked anchors.'),
        'submissionPolicy': dict(biography_submission_policy),
    }


def _party_adversity_model(*, style_mode: str, adversity_mode: str, adversity_intensity: str, adversity_scope: str) -> dict[str, Any]:
    enabled = adversity_mode != 'disabled'
    scope = adversity_scope or ('isolated' if adversity_mode == 'disabled' else 'crossed')
    intensity = adversity_intensity or ('light' if adversity_mode in {'disabled', 'optional'} else 'standard')
    principles = {
        'disabled': 'The party may disagree, but the generator does not actively seed inter-player adversity as a structural layer.',
        'optional': 'Conflicts of interest may exist, but cooperation remains the dominant expectation.',
        'always': 'The generator should assume meaningful inter-player friction or incompatible agendas are part of play.',
    }
    examples = {
        'isolated': ['small conflicts of interest', 'mild status friction'],
        'crossed': ['crossed obligations', 'misaligned loyalties', 'competing priorities'],
        'factional': ['secretly opposed sponsors', 'mutually harmful disclosure'],
        'last_one_standing': ['murder-party logic', 'endgame elimination pressure'],
    }
    return {
        'mode': adversity_mode,
        'enabled': enabled,
        'intensity': intensity,
        'scope': scope,
        'styleMode': style_mode,
        'principle': principles.get(adversity_mode, 'Inter-player adversity is configurable.'),
        'scopeMeaning': {
            'isolated': 'Small, local, and usually survivable tensions.',
            'crossed': 'Recurring conflicts of interest that can cut across several relationships.',
            'factional': 'Separate agendas or patrons can split the party under pressure.',
            'last_one_standing': 'The structure explicitly supports betrayal or endgame survival against other PCs.',
        }.get(scope, 'Configurable friction scope.'),
        'intensityMeaning': {
            'light': 'Mostly roleplay friction and asymmetric priorities.',
            'standard': 'Persistent but playable conflicts of interest.',
            'heavy': 'Strong rivalry, betrayal risk, or repeated sacrifice choices.',
            'extreme': 'The scenario can support lethal or terminal PC-vs-PC outcomes.',
        }.get(intensity, 'Persistent but playable conflicts of interest.'),
        'examples': list(examples.get(scope) or [])[:2],
    }


def _player_character_frame(*, skeleton: str, party_bond: str, mystery_opacity: str, difficulty: str, world_foundry: dict[str, Any], parameter_authority_mode: str, character_authorship_mode: str, character_provision_mode: str, party_knowledge_mode: str, secret_objective_mode: str, secret_reveal_mode: str, private_briefing_mode: str, relationship_drama_mode: str, simple_character_profile: str, personal_history_mode: str, personal_history_intensity: str, adversity_mode: str, adversity_intensity: str, adversity_scope: str, player_biography_submission_mode: str, table_style_profile: dict[str, Any]) -> dict[str, Any]:
    world_frame = world_foundry.get('frame') if isinstance(world_foundry.get('frame'), dict) else {}
    horror_mode = str(world_frame.get('horrorMode') or '')
    style_mode = str(table_style_profile.get('mode') or 'heroic_adventure')
    simple_profiles = _simple_character_profiles(style_mode)
    default_profile = simple_character_profile or _default_simple_character_profile(style_mode)
    profile_presets = dict(simple_profiles.get(default_profile) or {})
    recommended_provision = character_provision_mode or str(profile_presets.get('characterProvisionMode') or table_style_profile.get('recommendedProvisionMode') or ('pregenerated_optional' if skeleton in {'occult_descent', 'investigation'} or horror_mode in {'cosmic', 'psychological'} else 'player_selected'))
    recommended_authorship = character_authorship_mode or str(profile_presets.get('characterAuthorshipMode') or table_style_profile.get('recommendedAuthorshipMode') or ('ai_assisted_background_only' if recommended_provision in {'pregenerated_optional', 'player_selected'} else 'ai_full_biography'))
    if party_knowledge_mode and party_knowledge_mode != 'auto':
        default_knowledge = party_knowledge_mode
    elif profile_presets.get('partyKnowledgeMode'):
        default_knowledge = str(profile_presets.get('partyKnowledgeMode'))
    elif party_bond in {'family', 'cell'}:
        default_knowledge = 'shared_history'
    elif recommended_provision in {'pregenerated_imposed', 'gm_curated'}:
        default_knowledge = 'imposed_ties'
    elif party_bond in {'crew', 'shared_contract'}:
        default_knowledge = 'linked_histories'
    else:
        default_knowledge = str(table_style_profile.get('recommendedKnowledgeMode') or 'thin_acquaintance')
    default_secret_mode = secret_objective_mode or str(table_style_profile.get('recommendedSecretObjectiveMode') or profile_presets.get('secretObjectiveMode') or ('mixed' if skeleton in {'occult_descent', 'court_intrigue', 'investigation'} else 'optional_private'))
    default_secret_reveal = secret_reveal_mode or str(table_style_profile.get('recommendedSecretRevealMode') or profile_presets.get('secretRevealMode') or ('staged' if default_secret_mode != 'none' else 'none'))
    default_private_briefing = private_briefing_mode or str(table_style_profile.get('recommendedPrivateBriefingMode') or profile_presets.get('privateBriefingMode') or ('dense' if recommended_provision in {'pregenerated_imposed', 'gm_curated'} else 'standard'))
    default_relationship_drama = relationship_drama_mode or str(table_style_profile.get('recommendedRelationshipDramaMode') or profile_presets.get('relationshipDramaMode') or ('loaded' if recommended_provision in {'pregenerated_imposed', 'gm_curated'} else 'standard'))
    default_personal_history_mode = personal_history_mode or str(profile_presets.get('personalHistoryMode') or ('optional' if recommended_provision == 'player_selected' else 'enabled'))
    default_personal_history_intensity = personal_history_intensity or str(profile_presets.get('personalHistoryIntensity') or ('light' if default_personal_history_mode == 'optional' else 'standard'))
    default_adversity_mode = adversity_mode or str(profile_presets.get('adversityMode') or ('optional' if style_mode in {'mystery_pressure', 'mission_ensemble'} else 'disabled'))
    default_adversity_intensity = adversity_intensity or str(profile_presets.get('adversityIntensity') or ('light' if default_adversity_mode in {'disabled', 'optional'} else 'standard'))
    default_adversity_scope = adversity_scope or str(profile_presets.get('adversityScope') or ('isolated' if default_adversity_mode == 'disabled' else 'crossed'))
    biography_submission_policy = _biography_submission_policy(authorship_mode=recommended_authorship, provision_mode=recommended_provision, personal_history_mode=default_personal_history_mode, submission_mode=player_biography_submission_mode or str(profile_presets.get('playerBiographySubmissionMode') or ''))
    personal_history_model = _personal_history_model(style_mode=style_mode, personal_history_mode=default_personal_history_mode, personal_history_intensity=default_personal_history_intensity, biography_submission_policy=biography_submission_policy)
    party_adversity_model = _party_adversity_model(style_mode=style_mode, adversity_mode=default_adversity_mode, adversity_intensity=default_adversity_intensity, adversity_scope=default_adversity_scope)
    parameter_catalog = [
        'simpleCharacterProfile',
        'characterAuthorshipMode',
        'characterProvisionMode',
        'partyKnowledgeMode',
        'secretObjectiveMode',
        'parameterAuthorityMode',
        'tableStyleMode',
        'secretRevealMode',
        'privateBriefingMode',
        'relationshipDramaMode',
        'personalHistoryMode',
        'personalHistoryIntensity',
        'adversityMode',
        'adversityIntensity',
        'adversityScope',
        'playerBiographySubmissionMode',
    ]
    default_vote_categories = ['simpleCharacterProfile', 'characterAuthorshipMode', 'characterProvisionMode', 'partyKnowledgeMode', 'secretObjectiveMode', 'parameterAuthorityMode', 'secretRevealMode', 'privateBriefingMode', 'relationshipDramaMode', 'personalHistoryMode', 'personalHistoryIntensity', 'adversityMode', 'adversityIntensity', 'adversityScope', 'playerBiographySubmissionMode']
    return {
        'supportsImposedSheets': True,
        'supportsPlayerStatsChoice': True,
        'parameterAuthorityMode': parameter_authority_mode or 'manager_choice',
        'tableStyleMode': style_mode,
        'tableStyleProfile': dict(table_style_profile),
        'governanceModes': ['random', 'player_vote', 'manager_choice', 'hybrid'],
        'defaultProvisionMode': recommended_provision,
        'defaultAuthorshipMode': recommended_authorship,
        'defaultKnowledgeMode': default_knowledge,
        'defaultSecretObjectiveMode': default_secret_mode,
        'defaultSecretRevealMode': default_secret_reveal,
        'defaultPrivateBriefingMode': default_private_briefing,
        'defaultRelationshipDramaMode': default_relationship_drama,
        'defaultSimpleCharacterProfile': default_profile,
        'defaultPersonalHistoryMode': default_personal_history_mode,
        'defaultPersonalHistoryIntensity': default_personal_history_intensity,
        'defaultAdversityMode': default_adversity_mode,
        'defaultAdversityIntensity': default_adversity_intensity,
        'defaultAdversityScope': default_adversity_scope,
        'biographySubmissionPolicy': biography_submission_policy,
        'playerBiographySubmissionMode': str(biography_submission_policy.get('mode') or ''),
        'personalHistoryModel': personal_history_model,
        'partyAdversityModel': party_adversity_model,
        'simpleProfiles': simple_profiles,
        'parameterCatalog': parameter_catalog,
        'parameterOptions': {key: list(CAMPAIGN_OPTIONS.get(key) or []) for key in parameter_catalog},
        'defaultVoteCategories': default_vote_categories,
        'supportsPerParameterRandomization': True,
        'supportsGlobalRandomization': True,
        'supportsPrivateBriefings': True,
        'supportsSecretRevelation': True,
        'supportsRelationshipArcs': True,
        'defaultsAreRecommendations': True,
        'recommendedUseCases': [
            'Pregenerated or imposed sheets work well when the scenario needs dense prior entanglement, hidden motives, or immediate pressure.',
            'Player-authored sheets remain valid when the table wants stronger authorship and slower discovery.',
            'Hybrid prompting is the middle road when players choose stats but still want the world and scenario to bite into the backstory.',
        ],
        'relationshipPressure': 'The stronger the pre-existing ties, the easier it is to start fast and to aim roleplay pressure at something already loaded.',
        'briefingDiscipline': 'Private briefings should give roleplay traction and secrets, not replace discovery with a lore dump.',
        'structureWarning': 'Imposed characters should remain a deliberate table choice, not a silent default.',
        'styleStatement': str(table_style_profile.get('styleStatement') or ''),
        'sheetImpositionFit': str(table_style_profile.get('sheetImpositionFit') or ''),
        'playerAgencyNote': str(table_style_profile.get('playerAgencyNote') or ''),
        'overrideRule': str(table_style_profile.get('overrideRule') or ''),
        'opacityFit': mystery_opacity,
        'difficultyFit': difficulty,
    }


def _party_retention_model(*, skeleton: str, visible_hook: str, chosen_region: dict[str, Any], chosen_faction: dict[str, Any], fronts: list[dict[str, Any]], lead_web: list[dict[str, Any]], entry_frames: list[dict[str, Any]], player_character_frame: dict[str, Any], table_style_profile: dict[str, Any]) -> dict[str, Any]:
    front_name = str((fronts[0] or {}).get('name') or 'the main pressure') if fronts else 'the main pressure'
    region_name = str(chosen_region.get('name') or 'the current district')
    faction_name = str(chosen_faction.get('name') or 'the local faction')
    lead = str((lead_web[0] or {}).get('playerView') or visible_hook) if lead_web else visible_hook
    entry_site = str((entry_frames[0] or {}).get('site') or 'the opening site') if entry_frames else 'the opening site'
    style_mode = str(table_style_profile.get('mode') or 'heroic_adventure')
    style_reason = {
        'heroic_adventure': 'The group stays because the quest remains a shared promise and visible duty.',
        'mystery_pressure': 'The group stays because unanswered contradictions keep generating the next useful move.',
        'mythic_horror': 'The group stays because witnessing the wrong thing makes ignorance impossible and retreat costly.',
        'intrigue_web': 'The group stays because networks of obligation and leverage keep pulling them back into the same orbit.',
        'survival_pressure': 'The group stays because leaving the group often means losing the resources or bodies needed to survive.',
        'mission_ensemble': 'The group stays because the mission, chain of reliance, and operational fallout keep them tied together.',
    }.get(style_mode, 'The group stays because pressure keeps finding them together.')
    initial = [
        f"{visible_hook} lands close enough to {entry_site} that ignoring it already costs position, safety, or face.",
        f"{lead} creates an actionable first move instead of a purely decorative mystery.",
    ]
    stay = [
        f"Walking away leaves {front_name} free to define the outcome around {region_name}.",
        f"{faction_name} can retaliate against absence, delay, or public withdrawal.",
    ]
    if player_character_frame.get('defaultProvisionMode') in {'pregenerated_imposed', 'gm_curated', 'pregenerated_optional'}:
        stay.append('Pre-generated ties, shared dossiers, or inherited obligations keep the group in the same dramatic orbit even when trust fractures.')
    if player_character_frame.get('defaultSecretObjectiveMode') != 'none':
        stay.append('Private objectives make departure costly because leaving also abandons one’s hidden agenda to rivals or consequences.')
    return {
        'initialTriggers': initial,
        'stayDrivers': stay,
        'softTies': [
            'practical dependency',
            'shared witness status',
            'reputation risk',
        ],
        'hardConstraints': [
            f"Local consequence follows them through {faction_name}.",
            f"The problem remains geographically anchored to {region_name}, so distance does not fully remove obligation.",
        ],
        'divergenceTolerance': 'The party may split tactically, but the same pressure network keeps drawing them back toward the same front.',
        'walkAwayConsequences': [
            f"{front_name} escalates without them.",
            'Their absence creates debt, suspicion, or collateral damage that later follows them.',
        ],
        'worldBoundStayReason': f"This world makes disengagement expensive because institutions, factions, and routes remember who stayed absent when pressure peaked.",
        'hiddenObjectiveFit': 'Secret personal agendas should complicate loyalty, not replace the common dramatic spine.',
        'styleMode': style_mode,
        'styleAdhesionPrinciple': style_reason,
    }




def _secret_revelation_model(*, skeleton: str, mystery_opacity: str, secret_objective_mode: str, secret_reveal_mode: str, beats: list[dict[str, Any]], entry_frames: list[dict[str, Any]], lead_web: list[dict[str, Any]], table_style_profile: dict[str, Any]) -> dict[str, Any]:
    mode = secret_reveal_mode or ('staged' if secret_objective_mode != 'none' else 'none')
    style_mode = str(table_style_profile.get('mode') or 'heroic_adventure')
    if mode == 'none':
        return {
            'mode': 'none',
            'styleMode': style_mode,
            'principle': 'Secrets may exist, but the campaign does not actively stage their revelation as a dedicated dramatic system.',
            'revealWindows': [],
            'prematureRevealCosts': [],
            'lateRevealRisks': [],
            'gmUse': 'Use only when the table explicitly prefers secrets to remain ambient.',
        }
    early_site = str((entry_frames[0] or {}).get('site') or 'the opening site') if entry_frames else 'the opening site'
    early_lead = str((lead_web[0] or {}).get('playerView') or 'the first actionable clue') if lead_web else 'the first actionable clue'
    windows = []
    for idx, beat in enumerate(beats[:4]):
        windows.append({
            'step': idx + 1,
            'beat': str(beat.get('name') or f'Beat {idx + 1}'),
            'trigger': str(beat.get('purpose') or early_lead),
            'carrier': ['contradiction', 'witness stress', 'private confession', 'material proof'][idx % 4],
            'whatMaySurface': [
                f'A small inconsistency first visible around {early_site}.',
                'A private objective or loyalty split starts to distort decisions.',
                'A trusted version of events becomes harder to maintain.',
                'A secret can now be spoken aloud without feeling arbitrary.',
            ][idx % 4],
        })
    return {
        'mode': mode,
        'styleMode': style_mode,
        'principle': f'Secrets are revealed through staged pressure rather than by a single dump; opacity={mystery_opacity}, skeleton={skeleton}, style={style_mode}.',
        'revealWindows': windows,
        'prematureRevealCosts': [
            'Early revelation may fracture trust before the group has working leverage.',
            'Speaking too soon can expose the wrong person to institutional or supernatural retaliation.',
        ],
        'lateRevealRisks': [
            'Waiting too long can make the secret feel arbitrary instead of earned.',
            'A secret held past the last workable window tends to convert tension into resentment or avoidable collateral damage.',
        ],
        'playerBurden': 'Players should receive enough cues to choose when to disclose, not just be told a final answer.',
        'gmUse': 'Escalate through contradictions, confidences, and pressure, not through omniscient exposition.',
    }


def _relationship_drama_model(*, skeleton: str, party_bond: str, relationship_drama_mode: str, player_character_frame: dict[str, Any], fronts: list[dict[str, Any]], beats: list[dict[str, Any]], table_style_profile: dict[str, Any]) -> dict[str, Any]:
    mode = relationship_drama_mode or ('loaded' if player_character_frame.get('defaultProvisionMode') in {'pregenerated_imposed', 'gm_curated'} else 'standard')
    front_name = str((fronts[0] or {}).get('name') or 'the main front') if fronts else 'the main front'
    phases = [
        {'phase': 'opening_alignment', 'question': 'Why do these people tolerate each other long enough to act?', 'pressure': 'shared necessity'},
        {'phase': 'mid_campaign_strain', 'question': 'Which debt, fear, or loyalty starts to pull them apart?', 'pressure': front_name},
        {'phase': 'crisis_recommitment', 'question': 'What makes them choose each other, the mission, or a costly compromise?', 'pressure': str((beats[-1] or {}).get('name') or 'final choice') if beats else 'final choice'},
    ]
    if mode == 'none':
        phases = phases[:1]
    elif mode == 'light':
        phases = phases[:2]
    style_mode = str(table_style_profile.get('mode') or 'heroic_adventure')
    style_seeds = {
        'heroic_adventure': ['trust forged by quest hardship', 'rival ideals becoming mutual respect', 'oath versus friendship'],
        'mystery_pressure': ['withheld evidence straining trust', 'interpretation conflict under pressure', 'competing witness loyalties'],
        'mythic_horror': ['shared guilt becoming either glue or poison', 'fear of truth poisoning intimacy', 'mutual protection curdling into control'],
        'intrigue_web': ['status bargain becoming dependence', 'protective lie reshaping allegiance', 'old debt returning under public scrutiny'],
        'survival_pressure': ['rationing and triage poisoning bonds', 'sacrifice remembered differently', 'competence versus compassion under attrition'],
        'mission_ensemble': ['procedure versus loyalty', 'command burden splitting allies', 'mission success costing personal trust'],
    }
    return {
        'mode': mode,
        'styleMode': style_mode,
        'baselineTension': f'partyBond={party_bond}; pregenerated pressure={player_character_frame.get("defaultProvisionMode")}; style={style_mode}.',
        'phases': phases,
        'fractureWithoutCollapse': [
            'The party may split on method, but still chase the same pressure network.',
            'A broken friendship should create scenes, not force campaign invalidation by default.',
        ],
        'longArcSeeds': list((style_seeds.get(style_mode) or ['trust tested by secrecy', 'old debt returning under new pressure', 'shared guilt becoming either glue or poison', 'competing duties pulling allies into asymmetry']))[: (4 if mode in {'standard', 'loaded'} else 2)],
        'endgameQuestions': [
            'Who is still willing to tell the truth to the others?',
            'What bond survives once the common external pressure changes shape?',
        ],
    }


def _campaign_documents(*, world_title: str, visible_hook: str, hidden_truth: str, fronts: list[dict[str, Any]], revelation_ladder: list[dict[str, Any]], beats: list[dict[str, Any]], hidden_architecture: dict[str, Any], guardrails: list[str], critique_lane: dict[str, Any], state_vectors: list[dict[str, Any]], reveal_schedule: list[dict[str, Any]], entry_frames: list[dict[str, Any]], lead_web: list[dict[str, Any]], lane_matrix: list[dict[str, Any]], discovery_model: dict[str, Any], player_character_frame: dict[str, Any], party_retention_model: dict[str, Any], secret_revelation_model: dict[str, Any], relationship_drama_model: dict[str, Any], table_style_profile: dict[str, Any], personal_history_model: dict[str, Any], party_adversity_model: dict[str, Any]) -> dict[str, Any]:
    player_brief = "\n".join([
        f"Campaign frame for {world_title}",
        visible_hook,
        f"Front pressure: {', '.join(str((row or {}).get('name') or '') for row in fronts[:2])}",
    ])
    table_brief = "\n".join([
        visible_hook,
        *[f"Beat: {row.get('name')} — {row.get('purpose')}" for row in beats[:3]],
    ])
    gm_dossier = "\n".join([
        f"Hidden truth: {hidden_truth}",
        *[f"Reveal {row.get('step')}: {row.get('text')}" for row in revelation_ladder[:3]],
        f"True mover: {hidden_architecture.get('trueMover')}",
        *[f"Guardrail: {row}" for row in guardrails[:3]],
    ])
    contradiction_sheet = "\n".join([f"Risk: {row}" for row in (critique_lane.get('contradictionRisks') or [])] + [f"Visibility: {row.get('beat')} -> {row.get('visibility')}" for row in reveal_schedule[:2]])
    return {
        'playerBrief': player_brief,
        'tableBrief': table_brief,
        'gmDossier': gm_dossier,
        'tableSituation': "\n".join([f"Vector: {row.get('name')} = {row.get('state')} ({row.get('source')})" for row in state_vectors[:4]]),
        'contradictionSheet': contradiction_sheet,
        'gmRescueSheet': "\n".join([f"Rescue: {row}" for row in (critique_lane.get('rescueMoves') or [])]),
        'playerStartSheet': "\n".join(
            [f"Entry: {row.get('playerFacingFrame')}" for row in entry_frames[:3]]
            + [f"Discovery: {discovery_model.get('tableDiscoveryRule') or ''}"]
            + [f"Character frame: {player_character_frame.get('defaultProvisionMode')} / {player_character_frame.get('defaultAuthorshipMode')}"]
            + [f"Stay pressure: {row}" for row in (party_retention_model.get('stayDrivers') or [])[:2]]
            + [f"Table style: {table_style_profile.get('mode')}"]
            + [f"Private briefing mode: {player_character_frame.get('defaultPrivateBriefingMode')}"]
            + [f"Secret reveal mode: {secret_revelation_model.get('mode')}"]
            + [f"Personal history: {personal_history_model.get('mode')} / {personal_history_model.get('intensity')}"]
            + [f"Adversity: {party_adversity_model.get('mode')} / {party_adversity_model.get('intensity')} / {party_adversity_model.get('scope')}"]
        ),
        'tableEntrySheet': "\n".join([f"Lane: {row.get('playerFacingPromise')}" for row in lane_matrix[:3]]),
        'gmEntrySheet': "\n".join(
            [f"GM entry: {row.get('gmFrame')}" for row in entry_frames[:3]]
            + [f"Lead: {row.get('id')} -> {row.get('hiddenMeaning')}" for row in lead_web[:3]]
            + [f"Character governance: {player_character_frame.get('parameterAuthorityMode')}"]
            + [f"Table style profile: {table_style_profile.get('mode')} — {table_style_profile.get('styleStatement')}"]
            + [f"Retention: {row}" for row in (party_retention_model.get('walkAwayConsequences') or [])[:2]]
            + [f"Secret reveal windows: {len(secret_revelation_model.get('revealWindows') or [])}"]
            + [f"Relationship drama mode: {relationship_drama_model.get('mode')}"]
            + [f"Biography submission: {player_character_frame.get('playerBiographySubmissionMode')}"]
            + [f"Adversity model: {party_adversity_model.get('mode')} / {party_adversity_model.get('scope')}"]
        ),
    }


def _reveal_schedule(*, beats: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    schedule: list[dict[str, Any]] = []
    for idx, beat in enumerate(beats[:max(2, count)]):
        schedule.append({
            'step': idx + 1,
            'beat': beat.get('name'),
            'trigger': beat.get('purpose'),
            'visibility': 'public' if idx < 2 else 'gm',
        })
    return schedule


def _pressure_forecast(*, fronts: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, front in enumerate(fronts[:max(2, count)]):
        rows.append({
            'front': front.get('name'),
            'nextEscalation': front.get('escalation'),
            'window': ['immediate', 'short', 'mid', 'late'][idx % 4],
        })
    return rows

def generate_campaign_frame(payload: dict[str, Any] | None, *, world: PackRecord | None = None) -> dict[str, Any]:
    payload = payload if isinstance(payload, dict) else {}
    seed = int(payload.get('seed') or 1)
    rng = random.Random(seed)
    title = str(payload.get('title') or '').strip() or 'Procedural campaign skeleton'
    skeleton = str(payload.get('skeletonType') or 'investigation')
    revelation = str(payload.get('revelationPace') or 'steady')
    difficulty = str(payload.get('difficulty') or 'standard')
    party_bond = str(payload.get('partyBond') or 'shared_contract')
    mystery_opacity = str(payload.get('mysteryOpacity') or 'public_hook_hidden_truth')
    prep_depth = str(payload.get('prepDepth') or 'table_ready')
    twist_budget = str(payload.get('twistBudget') or 'medium')
    character_authorship_mode = str(payload.get('characterAuthorshipMode') or '')
    character_provision_mode = str(payload.get('characterProvisionMode') or '')
    party_knowledge_mode = str(payload.get('partyKnowledgeMode') or 'auto')
    secret_objective_mode = str(payload.get('secretObjectiveMode') or '')
    parameter_authority_mode = str(payload.get('parameterAuthorityMode') or 'manager_choice')
    table_style_mode = str(payload.get('tableStyleMode') or 'auto')
    secret_reveal_mode = str(payload.get('secretRevealMode') or '')
    private_briefing_mode = str(payload.get('privateBriefingMode') or '')
    relationship_drama_mode = str(payload.get('relationshipDramaMode') or '')
    simple_character_profile = str(payload.get('simpleCharacterProfile') or '')
    personal_history_mode = str(payload.get('personalHistoryMode') or '')
    personal_history_intensity = str(payload.get('personalHistoryIntensity') or '')
    adversity_mode = str(payload.get('adversityMode') or '')
    adversity_intensity = str(payload.get('adversityIntensity') or '')
    adversity_scope = str(payload.get('adversityScope') or '')
    player_biography_submission_mode = str(payload.get('playerBiographySubmissionMode') or '')
    world_title = world.title if world else str(payload.get('worldTitle') or 'Unknown world')
    world_tags = list((world.game or {}).get('sceneTags') or []) if world else []
    world_frame = (world.game or {}).get('frame') if world and isinstance((world.game or {}).get('frame'), dict) else {}
    foundry = _world_foundry(world)
    complexity_level = str(payload.get('complexityLevel') or (((world.game or {}).get('frame') or {}).get('complexityLevel') if world and isinstance((world.game or {}).get('frame'), dict) else '') or 'medium')
    complexity = _complexity_profile(complexity_level)
    factions = list(foundry.get('factions') or [])
    regions = list(foundry.get('regions') or [])
    seeds = list(foundry.get('adventureSeeds') or [])

    if skeleton == 'investigation':
        objective = 'Discover who benefits first, then decide whether the truth can survive daylight.'
        danger = 'Every answer exposes another patron with more leverage.'
        opening = 'A body, breach, or impossible message forces the table together.'
        tags = ['mystery', 'evidence', 'secrets']
        exits = ['Turn the evidence public before it can be buried.', 'Trade the truth to a rival institution.', 'Burn the archive and flee with fragments.']
    elif skeleton == 'heist':
        objective = 'Break into a defended site, take what matters, and escape with the fiction intact.'
        danger = 'The opposition learns and adapts faster than expected.'
        opening = 'The plan is sound until an unwelcome variable arrives early.'
        tags = ['heist', 'pressure', 'timers']
        exits = ['Leave with a partial score before the clock closes.', 'Frame another faction for the breach.', 'Collapse the route and negotiate survival.']
    elif skeleton == 'frontier_expedition':
        objective = 'Reach the site, map what matters, and return with proof or plunder.'
        danger = 'Distance, attrition, and local powers erode the party more than battle alone.'
        opening = 'A route opens briefly, and the table must move before rivals do.'
        tags = ['journey', 'frontier', 'attrition']
        exits = ['Retreat with maps instead of treasure.', 'Trade the site to a faction for safe passage.', 'Seal the route and leave the mystery unresolved.']
    elif skeleton == 'occult_descent':
        objective = 'Follow the ritual chain before the final door opens.'
        danger = 'Knowledge itself alters those who keep looking.'
        opening = 'Someone important has already seen too much.'
        tags = ['occult', 'horror', 'omens']
        exits = ['Break the chain at personal cost.', 'Complete the rite under new terms.', 'Contain the breach and accept ignorance.']
    elif skeleton == 'warband':
        objective = 'Hold ground long enough to turn a local defeat into a survivable position.'
        danger = 'Material losses and morale collapse matter as much as bodies.'
        opening = 'Orders arrive late, incomplete, and probably political.'
        tags = ['war', 'scarcity', 'command']
        exits = ['Withdraw with the core force intact.', 'Offer one objective to save another.', 'Expose the political sabotage and force a command split.']
    elif skeleton == 'survival':
        objective = 'Keep enough people alive long enough to reach a stable refuge.'
        danger = 'Exhaustion and hidden fractures become the real enemy.'
        opening = 'A place once considered safe ceases to be so.'
        tags = ['survival', 'resource_pressure', 'weather']
        exits = ['Abandon a cherished route to save the group.', 'Trade safety for debt to a terrible patron.', 'Fortify and outlast what should not be survivable.']
    else:
        objective = 'Navigate a web of favors, insults, and threats until one faction commits first.'
        danger = 'A public mistake can destroy what a private success built.'
        opening = 'An invitation arrives that cannot safely be ignored.'
        tags = ['court', 'debt', 'mask']
        exits = ['Expose one debt in public and burn the board.', 'Trade one alliance for protection.', 'Take a humiliating truce and survive.']

    seed_hook = rng.choice(seeds) if seeds else None
    chosen_faction = rng.choice(factions) if factions else {'name': 'Unknown patron', 'agenda': 'retain control', 'method': 'opaque leverage', 'weakness': 'overconfidence'}
    chosen_region = rng.choice(regions) if regions else {'name': 'Unknown district', 'pressure': 'scarcity', 'landmark': 'Unknown site'}
    visible_hook = seed_hook.get('hook') if isinstance(seed_hook, dict) else opening
    hidden_truth = seed_hook.get('hiddenTruth') if isinstance(seed_hook, dict) else 'The obvious culprit is downstream of the actual leverage holder.'
    stakes = seed_hook.get('stakes') if isinstance(seed_hook, dict) else rng.choice(['reputation', 'supply', 'territory', 'sanity'])

    fronts = [
        {
            'name': chosen_faction['name'],
            'drive': chosen_faction.get('agenda') or 'retain leverage',
            'pressure': chosen_region.get('pressure') or 'scarcity',
            'escalation': rng.choice(['quiet capture', 'public coercion', 'ritual deadline', 'resource choke']),
        },
        {
            'name': 'Structural pressure',
            'drive': f"Make {difficulty} consequences felt before any final answer is obvious.",
            'pressure': stakes,
            'escalation': rng.choice(['time loss', 'exposure', 'attrition', 'panic']),
        },
        {
            'name': 'Complication front',
            'drive': 'Turn delay into secondary damage or moral compromise.',
            'pressure': rng.choice(['trust', 'supply', 'heat', 'faith']),
            'escalation': rng.choice(['social fracture', 'budget collapse', 'witness loss', 'new obligation']),
        },
        {
            'name': 'Environmental front',
            'drive': 'Make the world itself react before antagonists do.',
            'pressure': chosen_region.get('pressure') or 'exposure',
            'escalation': rng.choice(['transport break', 'weather shift', 'ritual bleed', 'system strain']),
        },
        {
            'name': 'Revelation front',
            'drive': 'Push the hidden truth toward the surface before the table is ready.',
            'pressure': mystery_opacity,
            'escalation': rng.choice(['panic', 'misread clue', 'public leak', 'premature confrontation']),
        },
    ][:max(2, int(complexity['fronts']))]
    revelation_ladder = [
        {'step': 1, 'text': f"Reveal a contradiction inside {chosen_region['name']}."},
        {'step': 2, 'text': f"Show that {chosen_faction['name']} profits from the current confusion."},
        {'step': 3, 'text': f"Expose the hidden truth: {hidden_truth}"},
    ]
    contingency_routes = [
        {'name': 'Hard left turn', 'guidance': 'If players abandon the expected lane, route them through a faction demand or a region pressure instead of inventing unrelated lore.'},
        {'name': 'Failed plan route', 'guidance': 'On a failed plan, preserve momentum by trading success for debt, noise, loss, or escalation rather than dead-stopping the scenario.'},
        {'name': 'No clue route', 'guidance': 'If the table misses the intended clue, move the clue into consequence, witness fallout, or a rival action.'},
    ]
    scene_templates = [
        {'name': 'Pressure scene', 'purpose': 'Force a choice between safety and momentum.'},
        {'name': 'Revelation scene', 'purpose': 'Show a contradiction that reframes the current assumption.'},
        {'name': 'Leverage scene', 'purpose': 'Make a faction, institution, or hidden cost visible.'},
        {'name': 'Consequence scene', 'purpose': 'Show what delay, overreach, or hesitation costs.'},
        {'name': 'Rumor scene', 'purpose': 'Expose half-truths that push the table onto a dangerous interpretation.'},
        {'name': 'Exit scene', 'purpose': 'Offer a scarred but natural way out before total collapse.'},
    ][:max(2, int(complexity['templates']))]
    improv_guardrails = [
        f"Opacity mode: {mystery_opacity.replace('_', ' ')}. Keep the hidden truth stable even when the surface story changes.",
        f"Prep depth: {prep_depth.replace('_', ' ')}. Use the front list and revelation ladder before inventing a wholly new subplot.",
        f"Twist budget: {twist_budget}. Avoid stacking more than one major twist per scene unless the table earned it.",
        'When players go off the expected route, promote an existing faction, region pressure, or seed instead of rebuilding the world from scratch.',
    ]
    opening_variations = [
        opening,
        f"{visible_hook} The pressure points toward {chosen_region['name']}, but the reason is still hidden.",
        f"A problem surfaces inside {chosen_region['landmark']} and quickly exposes {chosen_faction['name']}.",
    ]
    npc_templates = [
        {
            'name': 'Field witness',
            'role': 'witness',
            'need': 'survival',
            'fear': stakes,
            'actorCategoryHint': 'npc_major_support',
            'worldAnchors': [chosen_region.get('name') or '', chosen_region.get('landmark') or ''],
            'intrigueAnchors': [visible_hook, hidden_truth],
            'voiceSeed': {'register': 'shaken', 'density': 'measured', 'frankness': 'partial', 'evasiveness': 'medium', 'pressureResponse': 'frays'},
            'postureSeed': {'attitude': 'shaken', 'pressureState': 'fearful', 'dominantLeverage': 'knowledge', 'stakeLevel': 'high'},
            'investigationSeed': {'clueVector': 'eyewitness shard', 'disclosureMode': 'partial', 'revealCost': 'attention', 'falseLeadRisk': 'medium', 'gmUse': 'The witness should move the inquiry by giving a fragment players can act on immediately.'},
            'groupProfileSeed': {'formation': 'cluster', 'sizeBand': 'small', 'countEstimate': 2, 'cohesion': 'frayed', 'pressureMode': 'panic', 'primaryUse': 'survival', 'gmUse': 'Treat frightened survivors as one fragile node before splitting them into individual voices.'},
            'frontProfileSeed': {'factionName': chosen_faction.get('name') or 'local witnesses', 'frontName': visible_hook, 'pressureVector': 'fragmented testimony drags the scene toward the truth', 'competingFactionName': 'street rumor', 'competingFrontName': hidden_truth, 'competitionMode': 'confused overlap', 'gmUse': 'Let witness pressure embody the front instead of keeping it abstract.'},
            'relationWebSeed': {'propagationMode': 'rumor', 'visibility': 'light', 'publicitySensitivity': 'high', 'statusSpreadBias': 'crowd_weighted'},
            'initiativeHooks': [
                {'kind': 'revelation', 'label': 'Witness buckles', 'trigger': f'Give up a concrete shard of what happened around {hidden_truth}.', 'gmUse': 'Embodied clue release instead of summary exposition.', 'costHint': 'truth attracts attention', 'sceneUse': 'investigation'},
                {'kind': 'request_help', 'label': 'Needs protection first', 'trigger': f'Ask the table to secure them before they speak openly about {stakes}.', 'gmUse': 'Trade information for immediate action.', 'costHint': 'time pressure', 'sceneUse': 'survival'},
            ],
            'tags': ['witness', 'scene_bearing'],
        },
        {
            'name': 'Pressure agent',
            'role': 'pressure agent',
            'need': 'retain leverage',
            'fear': chosen_faction.get('weakness') or 'exposure',
            'actorCategoryHint': 'npc_major_threat',
            'worldAnchors': [chosen_faction.get('name') or '', chosen_region.get('name') or ''],
            'intrigueAnchors': [visible_hook],
            'voiceSeed': {'register': 'brief', 'density': 'brief', 'frankness': 'guarded', 'evasiveness': 'medium', 'pressureResponse': 'hardens'},
            'postureSeed': {'attitude': 'wary', 'pressureState': 'tense', 'dominantLeverage': 'position', 'stakeLevel': 'medium'},
            'groupProfileSeed': {'formation': 'line', 'sizeBand': 'small', 'countEstimate': 4, 'cohesion': 'trained', 'pressureMode': 'containment', 'primaryUse': 'combat', 'gmUse': 'Run gatekeepers as a readable formation before resolving individuals.'},
            'frontProfileSeed': {'factionName': chosen_faction.get('name') or 'watch', 'frontName': visible_hook, 'pressureVector': 'seal access and make the front physically felt', 'competingFactionName': 'local dissent', 'competingFrontName': hidden_truth, 'competitionMode': 'open contest', 'gmUse': 'Make guards the face of the faction before abstract escalation.'},
            'relationWebSeed': {'propagationMode': 'alarm', 'visibility': 'public', 'publicitySensitivity': 'high', 'statusSpreadBias': 'officer_first'},
            'initiativeHooks': [
                {'kind': 'warning', 'label': 'Barrier hardens', 'trigger': f'Warn the table away from the visible route into {chosen_region.get("name") or "the site"}.', 'gmUse': 'Use them to embody obstruction before combat.', 'costHint': 'delay or exposure', 'sceneUse': 'gatekeeping'},
                {'kind': 'threat', 'label': 'Pressure turns personal', 'trigger': f'Make the current pressure around {stakes} land on a named actor.', 'gmUse': 'Escalate the scene through a face, not a floating threat.', 'costHint': 'harm or loss', 'sceneUse': 'combat or coercion'},
            ],
            'tags': ['pressure', 'scene_bearing'],
        },
        {
            'name': 'Compromised ally',
            'role': 'ally',
            'need': 'buy time',
            'fear': 'the hidden truth becoming public',
            'actorCategoryHint': 'npc_major_support',
            'worldAnchors': [chosen_faction.get('name') or '', chosen_region.get('landmark') or ''],
            'intrigueAnchors': [hidden_truth],
            'voiceSeed': {'register': 'steady', 'density': 'measured', 'frankness': 'plain', 'evasiveness': 'low', 'pressureResponse': 'focuses'},
            'postureSeed': {'attitude': 'guarded_helpful', 'pressureState': 'calm', 'dominantLeverage': 'access', 'stakeLevel': 'medium'},
            'frontProfileSeed': {'factionName': chosen_faction.get('name') or 'local ally network', 'frontName': hidden_truth, 'pressureVector': 'support comes bound to a wider pressure line', 'competingFactionName': 'official watch', 'competingFrontName': visible_hook, 'competitionMode': 'covert resistance', 'gmUse': 'Allies should still reveal which front they belong to.'},
            'relationWebSeed': {'propagationMode': 'whisper', 'visibility': 'light', 'publicitySensitivity': 'medium', 'statusSpreadBias': 'trusted_first'},
            'initiativeHooks': [
                {'kind': 'offer', 'label': 'A costly ally route', 'trigger': f'Offer access, shelter, or cover tied to {visible_hook}.', 'gmUse': 'Let support come with a readable future debt.', 'costHint': 'debt or exposure', 'sceneUse': 'route opening'},
                {'kind': 'betrayal', 'label': 'Help arrives bent', 'trigger': 'Reveal that their help is compromised, late, or watched.', 'gmUse': 'Bend trust without voiding it completely.', 'costHint': 'trust fracture', 'sceneUse': 'social pressure'},
            ],
            'tags': ['ally', 'scene_bearing'],
        },
        {
            'name': 'Institutional fixer',
            'role': 'fixer',
            'need': 'contain scandal',
            'fear': 'audit or purge',
            'actorCategoryHint': 'npc_major_threat',
            'worldAnchors': [chosen_faction.get('name') or ''],
            'intrigueAnchors': [hidden_truth, visible_hook],
            'voiceSeed': {'register': 'controlled', 'density': 'layered', 'frankness': 'guarded', 'evasiveness': 'high', 'pressureResponse': 'reprices'},
            'postureSeed': {'attitude': 'measured', 'pressureState': 'tense', 'dominantLeverage': 'scarcity', 'stakeLevel': 'medium'},
            'investigationSeed': {'clueVector': 'paper trail or missing witness route', 'disclosureMode': 'priced', 'revealCost': 'future leverage', 'falseLeadRisk': 'medium', 'gmUse': 'Institutional NPCs should bend the inquiry through access, records, or erasure.'},
            'frontProfileSeed': {'factionName': chosen_faction.get('name') or 'institution', 'frontName': hidden_truth, 'pressureVector': 'erase, price, or redirect the trail before it settles', 'competingFactionName': 'unofficial brokers', 'competingFrontName': visible_hook, 'competitionMode': 'quiet sabotage', 'gmUse': 'Use fixers as the human face of institutional pressure.'},
            'relationWebSeed': {'propagationMode': 'cleanup', 'visibility': 'shadow', 'publicitySensitivity': 'low', 'statusSpreadBias': 'tiered'},
            'initiativeHooks': [
                {'kind': 'trade', 'label': 'Everything has a margin', 'trigger': 'Trade silence, access, or delay for a future obligation.', 'gmUse': 'Keep institutional pressure human-sized and transactional.', 'costHint': 'future leverage', 'sceneUse': 'negotiation'},
                {'kind': 'disappearance', 'label': 'The trail is cleaned', 'trigger': 'Remove a witness, paper trail, or route before the table arrives.', 'gmUse': 'Shift the scene without requiring a new villain.', 'costHint': 'lost time', 'sceneUse': 'investigation'},
            ],
            'tags': ['broker', 'scene_bearing'],
        },
        {
            'name': 'Unstable believer',
            'role': 'devotee',
            'need': 'meaning',
            'fear': 'disillusionment',
            'actorCategoryHint': 'npc_major_support',
            'worldAnchors': [chosen_region.get('name') or ''],
            'intrigueAnchors': [hidden_truth],
            'voiceSeed': {'register': 'fervent', 'density': 'layered', 'frankness': 'partial', 'evasiveness': 'medium', 'pressureResponse': 'escalates'},
            'postureSeed': {'attitude': 'fervent', 'pressureState': 'tense', 'dominantLeverage': 'belief', 'stakeLevel': 'high'},
            'initiativeHooks': [
                {'kind': 'summons', 'label': 'Faith calls the scene forward', 'trigger': f'Carry a warning, omen, or desperate need tied to {hidden_truth}.', 'gmUse': 'Use belief to embody a world movement or omen.', 'costHint': 'new obligation', 'sceneUse': 'world pressure'},
                {'kind': 'revelation', 'label': 'Fevered truth', 'trigger': 'Speak a truth half-right, half-dangerous, that still moves the table.', 'gmUse': 'Give the table a hot clue, not a cold lecture.', 'costHint': 'misreading risk', 'sceneUse': 'investigation'},
            ],
            'tags': ['voice_of_world', 'scene_bearing'],
        },
        {
            'name': 'Resource broker',
            'role': 'broker',
            'need': 'profit',
            'fear': 'being cut out of the route',
            'actorCategoryHint': 'npc_major_support',
            'worldAnchors': [chosen_region.get('name') or '', chosen_faction.get('name') or ''],
            'intrigueAnchors': [visible_hook],
            'voiceSeed': {'register': 'controlled', 'density': 'measured', 'frankness': 'guarded', 'evasiveness': 'high', 'pressureResponse': 'reprices'},
            'postureSeed': {'attitude': 'measured', 'pressureState': 'tense', 'dominantLeverage': 'scarcity', 'stakeLevel': 'medium'},
            'groupProfileSeed': {'formation': 'cell', 'sizeBand': 'small', 'countEstimate': 3, 'cohesion': 'pragmatic', 'pressureMode': 'attrition', 'primaryUse': 'survival', 'gmUse': 'Supply circles can be treated as one survival pressure node before individuating them.'},
            'frontProfileSeed': {'factionName': chosen_faction.get('name') or 'route brokers', 'frontName': visible_hook, 'pressureVector': 'scarcity reroutes the front through supplies and exits', 'competingFactionName': 'hoarders', 'competingFrontName': hidden_truth, 'competitionMode': 'resource war', 'gmUse': 'Let scarcity reveal faction shape.'},
            'relationWebSeed': {'propagationMode': 'market_rumor', 'visibility': 'light', 'publicitySensitivity': 'medium', 'statusSpreadBias': 'merchant_first'},
            'initiativeHooks': [
                {'kind': 'trade', 'label': 'Supply opens at a price', 'trigger': f'Offer scarce help or equipment around {stakes}.', 'gmUse': 'Useful in survival, siege, or logistics scenes.', 'costHint': 'favor or scarcity', 'sceneUse': 'survival'},
                {'kind': 'offer', 'label': 'A route appears', 'trigger': f'Point toward an ugly but usable way through {chosen_region.get("landmark") or "the region"}.', 'gmUse': 'Open the next move through a person, not a disembodied tip.', 'costHint': 'future call-in', 'sceneUse': 'route opening'},
            ],
            'tags': ['broker', 'scene_bearing'],
        },
    ][:max(2, int(complexity['npcs']))]

    acts = [
        {'name': 'Act I', 'purpose': 'Establish the public hook, the first contradiction, and the immediate cost of inaction.'},
        {'name': 'Act II', 'purpose': f'Escalate through {revelation} revelations and split loyalties while fronts sharpen.'},
        {'name': 'Act III', 'purpose': f'Resolve the main front under {difficulty} pressure and leave scars that can seed follow-up play.'},
    ]
    scenario_axes = _scenario_axes(
        skeleton=skeleton,
        revelation=revelation,
        difficulty=difficulty,
        party_bond=party_bond,
        mystery_opacity=mystery_opacity,
        prep_depth=prep_depth,
        twist_budget=twist_budget,
        stakes=stakes,
    )
    narrative_beats = _narrative_beats(
        skeleton=skeleton,
        visible_hook=visible_hook,
        hidden_truth=hidden_truth,
        fronts=fronts,
        stakes=stakes,
        revelation=revelation,
        twist_budget=twist_budget,
    )[:max(3, int(complexity['beats']))]
    hidden_architecture = _hidden_architecture(chosen_faction=chosen_faction, chosen_region=chosen_region, hidden_truth=hidden_truth, exits=exits)
    entry_frames = _entry_frames(world_foundry=foundry, skeleton=skeleton, visible_hook=visible_hook, party_bond=party_bond, mystery_opacity=mystery_opacity, difficulty=difficulty, count=max(2, min(5, int(complexity['routes']))))
    lead_web = _lead_web(visible_hook=visible_hook, chosen_region=chosen_region, chosen_faction=chosen_faction, fronts=fronts, routes=contingency_routes, scene_templates=scene_templates, count=max(3, int(complexity['routes'])))
    player_discovery_model = _player_discovery_model(entry_frames=entry_frames, party_bond=party_bond, mystery_opacity=mystery_opacity)
    table_style_profile = _table_style_profile(world_foundry=foundry, world_frame=world_frame, skeleton=skeleton, party_bond=party_bond, mystery_opacity=mystery_opacity, explicit_mode=table_style_mode)
    situation_patterns = _situation_patterns(
        skeleton=skeleton,
        visible_hook=visible_hook,
        stakes=stakes,
        faction=chosen_faction,
        region=chosen_region,
        style_mode=str(table_style_profile.get('mode') or ''),
    )
    player_character_frame = _player_character_frame(
        skeleton=skeleton,
        party_bond=party_bond,
        mystery_opacity=mystery_opacity,
        difficulty=difficulty,
        world_foundry=foundry,
        parameter_authority_mode=parameter_authority_mode,
        character_authorship_mode=character_authorship_mode,
        character_provision_mode=character_provision_mode,
        party_knowledge_mode=party_knowledge_mode,
        secret_objective_mode=secret_objective_mode,
        secret_reveal_mode=secret_reveal_mode,
        private_briefing_mode=private_briefing_mode,
        relationship_drama_mode=relationship_drama_mode,
        simple_character_profile=simple_character_profile,
        personal_history_mode=personal_history_mode,
        personal_history_intensity=personal_history_intensity,
        adversity_mode=adversity_mode,
        adversity_intensity=adversity_intensity,
        adversity_scope=adversity_scope,
        player_biography_submission_mode=player_biography_submission_mode,
        table_style_profile=table_style_profile,
    )
    secret_revelation_model = _secret_revelation_model(
        skeleton=skeleton,
        mystery_opacity=mystery_opacity,
        secret_objective_mode=secret_objective_mode or player_character_frame.get('defaultSecretObjectiveMode') or 'optional_private',
        secret_reveal_mode=secret_reveal_mode or player_character_frame.get('defaultSecretRevealMode') or 'staged',
        beats=narrative_beats,
        entry_frames=entry_frames,
        lead_web=lead_web,
        table_style_profile=table_style_profile,
    )
    relationship_drama_model = _relationship_drama_model(
        skeleton=skeleton,
        party_bond=party_bond,
        relationship_drama_mode=relationship_drama_mode or player_character_frame.get('defaultRelationshipDramaMode') or 'standard',
        player_character_frame=player_character_frame,
        fronts=fronts,
        beats=narrative_beats,
        table_style_profile=table_style_profile,
    )
    personal_history_model = player_character_frame.get('personalHistoryModel') if isinstance(player_character_frame.get('personalHistoryModel'), dict) else {}
    party_adversity_model = player_character_frame.get('partyAdversityModel') if isinstance(player_character_frame.get('partyAdversityModel'), dict) else {}
    party_retention_model = _party_retention_model(
        skeleton=skeleton,
        visible_hook=visible_hook,
        chosen_region=chosen_region,
        chosen_faction=chosen_faction,
        fronts=fronts,
        lead_web=lead_web,
        entry_frames=entry_frames,
        player_character_frame=player_character_frame,
        table_style_profile=table_style_profile,
    )
    lane_matrix = _lane_matrix(entry_frames=entry_frames, lead_web=lead_web, routes=contingency_routes, beats=narrative_beats, count=max(3, int(complexity['routes'])))
    reveal_schedule = _reveal_schedule(beats=narrative_beats, count=int(complexity['beats']))
    pressure_forecast = _pressure_forecast(fronts=fronts, count=int(complexity['fronts']))
    campaign_critique = _campaign_critique_lane(scenario_axes=scenario_axes, fronts=fronts, beats=narrative_beats, hidden_architecture=hidden_architecture, routes=contingency_routes, entry_frames=entry_frames, lead_web=lead_web, twist_budget=twist_budget, complexity_level=complexity_level)
    campaign_state_vectors = _campaign_state_vectors(fronts=fronts, reveal_schedule=reveal_schedule, pressure_forecast=pressure_forecast, hidden_architecture=hidden_architecture)
    document_bundle = _campaign_documents(
        world_title=world_title,
        visible_hook=visible_hook,
        hidden_truth=hidden_truth,
        fronts=fronts,
        revelation_ladder=revelation_ladder,
        beats=narrative_beats,
        hidden_architecture=hidden_architecture,
        guardrails=improv_guardrails,
        critique_lane=campaign_critique,
        state_vectors=campaign_state_vectors,
        reveal_schedule=reveal_schedule,
        entry_frames=entry_frames,
        lead_web=lead_web,
        lane_matrix=lane_matrix,
        discovery_model=player_discovery_model,
        player_character_frame=player_character_frame,
        party_retention_model=party_retention_model,
        secret_revelation_model=secret_revelation_model,
        relationship_drama_model=relationship_drama_model,
        table_style_profile=table_style_profile,
        personal_history_model=personal_history_model,
        party_adversity_model=party_adversity_model,
    )
    frame = {
        'worldTitle': world_title,
        'skeletonType': skeleton,
        'revelationPace': revelation,
        'difficulty': difficulty,
        'partyBond': party_bond,
        'mysteryOpacity': mystery_opacity,
        'prepDepth': prep_depth,
        'twistBudget': twist_budget,
        'complexityLevel': complexity_level,
        'complexityProfile': complexity,
        'acts': acts,
        'secrets': [
            'One ally is already compromised.',
            'The obvious antagonist is not the original author of the crisis.',
            f'The chosen world frame ({world_title}) hides an institution that profits from this pressure.',
        ],
        'scenarioAxes': scenario_axes,
        'tableStyleProfile': table_style_profile,
        'situationPatterns': situation_patterns,
        'playerCharacterFrame': player_character_frame,
        'partyRetentionModel': party_retention_model,
        'secretRevelationModel': secret_revelation_model,
        'relationshipDramaModel': relationship_drama_model,
        'personalHistoryModel': personal_history_model,
        'partyAdversityModel': party_adversity_model,
    }
    campaign_foundry = {
        'visibleHook': visible_hook,
        'hiddenTruth': hidden_truth,
        'stakes': stakes,
        'fronts': fronts,
        'revelationLadder': revelation_ladder,
        'contingencyRoutes': contingency_routes,
        'sceneTemplates': scene_templates,
        'improvGuardrails': improv_guardrails,
        'openingVariations': opening_variations,
        'escapeRoutes': exits,
        'npcTemplates': npc_templates,
        'revealSchedule': reveal_schedule,
        'pressureForecast': pressure_forecast,
        'worldBinding': {
            'region': chosen_region,
            'faction': chosen_faction,
            'seedHook': seed_hook or {},
        },
        'scenarioAxes': scenario_axes,
        'entryFrames': entry_frames,
        'leadWeb': lead_web,
        'laneMatrix': lane_matrix,
        'playerDiscoveryModel': player_discovery_model,
        'tableStyleProfile': table_style_profile,
        'situationPatterns': situation_patterns,
        'playerCharacterFrame': player_character_frame,
        'partyRetentionModel': party_retention_model,
        'secretRevelationModel': secret_revelation_model,
        'relationshipDramaModel': relationship_drama_model,
        'personalHistoryModel': personal_history_model,
        'partyAdversityModel': party_adversity_model,
        'narrativeBeats': narrative_beats,
        'hiddenArchitecture': hidden_architecture,
        'campaignCritique': campaign_critique,
        'campaignStateVectors': campaign_state_vectors,
        'documentBundle': document_bundle,
        'complexityLevel': complexity_level,
    }
    description = str(payload.get('description') or f'Procedural {skeleton.replace("_", " ")} skeleton for {world_title}.')
    record = build_inline_pack('scenario', {
        'id': str(payload.get('id') or f'user_scenario_{_sid(title)}'),
        'title': title,
        'description': description,
        'game': {
            'objective': objective,
            'danger': danger,
            'opening': opening_variations[0],
            'sceneTags': list(dict.fromkeys(tags + world_tags[:4] + [stakes])),
            'frame': frame,
            'campaignFoundry': campaign_foundry,
            'npcs': [
                {'name': 'Aster Quill', 'role': 'witness', 'temperament': revelation, 'agenda': 'survive the fallout'},
                {'name': 'Marshal Thorn', 'role': 'pressure agent', 'temperament': difficulty, 'agenda': chosen_faction.get('agenda') or 'apply pressure'},
            ],
        },
        'module': {
            'themeHints': tags + world_tags[:3] + [mystery_opacity, prep_depth],
            'compatibilityNotes': f'Generated {skeleton} scaffold keyed to {world_title} with {mystery_opacity} opacity.',
            'runtimeContext': [
                {'key': 'campaign_skeleton', 'value': skeleton},
                {'key': 'party_bond', 'value': party_bond},
                {'key': 'table_style', 'value': table_style_profile.get('mode')},
                {'key': 'hidden_truth', 'value': hidden_truth},
            ],
        },
    }, fallback_id=f'user_scenario_{_sid(title)}', fallback_title=title)
    assert record is not None
    return {
        'record': record.raw,
        'catalogRow': record.catalog_row(),
        'preview': {
            'title': title,
            'complexityLevel': complexity_level,
            'complexityProfile': complexity,
            'visibleHook': visible_hook,
            'hiddenTruth': hidden_truth,
            'fronts': fronts,
            'revelationLadder': revelation_ladder,
            'escapeRoutes': exits,
            'contingencyRoutes': contingency_routes,
            'openingVariations': opening_variations,
            'narrativeBeats': narrative_beats,
            'hiddenArchitecture': hidden_architecture,
            'entryFrames': entry_frames,
            'leadWeb': lead_web,
            'laneMatrix': lane_matrix,
            'playerDiscoveryModel': player_discovery_model,
            'tableStyleProfile': table_style_profile,
            'playerCharacterFrame': player_character_frame,
            'partyRetentionModel': party_retention_model,
            'secretRevelationModel': secret_revelation_model,
            'relationshipDramaModel': relationship_drama_model,
            'campaignCritique': campaign_critique,
            'campaignStateVectors': campaign_state_vectors,
            'revealSchedule': reveal_schedule,
            'pressureForecast': pressure_forecast,
            'scenarioAxes': scenario_axes,
            'documentBundle': document_bundle,
        },
    }
