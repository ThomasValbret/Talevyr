"""Lot 6 launch policies shared by API, preparation and local fallbacks."""
from copy import deepcopy
import random


def embedding_defaults(plan, primary):
    row = deepcopy(plan) if isinstance(plan, dict) else {}
    row.setdefault('enabled', True)
    inherit = row.get('inheritPrimary', not row.get('provider'))
    if inherit:
        for key in ('provider', 'baseUrl', 'apiKeyEnv'):
            row[key] = str(primary.get(key) or '')
    row['inheritPrimary'] = bool(inherit)
    if row.get('provider') == 'openai' and not row.get('model'):
        row['model'] = 'text-embedding-3-small'
    # A chat model is never silently sent to the embeddings endpoint. For local
    # providers the model must be available in the provider's inventory.
    row.setdefault('model', '')
    row.setdefault('instantiation', 'provider_vectors_v1')
    row.setdefault('topK', 6)
    row.setdefault('chunkSize', 900)
    return row


STYLES = ('social', 'mission', 'journey', 'mystery')
FR = {
    'social': ('Faire connaissance', 'Vous avez un moment pour prendre vos repères et parler aux personnes présentes. Chacun peut expliquer ce qui l’amène ici, poser une question ou observer les lieux.', 'Nouer un premier contact et décider de la suite ensemble.'),
    'mission': ('Préparer la suite', 'Avant de vous engager, vous pouvez mettre en commun vos intentions, examiner les informations disponibles et préparer votre départ. Aucun danger immédiat ne vous oblige à agir dans la précipitation.', 'Clarifier votre mission, vos moyens et vos motivations.'),
    'journey': ('À l’arrivée', 'Votre groupe arrive sur place. Vous pouvez décrire votre arrivée, vous orienter, chercher un interlocuteur ou faire une première reconnaissance. Prenez le temps de décider de votre approche.', 'Se repérer et choisir où commencer.'),
    'mystery': ('Les premières questions', 'Quelque chose mérite votre attention, mais rien ne vous force encore à intervenir. Commencez par établir ce que vous cherchez, confronter vos connaissances et choisir une piste à examiner.', 'Définir une première piste et recueillir des informations.'),
}
EN = {
    'social': ('First encounters', 'There is time to get your bearings and speak with those present. Each character can explain what brings them here, ask a question or observe the surroundings.', 'Make a first contact and decide together what comes next.'),
    'mission': ('Making preparations', 'Before committing, you can compare intentions, review the available information and prepare to set out. No immediate threat forces a hurried decision.', 'Clarify your mission, resources and motivations.'),
    'journey': ('On arrival', 'Your group arrives. Describe your approach, get your bearings, find someone to talk to or explore the surroundings. There is time to decide how to proceed.', 'Get your bearings and choose where to begin.'),
    'mystery': ('First questions', 'Something deserves your attention, but nothing forces immediate intervention. Establish what you seek, compare your knowledge and choose a lead to investigate.', 'Choose an initial lead and gather information.'),
}


def prepare_opening(scene, prepared, style, language, seed):
    style = str(style or 'standard')
    if style == 'standard':
        style = random.Random(seed).choice(STYLES)
    scene['openingStyle'] = style
    if style not in STYLES:
        return
    title, text, objective = (FR if str(language).startswith('fr') else EN)[style]
    # Keep the planned crisis for later; do not retain a live decompression timer
    # while merely replacing its prose with a peaceful introduction.
    prepared['deferredOpeningPressure'] = {'objective': scene.get('objective'), 'danger': scene.get('danger'), 'tags': deepcopy(scene.get('tags', []))}
    scene.update(objective=objective, danger='', threat=0, flowMode='free', tags=[t for t in scene.get('tags', []) if t not in {'combat','countdown','alarm','pursuit','stealth','infiltration','heist'}])
    prepared['openingStyle'] = style
    prepared['openingContract'] = 'No immediate crisis or countdown in the first scene. Give the group time to orient, introduce themselves and choose an approach. Planned threats remain later possibilities, triggered by fictional events, never silence.'
    prepared['onboardingFrame'] = {'title': title, 'text': f"{scene.get('location', '')}\n\n{text}", 'location': scene.get('location',''), 'objective': objective, 'certainty': 'framed', 'openingStyle': style}


def opening_instruction(state):
    language = str(state.get('config', {}).get('language', 'fr'))
    style = state.get('config', {}).get('openingStyle', 'standard')
    return ('All human-readable JSON values and narration must be in ' + ('French' if language.startswith('fr') else 'English') + '. Keep JSON keys and proper names unchanged. Opening style: ' + str(style) + '. ' + str(state.get('preparedScenario', {}).get('openingContract', 'Respect the authored opening.')))


def connection_fields(primary, override):
    from core.provider_contracts import provider_default_api_base_url, provider_default_api_key_env
    provider=str(override.get('provider') or primary.get('provider') or '')
    same_provider=provider==str(primary.get('provider') or '')
    base=str(override.get('baseUrl') or (primary.get('baseUrl') if same_provider else '') or provider_default_api_base_url(provider) or '')
    primary_base=str(primary.get('baseUrl') or provider_default_api_base_url(str(primary.get('provider') or '')) or '')
    share=same_provider and base.rstrip('/')==primary_base.rstrip('/')
    return {'provider':provider,'baseUrl':base,'apiKeyEnv':str(override.get('apiKeyEnv') or (primary.get('apiKeyEnv') if share else '') or provider_default_api_key_env(provider) or '')}
