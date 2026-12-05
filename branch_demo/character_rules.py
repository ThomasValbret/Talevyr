"""Talevyr character templates: world vocabulary, rule math, validated actor sheets.

The five dice families are internal templates, not complete commercial rulebooks.
Canonical skill IDs let existing actions operate on different setting lexicons.
"""
from copy import deepcopy
import random
import re
import unicodedata
from branch_demo.rules_profiles import canonical_rules_profile

VERSION = 'talevyr_sheet_v1'
STATS = ('might', 'agility', 'grit', 'wits', 'presence')
SKILLS = {'combat':'might', 'athletics':'agility', 'perception':'wits', 'investigation':'wits',
          'stealth':'agility', 'social':'presence', 'survival':'grit', 'resistance':'grit',
          'support':'presence', 'special':'wits'}
ACTIONS = {'mislead':'social','command':'social','feed':'stealth','climb':'athletics','attack':'combat','defend':'resistance','move':'athletics','maneuver':'athletics',
           'observe':'perception','search':'investigation','study':'investigation','sneak':'stealth',
           'parley':'social','recover':'survival','resist':'resistance','assist':'support',
           'protect':'resistance','interact':'investigation','cast_power':'special','use_technique':'special'}
SETTINGS = {
 'fantasy': (['Armes','Athlétisme','Vigilance','Savoirs','Discrétion','Négociation','Survie','Résistance','Entraide','Arts du monde'],
             ['Éclaireur','Érudit','Soigneur','Émissaire','Garde'], 'matériel de voyage', 'Apprentissage', 'Concentration', 'Effort'),
 'science_fiction': (['Combat et tir','Mobilité','Capteurs et vigilance','Sciences et diagnostic','Infiltration','Diplomatie','Survie en milieu hostile','Résilience','Coordination','Systèmes et ingénierie'],
             ['Pilote','Ingénieur','Scientifique','Médecin','Officier de sécurité'], 'terminal et matériel de terrain', 'Certification', 'Assistance instrumentale', 'Charge technique'),
 'cyberpunk': (['Combat urbain','Mobilité','Surveillance','Analyse de données','Infiltration','Contacts','Survie urbaine','Résilience','Coordination','Interfaces et réseaux'],
             ['Technicien réseau','Médiateur','Enquêteur','Médecin','Agent de sécurité'], 'terminal et matériel urbain', 'Spécialisation', 'Routine assistée', 'Charge technique'),
 'realistic': (['Combat','Mobilité','Observation','Enquête','Discrétion','Relations sociales','Survie','Sang-froid','Coopération','Expertise professionnelle'],
             ['Enquêteur','Médecin','Journaliste','Technicien','Secouriste'], 'matériel professionnel', 'Expérience', 'Préparation méthodique', 'Effort'),
 'gothic': (['Affrontement','Mobilité','Vigilance','Enquête','Discrétion','Influence','Survie','Maîtrise de soi','Relations','Savoirs interdits'],
             ['Émissaire','Enquêteur','Archiviste','Protecteur','Informateur'], 'effets personnels et documents', 'Réseau', 'Volonté concentrée', 'Effort'),
 'steampunk': (['Combat','Mobilité','Observation','Diagnostic mécanique','Discrétion','Négociation','Survie','Résistance','Coordination','Ingénierie'],
             ['Mécanicien','Pilote','Enquêteur','Diplomate','Médecin'], 'outillage de terrain', 'Savoir-faire', 'Réglage de précision', 'Effort'),
}
# native id, default label, canonical stat. Other labels may be specified by the world/scenario.
ATTRS = {
 'd20': [('strength','Force','might'),('dexterity','Adresse','agility'),('constitution','Endurance','grit'),('intelligence','Analyse','wits'),('wisdom','Vigilance','wits'),('charisma','Présence','presence')],
 'd100': [('strength','Force','might'),('constitution','Endurance','grit'),('will','Volonté','presence'),('dexterity','Adresse','agility'),('composure','Aisance','presence'),('size','Gabarit','might'),('intelligence','Raisonnement','wits'),('education','Savoirs','wits')],
 'd10_pool': [('strength','Force','might'),('dexterity','Adresse','agility'),('stamina','Endurance','grit'),('charisma','Présence','presence'),('manipulation','Influence','presence'),('composure','Sang-froid','grit'),('intelligence','Analyse','wits'),('wits','Vigilance','wits'),('resolve','Détermination','grit')],
}
for _family in ('2d6','d6'):
    ATTRS[_family] = list(zip(STATS,['Puissance','Mobilité','Résilience','Analyse','Influence'],STATS))
# min,max,step,budget,growth,primaryMin,secondaryMin
SCALES = {'d20':(8,18,1,24,2,12,10), 'd100':(20,80,5,32,2,50,35),
          'd10_pool':(1,5,1,9,1,3,2), '2d6':(-1,3,1,8,1,1,0), 'd6':(0,4,1,8,1,2,1)}
NATIVE_SKILLS = {
 'd20': ['strength','dexterity','wisdom','intelligence','dexterity','charisma','wisdom','constitution','charisma','intelligence'],
 'd100': ['strength','dexterity','intelligence','education','dexterity','composure','size','constitution','will','education'],
 'd10_pool': ['strength','dexterity','wits','intelligence','dexterity','manipulation','stamina','resolve','charisma','composure'],
}


def slug(value):
    value=unicodedata.normalize('NFKD',str(value)).encode('ascii','ignore').decode().lower()
    return re.sub('[^a-z0-9]+','_',value).strip('_')[:64]


def sync_health(actor):
    """The existing harm counter owns health; the sheet is its projection.

    Packs may express a longer health bar than their harm track. Preserve that
    scale while projecting damage, rather than letting the bar stay full.
    """
    harm = max(0, int(actor.get('harm') or 0))
    ceiling = max(1, int(actor.get('maxHarm') or 1))
    for row in actor.get('resources', []):
        if row.get('id') == 'health':
            maximum = max(1, int(row.get('max') or row.get('default') or ceiling))
            row['current'] = max(0, maximum - (min(harm, ceiling) * maximum + ceiling - 1) // ceiling)
    if isinstance(actor.get('rulesSheet'), dict):
        actor['rulesSheet']['resourceTracks'] = deepcopy(actor.get('resources') or [])


def integer(value, label, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{label} doit être un entier entre {low} et {high}.')
    return value


def profession(label, setting, details=None, *, skill_ids=None):
    d=deepcopy(details or {}); key=slug(label); primary='wits'
    for words,stat in [(('guard','garde','sold','fighter','warrior','guerrier','security','securite','mercen','marshal','hunter','chasseur','predator'),'might'),
                       (('pilot','scout','eclaireur','rogue','roublard','rodeur','ranger','infiltr','runner','voleur'),'agility'),
                       (('diplom','emiss','medi','broker','court','journal','envoy'),'presence'),
                       (('warden','protect','surviv','secour'),'grit')]:
        if any(w in key for w in words): primary=stat; break
    primary=d.get('primary',primary); secondary=d.get('secondary','grit' if primary!='grit' else 'presence')
    if primary not in STATS or secondary not in STATS: raise ValueError('Caractéristique de métier inconnue.')
    trained=[s for s,stat in SKILLS.items() if stat==primary][:2]
    for words,skills in [(('engineer','ingenieur','mecan','mechan','techn','reseau','hacker'),['special','investigation']),
                         (('medic','soign','doctor','physic','healer'),['support','survival']),
                         (('mage','wizard','sorc','pretre','priest'),['special','investigation']),
                         (('scout','rogue','roublard','rodeur','ranger','eclaireur','voleur','infiltr'),['stealth','perception']),
                         (('pilot',),['athletics','special'])]:
        if any(w in key for w in words): trained=skills; break
    trained=d.get('trainedSkills',trained)
    allowed = set(SKILLS) if skill_ids is None else set(skill_ids)
    if not isinstance(trained,list) or not trained or any(s not in allowed for s in trained): raise ValueError('Compétences de métier invalides.')
    return {'id':str(d.get('id') or key),'label':str(label)[:80],'primary':primary,'secondary':secondary,
            'trainedSkills':list(dict.fromkeys(trained))[:3], 'minimums':d.get('minimums') or {},
            'species':d.get('species') or [],'equipment':d.get('equipment') or [SETTINGS[setting][2]],
            'description':str(d.get('description') or '')[:700], 'abilities':d.get('abilities') or []}


def _definition_id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,63}', value):
        raise ValueError('Identifiant mécanique invalide.')
    return value


def _definition_text(value, label, maximum=100):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f'{label} invalide.')
    return value.strip()


def _custom_definitions(options, style):
    """Compile data-only vocabulary. Canonical action IDs remain the runtime ABI."""
    attrs = options.get('attributes')
    if 'attributes' in options:
        if not isinstance(attrs, list) or not 5 <= len(attrs) <= 16:
            raise ValueError('Définissez entre 5 et 16 caractéristiques.')
        compiled = []
        for row in attrs:
            if not isinstance(row, dict) or set(row) - {'id','name','stat','description'}:
                raise ValueError('Définition de caractéristique invalide.')
            key = _definition_id(row.get('id'))
            stat = row.get('stat')
            if stat not in STATS or (key in STATS and key != stat):
                raise ValueError('Pont de caractéristique canonique invalide.')
            compiled.append({'id':key,'name':_definition_text(row.get('name'),'Nom de caractéristique'),
                             'stat':stat,'description':str(row.get('description') or '')[:600]})
        if len({a['id'] for a in compiled}) != len(compiled) or {a['stat'] for a in compiled} != set(STATS):
            raise ValueError('Caractéristiques dupliquées ou pont canonique incomplet.')
        attrs = compiled
    skills = [{'id':k,'name':n,'stat':v} for (k,v),n in zip(SKILLS.items(),style[0])]
    supplied = options.get('skills') or []
    if not isinstance(supplied, list) or len(supplied)>40:
        raise ValueError('Catalogue de compétences invalide.')
    seen = set()
    for row in supplied:
        if not isinstance(row, dict) or set(row) - {'id','name','stat','attributeId','description'}:
            raise ValueError('Définition de compétence invalide.')
        key = _definition_id(row.get('id'))
        if key in seen:
            raise ValueError('Compétence dupliquée.')
        seen.add(key)
        existing = next((item for item in skills if item['id']==key), None)
        stat = row.get('stat', (existing or {}).get('stat'))
        if stat not in STATS:
            raise ValueError('Caractéristique de compétence inconnue.')
        item = {'id':key,'name':_definition_text(row.get('name'),'Nom de compétence'),'stat':stat}
        if 'attributeId' in row:
            item['attributeId'] = _definition_id(row['attributeId'])
        if 'stat' in row:
            item['explicitStat'] = True
        if 'description' in row:
            item['description'] = str(row['description'])[:600]
        if existing is None:
            skills.append(item)
        else:
            existing.update(item)
    mapping = options.get('actionSkills', {})
    if not isinstance(mapping, dict) or any(
        k not in {*ACTIONS, 'freeform'} or not isinstance(v, str) or v not in {s['id'] for s in skills}
        for k,v in mapping.items()
    ):
        raise ValueError('Association action-compétence inconnue.')
    return attrs, skills, mapping


def skill_for_action(actor, action_id):
    sheet = (actor or {}).get('rulesSheet') or {}
    return (sheet.get('actionSkills') or {}).get(action_id, ACTIONS.get(action_id, 'investigation'))


def catalog(world, scenario=None, config=None, *, rules=None):
    game=world.game or {}; sg=scenario.game if scenario else {}; config=config or {}
    options={**deepcopy(game.get('characterOptions') or {}),**deepcopy(sg.get('characterOptions') or {})}
    # Explicit mechanical rules take precedence; world/scenario retain setting and laws.
    if rules is not None:
        declared=rules.game.get('characterOptions',{})
        if not isinstance(declared,dict):
            raise ValueError('Options de personnage des règles invalides.')
        for key in ('attributes','skills','actionSkills','classless','professions','attributeLabels'):
            if key in declared:
                options[key]=deepcopy(declared[key])
    frame=game.get('frame') or {}; foundry=game.get('worldFoundry') or {}; cf=sg.get('campaignFoundry') or {}
    tags=' '.join([world.id,str(frame.get('genre') or ''),*map(str,game.get('sceneTags') or [])]).lower()
    setting=options.get('setting')
    if setting not in SETTINGS and config.get('scenarioMode') == 'generate' and not config.get('worldId'):
        requested = {'hard_science':'science_fiction'}.get(config.get('settingGenre'), config.get('settingGenre'))
        if requested in SETTINGS:
            setting = requested
    if setting not in SETTINGS:
        setting='realistic'
        for tokens,kind in [(('cyberpunk',),'cyberpunk'),(('science','hard_sf','space','voidfront','transhuman','night_sector'),'science_fiction'),(('steampunk',),'steampunk'),(('gothic','velvet','vampire'),'gothic'),(('fantasy','emberfall','sunfall','grimreach'),'fantasy')]:
            if any(t in tags for t in tokens): setting=kind; break
    style=SETTINGS[setting]
    attrs,skills,action_skills=_custom_definitions(options,style)
    skill_ids={s['id'] for s in skills}
    classless=options.get('classless',False)
    if type(classless) is not bool: raise ValueError('Option sans classe invalide.')
    role_rows=options.get('professions') or options.get('archetypes') or ([] if classless else style[1])
    if config.get('allowedCharacterRoles'):
        available=[{'label':r} if isinstance(r,str) else r for r in role_rows]
        role_rows=[next((r for r in available if slug(label) in {slug(r.get('id','')),slug(r.get('label') or r.get('name',''))}),{'label':label}) for label in config['allowedCharacterRoles'] if not (classless and slug(label) in ('sans_classe','unclassed'))]
    roles=[]
    for item in role_rows:
        item={'label':item} if isinstance(item,str) else item
        label=str(item.get('label') or item.get('name') or '').strip()
        if not label: raise ValueError('Métier sans nom.')
        roles.append(profession(label,setting,item,skill_ids=skill_ids))
    if classless and (not config.get('allowedCharacterRoles') or any(slug(label) in ('sans_classe','unclassed') for label in config['allowedCharacterRoles'])):
        roles.insert(0,{'id':'unclassed','label':'Sans classe','primary':'wits','secondary':'grit',
                        'trainedSkills':[],'minimums':{},'species':[],'equipment':[],
                        'description':'','abilities':[],'classless':True})
    if not 1<=len(roles)<=40 or len({r['id'] for r in roles})!=len(roles): raise ValueError('Métiers absents ou dupliqués.')
    species=[]
    for item in options.get('species') or ['Humain']:
        item={'label':item} if isinstance(item,str) else item
        label=str(item.get('label') or item.get('name') or '').strip()
        if not label: raise ValueError('Origine sans nom.')
        species.append({'id':str(item.get('id') or slug(label)), 'label':label,'bonuses':deepcopy(item.get('bonuses') or {})})
    if len({r['id'] for r in species})!=len(species): raise ValueError('Origines dupliquées.')
    for role in roles:
        if not set(role['species'])<={s['id'] for s in species}: raise ValueError('Origine de métier absente du monde.')
    return {'version':'talevyr_catalog_v1','worldId':world.id,'worldTitle':world.title,'setting':setting,
            'worldBrief':str(foundry.get('playerFacingBrief') or game.get('summary') or world.description)[:2500],
            'invariants':deepcopy(foundry.get('invariants') or []),'forbiddenElements':deepcopy(foundry.get('forbiddenElements') or []),
            'scenarioId':scenario.id if scenario else '', 'publicHook':str(sg.get('publicBrief') or cf.get('visibleHook') or sg.get('objective') or sg.get('summary') or '')[:900],
            'roles':roles,'species':species,'skills':skills,'attributeLabels':options.get('attributeLabels') or {},
            **({'attributeDefinitions':attrs} if attrs is not None else {}),
            **({'actionSkills':action_skills} if action_skills else {}),
            'magic':str(frame.get('magicLevel') or ('medium' if setting=='fantasy' else 'none')) not in ('none','disabled','0'),
            'perkLabel':style[3],'abilityLabel':style[4],'effortLabel':style[5],
            'requirements':deepcopy(sg.get('characterRequirements') or cf.get('characterRequirements') or [])}


def party_plan(ctx, humans, ai, imposed):
    count=humans+ai; slots=[]
    for req in ctx['requirements']:
        if req.get('required',True) and not imposed:
            raise ValueError('Ce scénario exige une distribution précise : cochez « Personnages imposés » ou choisissez un scénario adaptable.')
        if req.get('roleId') not in {r['id'] for r in ctx['roles']}: raise ValueError('Métier imposé absent du catalogue.')
        amount=integer(req.get('count',1),'Nombre de personnages imposés',1,12)
        if imposed:
            slots.extend([{k:deepcopy(req[k]) for k in ('roleId','speciesId','minimums','publicBrief','privateHook','name') if k in req} for _ in range(amount)])
    if len(slots)>count: raise ValueError('Le scénario exige plus de personnages que le nombre de PJ prévu.')
    for i in range(len(slots),count): slots.append({'roleId':ctx['roles'][i%len(ctx['roles'])]['id'],'publicBrief':ctx['publicHook']})
    return {'imposed':bool(imposed),'humanCount':humans,'aiCount':ai,'slots':slots}


def template(rules,ctx,level=1):
    level=integer(level,'Niveau',1,10); profile=canonical_rules_profile(rules); family=profile['family']
    if family not in SCALES: raise ValueError('Famille de règles non prise en charge.')
    from branch_demo.rule_systems import modular_bands
    bands=modular_bands(rules.game, family)
    spec=dict(zip(('min','max','step','budget','growth','primaryMin','secondaryMin'),SCALES[family]))
    for k,v in (rules.game.get('characterCreation') or {}).items():
        if k in spec: spec[k]=integer(v,k,-5 if k in ('min','primaryMin','secondaryMin') else 0,100)
    if spec['step']<1 or spec['max']<=spec['min'] or (spec['max']-spec['min'])%spec['step']: raise ValueError('Échelle de caractéristiques invalide.')
    defs=ctx.get('attributeDefinitions')
    if defs is None:
        defs=[{'id':key,'name':label,'stat':stat} for key,label,stat in ATTRS[family]]
    attrs=[{**a,'name':str(ctx['attributeLabels'].get(a['id']) or a['name']),
            'min':spec['min'],'max':spec['max'],'step':spec['step']} for a in defs]
    if any(s.get('attributeId') and s['attributeId'] not in {a['id'] for a in attrs} for s in ctx['skills']):
        raise ValueError('Compétence liée à une caractéristique absente.')
    spec['budget']=min(spec['budget']+(level-1)*spec['growth'],len(attrs)*(spec['max']-spec['min'])//spec['step'])
    return {**spec,'attributes':attrs,'family':family,'profile':profile,'level':level,**({'modularResolution':bands} if bands is not None else {})}


def limits(t,role,origin,slot=None):
    attrs=t['attributes']; by_id={a['id']:a for a in attrs}; minimums={a['id']:a['min'] for a in attrs}
    def native(key): return next(a['id'] for a in attrs if a['stat']==key) if key in STATS else key
    if not role.get('classless'):
        for stat,value in ((role['primary'],t['primaryMin']),(role['secondary'],t['secondaryMin'])):
            k=native(stat); minimums[k]=max(minimums[k],value)
    for k,v in list(role['minimums'].items())+list(((slot or {}).get('minimums') or {}).items()):
        k=native(k)
        if k not in by_id: raise ValueError('Minimum sur une caractéristique inconnue.')
        minimums[k]=max(minimums[k],integer(v,'Minimum',t['min'],t['max']))
    bonuses={k:0 for k in by_id}
    for k,v in origin['bonuses'].items():
        k=native(k)
        if k not in by_id: raise ValueError('Bonus d’origine inconnu.')
        v=integer(v,'Bonus d’origine',-10,10)
        if v%t['step']: raise ValueError('Le bonus d’origine doit respecter le pas des règles.')
        bonuses[k]=v
    return minimums,bonuses


def allocate(t,role,origin,slot=None,*,seed=0,randomize=False,initial=None):
    minimums,bonuses=limits(t,role,origin,slot); values={}; remaining=t['budget']; rng=random.Random(seed)
    for a in t['attributes']:
        low=max(a['min'],minimums[a['id']]-bonuses[a['id']])
        value=a['min']+((low-a['min']+a['step']-1)//a['step'])*a['step']
        value=max(value,(initial or {}).get(a['id'],value))
        values[a['id']]=value; remaining-=(value-a['min'])//a['step']
    if remaining<0: raise ValueError('Les minimums dépassent le budget de création.')
    while remaining:
        available=[a for a in t['attributes'] if values[a['id']]+a['step']+bonuses[a['id']]<=a['max']]
        if not available: raise ValueError('Budget incompatible avec les plafonds et bonus d’origine.')
        a=rng.choice(available) if randomize else min(available,key=lambda a:(values[a['id']]-a['min'])/a['step']-(0 if role.get('classless') else 2 if a['stat']==role['primary'] else 1 if a['stat']==role['secondary'] else 0))
        values[a['id']]+=a['step']; remaining-=1
    validate_allocation(t,role,origin,values,slot)
    return values


def validate_allocation(t,role,origin,values,slot=None):
    if not isinstance(values,dict) or set(values)!={a['id'] for a in t['attributes']}: raise ValueError('Répartition incomplète ou caractéristiques inconnues.')
    minima,bonuses=limits(t,role,origin,slot); spent=0
    for a in t['attributes']:
        value=integer(values[a['id']],a['name'],a['min'],a['max']); final=value+bonuses[a['id']]
        if (value-a['min'])%a['step'] or not minima[a['id']]<=final<=a['max']: raise ValueError(f"{a['name']} : minimum, plafond ou pas non respecté.")
        spent+=(value-a['min'])//a['step']
    if spent!=t['budget']: raise ValueError(f"Répartissez exactement {t['budget']} points ({spent} utilisés).")
    return bonuses


def build(actor,rules,ctx,*,role_id,species_id,level=1,allocation=None,seed=0,randomize=False,slot=None,imposed=False):
    actor=deepcopy(actor); slot=slot or {}; t=template(rules,ctx,level); family=t['family']
    role=next((r for r in ctx['roles'] if r['id']==role_id),None); origin=next((s for s in ctx['species'] if s['id']==species_id),None)
    if not role or not origin: raise ValueError('Métier ou origine indisponible dans ce monde et ce scénario.')
    if role['species'] and species_id not in role['species']: raise ValueError('Origine incompatible avec ce métier.')
    if slot.get('speciesId') and species_id!=slot['speciesId']: raise ValueError('Origine imposée par le scénario.')
    values=deepcopy(allocation) if allocation is not None else allocate(t,role,origin,slot,seed=seed,randomize=randomize)
    bonuses=validate_allocation(t,role,origin,values,slot); minima,_=limits(t,role,origin,slot)
    attrs=[{**a,'base':values[a['id']],'originBonus':bonuses[a['id']],'value':values[a['id']]+bonuses[a['id']]} for a in t['attributes']]
    broad={k:next(a['value'] for a in attrs if a['stat']==k) for k in STATS}
    trained=role['trainedSkills']; perk_skill=trained[0] if trained else None; perk_bonus=5 if family=='d100' else 1; skills=[]
    for i,s in enumerate(ctx['skills']):
        attr_id=s.get('attributeId')
        if not attr_id and i<len(SKILLS) and not ctx.get('attributeDefinitions') and not s.get('explicitStat'):
            attr_id=NATIVE_SKILLS.get(family,list(SKILLS.values()))[i]
        if not attr_id:
            attr_id=next(a['id'] for a in attrs if a['stat']==s['stat'])
        value=next(a['value'] for a in attrs if a['id']==attr_id)
        base=(value-10)//2 if family=='d20' else value
        training=0
        if s['id'] in trained: training={'d20':2+(level-1)//4,'d100':15+5*((level-1)//3),'d10_pool':min(3,1+(level-1)//4),'2d6':1,'d6':1}[family]
        perk=perk_bonus if s['id']==perk_skill else 0; low,high={'d20':(-5,10),'d100':(5,95),'d10_pool':(1,10),'2d6':(-3,3),'d6':(0,6)}[family]
        skills.append({**s,'attributeId':attr_id,'attributeContribution':base,'training':training,'perkBonus':perk,'value':max(low,min(high,base+training+perk)),'cap':high})
    skill=next((s for s in skills if s['id']==perk_skill),None)
    perks=[] if skill is None else [{'id':'profession_training','name':f"{ctx['perkLabel']} — {skill['name']}",'skillId':perk_skill,'bonus':perk_bonus,'rank':1,'description':f"Bonus de {perk_bonus} déjà inclus dans cette compétence."}]
    magic_role=ctx['magic'] and any(w in slug(role['label']) for w in ('wizard','mage','sorc','pretre','priest'))
    powers=[] if skill is None else deepcopy(role['abilities'] or [{'id':'focused_expertise','name':f"{'Canalisation' if magic_role else ctx['abilityLabel']} — {skill['name']}",'skillId':perk_skill,'kind':'magic' if magic_role else 'technique'}])
    if len(powers)>4 or len({p.get('id') for p in powers})!=len(powers): raise ValueError('Capacités trop nombreuses ou dupliquées.')
    for p in powers:
        if not p.get('id') or not p.get('name') or p.get('skillId') not in {s['id'] for s in skills}: raise ValueError('Capacité mal définie.')
        if p.get('kind')=='magic' and not ctx['magic']: raise ValueError('La magie est interdite dans ce monde.')
        p['bonus']=integer(p.get('bonus',perk_bonus),'Bonus de capacité',1,10 if family=='d100' else 2)
        p['cost']=integer(p.get('cost',1),'Coût de capacité',1,3)
        p['description']=str(p.get('description') or 'Renforce le prochain jet de cette compétence. Réserve dépensée à l’activation, une seule capacité en attente.')[:600]
    resources=deepcopy(t['profile'].get('resourceTracks') or [])
    for row in resources:
        current=int(row.get('default',1));maximum=int(row.get('max',current))
        row.update(current=min(maximum,current),max=maximum)
    effort=min(6,2+(level-1)//2);resources.append({'id':'character_effort','label':ctx['effortLabel'],'kind':'ability_track','current':effort,'max':effort})
    actor.update(archetype=role['label'],species=origin['label'],level=level,rulesProfile=deepcopy(t['profile']),
                 stats={k:(v-10)//2 if family=='d20' else v for k,v in broad.items()},derivedStats=broad,resources=resources,
                 inventory=list(dict.fromkeys(map(str,role['equipment'])))[:12])
    actor['progression']={**actor.get('progression',{}),'level':level}
    actor['equipment']={'equipped':actor['inventory'][:2],'bag':actor['inventory'][2:]}
    actor['initiativeBonus']=max(-2,min(8,actor['stats']['agility'] if family!='d100' else broad['agility']//15))
    actor['rulesSheet']={'version':VERSION,'columns':['attributes','skills','perks','powers'],'family':family,'profileId':t['profile']['id'],'profileLabel':t['profile']['label'],
        'attributes':attrs,'skills':skills,'perks':perks,'powers':powers,'resourceTracks':deepcopy(resources),'activeAbility':None,
        'creation':{'budget':t['budget'],'minimums':minima,'level':level},
        'ruleGame':{'ruleContract':{**deepcopy(rules.game.get('ruleContract') or {}),'family':family}},
        'context':{'worldId':ctx['worldId'],'scenarioId':ctx['scenarioId'],'setting':ctx['setting']}}
    if t.get('modularResolution'):
        actor['rulesSheet']['ruleGame']['modularResolution']=deepcopy(t['modularResolution'])
    if ctx.get('actionSkills'):
        actor['rulesSheet']['actionSkills']=deepcopy(ctx['actionSkills'])
        actor['rulesSheet']['ruleGame']['characterActionSkills']=deepcopy(ctx['actionSkills'])
    if role.get('classless'):
        actor['rulesSheet']['classless']=True
    actor['characterBuild']={'version':VERSION,'roleId':role_id,'speciesId':species_id,'level':level,'allocation':values,
        'slot':deepcopy(slot),'imposed':bool(imposed),'revision':int(actor.get('characterBuild',{}).get('revision') or 0)+1}
    sync_health(actor)
    from branch_demo.language_policy import localized_seed
    lang=ctx.get('language','fr')
    public_brief=localized_seed(slot.get('publicBrief') or ctx['publicHook'], lang, 'Votre groupe peut prendre ses repères et préciser ses intentions.' if lang=='fr' else 'Your group can get its bearings and clarify its intentions.')
    actor['scenarioBond']={'publicBrief':public_brief}
    if slot.get('name'):actor['name']=str(slot['name'])[:80]
    if slot.get('privateHook'):actor['privateObjective']=str(slot['privateHook'])[:1500]
    actor['biography']=f"{actor.get('name') or 'Ce personnage'} exerce comme {role['label'].lower()} dans {ctx['worldTitle']}. {role['description']}\n\n{actor['scenarioBond']['publicBrief']}".strip()
    if ctx.get('language') == 'en':
        from branch_demo.language_policy import EN
        actor['biography']=f"{actor.get('name') or 'This character'} works as a {role['label'].lower()} in {ctx['worldTitle']}. {role['description']}\n\n{actor['scenarioBond']['publicBrief']}".strip()
        for attr in actor['rulesSheet']['attributes']:attr['name']=EN.get(attr.get('name'),attr.get('name')) if 'name' in attr else attr.get('name', '')
        for power in actor['rulesSheet']['powers']:
            if power.get('description','').startswith('Renforce le prochain jet'):
                power['description']='Strengthens the next check using this skill. The reserve is spent on activation; only one ability can be prepared at a time.'
    if role.get('classless'):
        actor['biography']=str(actor.get('name') or '')+' · '+ctx['worldTitle']+'\n\n'+public_brief
    actor['playerFacingSummary']=f"{role['label']} · {origin['label']} · {ctx['worldTitle']}"
    return actor


def actor_context(ctx,actor):
    if actor.get('type')!='npc': return ctx
    ctx=deepcopy(ctx);label=str(actor.get('archetype') or actor.get('role') or 'Intervenant')
    existing=next((i for i,r in enumerate(ctx['roles']) if slug(r['label'])==slug(label)),None)
    if existing is None: ctx['roles'].append(profession(label,ctx['setting'],actor.get('characterTemplate'),skill_ids={s['id'] for s in ctx['skills']}))
    elif actor.get('characterTemplate'):ctx['roles'][existing]=profession(label,ctx['setting'],actor['characterTemplate'],skill_ids={s['id'] for s in ctx['skills']})
    origin=str(actor.get('species') or '').strip()
    if origin and not any(s['label']==origin for s in ctx['species']):ctx['species'].append({'id':slug(origin),'label':origin,'bonuses':{}})
    return ctx


def cast(actors,rules,ctx,plan,config,seed):
    out=deepcopy(actors);index=0;seen=set()
    for bucket in ('humans','aiPlayers','npcs'):
        for i,actor in enumerate(out.get(bucket,[])):
            actor_id=str(actor.get('id') or f'{bucket}_{i+1}')
            if actor_id in seen:actor_id=f'{bucket}_{i+1}_{actor_id}'
            seen.add(actor_id);actor['id']=actor_id
            local=actor_context(ctx,actor); slot=plan['slots'][index] if bucket!='npcs' else {}
            if bucket!='npcs': index+=1
            old=next((r for r in local['roles'] if slug(r['label'])==slug(actor.get('archetype') or actor.get('role'))),None)
            if actor_id in config.get('_authoredActorIds',[]) and actor_id not in config.get('_importedActorIds',[]) and not old and bucket!='npcs':
                raise ValueError('Métier du personnage non reconnu : choisissez et confirmez un métier disponible, sans déduire celui-ci de sa biographie.')
            role=next(r for r in ctx['roles'] if r['id']==slot['roleId']) if plan['imposed'] and bucket!='npcs' else old or ctx['roles'][i%len(ctx['roles'])]
            origin=next((s for s in local['species'] if (not role['species'] or s['id'] in role['species']) and s['label']==actor.get('species')),None)
            origin=origin or next(s for s in local['species'] if not role['species'] or s['id'] in role['species'])
            level=min(10,int(config.get('startingLevel') or 1)+(1 if actor.get('actorCategory')=='antagonist' else 0)); allocation=None
            imported=actor_id in config.get('_importedActorIds',[])
            if imported:
                b=actor.get('characterBuild') or {};sheet=actor.get('rulesSheet') or {}
                if b.get('version')!=VERSION: raise ValueError('Importez une fiche du lot 5 ou créez de nouveaux personnages.')
                if sheet.get('context',{}).get('worldId')!=ctx['worldId'] or sheet.get('family')!=template(rules,ctx)['family']: raise ValueError('Fiche importée incompatible avec ce monde ou ces règles.')
                role=next((r for r in local['roles'] if r['id']==b['roleId']),None)
                if not role or (plan['imposed'] and bucket!='npcs' and role['id']!=slot['roleId']):raise ValueError('Le métier importé ne remplit pas les contraintes du scénario.')
                origin=next(s for s in local['species'] if s['id']==b['speciesId']);allocation=b['allocation'];level=b['level']
            out[bucket][i]=build(actor,rules,local,role_id=role['id'],species_id=slot.get('speciesId') or origin['id'],level=level,
                allocation=allocation,seed=seed+i+index*17,randomize=config.get('characterAllocationMode')=='random',slot=slot,imposed=plan['imposed'] and bucket!='npcs')
            if imported:
                for key in ('inventory','equipment'):
                    if actor.get(key):out[bucket][i][key]=deepcopy(actor[key])
                previous={r['id']:r for r in actor.get('resources',[])}
                for resource in out[bucket][i]['resources']:
                    if resource['id'] in previous:resource['current']=max(0,min(resource['max'],previous[resource['id']]['current']))
            if imported or actor_id in config.get('_authoredActorIds',[]):
                out[bucket][i]['biography']=actor.get('biography') or out[bucket][i]['biography']
            out[bucket][i]['rulesSheet']['resourceTracks']=deepcopy(out[bucket][i]['resources'])
    return out


def modifier(actor, action_id):
    sheet=actor.get('rulesSheet') or {}
    if sheet.get('version')!=VERSION:return None
    skill=skill_for_action(actor,action_id);row=next(s for s in sheet['skills'] if s['id']==skill)
    active=sheet.get('activeAbility');bonus=int(active['bonus']) if active and active['skillId']==skill else 0
    low,high={'d20':(-5,12),'d100':(5,95),'d10_pool':(1,12),'2d6':(-3,5),'d6':(0,8)}[sheet['family']]
    return {'modifier':max(low,min(high,row['value']+bonus)),'source':('pool:' if sheet['family']=='d10_pool' else 'skill:')+skill+(':ability' if bonus else ''),
            'skill':skill,'stat':row['stat'],'sheetGrounded':True,'abilityBonus':bonus}


def activate(actor, ability_id):
    sheet=actor['rulesSheet'];p=next((p for p in sheet['powers'] if p['id']==ability_id),None)
    if not p:raise ValueError('Capacité inconnue.')
    if sheet.get('activeAbility'):raise ValueError('Une capacité attend déjà son prochain jet.')
    track=next((r for r in actor['resources'] if r['id']=='character_effort'),None)
    if not track or track['current']<p['cost']:raise ValueError('Réserve insuffisante.')
    track['current']-=p['cost'];sheet['activeAbility']={k:p[k] for k in ('id','name','skillId','bonus')}
    sheet['resourceTracks']=deepcopy(actor['resources'])
    return deepcopy(sheet['activeAbility'])


def consume(actor,action):
    sheet=(actor or {}).get('rulesSheet') or {}; active=sheet.get('activeAbility')
    if active and active['skillId']==skill_for_action(actor,action):sheet['activeAbility']=None


def attach_roll(roll,proposal):
    if not isinstance(roll,dict) or not isinstance(proposal,dict) or not proposal.get('version'):return
    roll['ruleCheckProposal']=deepcopy(proposal)
    for source,target in [('targetNumber','target'),('targetNumber','targetNumber'),('successThreshold','successThreshold'),('requiredSuccesses','requiredSuccesses')]:
        if proposal.get(source) is not None:roll[target]=int(proposal[source])
    difficulty=str(proposal.get('difficulty') or '')
    if difficulty.isdigit():roll['dc']=int(difficulty)


def recover_effort(actor, action, outcome):
    if not actor or action!='recover' or outcome not in {'success','strong success','critical success','mixed success','automatic action'}:return 0
    track=next((r for r in actor.get('resources',[]) if r['id']=='character_effort'),None)
    if not track:return 0
    before=track['current'];track['current']=min(track['max'],before+1)
    actor['rulesSheet']['resourceTracks']=deepcopy(actor['resources'])
    return track['current']-before
