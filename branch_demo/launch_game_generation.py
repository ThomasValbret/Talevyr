from __future__ import annotations

from copy import deepcopy
import random
from typing import Any

from branch_demo.campaign_studio import generate_campaign_frame
from branch_demo.content import PackRecord, build_inline_pack
from branch_demo.world_studio import generate_world_frame

REFERENCE_RULE_BY_INTENT = {
    'investigation': 'graphwrite_investigation',
    'horror': 'graphwrite_investigation',
    'adventure': 'graphwrite_adventure',
}


SCENARIO_DOCTRINES = {
    'graphwrite_adventure': {
        'focus': 'exploration_obstacles_and_choices',
        'requiredElements': ['locations', 'fronts', 'resource_pressure', 'contingency_routes'],
        'avoid': ['single_linear_route', 'combat_as_only_answer'],
    },
    'graphwrite_freeform': {
        'focus': 'open_situation_actors_and_desires',
        'requiredElements': ['actors', 'desires', 'pressures', 'open_questions'],
        'avoid': ['mandatory_scene_sequence'],
    },
    'graphwrite_investigation': {
        'focus': 'clue_forward_investigation',
        'requiredElements': ['hidden_truth', 'lead_web', 'revelation_ladder', 'redundant_routes'],
        'avoid': ['single_required_clue_behind_one_roll', 'linear_only_solution'],
    },
    'graphwrite_gothic': {
        'focus': 'desire_debt_secrets_and_factions',
        'requiredElements': ['factions', 'debts', 'social_secrets', 'temptations'],
        'avoid': ['purely_external_villain_without_relationship_cost'],
    },
    'graphwrite_edge': {
        'focus': 'pressure_resources_and_mixed_success',
        'requiredElements': ['pressure_tracks', 'resource_costs', 'heat_or_exposure', 'contingency_routes'],
        'avoid': ['costless_success_chain'],
    },
}

SETTING_TO_WORLD_GENRE = {
    'realistic': 'realistic',
    'fantasy': 'fantasy',
    'cyberpunk': 'cyberpunk',
    'steampunk': 'steampunk',
    'hard_science': 'hard_science',
    'science_fiction': 'science_fiction',
    # Studio-extended genres (aligned without forcing fantasy fallback).
    'grim_fantasy': 'grim_fantasy',
    'transhuman_scifi': 'transhuman_scifi',
    'grim_scifi': 'grim_scifi',
    'mythos_horror': 'mythos_horror',
    'urban_gothic': 'urban_gothic',
    'unspecified': 'unspecified',
}

ERA_DEFAULTS = {
    'realistic': 'modern',
    'fantasy': 'medieval',
    'cyberpunk': 'near_future',
    'steampunk': 'industrial',
    'hard_science': 'near_future',
    'science_fiction': 'far_future',
    'grim_fantasy': 'medieval',
    'transhuman_scifi': 'far_future',
    'grim_scifi': 'far_future',
    'mythos_horror': 'modern',
    'urban_gothic': 'modern',
    'unspecified': 'unspecified',
}

# Player activity at the table (distinct from settingGenre / physical world laws).
# Keep the public backend vocabulary and scenario contract in sync.
from branch_demo.open_situations import PROFILES as ACTIVITY_PROFILES
KNOWN_ACTIVITY_TYPES = tuple(ACTIVITY_PROFILES)

DEFAULT_TECH_BY_SETTING = {
    'realistic': 'modern',
    'fantasy': 'iron',
    'cyberpunk': 'posthuman',
    'steampunk': 'powder',
    'hard_science': 'hard_science',
    'science_fiction': 'posthuman',
    'grim_fantasy': 'iron',
    'transhuman_scifi': 'posthuman',
    'grim_scifi': 'posthuman',
    'mythos_horror': 'modern',
    'urban_gothic': 'modern',
    'unspecified': 'unspecified',
}

DEFAULT_MAGIC_BY_SETTING = {
    'realistic': 'none',
    'fantasy': 'medium',
    'cyberpunk': 'none',
    'steampunk': 'low',
    'hard_science': 'none',
    'science_fiction': 'none',
    'grim_fantasy': 'medium',
    'transhuman_scifi': 'none',
    'grim_scifi': 'none',
    'mythos_horror': 'low',
    'urban_gothic': 'low',
    'unspecified': 'unspecified',
}


def normalize_launch_intent(config: dict[str, Any] | None, *, pack: Any = None) -> dict[str, Any]:
    cfg = config if isinstance(config, dict) else {}
    raw_types = cfg.get('gameTypes')
    if isinstance(raw_types, str):
        raw_types = [part.strip() for part in raw_types.split(',') if part.strip()]
    types = []
    for item in (raw_types if isinstance(raw_types, list) else []):
        token = str(item or '').strip().lower().replace('-', '_')
        if token in KNOWN_ACTIVITY_TYPES and token not in types:
            types.append(token)
    if not types:
        types = ['adventure']
    # Public bootstrap may inject schema defaults (e.g. settingGenre='fantasy').
    # When `_explicitFields` is present (router model_fields_set), ONLY listed fields
    # count as table choices — even if the list is empty.
    # When the key is absent (direct engine callers), a non-empty settingGenre is explicit.
    has_explicit_key = '_explicitFields' in cfg
    explicit_fields = {
        str(x) for x in (cfg.get('_explicitFields') or [])
    } if isinstance(cfg.get('_explicitFields'), (list, tuple, set)) else set()
    if not has_explicit_key:
        if str(cfg.get('settingGenre') or '').strip():
            explicit_fields.add('settingGenre')
        if str(cfg.get('era') or '').strip():
            explicit_fields.add('era')
    raw_setting = str(cfg.get('settingGenre') or '').strip().lower().replace('-', '_')
    raw_era = str(cfg.get('era') or '').strip().lower().replace('-', '_')
    if 'settingGenre' in explicit_fields and raw_setting:
        setting = raw_setting if raw_setting in SETTING_TO_WORLD_GENRE else raw_setting
        setting_source = 'explicit'
    else:
        inferred = None
        if pack is not None:
            from branch_demo.compatibility import setting_genre_from_pack
            inferred = setting_genre_from_pack(pack)
        if inferred:
            setting = inferred
            setting_source = 'pack_compat'
        else:
            # WF1: injected schema fantasy / empty → unspecified (not silent medieval world).
            setting = 'unspecified'
            setting_source = 'default_unspecified'
    if setting not in SETTING_TO_WORLD_GENRE:
        raise ValueError('Genre non disponible : choisissez un genre proposé ou un cadre personnalisé explicite.')
    # A selected authored world supplies its actual era, not the genre's
    # generic period. Keep exact historical dates and explicit unknowns.
    pack_game = getattr(pack, 'game', None) or {}
    pack_frame = pack_game.get('frame') if isinstance(pack_game.get('frame'), dict) else {}
    published = pack_game.get('publishedWorld')
    published_doc = published.get('document', {}) if isinstance(published, dict) else {}
    sealed_constraints = published_doc.get('constraints') or {}
    pack_era = str(sealed_constraints.get('era') or pack_frame.get('era') or '').strip()
    if published_doc and 'era' in explicit_fields and raw_era and raw_era != pack_era.lower().replace('-', '_'):
        raise ValueError('L’époque du canon publié est immuable.')
    if 'era' in explicit_fields and raw_era and not published_doc:
        era = raw_era
        era_source = 'explicit'
    elif pack_era:
        era = pack_era
        era_source = 'pack_compat'
    elif setting_source == 'pack_compat':
        era = ERA_DEFAULTS[setting]
        era_source = 'pack_compat'
    else:
        era = ERA_DEFAULTS[setting]
        era_source = 'default'
    scenario_mode = str(cfg.get('scenarioMode') or 'library').strip().lower()
    if scenario_mode not in {'generate', 'library'}:
        scenario_mode = 'generate'
    profile = str(((cfg.get('generationCostPolicy') or {}).get('profile') if isinstance(cfg.get('generationCostPolicy'), dict) else '') or 'balanced')
    if profile not in {'economy', 'balanced', 'rich'}:
        profile = 'balanced'
    return {
        'version': 'minimal_launch_intent_v1',
        'gameTypes': types,
        'settingGenre': setting,
        'era': era,
        'scenarioMode': scenario_mode,
        'generationProfile': profile,
        'worldComplexity': str(published_doc.get('extent') or cfg.get('worldComplexity') or pack_frame.get('complexityLevel') or ''),
        'sessionDurationMinutes': cfg.get('sessionDurationMinutes'),
        'humanPlayers': int(cfg.get('humanPlayers') or 0),
        'aiPlayers': int(cfg.get('aiPlayers') or 0),
        'settingGenreSource': setting_source,
        'eraSource': era_source,
    }


def recommended_ruleset_id(intent: dict[str, Any]) -> str:
    setting = str(intent.get('settingGenre') or '')
    types = list(intent.get('gameTypes') or [])
    if 'investigation' in types:
        return 'graphwrite_investigation'
    if 'horror' in types and setting in {'realistic', 'fantasy'}:
        return 'graphwrite_investigation'
    if setting in {'cyberpunk', 'steampunk', 'hard_science', 'science_fiction'}:
        return 'graphwrite_edge'
    if types == ['horror']:
        return 'graphwrite_gothic'
    return 'graphwrite_adventure'


def _world_generation_payload(intent: dict[str, Any], *, seed: int, language: str) -> dict[str, Any]:
    setting = str(intent.get('settingGenre') or 'unspecified')
    game_types = list(intent.get('gameTypes') or [])
    profile = str(intent.get('generationProfile') or 'balanced')
    complexity = str(intent.get('worldComplexity') or {'economy': 'medium', 'balanced': 'major', 'rich': 'extended'}[profile])
    # Horror pressure can color tone/secrecy; romance alone does not rewrite physical laws.
    horror = 'psychological' if 'horror' in game_types else 'none'
    if 'horror' in game_types:
        tone = 'paranoid'
    elif setting == 'fantasy':
        tone = 'mystic'
    elif setting in {'unspecified', ''}:
        tone = 'unspecified'
    else:
        tone = 'heroic'
    magic = DEFAULT_MAGIC_BY_SETTING.get(setting, 'none')
    tech = DEFAULT_TECH_BY_SETTING.get(setting, 'iron')
    secrecy = 'hidden_orders' if {'investigation', 'horror'} & set(game_types) else 'open'
    # Title is composed inside generate_world_frame unless the table/pack supplies one.
    authored_title = str(intent.get('worldTitle') or intent.get('title') or '').strip()
    return {
        'id': f'generated_world_{seed}',
        'title': authored_title,
        'seed': seed,
        'genre': SETTING_TO_WORLD_GENRE[setting],
        'era': str(intent.get('era') or ERA_DEFAULTS[setting]),
        'tone': tone,
        'magicLevel': magic,
        'techLevel': tech,
        'horrorMode': horror,
        'secrecy': secrecy,
        'detailDepth': 'table_ready' if profile == 'economy' else 'deep',
        'surpriseMode': 'hidden_to_players',
        'coherenceBias': 'strict' if setting in {'realistic', 'hard_science'} else 'balanced',
        'complexityLevel': complexity,
        'language': language,
        'launchIntent': deepcopy(intent),
    }


def _scenario_skeleton(intent: dict[str, Any]) -> str:
    types = set(intent.get('gameTypes') or [])
    if 'investigation' in types and 'horror' in types:
        return 'occult_descent'
    if 'investigation' in types:
        return 'investigation'
    if 'horror' in types:
        return 'occult_descent'
    if 'adventure' in types or 'exploration' in types:
        return 'frontier_expedition'
    if 'combat' in types:
        return 'warband'
    if 'survival' in types:
        return 'survival'
    if types & {'romance', 'social'}:
        return 'court_intrigue'  # provisional studio structure, not an accepted intrigue
    return 'frontier_expedition'


def _scenario_generation_payload(intent: dict[str, Any], *, seed: int, language: str, ruleset_id: str) -> dict[str, Any]:
    profile = str(intent.get('generationProfile') or 'balanced')
    return {
        'id': f'generated_scenario_{seed}',
        'title': 'Generated campaign situation',
        'seed': seed + 17,
        'skeletonType': _scenario_skeleton(intent),
        'revelationPace': 'slow' if 'investigation' in set(intent.get('gameTypes') or []) else 'steady',
        'difficulty': 'standard',
        'partyBond': 'shared_contract',
        'mysteryOpacity': 'fog_of_war' if {'investigation', 'horror'} & set(intent.get('gameTypes') or []) else 'public_hook_hidden_truth',
        'prepDepth': 'table_ready' if profile == 'economy' else 'deep',
        'twistBudget': 'low' if profile == 'economy' else ('medium' if profile == 'balanced' else 'high'),
        'complexityLevel': {'economy': 'medium', 'balanced': 'major', 'rich': 'extended'}[profile],
        'tableStyleMode': 'mystery_pressure' if 'investigation' in set(intent.get('gameTypes') or []) else ('mythic_horror' if 'horror' in set(intent.get('gameTypes') or []) else 'heroic_adventure'),
        'relationshipDramaMode': 'standard',
        'personalHistoryMode': 'optional',
        'personalHistoryIntensity': 'standard',
        'language': language,
        'rulesetId': ruleset_id,
        'launchIntent': deepcopy(intent),
    }


def _pack_from_generated(kind: str, generated: dict[str, Any], *, fallback_id: str, fallback_title: str) -> PackRecord:
    raw = generated.get('record') if isinstance(generated.get('record'), dict) else {}
    pack = build_inline_pack(kind, raw, fallback_id=fallback_id, fallback_title=fallback_title)
    if pack is None:
        raise ValueError(f'generated_{kind}_invalid')
    return pack


def generate_world_from_minimal_intent(intent: dict[str, Any], *, seed: int, language: str = 'fr') -> PackRecord:
    generated = generate_world_frame(_world_generation_payload(intent, seed=seed, language=language))
    if str(language).startswith('fr'):
        from branch_demo.generated_vocabulary import translate_seed
        generated = translate_seed(generated)
    return _pack_from_generated('world', generated, fallback_id=f'generated_world_{seed}', fallback_title='Generated world')



def _first_named(rows: list[dict[str, Any]], key: str, fallback: str) -> str:
    for row in rows:
        if isinstance(row, dict) and str(row.get(key) or '').strip():
            return str(row.get(key)).strip()
    return fallback


def _genre_specific_launch_scenario(raw: dict[str, Any], *, intent: dict[str, Any], world: PackRecord, seed: int, language: str) -> dict[str, Any]:
    """Deepen minimal-launch scenarios without replacing the Campaign Studio engine.

    The Campaign Studio supplies the large structural models.  This pass only
    replaces generic vocabulary/anchors with a coherent genre-specific situation
    for the normal launch path, so a rich dossier does not read like a generic
    template wearing different dice.
    """
    if not isinstance(raw, dict):
        return raw
    game = raw.get('game') if isinstance(raw.get('game'), dict) else {}
    foundry = game.get('campaignFoundry') if isinstance(game.get('campaignFoundry'), dict) else {}
    world_foundry = (world.game or {}).get('worldFoundry') if isinstance((world.game or {}).get('worldFoundry'), dict) else {}
    factions = [row for row in (world_foundry.get('factions') or []) if isinstance(row, dict)]
    regions = [row for row in (world_foundry.get('regions') or []) if isinstance(row, dict)]
    rng = random.Random(int(seed or 0) + 29317)
    faction = factions[(int(seed or 0) + 1) % len(factions)] if factions else {'name': 'une puissance locale'}
    region = regions[int(seed or 0) % len(regions)] if regions else {'name': 'le secteur', 'landmark': 'un lieu disputé'}
    faction_name = str(faction.get('name') or 'une puissance locale')
    region_name = str(region.get('name') or 'le secteur')
    landmark = str(region.get('landmark') or region_name)
    setting = str(intent.get('settingGenre') or 'fantasy')
    game_types = set(intent.get('gameTypes') or [])
    french = str(language or '').lower().startswith('fr')
    if not french:
        return raw
    # The old genre-specializer would replace every romance/social/combat/
    # survival bootstrap with the same expedition or cyberpunk mystery.
    # Preserve the selected studio structure provisionally; the scenario
    # architect owns the actual open situation.
    if not game_types.intersection({'adventure','investigation','horror','exploration'}):
        return raw

    if 'investigation' in game_types and 'horror' in game_types and setting == 'realistic':
        titles = [f'Les dossiers de {landmark}', f'Les absents de {region_name}', f'Le registre de {landmark}']
        visible_hook = rng.choice([
            f'À {landmark}, trois dossiers officiels décrivent le même incident avec des heures incompatibles.',
            f'Une famille affirme qu’un proche admis à {landmark} n’a jamais été enregistré, alors que plusieurs témoins se souviennent de lui.',
            f'Un employé de {landmark} demande de l’aide après avoir découvert que des pages d’archives sont remplacées chaque nuit.',
        ])
        hidden_truth = rng.choice([
            f'{faction_name} couvre une opération clandestine qui utilise les incidents de {region_name} pour isoler des témoins; un phénomène inexpliqué s’y greffe et rend les souvenirs moins fiables.',
            f'Les disparitions ne sont pas indépendantes : {faction_name} déplace discrètement les personnes exposées à un même phénomène, puis réécrit les traces administratives.',
            f'Un programme secret lié à {faction_name} provoque une exposition anormale autour de {landmark}; l’institution masque les cas pour éviter qu’un motif commun soit reconnu.',
        ])
        objective = 'Établir ce qui est réellement arrivé, préserver les témoins encore accessibles et décider quoi faire d’une vérité que plusieurs institutions veulent rendre inutilisable.'
        opening = f'La pluie plaque les affiches contre les murs de {region_name}. À {landmark}, un témoin attend le groupe avec une copie qu’il refuse de remettre à la police; derrière lui, le service d’archives vient de fermer plus tôt que prévu.'
        danger = 'Chaque heure permet à quelqu’un de déplacer un témoin, nettoyer un registre ou rendre une version des faits plus crédible que les autres.'
        fronts = [
            {'name': faction_name, 'drive': 'contenir le scandale sans révéler la véritable opération', 'pressure': 'accès institutionnel', 'escalation': 'témoins déplacés et dossiers verrouillés'},
            {'name': 'Effacement des preuves', 'drive': 'rendre les contradictions administratives impossibles à recouper', 'pressure': 'temps', 'escalation': 'archives altérées, vidéos perdues, témoins isolés'},
            {'name': 'Contamination du récit', 'drive': 'faire converger les témoins vers une explication fausse mais plausible', 'pressure': 'certitude', 'escalation': 'rumeurs, faux souvenirs et accusations croisées'},
            {'name': 'Phénomène non expliqué', 'drive': 'se manifester assez pour modifier l’enquête sans encore livrer sa nature', 'pressure': 'stress', 'escalation': 'coïncidences impossibles et perceptions discordantes'},
        ]
        leads = [
            {'id':'lead_witness','kind':'witness_chain','playerView':f'Un brancardier de {landmark} a vu un patient déplacé après minuit sans ordre signé.','surfaceQuestion':'Qui a donné l’ordre, et pourquoi le registre ne le montre-t-il pas ?','hiddenMeaning':f'Le déplacement mène vers les procédures contrôlées par {faction_name}.','lane':'social','front':faction_name,'escalationIfIgnored':'le témoin est muté ou intimidé'},
            {'id':'lead_archive','kind':'record_anomaly','playerView':f'Une série de numéros de dossiers manque dans les archives de {landmark}, mais les factures correspondantes existent encore.','surfaceQuestion':'Que relient réellement ces numéros manquants ?','hiddenMeaning':'Les absences dessinent la chronologie de l’opération clandestine.','lane':'investigation','front':'Effacement des preuves','escalationIfIgnored':'les copies comptables sont corrigées'},
            {'id':'lead_site','kind':'site_anomaly','playerView':f'Dans une zone technique de {landmark}, plusieurs montres mécaniques se sont arrêtées à la même minute.','surfaceQuestion':'Accident, sabotage ou manifestation du phénomène ?','hiddenMeaning':'Le phénomène est réel, mais son interprétation reste ouverte.','lane':'physical','front':'Phénomène non expliqué','escalationIfIgnored':'la zone est nettoyée et condamnée'},
            {'id':'lead_family','kind':'contradictory_testimony','playerView':f'Deux proches d’un disparu décrivent la même nuit de façon incompatible, tout en produisant chacun des détails vérifiables.','surfaceQuestion':'Lequel ment, ou qu’est-ce qui a altéré leur souvenir ?','hiddenMeaning':'Les deux versions sont partielles et la divergence est elle-même un indice.','lane':'social','front':'Contamination du récit','escalationIfIgnored':'la famille accuse publiquement un innocent'},
            {'id':'lead_money','kind':'institutional_trace','playerView':f'Un paiement inhabituel relie {faction_name} à un prestataire intervenu sur plusieurs scènes prétendument sans rapport.','surfaceQuestion':'Pourquoi payer le même prestataire sur des incidents différents ?','hiddenMeaning':'Le prestataire assure la logistique de l’effacement.','lane':'institutional','front':faction_name,'escalationIfIgnored':'le contrat est dissous et les comptes déplacés'},
        ]
        reveals = [
            {'step':1,'text':'Établir que les incidents partagent une même chaîne administrative malgré des récits publics différents.'},
            {'step':2,'text':f'Montrer que {faction_name} bénéficie de la disparition ou de la confusion des témoins.'},
            {'step':3,'text':'Démontrer que certaines anomalies ne s’expliquent pas par la fraude seule.'},
            {'step':4,'text':f'Exposer la vérité cachée : {hidden_truth}'},
        ]
        routes = [
            {'name':'Route des témoins','guidance':'Si une piste documentaire se ferme, faire progresser l’enquête par un témoin, une conséquence ou un déplacement institutionnel; ne jamais supprimer toute voie.'},
            {'name':'Route des archives','guidance':'Si les joueurs évitent les témoins, déplacer la pression vers factures, registres, accès physiques et contradictions mesurables.'},
            {'name':'Route du phénomène','guidance':'Si les joueurs privilégient une explication rationnelle, laisser les faits la soutenir un temps puis introduire une anomalie testable, jamais une révélation gratuite.'},
        ]
        beats = [
            {'name':'Contradiction initiale','purpose':'Donner au groupe deux faits vrais qui ne peuvent pas coexister dans la version officielle.','failureRedirect':'Le coût est du temps ou de l’exposition, jamais la disparition de la piste.'},
            {'name':'Pression sur les témoins','purpose':'Montrer qu’un acteur réagit aux questions du groupe avant qu’il soit identifié avec certitude.','failureRedirect':'Déplacer le témoin ou compliquer son accès plutôt que le supprimer arbitrairement.'},
            {'name':'Anomalie vérifiable','purpose':'Introduire un élément inquiétant que les joueurs peuvent mesurer, comparer ou contester.','failureRedirect':'L’incertitude augmente, pas l’omniscience.'},
            {'name':'Convergence','purpose':'Permettre à plusieurs pistes indépendantes de pointer vers une même structure causale.','failureRedirect':'Offrir une vérité partielle avec un prix réel.'},
        ]
    elif setting == 'cyberpunk':
        titles = [f'Les identifiants de {landmark}', f'Le fantôme de {region_name}', f'La dette morte']
        visible_hook = rng.choice([
            f'Un sous-traitant déclaré mort utilise encore des accès privilégiés autour de {landmark}.',
            f'Le réseau civique de {region_name} modifie discrètement les droits d’accès d’habitants qui n’ont aucun lien apparent.',
            f'Une clinique de {region_name} facture des implants à des identités qui n’existent dans aucun registre civil.',
        ])
        hidden_truth = rng.choice([
            f'{faction_name} recycle des identités administratives pour déplacer personnes, crédits et accès sans déclencher les contrôles automatiques.',
            f'{faction_name} maintient volontairement un ensemble de comptes “morts” afin de financer une opération qui dépend de {landmark}.',
            f'Une infrastructure compromise à {landmark} est exploitée par {faction_name}; le faux problème de sécurité masque une lutte pour le contrôle des données de quartier.',
        ])
        objective = 'Identifier qui contrôle réellement la chaîne d’accès, obtenir une preuve exploitable et choisir entre exposition, négociation, extraction ou détournement du système.'
        opening = f'À {landmark}, les portiques reconnaissent un homme mort depuis six mois. Une minute plus tard, son identifiant ouvre une porte réservée au personnel et le réseau local efface la ligne du journal.'
        danger = 'Chaque action laisse de la trace : sécurité privée, réseau civique et intermédiaires déplacent leurs actifs dès qu’ils comprennent ce que le groupe cherche.'
        fronts = [
            {'name':faction_name,'drive':'conserver le contrôle de la chaîne d’identités et monétiser l’accès','pressure':'heat','escalation':'révocation d’accès, chasse ciblée et gel de comptes'},
            {'name':'Trace réseau','drive':'corréler progressivement les actions du groupe','pressure':'trace','escalation':'profilage, drones et isolement des relais'},
            {'name':'Dette opérationnelle','drive':'faire payer chaque raccourci par une ressource, une faveur ou une dépendance','pressure':'supply','escalation':'matériel bloqué, contact compromis, prix multipliés'},
            {'name':'Quartier pris en étau','drive':'faire réagir les habitants et infrastructures aux mesures de sécurité','pressure':'legitimacy','escalation':'couvre-feu, coupures et dénonciations'},
        ]
        leads = [
            {'id':'lead_access','kind':'access_log','playerView':f'Le badge du mort ouvre trois portes autour de {landmark}, toujours moins de deux minutes avant une purge de logs.','surfaceQuestion':'Qui peut déclencher ces purges ?','hiddenMeaning':f'La signature d’administration remonte vers des relais utilisés par {faction_name}.','lane':'technical','front':'Trace réseau','escalationIfIgnored':'les clés sont renouvelées'},
            {'id':'lead_clinic','kind':'biometric_trace','playerView':f'Une clinique de {region_name} possède une empreinte biométrique liée au compte mort, mais sous un autre nom.','surfaceQuestion':'La personne est-elle vivante, copiée ou simplement utilisée comme couverture ?','hiddenMeaning':'La chaîne d’identités relie finances, soins et accès physiques.','lane':'social','front':faction_name,'escalationIfIgnored':'le dossier médical est déplacé hors ligne'},
            {'id':'lead_broker','kind':'contact_pressure','playerView':'Un courtier propose de vendre la liste des prochains comptes réactivés, mais exige une faveur avant de livrer quoi que ce soit.','surfaceQuestion':'Le courtier sait-il réellement ce qu’il vend ?','hiddenMeaning':'La liste est correcte mais a été obtenue via une dette envers le véritable réseau.','lane':'social','front':'Dette opérationnelle','escalationIfIgnored':'un rival achète la liste'},
            {'id':'lead_mesh','kind':'network_pattern','playerView':f'Les modifications d’accès dessinent une route à travers {region_name} plutôt qu’une simple série d’intrusions.','surfaceQuestion':'Que transporte cette route ?','hiddenMeaning':'Elle protège une opération physique, pas seulement un vol de données.','lane':'technical','front':'Quartier pris en étau','escalationIfIgnored':'la route change de topologie'},
        ]
        reveals = [
            {'step':1,'text':'Prouver que les accès fantômes suivent une logique coordonnée et non des incidents isolés.'},
            {'step':2,'text':f'Relier plusieurs relais à des actifs ou sous-traitants de {faction_name}.'},
            {'step':3,'text':'Établir ce que transporte réellement la chaîne d’identités et quels acteurs en dépendent.'},
            {'step':4,'text':f'Exposer la vérité cachée : {hidden_truth}'},
        ]
        routes = [
            {'name':'Route réseau','guidance':'Suivre accès, traces et infrastructure; un échec augmente heat/trace ou ferme temporairement un relais mais laisse une autre prise.'},
            {'name':'Route sociale','guidance':'Passer par contacts, clinique, syndicats ou courtier; chaque accélération crée dette ou exposition.'},
            {'name':'Route physique','guidance':'Infiltrer les lieux où les identités sont utilisées; rendre l’environnement et les ressources aussi importants que le jet.'},
        ]
        beats = [
            {'name':'Accès impossible','purpose':'Montrer un usage concret d’une identité qui ne devrait plus fonctionner.','failureRedirect':'Augmenter heat ou perdre du temps, pas annuler la preuve.'},
            {'name':'Prix du raccourci','purpose':'Forcer un choix entre vitesse, dette, matériel et discrétion.','failureRedirect':'Faire bouger une ressource ou un acteur.'},
            {'name':'Réaction du réseau','purpose':'Montrer que l’opposition adapte sécurité et intermédiaires aux méthodes du groupe.','failureRedirect':'Changer la topologie plutôt que fermer toute piste.'},
            {'name':'Choix de contrôle','purpose':'Faire émerger plusieurs sorties : exposer, négocier, voler, détruire ou reprendre le système.','failureRedirect':'Laisser une sortie coûteuse plutôt qu’un cul-de-sac.'},
        ]
    else:
        titles = [f'Les portes de {landmark}', f'La route de {region_name}', f'Le serment de {landmark}']
        visible_hook = rng.choice([
            f'Une carte ancienne ouvre pour quelques jours une route vers {landmark}, et plusieurs groupes la revendiquent déjà.',
            f'Un messager blessé apporte la preuve qu’un passage oublié sous {landmark} est de nouveau praticable.',
            f'Un objet lié à {landmark} réapparaît sur le marché alors que l’endroit est censé être inaccessible depuis une génération.',
        ])
        hidden_truth = rng.choice([
            f'{faction_name} ne cherche pas le trésor de {landmark} mais un ancien pacte qui lui donnerait le contrôle des routes de {region_name}.',
            f'Le site de {landmark} n’est pas une ruine vide : ses gardiens négocient encore selon un serment que {faction_name} veut briser.',
            f'La richesse visible de {landmark} sert de leurre; la véritable valeur est une route et une obligation ancienne que plusieurs factions ont intérêt à garder secrètes.',
        ])
        objective = 'Atteindre le site, comprendre ce que les factions cherchent réellement et décider ce que le groupe rapporte, détruit, protège ou négocie.'
        opening = f'À l’aube, la route de {region_name} est ouverte pour la première fois depuis des semaines. Près de {landmark}, un convoi rival brûle encore et ses survivants jurent qu’ils n’ont été attaqués ni par des bandits ni par des bêtes.'
        danger = 'La route se referme, les rivaux progressent et le site réagit aux intrusions; chaque détour change qui arrivera en position de force.'
        fronts = [
            {'name':faction_name,'drive':'atteindre le cœur du site avant les autres et contrôler ce qui en ressort','pressure':'rivalité','escalation':'éclaireurs, offres, sabotage et confrontation'},
            {'name':'Route qui se referme','drive':'rendre le voyage et le retour progressivement plus coûteux','pressure':'temps','escalation':'pont perdu, météo, ravitaillement coupé'},
            {'name':'Le site répond','drive':'faire sentir que le lieu a ses propres règles et gardiens','pressure':'danger','escalation':'passages déplacés, défenses réveillées, pactes activés'},
            {'name':'Dette locale','drive':'lier l’expédition aux habitants et aux conséquences du passage','pressure':'réputation','escalation':'alliances, serments et demandes incompatibles'},
        ]
        leads = [
            {'id':'lead_map','kind':'route_fragment','playerView':f'La carte du convoi montre deux accès à {landmark}, dont un passage effacé à la main.','surfaceQuestion':'Pourquoi cacher une voie qui semble plus sûre ?','hiddenMeaning':'Le passage mène vers la partie du site que la faction veut contrôler.','lane':'exploration','front':faction_name,'escalationIfIgnored':'un rival emprunte la voie cachée'},
            {'id':'lead_survivor','kind':'witness_chain','playerView':'Un survivant affirme que les attaquants ont exigé un nom et non l’or du convoi.','surfaceQuestion':'Quel nom cherchaient-ils ?','hiddenMeaning':'Le nom renvoie au pacte ou gardien central du site.','lane':'social','front':'Dette locale','escalationIfIgnored':'le témoin disparaît avec une autre expédition'},
            {'id':'lead_site','kind':'site_anomaly','playerView':f'Des marques récentes autour de {landmark} montrent que le site modifie ou referme certains passages après usage.','surfaceQuestion':'Le lieu réagit-il aux intrus ou à quelque chose qu’ils transportent ?','hiddenMeaning':'Les règles du site sont cohérentes et peuvent être apprises.','lane':'exploration','front':'Le site répond','escalationIfIgnored':'un accès sûr devient dangereux'},
            {'id':'lead_supplies','kind':'resource_pressure','playerView':f'Un relais de {region_name} refuse soudain de ravitailler les expéditions allant vers {landmark}.','surfaceQuestion':'Qui paie pour bloquer cette route ?','hiddenMeaning':f'La pression logistique sert les intérêts de {faction_name}.','lane':'logistics','front':'Route qui se referme','escalationIfIgnored':'le retour devient plus coûteux'},
        ]
        reveals = [
            {'step':1,'text':'Montrer que les rivaux cherchent autre chose que la richesse visible.'},
            {'step':2,'text':'Établir que le site possède des règles cohérentes que l’on peut exploiter ou respecter.'},
            {'step':3,'text':f'Relier les manœuvres de {faction_name} à un enjeu de contrôle durable.'},
            {'step':4,'text':f'Exposer la vérité cachée : {hidden_truth}'},
        ]
        routes = [
            {'name':'Route d’exploration','guidance':'Si le groupe quitte la voie prévue, utiliser géographie, gardiens et ressources du même site plutôt qu’inventer un nouveau donjon.'},
            {'name':'Route de faction','guidance':'Permettre négociation, alliance, tromperie ou rivalité avec les groupes déjà présents; aucun combat n’est obligatoire.'},
            {'name':'Route de retrait','guidance':'Un retrait doit rester jouable avec cartes, dettes, pertes ou informations comme gains partiels.'},
        ]
        beats = [
            {'name':'Route disputée','purpose':'Donner au groupe plusieurs moyens d’atteindre le site et montrer qu’un rival agit déjà.','failureRedirect':'Le coût porte sur temps, position ou ressource.'},
            {'name':'Première règle du site','purpose':'Faire découvrir une logique exploitable du lieu plutôt qu’un piège arbitraire.','failureRedirect':'Montrer la règle par une conséquence lisible.'},
            {'name':'Choix de faction','purpose':'Faire apparaître des intérêts incompatibles sans imposer d’alliance.','failureRedirect':'Transformer l’hostilité en coût ou dette plutôt qu’en combat automatique.'},
            {'name':'Vraie valeur du site','purpose':'Recontextualiser le but de l’expédition et laisser plusieurs fins possibles.','failureRedirect':'Offrir une sortie imparfaite mais significative.'},
        ]

    foundry['visibleHook'] = visible_hook
    foundry['hiddenTruth'] = hidden_truth
    foundry['stakes'] = 'temps_et_certitude' if 'investigation' in game_types else ('heat_trace_et_dette' if setting == 'cyberpunk' else 'temps_ressources_et_reputation')
    foundry['fronts'] = fronts[:max(2, len(foundry.get('fronts') or fronts))]
    foundry['leadWeb'] = leads[:max(3, len(foundry.get('leadWeb') or leads))]
    foundry['revelationLadder'] = reveals
    foundry['contingencyRoutes'] = routes
    foundry['narrativeBeats'] = beats[:max(3, len(foundry.get('narrativeBeats') or beats))]
    foundry['openingVariations'] = [opening]
    foundry['entryFrames'] = [
        {'kind':'shared_pressure','site':landmark,'playerFacingFrame':opening,'purpose':'start_from_a_concrete_problem'},
        {'kind':'contact_route','site':region_name,'playerFacingFrame':visible_hook,'purpose':'alternate_entry_if_the_table_reframes_the_start'},
    ]
    hidden_arch = foundry.get('hiddenArchitecture') if isinstance(foundry.get('hiddenArchitecture'), dict) else {}
    hidden_arch['trueMover'] = faction_name
    hidden_arch['truthCore'] = hidden_truth
    hidden_arch['publicMask'] = visible_hook
    hidden_arch['latentCatastrophe'] = danger
    foundry['hiddenArchitecture'] = hidden_arch
    foundry['genreSpecialization'] = {
        'version':'launch_genre_specialization_v1', 'setting':setting, 'gameTypes':sorted(game_types),
        'region':region_name, 'landmark':landmark, 'primaryFaction':faction_name, 'language':'fr',
    }
    game['campaignFoundry'] = foundry
    game['objective'] = objective
    game['danger'] = danger
    game['opening'] = opening
    game['summary'] = visible_hook
    raw['title'] = rng.choice(titles)
    raw['description'] = visible_hook
    raw['game'] = game
    return raw

def generate_scenario_from_minimal_intent(intent: dict[str, Any], *, world: PackRecord, ruleset_id: str, seed: int, language: str = 'fr') -> PackRecord:
    generated = generate_campaign_frame(_scenario_generation_payload(intent, seed=seed, language=language, ruleset_id=ruleset_id), world=world)
    pack = _pack_from_generated('scenario', generated, fallback_id=f'generated_scenario_{seed}', fallback_title='Generated campaign situation')
    raw = _genre_specific_launch_scenario(deepcopy(pack.raw), intent=intent, world=world, seed=seed, language=language)
    game = raw.get('game') if isinstance(raw.get('game'), dict) else {}
    foundry = game.get('campaignFoundry') if isinstance(game.get('campaignFoundry'), dict) else {}
    foundry['launchIntent'] = deepcopy(intent)
    foundry['ruleDoctrineBinding'] = {
        'rulesetId': ruleset_id,
        'source': 'minimal_launch_intent',
        'scenarioDoctrine': deepcopy(SCENARIO_DOCTRINES.get(ruleset_id) or {}),
    }
    foundry['generationMaturity'] = 'prepared'
    game['campaignFoundry'] = foundry
    game['generationMaturity'] = 'prepared'
    raw['game'] = game
    final_pack = build_inline_pack('scenario', raw, fallback_id=pack.id, fallback_title=pack.title)
    if final_pack is None:
        raise ValueError('generated_scenario_binding_invalid')
    return final_pack



def integrate_party_into_prepared_scenario(prepared: dict[str, Any], actors: dict[str, Any]) -> dict[str, Any]:
    prepared = prepared if isinstance(prepared, dict) else {}
    actor_rows = [row for key in ('humans', 'aiPlayers') for row in (actors.get(key) or []) if isinstance(row, dict)] if isinstance(actors, dict) else []
    leads = [row for row in (prepared.get('leadWeb') or []) if isinstance(row, dict)]
    spotlight = [{'actorId': str(row.get('id') or ''), 'name': str(row.get('name') or ''), 'kind': str(row.get('kind') or '')} for row in actor_rows]
    assignments = []
    if spotlight:
        for idx, lead in enumerate(leads[: max(len(spotlight) * 2, 4)]):
            actor = spotlight[idx % len(spotlight)]
            assignments.append({
                'leadId': str(lead.get('id') or f'lead_{idx+1}'),
                'actorId': actor['actorId'],
                'purpose': 'initial_information_vector',
                'canonical': False,
                'visibility': 'gm_planning',
            })
    count = len(spotlight)
    prepared['partyIntegration'] = {
        'version': 'party_scenario_integration_v1',
        'partySize': count,
        'partySizeBand': 'solo' if count <= 1 else ('small' if count <= 3 else 'group'),
        'spotlightOrder': spotlight,
        'leadAssignments': assignments,
        'pressureScale': max(1, (count + 1) // 2),
        'principle': 'The scenario is adapted to the actual table without changing hidden truth merely to flatter the party.',
    }
    return prepared

def generation_preview(intent: dict[str, Any], world: PackRecord, scenario: PackRecord, ruleset_id: str) -> dict[str, Any]:
    foundry = (scenario.game or {}).get('campaignFoundry') if isinstance((scenario.game or {}).get('campaignFoundry'), dict) else {}
    world_foundry = (world.game or {}).get('worldFoundry') if isinstance((world.game or {}).get('worldFoundry'), dict) else {}
    return {
        'version': 'automatic_rich_game_generation_v1',
        'intent': deepcopy(intent),
        'world': {'id': world.id, 'title': world.title, 'regions': len(world_foundry.get('regions') or []), 'factions': len(world_foundry.get('factions') or [])},
        'scenario': {
            'id': scenario.id, 'title': scenario.title,
            'fronts': len(foundry.get('fronts') or []),
            'beats': len(foundry.get('narrativeBeats') or []),
            'routes': len(foundry.get('contingencyRoutes') or []),
            'leads': len(foundry.get('leadWeb') or []),
            'entries': len(foundry.get('entryFrames') or []),
            'hiddenTruth': bool(foundry.get('hiddenTruth')),
        },
        'rulesetId': ruleset_id,
        'completeMinimum': all([
            len(world_foundry.get('regions') or []) >= 3,
            len(world_foundry.get('factions') or []) >= 3,
            len(foundry.get('fronts') or []) >= 2,
            len(foundry.get('contingencyRoutes') or []) >= 2,
            bool(foundry.get('hiddenTruth')),
            bool(foundry.get('entryFrames')),
        ]),
    }
