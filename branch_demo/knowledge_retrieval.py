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
           'ignore':'uncertainty','ignorer':'uncertainty','ignorait':'uncertainty','ignoree':'uncertainty',
           'incertain':'uncertainty','incertaine':'uncertainty','incertains':'uncertainty','incertaines':'uncertainty',
           'unknown':'uncertainty','uncertain':'uncertainty','inconnu':'uncertainty','inconnue':'uncertainty',
           'photographie':'photo','photographier':'photo','photograph':'photo','photographing':'photo','photographia':'photo',
           'observation':'observe','observations':'observe','observee':'observe','observes':'observe',
           'route':'path','sentier':'path','chemin':'path','passage':'path','path':'path','trail':'path',
           'dernier':'recency','derniere':'recency','derniers':'recency','dernieres':'recency',
           'recent':'recency','recemment':'recency','recentement':'recency','last':'recency','recently':'recency',
           'deduit':'inference','deduction':'inference','inference':'inference',
           'humide':'humid','humidite':'humid','wet':'humid','damp':'humid','moist':'humid',
           'trace':'trace','track':'trace','trail':'trace','objectif':'objective','mission':'mission'}


def words(text):
    value = unicodedata.normalize('NFKD', re.sub(r"['’`]+", ' ', str(text).lower())).encode('ascii','ignore').decode()
    # Apostrophes and hyphens separate words in French contractions and
    # compounds: "qu'Aster" must tokenize as "aster", not "quaster".
    value = re.sub(r"['`]+", ' ', value).replace('-', ' ')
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


def concise_evidence(entries, question, *, limit=1, uncertainty_only=False, exclude_uncertainty=False):
    """Return only the strongest sentence-level evidence for a private query.

    Retrieval sources may be long observed scenes. Keeping the excerpts narrow
    prevents a question about one fact from dumping an opening or a biography.
    """
    query = words(question)
    candidates = []
    for entry_order, row in enumerate(entries):
        text = str(row.get('text') or '')
        sentences = [part.strip() for part in re.split(r'(?<=[.!?])\s+', text) if len(part.strip()) >= 20]
        evidence_units = []
        for sentence_order, sentence in enumerate(sentences):
            excerpt = sentence
            following = sentences[sentence_order + 1].lstrip('«“”»\" ') if sentence_order + 1 < len(sentences) else ''
            if following and re.match(r'^(?:il|elle|ils|elles|ce chemin|cette voie|ce qui|mon d[ée]duit|ma d[ée]duction|sa d[ée]duction|cela|it|they|this path|my inference|my guess)\b', following, re.I):
                excerpt += ' ' + following
            evidence_units.append((sentence_order, excerpt))
        best_for_entry = None
        unknown_for_entry = None
        for sentence_order, sentence in evidence_units:
            sentence_words = words(sentence)
            has_uncertainty = 'uncertainty' in sentence_words
            if uncertainty_only and not has_uncertainty:
                continue
            if exclude_uncertainty and has_uncertainty:
                continue
            overlap = query & sentence_words
            # A shared location/person token is not evidence for a more
            # specific question (for example, "which access code?" cannot be
            # answered by a sentence that merely mentions the maintenance
            # bay). Require meaningful coverage before presenting a sentence
            # as an answer; otherwise the caller must say the fact is unknown.
            required_overlap = 1 if uncertainty_only else (3 if len(query) >= 5 else 2)
            if uncertainty_only and 'uncertainty' not in overlap:
                continue
            if uncertainty_only and not (overlap - {'uncertainty'}):
                continue
            if not overlap or len(overlap) < required_overlap or (not uncertainty_only and len(overlap) / max(1, len(query)) < 0.25):
                continue
            score = len(overlap) * 4 + len(overlap) / max(1, len(query))
            candidate = (score, -entry_order, -sentence_order, row, sentence)
            if best_for_entry is None or candidate[:3] > best_for_entry[:3]:
                best_for_entry = candidate
        if best_for_entry is not None:
            candidates.append(best_for_entry)
    candidates.sort(key=lambda item: item[:3], reverse=True)
    result = []
    seen = set()
    for _, _, _, row, sentence in candidates:
        key = re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', unicodedata.normalize('NFKD', sentence.lower()).encode('ascii', 'ignore').decode())).strip()
        if not key or key in seen:
            continue
        seen.add(key)
        result.append({**row, 'text': sentence[:700]})
        if len(result) >= max(1, int(limit)):
            break
    return result


def narration_entries(history, *, french=True):
    """Caller must filter history using the seat/actor permissions first.

    A player declaration is a proposal, not a fact. Committed GM narration and
    witnessed companion replies are eligible; companion claims remain attributed
    testimony. Questions/options remain context, not independent claims.
    """
    rows=[];seen=set()
    excluded={'intent_arbitration','recipient_clarification_request','human_social_result',
              'human_facilitated','human_gm','human_gm_ai_team','co_gm_ai_support','conversation_fallback',
              'provider_unavailable_notice','fault_containment_minimum_continuity',
              'physical_world_exposition','social_world_exposition'}
    for event in history:
        source = str(event.get('source') or '')
        details = event.get('details') if isinstance(event.get('details'), dict) else {}
        companion_reply = event.get('type') == 'ai' and details.get('messageClass') == 'conversation_response'
        if (event.get('type') != 'gm' and not companion_reply) or source.split(':', 1)[0] in excluded or details.get('messageClass') == 'service_notice':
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
        companion = companion_reply
        speaker = str(event.get('speaker') or '').strip()
        title = (('Parole de ' + speaker) if companion and french else ('Words of ' + speaker) if companion else ('Récit observé' if french else 'Observed scene'))
        rows.append({'id':'narration:'+key,'title':title,
                     'text':'\n\n'.join(paragraphs),'source':'observed_companion' if companion else 'observed_narration','tags':[]})
    return rows
