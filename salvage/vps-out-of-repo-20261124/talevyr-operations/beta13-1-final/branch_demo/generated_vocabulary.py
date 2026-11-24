"""French vocabulary for newly generated built-in worlds; identifiers stay stable.
This translates known seed names, not user-authored worlds or model responses.
"""
import re
from branch_demo.language_policy import EN

FR = {v:k for k,v in EN.items()}
FR.update({
 'Fighter':'Guerrier','Rogue':'Roublard','Wizard':'Mage','Cleric':'Prêtre','Ranger':'Rôdeur',
 'Elf':'Elfe','Dwarf':'Nain','Halfling':'Semi-homme','Physician':'Médecin','Local official':'Agent municipal',
 'Explorer':'Explorateur','Detective':'Détective','Mechanist':'Mécaniste','Agitator':'Agitateur',
 'Flight engineer':'Ingénieur de bord','Mission specialist':'Spécialiste de mission','Systems investigator':'Analyste des systèmes',
 'Runner':'Coursier','Broker':'Intermédiaire','Tech':'Technicien','Medic':'Médecin','Augmented human':'Humain augmenté','Synthetic citizen':'Citoyen synthétique','Synthetic':'Synthétique','Uplift':'Espèce éveillée',
 'Municipal archive':'Archives municipales','Regional hospital':'Hôpital régional','Rail station':'Gare ferroviaire','Industrial estate':'Zone industrielle','Old residential quarter':'Vieux quartier résidentiel',
 'Central district':'Quartier central','Industrial belt':'Ceinture industrielle','Outer communes':'Communes périphériques','River corridor':'Corridor fluvial',
 'County archives':'Archives départementales','Disused factory':'Usine désaffectée','Transit hub':'Pôle de transport','Hilltop clinic':'Clinique des hauteurs',
 'Civic coalition':'Coalition civique','Private contractor':'Entreprise privée','Union network':'Réseau syndical','Old families':'Anciennes familles',
 'Soot railway terminus':'Terminus des suies','Royal patent office':'Office royal des brevets','Pressure works':'Usine à vapeur','Airship quay':'Quai des dirigeables','Workers district':'Quartier ouvrier',
 'Iron Borough':'Bourg de fer','Royal Quarter':'Quartier royal','Canal Belt':'Ceinture des canaux','Outer Manufactories':'Manufactures extérieures',
 'Aether tower':'Tour d’éther','Grand engine hall':'Grande halle des machines','Suspension station':'Gare suspendue','Glass conservatory':'Serre de verre',
 'Brass Syndicate':'Syndicat du laiton','Free Engineers':'Ingénieurs libres','Crown Survey':'Cadastre de la Couronne','Dock Workers League':'Ligue des dockers',
 'Patent ministry':'Ministère des brevets','Rail combine':'Compagnie ferroviaire','Royal society':'Société royale','Workers league':'Ligue ouvrière',
 'Transit megablock':'Mégabloc de transit','Clinic alley':'Ruelle des cliniques','Corporate concourse':'Esplanade corporatiste','Data bazaar':'Bazar des données','Flooded utility level':'Niveau technique inondé',
 'Lower Arcology':'Arcologie basse','Harbor Stack':'Tours du port','Civic Core':'Centre civique','Floodline':'Ligne des crues',
 'Cooling cathedral':'Cathédrale de refroidissement','Black clinic':'Clinique clandestine','Transit spine':'Axe de transit','Mirror datacenter':'Centre de données Miroir',
 'Night Transit Union':'Syndicat du transit nocturne','Helix Security':'Sécurité Hélice','Ghost Market':'Marché fantôme','Civic Mesh Collective':'Collectif du réseau civique',
 'Orbital transfer node':'Nœud de transfert orbital','Research habitat':'Habitat de recherche','Lunar logistics yard':'Plateforme logistique lunaire','Deep-space telescope array':'Réseau de télescopes spatiaux','Radiation shelter':'Abri antiradiation',
 'Low orbit':'Orbite basse','Cislunar corridor':'Corridor cislunaire','Lunar south':'Sud lunaire','Mars transfer':'Trajet vers Mars',
 'Cycler node':'Relais cyclique','Polar depot':'Dépôt polaire','Radiation vault':'Enceinte antiradiation','Array hub':'Centre du réseau',
 'Mission Control':'Contrôle de mission','Independent Science Board':'Conseil scientifique indépendant','Habitat Council':'Conseil de l’habitat','Commercial Logistics':'Logistique commerciale',
 'Orbital city':'Cité orbitale','Colony port':'Port colonial','Survey vessel':'Vaisseau d’exploration','Frontier habitat':'Habitat frontalier','Alien research zone':'Zone de recherche extraterrestre',
 'Core orbit':'Orbite centrale','Frontier cluster':'Amas frontalier','Relay corridor':'Corridor des relais','Survey zone':'Zone d’exploration',
 'Ring station':'Station annulaire','Relay spine':'Axe des relais','Terraforming basin':'Bassin de terraformation','Derelict ark':'Arche abandonnée',
 'Outer Systems League':'Ligue des systèmes extérieurs','Transit Combine':'Compagnie de transit','Survey Directorate':'Direction de l’exploration','Habitat Assembly':'Assemblée des habitats',
 'Border keep':'Forteresse frontalière','Weathered tavern':'Vieille taverne','Pilgrim road':'Route des pèlerins','Old shrine':'Ancien sanctuaire','River market':'Marché du fleuve',
 'Northmarch':'Marche du Nord','Pilgrim Vale':'Val des pèlerins','Cinderford':'Gué des cendres','Mirror Fen':'Marais du miroir',
 'Sunken watchtower':'Tour de guet engloutie','Moonwell':'Puits lunaire','Bridge of oaths':'Pont des serments','Glass orchard':'Verger de verre',
 'March Wardens':'Gardiens des marches','Amber Chapel':'Chapelle d’ambre','Glass Caravan':'Caravane de verre','Ashen Court':'Cour des cendres',
})
_PATTERN=re.compile(r'(?<!\w)('+'|'.join(re.escape(k) for k in sorted(FR,key=len,reverse=True))+r')(?!\w)')


def translate_seed(value, key=''):
    if isinstance(value, dict):
        return {k:translate_seed(v,k) for k,v in value.items()}
    if isinstance(value, list):
        return [translate_seed(v,key) for v in value]
    if isinstance(value, str) and not (key.lower().endswith('id') or key in {'genre','era','tags','sceneTags','kind','type','magicLevel','techLevel','roleType','code'}):
        return _PATTERN.sub(lambda m:FR[m[0]],value)
    return value
