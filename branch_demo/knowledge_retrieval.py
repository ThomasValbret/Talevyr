"""Deterministic retrieval over already-authorized character evidence.

No raw scenario secrets, new facts, model calls or repeated dice rolls. The
same evidence is returned for a paraphrase; unsupported questions stay unknown.
"""
import hashlib
import re
import unicodedata

STOP = set('les des une que qui est dans pour avec par sur sous aux ces cette cet cela celui celle ceux tant comme entre apres avant vers aussi suis sont etre avoir deja sais savoir connais connaissais connaissait connaissez pourquoi comment quand quel quels quelle quelles mon mes ton tes son ses nos vos leur leurs nous vous moi toi ici venu venue venus faire fait peux peut dois donc puis plus tres rien ainsi dont votre notre alors the and this that what have has had was were does did why how when where which with from about into onto before after your our their can could would should know knows known been being only some any'.split())
ALIASES = {'professeur':'profession', 'professeure':'profession', 'professor':'profession', 'metier':'profession',
           'biographie':'biography','passe':'biography','histoire':'biography','souvenir':'biography',
           'photographie':'photo','photographier':'photo','photograph':'photo','photographing':'photo','photographia':'photo',
           'humide':'humid','humidite':'humid','wet':'humid','damp':'humid','moist':'humid',
           'trace':'trace','track':'trace','trail':'trace','objectif':'objective','mission':'mission'}


def words(text):
    value = unicodedata.normalize('NFKD', str(text)).encode('ascii','ignore').decode().lower()
    result = set()
    for token in re.findall(r'[a-z0-9]{3,}', value):
        if token in STOP:
            continue
        # Light plural normalization only; no arbitrary substring stemming.
        singular = token[:-1] if token.endswith('s') and len(token)>4 and not token.endswith('ss') else token
        result.add(ALIASES.get(singular, singular))
    return result


def topic(text):
    value = unicodedata.normalize('NFKD', str(text)).encode('ascii','ignore').decode().lower()
    if re.search(r'pourquoi.{0,60}(ici|venu)|why.{0,60}(here|came)|ce qui m.amene', value):
        return ('mission','biography')
    if re.search(r'mon (histoire|passe|enfance)|ma biographie|my (history|past|biography)|connaissais.{0,80}avant',value):
        return ('biography','mission')
    if re.search(r'^(?:quelles sont |rappelle.moi )?mes competences[ ?.!]*$|^(?:quel est )?mon metier[ ?.!]*$|^my (skills|profession)[ ?.!]*$',value):
        return ('profession',)
    return ()


def select(entries, text, topic_id=''):
    if topic_id:
        return [r for r in entries if r['id']==topic_id]
    preferred = topic(text)
    if preferred:
        return [r for key in preferred for r in entries if r['id']==key]
    query = words(text)
    if not query:
        return []
    scored = []
    for order, row in enumerate(entries):
        body = words(row['text'])
        labels = words(' '.join([row['title'],*row.get('tags',[])]))
        overlap = query & (body | labels)
        # Actor names alone do not answer a question about a specific object.
        if not overlap:
            continue
        coverage = len(overlap) / len(query)
        if len(query)>=3 and len(overlap)<2 and coverage<.5:
            continue
        score = len(query & body)*3 + len(query & labels) + coverage
        scored.append((score, order, row))
    return [r for _,_,r in sorted(scored,key=lambda x:(-x[0],-x[1]))[:3]]


def narration_entries(history, *, french=True):
    """Caller must filter history using the seat/actor permissions first.

    A player declaration is a proposal, not a fact. Only committed GM narration
    and explicit opening text are eligible. Questions/options remain context,
    not independent claims, and source text is preserved verbatim.
    """
    rows=[];seen=set()
    excluded={'intent_arbitration','recipient_clarification_request','human_social_result',
              'human_facilitated','human_gm','human_gm_ai_team','co_gm_ai_support','conversation_fallback',
              'provider_unavailable_notice'}
    for event in history:
        source = str(event.get('source') or '')
        if event.get('type')!='gm' or source.split(':', 1)[0] in excluded or (event.get('details') or {}).get('messageClass') == 'service_notice':
            continue
        text=str(event.get('text') or '').strip()
        if not text or len(text)<50 or '<gm_' in text:
            continue
        key=hashlib.sha256(text.encode()).hexdigest()[:20]
        if key in seen:continue
        seen.add(key)
        # Use substantive paragraphs; the closing menu is not an acquired fact.
        paragraphs=[p.strip() for p in re.split(r'\n\s*\n',text) if p.strip() and not p.strip().endswith('?')]
        if not paragraphs:continue
        rows.append({'id':'narration:'+key,'title':('Récit observé' if french else 'Observed scene'),
                     'text':'\n\n'.join(paragraphs),'source':'observed_narration','tags':[]})
    return rows
