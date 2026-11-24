"""Deterministic language handling for the built-in character vocabulary."""
EN = {
    'Humain':'Human','Éclaireur':'Scout','Érudit':'Scholar','Soigneur':'Healer','Émissaire':'Envoy','Garde':'Guard',
    'Pilote':'Pilot','Ingénieur':'Engineer','Scientifique':'Scientist','Médecin':'Doctor','Officier de sécurité':'Security officer',
    'Technicien réseau':'Network technician','Médiateur':'Mediator','Enquêteur':'Investigator','Agent de sécurité':'Security agent',
    'Journaliste':'Journalist','Technicien':'Technician','Secouriste':'Rescue worker','Archiviste':'Archivist','Protecteur':'Protector','Informateur':'Informant',
    'Mécanicien':'Mechanic','Diplomate':'Diplomat','Armes':'Weapons','Athlétisme':'Athletics','Vigilance':'Awareness','Savoirs':'Knowledge',
    'Discrétion':'Stealth','Négociation':'Negotiation','Survie':'Survival','Résistance':'Resistance','Entraide':'Cooperation','Arts du monde':'World arts',
    'Combat et tir':'Combat and shooting','Mobilité':'Mobility','Capteurs et vigilance':'Sensors and awareness','Sciences et diagnostic':'Science and diagnosis',
    'Diplomatie':'Diplomacy','Survie en milieu hostile':'Hostile environment survival','Résilience':'Resilience','Systèmes et ingénierie':'Systems and engineering',
    'Combat urbain':'Urban combat','Analyse de données':'Data analysis','Survie urbaine':'Urban survival','Interfaces et réseaux':'Interfaces and networks',
    'Enquête':'Investigation','Relations sociales':'Social relations','Sang-froid':'Composure','Coopération':'Cooperation','Expertise professionnelle':'Professional expertise',
    'Affrontement':'Confrontation','Maîtrise de soi':'Self-control','Savoirs interdits':'Forbidden knowledge','Diagnostic mécanique':'Mechanical diagnosis','Ingénierie':'Engineering',
    'Apprentissage':'Training','Expérience':'Experience','Réseau':'Network','Spécialisation':'Specialization','Savoir-faire':'Craft',
    'Concentration':'Focus','Assistance instrumentale':'Instrument assistance','Routine assistée':'Assisted routine','Préparation méthodique':'Methodical preparation',
    'Volonté concentrée':'Focused will','Réglage de précision':'Precision adjustment','Charge technique':'Technical charge',
    'Force':'Strength','Adresse':'Dexterity','Endurance':'Endurance','Analyse':'Analysis','Présence':'Presence','Aisance':'Composure','Gabarit':'Size',
    'Raisonnement':'Reasoning','Détermination':'Resolve','Volonté':'Will','Puissance':'Might',
    'matériel de voyage':'travel equipment','terminal et matériel de terrain':'terminal and field equipment','terminal et matériel urbain':'terminal and urban equipment',
    'matériel professionnel':'professional equipment','effets personnels et documents':'personal belongings and documents','outillage de terrain':'field tools',
}


def localize_catalog(catalog, language):
    catalog['language'] = language
    if language != 'en':
        if str(language).startswith('fr'):
            from branch_demo.generated_vocabulary import FR
            for group in ('roles','species'):
                for row in catalog.get(group, []):
                    for key in ('name','label'):
                        if key in row: row[key] = FR.get(row[key], row[key])
        return catalog
    for group in ('roles','species','skills'):
        for row in catalog.get(group, []):
            for key in ('name','label'):
                if key in row:
                    row[key] = EN.get(row[key], row[key])
            if 'equipment' in row:
                row['equipment'] = [EN.get(value, value) for value in row['equipment']]
    for key in ('perkLabel','abilityLabel','effortLabel'):
        catalog[key] = EN.get(catalog.get(key), catalog.get(key))
    return catalog


def text_matches_language(text, language):
    import re
    value=str(text or '').strip()
    if not value:return False
    tokens=re.findall(r"[a-zA-Z']+",value.lower())
    en=sum(w in {'the','and','that','with','from','before','after','into','through','what','where','when','will','for','old','every','your','this','there','their','reach','leave','turn','pressure','bridge','vault','wards','guild','rival'} for w in tokens)
    fr=sum(w in {'le','la','les','un','une','des','et','que','qui','avec','dans','pour','avant','apres','vous','votre','ce','cette','ici','sur','sous','vers'} for w in tokens)
    return not (en>=3 and en>fr*2) if str(language).startswith('fr') else not (fr>=3 and fr>en*2)


def localized_seed(text, language, fallback=''):
    return str(text or '').strip() if text_matches_language(text,language) else fallback


PUBLIC_FR = {
    'Human':'Humain', 'Professor':'Professeur', 'professor':'professeur', 'Heroic D20':'D20 héroïque',
    'Health':'Santé', 'Supply / survival':'Provisions', 'Supply':'Provisions', 'Effort':'Effort',
    'Wound':'Blessure', 'Serious wound':'Blessure grave', 'wounded':'Blessé', 'maimed':'Gravement blessé',
    'off_balance':'Déséquilibré', 'Off balance':'Déséquilibré', 'down':'À terre', 'incapacitated':'Incapacité',
    'Scene status':'État de la scène', 'Scene objective':'Objectif connu', 'Scene location':'Lieu connu', 'Scene danger':'Danger connu',
    'active':'En cours', 'resolved':'Résolue', 'perception':'Observation', 'presence':'Présence',
    'social':'Relations sociales', 'combat':'Combat', 'investigation':'Enquête', 'agility':'Adresse',
    'wits':'Analyse', 'might':'Force', 'grit':'Endurance', 'general':'Compétence générale',
    'persuasion':'Persuasion', 'communication':'Communication', 'stealth':'Discrétion',
    'athletics':'Mobilité', 'resistance':'Résistance', 'opposed':'Opposition', 'check':'Test',
}


def public_label(value, language='fr'):
    value = str(value or '')
    if not str(language).startswith('fr'):
        return value
    if value.endswith(' last outcome'):
        return 'Dernière conséquence — ' + value.removesuffix(' last outcome')
    return PUBLIC_FR.get(value, value)
