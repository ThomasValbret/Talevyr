"""Conservative, bilingual hints. No generated prose can authorize an outcome."""
import re
import unicodedata


def normalized(text):
    return re.sub(r'[^a-z0-9 ]', ' ', ''.join(c for c in unicodedata.normalize('NFKD', str(text).lower()) if not unicodedata.combining(c)))



def without_question_clauses(text):
    """A question is not an asserted act; a preceding sentence stays intact."""
    return re.sub(r'[^.!?;\n]*\?', ' ', str(text or ''))


def asserted_text(text):
    """Keep affirmative clauses; a negated verb is not an action.

    This is a conservative hint, not a language model or a permission check.
    In particular 'sans le menacer' must never become intimidation, while the
    positive clause in 'je ne frappe pas, mais je fouille' remains available.
    """
    raw = str(text).lower().replace('’', "'")
    # Quoted acts, refusals, plans and orders to another actor are not an act
    # performed by the speaker. Keep later affirmative clauses independently.
    raw = re.sub(r'«[^»]*»|“[^”]*”|"[^"]*"', ' ', raw)
    raw = without_question_clauses(raw)
    clauses = re.split(r'[.!?;,\n]|\b(?:mais|puis|ensuite|but|then)\b', raw)
    result = []
    for clause in clauses:
        value = normalized(clause)
        if re.search(r'\b(?:demain|plus tard|un jour|tomorrow|later|one day)\b', value):
            continue
        if re.search(r'\b(?:renonce|renoncer|refuse|refuser|evite|eviter|abandonne|refuse to|decline|avoid|give up)\b', value):
            continue
        if re.search(r'\b(?:je demande|je propose|je dis|i ask|i tell|i suggest|je vais|je voudrais|j aimerais|i will|i would|si je|if i)\b', value):
            continue
        value = re.split(r'\b(?:sans|without)\b', value, maxsplit=1)[0]
        if re.search(r'\b(?:ne|n)\b.{0,60}\b(?:pas|jamais|plus|aucun)\b|\b(?:not|never|don t|doesn t|won t|cannot)\b', value):
            continue
        result.append(value)
    return ' '.join(result)


def contains_terms(text, terms):
    value = ' ' + ' '.join(normalized(text).split()) + ' '
    return any(' ' + ' '.join(normalized(term).split()) + ' ' in value for term in terms)


# Full words, with explicit French and English forms. Avoid broad stems: lie is
# a verb, not an occurrence in atelier, anomalie, escalier or chevalier.
VERBS = {
    'attack': ('attack','attacks','strike','hit','shoot','stab','fight','attaque','attaquer','frappe','frapper','brise','briser','arrache','arracher','poignarde','etrangle','assomme','desarme','saisis','agrippe','grab','donner un coup','donne un coup','tire sur'),
    'parley': ('convince','persuade','bargain','negotiate','intimidate','threaten','deceive','mislead','lie','convaincs','convainc','convaincre','persuade','persuader','negocie','negocier','intimide','intimider','menace','menacer','mens','mentir','trompe','tromper','soutire','soutirer','extorque','chantage'),
    'search': ('search','investigate','inspect','study','scan','track','cherche','chercher','fouille','fouiller','inspecte','inspecter','enquete','etudie','etudier','analyse','analyser','scrute','scruter'),
    'sneak': ('sneak','hide','creep','slip','me cache','se cache','me faufile','se faufile','discretement','furtivement','furtif'),
    'climb': ('climb','jump','leap','swing','grimpe','grimper','escalade','escalader','saute','sauter','franchis'),
    'resist': ('resist','brace','withstand','endure','resiste','resister','encaisse','tient bon'),
    'cast_power': ('cast','channel','invoke','spell','lance un sort','invoque','incantation','canalise'),
    'use_technique': ('repare','reparer','programme','programmer','repair','repairs','program','emploie ma technique','utilise ma technique'),
    'recover': ('me repose','nous reposons','recupere mes forces','recuperer de l effort','rest','rests','recover my strength'),
    'move': ('me rends','nous rendons','quittons','je quitte','je pars','nous partons','i leave','we leave','i go','we go'),
}


def asserted_route_movement(text):
    """Two ordinary first-person present verbs with an explicit destination.

    This is an intention hint, never arrival evidence. Reuse the assertion
    filter so questions, plans, negations and reported speech stay excluded.
    """
    value=' '.join(asserted_text(text).split())
    return bool(re.search(
        r'\bje (?:me deplace|me dirige)(?: (?:calmement|prudemment|lentement|rapidement|directement))? '
        r'(?:jusqu (?:a|au|aux)|vers|a|au|aux|en direction de) [a-z0-9]',value))


def intent_kind(text):
    value = asserted_text(text)
    for kind, terms in VERBS.items():
        if contains_terms(value, terms):
            return kind
    return 'move' if asserted_route_movement(text) else 'freeform'


def uncertain_action(text):
    return intent_kind(text) not in {'freeform', 'move', 'recover'} or contains_terms(asserted_text(text),
        ('force','forcer','crochette','crocheter','pick the lock','break the lock'))


def protected_information(text):
    # Asking for directions or ordinary context is not a contested secret.
    return contains_terms(asserted_text(text), ('secret','secrets','code secret','password','mot de passe','combinaison du coffre'))


def decisive_action(text):
    text = asserted_text(text)
    # The decisive gesture takes precedence over a preparatory observation.
    if re.search(r'\b(brise|briser|arrache|arracher|frappe|frapper|attaque|attaquer|poignarde|etrangle|assomme|desarme|saisis|agrippe|grab|strike|hit|stab)\b|donner un coup|donne un coup|tire sur', text):
        return 'attack'
    return ''


def physical_declaration(text):
    """A present-tense first-person gesture can be an action without a roll.

    Keep quoted speech, plans and negations as speech; this only fixes clearly
    described acts accidentally interpreted as a vocative before a comma.
    """
    raw = str(text or '').strip()
    if raw.startswith(('"', '«')):
        return False
    value = asserted_text(raw)
    if intent_kind(text) in {'move', 'recover'}:
        return True
    if re.search(r'\b(?:je dis|je demande|je propose|i say|i ask|i propose)\b', value):
        return False
    return bool(re.search(r'\b(?:je (?:(?:te |lui |vous |leur )?(?:prends|donne|depose|ramasse|ouvre|ferme|repare|teste|installe|quitte|remets)|me rends)|j (?:ouvre|installe)|i (?:take|give|place|open|close|repair|test|leave))\b', value))


def named_target(state, actor_id, text):
    """Only a unique, currently present actor name; never guess ambiguous pronouns."""
    text = ' ' + normalized(text) + ' '
    location = state.get('scene', {}).get('location', '')
    matches = []
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for actor in state.get('actors', {}).get(bucket, []):
            if actor.get('id') == actor_id or actor.get('currentLocation', location) != location:
                continue
            name = normalized(actor.get('name', '')).strip()
            if name and re.search(r'\b' + re.escape(name) + r's?\b', text):
                matches.append(actor['id'])
    return matches[0] if len(matches) == 1 else ''


def roll_reason(language, kind='check'):
    fr = str(language).startswith('fr')
    names = {'attack':('Affrontement','Confrontation'), 'parley':('Influence sur un interlocuteur','Influencing another character'),
             'search':('Recherche d’un indice difficile à repérer','Searching for a difficult clue'), 'sneak':('Discrétion','Stealth'),
             'climb':('Franchissement d’un obstacle','Overcoming an obstacle'), 'resist':('Résistance à une menace','Resisting a threat'),
             'cast_power':('Utilisation d’un pouvoir','Using a power')}
    name = names.get(kind, ('Tentative incertaine','Uncertain attempt'))[0 if fr else 1]
    return (name + ' : le résultat dépend du jet indiqué. En cas d’échec, la tentative peut être refusée ou compliquée ; une blessure exige un danger physique. Lancez les dés quand vous êtes prêt.' if fr else
            name + ': resolve using the check shown. Failure may mean refusal or a complication; injury requires physical danger. Roll when you are ready.')
