"""Strict long-run plan validator and evidence checks (no provider/network)."""
import re

FAMILIES={'opening_recall','world_geography','world_history','npc_knowledge','human_dialogue',
          'relationship_return','private_other','decline_hook','alternative','movement',
          'rule_resolution','time_passage','commitment','recall_partial','resume_recall'}

def require(condition,message):
    if not condition:raise RuntimeError(message)

def validate_long_scenes(scenes):
    require(isinstance(scenes,list) and 24<=len(scenes)<=60,'24–60 explicit steps per world required')
    names=set();families=set();who=set();restores=0
    for step in scenes:
        require(isinstance(step,dict) and set(step)<={'name','family','who','kind','expression','text',
                'expectedFacts','expect','expectRole','targetActorId','restoreBefore','rollId'},'Invalid step fields')
        name=step.get('name')
        require(isinstance(name,str) and re.fullmatch(r'[a-z0-9_-]{1,60}',name) and name not in names,'Unsafe or duplicate step name')
        names.add(name);family=step.get('family');families.add(family)
        require(family in FAMILIES,'Unknown test family')
        actor=step.get('who');require(actor in {'owner','player'},'Invalid seat');who.add(actor)
        kind=step.get('kind')
        require(kind in {'scene','private_question','roll'},'Invalid step kind')
        require(step.get('expression') in {'roleplay_utterance','declared_intent','table_talk'},'Explicit expression required')
        text=step.get('text')
        require(isinstance(text,str) and 0<len(text.strip())<=2000 and '{{' not in text and 'TODO' not in text,'Grounded text required; no placeholder')
        facts=step.get('expectedFacts')
        require(isinstance(facts,list) and facts and all(isinstance(x,str) and x.strip() and '{{' not in x for x in facts),'Expected facts required')
        require(step.get('expect') in {'provider','local'},'Explicit provider/local expectation required')
        role=step.get('expectRole')
        require((step['expect']=='provider' and role in {'gm_presenter','npc_director','rules_arbiter','companion_director'}) or
                (step['expect']=='local' and role is None),'Exact role required for a provider step')
        target=step.get('targetActorId')
        require(target is None or (kind=='scene' and isinstance(target,str) and 0<len(target)<=200),'Invalid addressed actor')
        require('restoreBefore' not in step or type(step['restoreBefore']) is bool,'Invalid restore flag')
        restores+=int(step.get('restoreBefore',False))
        if kind=='roll':
            require(isinstance(step.get('rollId'),str) and step['rollId'],'Explicit roll ID or sole_pending required')
        else:
            require('rollId' not in step,'Roll ID on non-roll step')
        if kind=='private_question':
            require(text.strip().endswith('?') and step['expect']=='local','Private knowledge query is deterministic')
        if family=='human_dialogue':
            require(kind=='scene' and target and step['expect']=='local' and step['expression']=='roleplay_utterance','Human dialogue must be addressed and unbilled')
    require(families>=FAMILIES and who=={'owner','player'} and restores>=2,'Missing test families, seats or two restore checkpoints')
    require(scenes[-1]['family']=='resume_recall' and scenes[-1].get('restoreBefore'),'Last step must recall after restoration')
    return scenes

def verify_step(step,attempts,before,after,receipt):
    require(after['worldPrep']['worldContentFingerprint']==before['worldPrep']['worldContentFingerprint'],'World seal changed')
    old=before.get('history',[]);new=after.get('history',[])
    # Compare identities rather than assuming an unbounded history.
    old_ids={r.get('id') for r in old if r.get('id')}
    if old_ids:
        delta=[r for r in new if r.get('id') not in old_ids]
    else:
        delta=new[len(old):]
    sources=[str(r.get('source') or '') for r in delta]
    provenance=(receipt.get('result') or {}).get('provenance')
    require(provenance!='fallback' and not any('fallback' in s or 'provider_unavailable' in s or 'minimum_continuity' in s for s in sources),'Narrative degraded; stop and review')
    if step['expect']=='provider':
        require(any(r['phase']==step['expectRole'] for r in attempts),'Expected real role absent; validation probe alone is insufficient')
        require(any(r.get('type') in {'gm','npc','ai'} and r.get('text') and ('provider' in str(r.get('source') or '') or 'openai' in str(r.get('source') or '')) for r in delta) or provenance=='provider','Provider answer not attested in history/receipt')
    else:
        require(not attempts,'Unexpected inference on deterministic step')
    if step['kind']=='private_question':
        require((receipt.get('result') or {}).get('kind')=='private_answer','Private answer missing')
    return {'newHistoryRows':len(delta),'attempts':len(attempts),'semanticVerdict':'unreviewed'}
