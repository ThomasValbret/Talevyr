#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(os.environ.get('GRAPHWRITE_ROOT') or Path(__file__).resolve().parents[1])
if not (ROOT / 'branch_demo').exists():
    ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser()
parser.add_argument('--turns', type=int, default=20)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--label', default='run')
parser.add_argument('--case', default='')
parser.add_argument('--progress', action='store_true')
args = parser.parse_args()

DB = Path(f'/tmp/graphwrite_rpg_v294_{args.label}.db')
DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from db.database import init_db
import branch_demo.engine as engine
from branch_demo.canonical_consequences import apply_canonical_consequence

init_db()

CASES: list[dict[str, Any]] = [
    {
        'id': 'investigation_horror_realistic',
        'gameTypes': ['investigation', 'horror'], 'settingGenre': 'realistic', 'era': 'industrial',
        'aiPlayers': 2,
        'humanActions': [
            'Je compare les horaires, les factures et les pages remplacées avant de suivre une accusation.',
            'Je demande au brancardier de raconter la même minute à rebours, sans lui proposer d’explication.',
            'Je quitte la piste officielle et vais voir une ancienne employée qui n’apparaît dans aucun dossier actuel.',
            'Je protège le témoin avant de poursuivre l’enquête : qui peut savoir qu’il nous a parlé ?',
            'Je retourne à la Salle des archives pour vérifier pourquoi le sceau et l’accès ne racontent plus la même histoire.',
            'Je teste l’hypothèse d’un déplacement coordonné plutôt que celle de disparitions indépendantes.',
            'Je laisse volontairement passer une heure et observe quelle institution agit la première.',
            'Je confronte le responsable des archives avec deux faits vrais qui ne peuvent pas coexister.',
            'Je suis la piste du phénomène sans décider encore s’il est naturel, criminel ou autre chose.',
            'Je choisis de sauver un témoin menacé même si cela laisse le registre sans surveillance.',
            'Je reviens à la Salle des archives et vérifie si son nouvel état invalide notre chronologie précédente.',
            'Je rends publique une contradiction limitée pour voir qui tente immédiatement de la corriger.',
        ],
        'aiFreeform': {
            0: [
                'examine les traces matérielles et note précisément ce qui a été déplacé depuis la veille.',
                'compare les versions de deux témoins sur un détail vérifiable plutôt que sur leur conclusion.',
                'reconstitue une chronologie minimale et garde deux hypothèses concurrentes.',
                'cherche qui avait matériellement accès aux archives au moment utile.',
                'reste près du témoin vulnérable et observe qui modifie son comportement.',
                'vérifie si le phénomène laisse une régularité mesurable sans le nommer trop tôt.',
            ],
            1: [
                'questionne l’employé sur ce qu’il risque personnellement en parlant.',
                'fouille les copies comptables que les responsables ont oublié de corriger.',
                'suit une piste latérale vers les familles sans abandonner les archives.',
                'provoque une réaction institutionnelle par une demande officielle soigneusement limitée.',
                'repère le prochain témoin susceptible d’être déplacé.',
                'met à l’épreuve l’explication la plus rassurante au lieu de la croire.',
            ],
        },
        'continuity': {
            'id': 'archive-room',
            'first': {'locationId': 'archive-room', 'label': 'Salle des archives', 'accessible': False, 'condition': 'sealed', 'transformations': ['porte officiellement scellée']},
            'second': {'locationId': 'archive-room', 'label': 'Salle des archives', 'accessible': True, 'condition': 'forced_open', 'transformations': ['sceau brisé de l’intérieur']},
        },
    },
    {
        'id': 'fantasy_adventure',
        'gameTypes': ['adventure'], 'settingGenre': 'fantasy', 'era': 'medieval',
        'aiPlayers': 3,
        'humanActions': [
            'Je ne fonce pas vers le site : j’examine pourquoi le convoi rival a été attaqué sans être pillé.',
            'Je propose aux habitants un accord précis au lieu de réclamer leur aide par principe.',
            'Je choisis le passage effacé sur la carte, mais je vérifie d’abord si le Pont de verre effondré condamne réellement notre retraite.',
            'Je laisse le groupe adverse passer devant pour observer comment le site réagit à son équipement.',
            'Je consacre des ressources au Pont de verre plutôt qu’à gagner du temps immédiatement.',
            'Je demande à Bram de protéger Sable pendant qu’elle étudie les marques du seuil.',
            'Je tente de comprendre la règle du lieu avant de forcer la porte suivante.',
            'Je refuse le combat proposé par les éclaireurs et négocie un échange d’informations.',
            'Je reviens au Pont de verre : sa traversée provisoire tient-elle encore après notre détour ?',
            'Je choisis de rendre un objet trouvé au gardien plutôt que de l’utiliser comme clé.',
            'Je partage le risque entre les compagnons au lieu d’envoyer toujours le même en avant.',
            'Je poursuis l’objectif par une route improvisée que le scénario initial ne pouvait pas prévoir.',
        ],
        'structuredPreferences': {
            0: ['search', 'study', 'sneak', 'assist', 'maneuver', 'move'],
            1: ['protect', 'assist', 'attack', 'defend', 'maneuver', 'search'],
            2: ['observe', 'parley', 'assist', 'move', 'study', 'sneak'],
        },
        'continuity': {
            'id': 'glass-bridge',
            'first': {'locationId': 'glass-bridge', 'label': 'Pont de verre', 'accessible': False, 'condition': 'collapsed', 'transformations': ['travée centrale effondrée']},
            'second': {'locationId': 'glass-bridge', 'label': 'Pont de verre', 'accessible': True, 'condition': 'provisional_crossing', 'transformations': ['cordages et madriers posés par le groupe']},
        },
    },
    {
        'id': 'cyberpunk',
        'gameTypes': ['adventure'], 'settingGenre': 'cyberpunk', 'era': 'near_future',
        'aiPlayers': 2,
        'humanActions': [
            'Je refuse de suivre le compte fantôme et vérifie qui finance l’infrastructure qui efface les logs.',
            'Je contacte un intermédiaire du quartier plutôt que d’attaquer le réseau de front.',
            'Je profite du changement de topologie de sécurité pour vérifier pourquoi le Relais neuf compromis refuse désormais notre accès.',
            'Je protège notre contact avant de télécharger les données : quelqu’un suit déjà sa biométrie.',
            'Je laisse volontairement une fausse signature pour voir quel service réagit le premier.',
            'Au Relais neuf désormais isolé, je dépense une ressource rare pour réduire la trace plutôt que pour accélérer l’intrusion.',
            'Je négocie avec le courtier en proposant une dette limitée, vérifiable et réciproque.',
            'Je compare les accès physiques de la clinique aux identités numériques du compte mort.',
            'Je coupe le Relais neuf compromis et accepte de perdre une partie des données.',
            'Je bifurque vers l’infrastructure municipale plutôt que vers la cible corporative attendue.',
            'Je confronte deux factions avec le même paquet de preuves, mais à des moments différents.',
            'Je choisis d’exfiltrer la personne liée au compte avant de publier ce que nous savons.',
        ],
        'structuredPreferences': {
            0: ['study', 'observe', 'sneak', 'interact', 'assist', 'move'],
            1: ['parley', 'protect', 'assist', 'study', 'sneak', 'move'],
        },
        'continuity': {
            'id': 'relay-nine',
            'first': {'locationId': 'relay-nine', 'label': 'Relais neuf', 'accessible': False, 'condition': 'compromised', 'transformations': ['clé d’accès révoquée', 'trace active']},
            'second': {'locationId': 'relay-nine', 'label': 'Relais neuf', 'accessible': True, 'condition': 'isolated', 'transformations': ['relais isolé hors réseau principal']},
        },
    },
]

GENRE = {
    'investigation_horror_realistic': {
        'channels': {
            'sound': [
                'le tic irrégulier d’une horloge derrière la cloison',
                'un chariot résonne dans un couloir pourtant condamné',
                'une plume gratte puis s’arrête dans le bureau voisin',
                'trois coups sourds remontent d’une conduite sans service',
                'la pluie efface brièvement les voix de la cour intérieure',
            ],
            'light': [
                'la lumière de gaz jaunit les marges du registre',
                'la pluie déforme les silhouettes derrière les vitres',
                'une lampe déplacée révèle une différence de poussière',
                'le jour gris accroche une rayure fraîche sur le verrou',
                'une flamme basse fait apparaître un fil pâle dans le papier',
            ],
            'air': [
                'l’odeur de papier humide se mêle au désinfectant',
                'un courant froid passe sous la porte scellée',
                'l’air du couloir porte une trace de cire chaude',
                'une senteur métallique persiste près des casiers nettoyés',
                'la pièce fermée sent la laine mouillée et l’encre récente',
            ],
            'touch': [
                'la reliure laisse une poussière grasse sur les doigts',
                'le métal du casier est plus froid que la pièce',
                'le sceau se fend sous une pression presque imperceptible',
                'le plancher vibre quand une porte lointaine se referme',
                'le bord d’une feuille remplacée reste plus raide que les autres',
            ],
        },
        'contamination': ['néon', 'mana', 'dragon', 'hologramme'],
    },
    'fantasy_adventure': {
        'channels': {
            'sound': [
                'les cordes du pont chantent sous le vent',
                'des pierres roulent loin sous la chaussée',
                'un oiseau de falaise se tait au passage du groupe',
                'le bois ancien répond par un craquement profond',
                'une cloche minérale résonne dans la gorge',
            ],
            'light': [
                'des éclats bleus circulent sous le verre ancien',
                'le soleil découpe les créneaux dans la poussière',
                'un reflet de cuivre suit la fissure du seuil',
                'les nuages ouvrent une bande claire sur la route effacée',
                'la lueur du feu révèle des marques sous la mousse',
            ],
            'air': [
                'l’air sent la résine, la pluie et la pierre ouverte',
                'une haleine minérale monte du passage',
                'le vent apporte l’odeur sèche d’un feu sans fumée',
                'la vallée exhale de la terre retournée et du fer',
                'un parfum de feuilles écrasées marque la voie secondaire',
            ],
            'touch': [
                'la rambarde vibre sous la paume',
                'la mousse humide cède sous les bottes',
                'le verre du pont conserve une chaleur inattendue',
                'la corde réparée tire par à-coups contre le gant',
                'la pierre du gardien pulse faiblement sous les doigts',
            ],
        },
        'contamination': ['serveur', 'biométrique', 'police industrielle', 'logs'],
    },
    'cyberpunk': {
        'channels': {
            'sound': [
                'les ventilateurs du relais changent de régime',
                'un train magnétique fait trembler les gaines',
                'le bourdonnement d’un transformateur saute une pulsation',
                'un drone de maintenance coupe son signal sonore',
                'le trafic lointain masque un clic de verrou réseau',
            ],
            'light': [
                'les diodes de maintenance passent du vert à l’ambre',
                'la pluie fragmente les publicités sur le bitume',
                'un écran de service affiche une ligne avant de la censurer',
                'les lampes du sas dessinent une zone morte dans la caméra',
                'un reflet violet révèle un câble récemment déplacé',
            ],
            'air': [
                'l’ozone des convertisseurs couvre l’odeur de friture',
                'l’air recyclé devient sec à l’approche du sas',
                'une fuite de liquide froid parfume la galerie technique',
                'la pluie chaude ramène la poussière des échangeurs',
                'le local de relais sent le plastique et le café rassis',
            ],
            'touch': [
                'le boîtier chauffe sous les doigts',
                'une vibration brève traverse le bracelet d’accès',
                'le câble optique transmet un tremblement irrégulier',
                'la poignée du sas résiste avant la confirmation logicielle',
                'le verre haptique renvoie une impulsion qui n’appartient à aucun menu',
            ],
        },
        'contamination': ['dragon', 'mana', 'rituel', 'foi'],
    },
}

PHASE_CLAUSES = {
    'orientation': [
        'la scène précise immédiatement ce qui peut être observé',
        'les positions et les enjeux deviennent lisibles sans expliquer le mystère',
        'un détail concret distingue la situation présente de son apparence initiale',
    ],
    'exploration': [
        'l’action ouvre un angle vérifiable plutôt qu’une réponse toute faite',
        'la méthode choisie modifie les accès et les risques disponibles',
        'le lieu répond par une possibilité nouvelle et un coût perceptible',
        'la progression révèle une prise sans fermer les autres voies',
    ],
    'relationship': [
        'la réaction d’autrui transforme la confiance, l’exposition ou l’obligation',
        'le choix du groupe déplace une relation au lieu de produire une simple approbation',
        'un accord devient possible, mais il crée une attente précise',
    ],
    'pressure': [
        'la pression produit une conséquence immédiate au lieu d’un simple avertissement',
        'le temps et le danger se resserrent autour de la décision actuelle',
        'un coût déjà latent devient impossible à ignorer',
    ],
    'revelation': [
        'deux faits commencent à former une structure sans livrer toute sa cause',
        'une contradiction devient exploitable et change la hiérarchie des hypothèses',
        'une vérité partielle réorganise les choix encore ouverts',
    ],
    'breath': [
        'un bref recul permet de mesurer ce qui a réellement changé',
        'le silence laisse apparaître les coûts, blessures et engagements accumulés',
        'la table dispose d’un instant pour redistribuer ses priorités',
    ],
    'development': [
        'la conséquence prolonge l’action sans répéter le même obstacle',
        'la situation avance d’un cran et redistribue les opportunités',
        'le monde accuse le choix par un changement concret',
    ],
    'climax': [
        'plusieurs pressions convergent et rendent le prochain engagement décisif',
        'la scène atteint un seuil où chaque option transforme durablement la suite',
        'le conflit latent devient un choix irréversible plutôt qu’un simple test',
    ],
}

QUESTION_BANK = {
    'choice': [
        'Quelle voie gardez-vous ouverte, et quel coût acceptez-vous de laisser entrer ?',
        'Entre ces possibilités, laquelle mérite maintenant votre engagement ?',
        'Que choisissez-vous de préserver avant que la situation ne se referme ?',
        'Quelle conséquence assumée rend votre prochaine décision cohérente ?',
    ],
    'method': [
        'Quel détail vérifiable testez-vous en premier, et comment évitez-vous de le contaminer ?',
        'Par quelle méthode distinguez-vous une piste réelle d’une mise en scène ?',
        'Que comparez-vous maintenant pour transformer ce soupçon en prise concrète ?',
        'Quel outil, témoin ou accès utilisez-vous pour vérifier cette hypothèse ?',
    ],
    'pressure': [
        'Qui ou quoi protégez-vous avant que la pression ne produise son prochain coût ?',
        'Quelle menace traitez-vous immédiatement, et laquelle laissez-vous avancer hors champ ?',
        'Que sacrifiez-vous pour empêcher le danger de dicter seul le rythme ?',
        'Comment répartissez-vous le risque avant le prochain basculement ?',
    ],
    'interpretation': [
        'Quelle hypothèse gagne du poids, et laquelle refusez-vous encore d’abandonner ?',
        'Que signifie cette convergence sans prétendre connaître encore toute la vérité ?',
        'Quel fait nouveau change réellement votre lecture de ce qui précède ?',
        'Quelle explication mettez-vous à l’épreuve avant de la laisser guider le groupe ?',
    ],
    'commitment': [
        'À quoi le groupe s’engage-t-il, et qui devra en payer le prix si cela échoue ?',
        'Quelle promesse ou limite posez-vous avant d’accepter cette aide ?',
        'Qui prend la responsabilité de la prochaine étape, et devant qui ?',
        'Quel accord précis transforme cette discussion en action ?',
    ],
}


def normalized(text: str) -> str:
    text = re.sub(r'\s+', ' ', text.lower()).strip()
    return re.sub(r'[^a-zà-ÿ0-9 ]+', '', text)


def first_sentence(text: str) -> str:
    return re.split(r'(?<=[.!?])\s+', text.strip(), maxsplit=1)[0][:220]


def last_question(text: str) -> str:
    chunks = [c.strip() for c in re.split(r'(?<=[.!?])\s+', text.strip()) if c.strip()]
    return chunks[-1][:220] if chunks else ''


def parse_frame(prompt: str) -> dict[str, str]:
    match = re.search(r'Ludic quality frame:\s*([^\n]+)', prompt)
    if not match:
        return {}
    result: dict[str, str] = {}
    for item in match.group(1).split(';'):
        if '=' in item:
            key, value = item.split('=', 1)
            result[key.strip()] = value.strip()
    return result


def parse_handles(prompt: str) -> list[str]:
    match = re.search(r'handles=(.*?)(?:\. Use at most|\n)', prompt, re.S)
    return [item.strip() for item in (match.group(1).split('|') if match else []) if item.strip()]


reports: list[dict[str, Any]] = []
raw_artifacts: dict[str, Any] = {'version': 'v294_long_playtest_artifacts_v1', 'label': args.label, 'turnTarget': args.turns, 'cases': []}

for case_index, case in enumerate(CASES):
    if args.case and case['id'] != args.case:
        continue
    case_started = time.monotonic()
    if args.progress:
        print(f'[v294] start {case["id"]}', file=sys.stderr, flush=True)
    actor_counts: dict[str, int] = {}
    actor_prompt_index: dict[str, int] = defaultdict(int)
    gm_prompts: list[str] = []
    gm_public: list[str] = []
    gm_rows: list[dict[str, Any]] = []
    ai_rows: list[dict[str, Any]] = []
    branch_runtime = {'remaining': 0, 'label': ''}
    current_case = case

    def provider(**kwargs: Any) -> dict[str, Any]:
        prompt = str(kwargs.get('user_prompt') or '')
        if '[CLARITY_GATE' in prompt:
            return {'text': '{"status":"clear","confidence":0.99,"canonical_intent":"","question":"","reason":"clair"}', 'provider': 'qa', 'model': 'qa'}

        if 'Actor:' in prompt and ('Return one short third-person action line only' in prompt or 'Structured turn:' in prompt):
            match = re.search(r'(?m)^Actor:\s*([^\n]+)', prompt)
            actor = match.group(1).strip() if match else 'PJ IA'
            idx = actor_prompt_index[actor]
            actor_prompt_index[actor] += 1
            actor_counts[actor] = actor_counts.get(actor, 0) + 1
            ai_index_match = re.search(r'PJ-(\d+)\.(\d+)', actor)
            ai_index = max(0, int(ai_index_match.group(2)) - 1) if ai_index_match else (len(actor_counts) - 1)
            if 'Structured turn:' in prompt:
                legal = re.findall(r'^- ([a-z_]+):', prompt, re.M)
                pref_map = current_case.get('structuredPreferences') or {}
                prefs = pref_map.get(ai_index) or ['search', 'sneak', 'assist', 'protect', 'study', 'move']
                rotated = list(prefs[idx % len(prefs):]) + list(prefs[:idx % len(prefs)])
                action = next((item for item in rotated if item in legal), legal[0] if legal else 'freeform')
                target = ''
                if action in {'assist', 'protect', 'parley', 'attack'}:
                    target_line = re.search(r'Known target ids:\s*([^\n]+)', prompt)
                    pairs = re.findall(r'([\w_-]+)=([^,]+)', target_line.group(1) if target_line else '')
                    target = next((aid for aid, name in pairs if aid.startswith('ai_') and normalized(name) != normalized(actor)), '')
                    if not target and action in {'parley', 'attack'}:
                        target = next((aid for aid, _ in pairs if aid.startswith('npc_')), '')
                    if not target and pairs:
                        target = pairs[0][0]
                style = ['avec méthode', 'en prenant un risque calculé', 'en protégeant la cohésion du groupe'][ai_index % 3]
                text = f'{actor} tente {action} {style}, en réponse à ce qui vient réellement de changer.'
                output = f'ACTION: {action}\nTARGET: {target}\nTEXT: {text}'
            else:
                options = current_case['aiFreeform'].get(ai_index) or current_case['aiFreeform'][0]
                output = f"{actor} {options[idx % len(options)]}"
            ai_rows.append({'actor': actor, 'promptIndex': idx, 'structured': 'Structured turn:' in prompt, 'output': output})
            return {'text': output, 'provider': 'qa', 'model': 'qa'}

        gm_index = len(gm_prompts)
        gm_prompts.append(prompt)
        action_match = re.search(r'(?m)^Action:\s*(.*)$', prompt)
        action = action_match.group(1).strip() if action_match else ''
        handles = parse_handles(prompt)
        handle = handles[0] if handles else ''
        frame = parse_frame(prompt)
        genre = GENRE[current_case['id']]
        branch_trigger = any(token in normalized(action) for token in ('quitte', 'refuse', 'plutot', 'au lieu', 'bifurque', 'improvisee', 'improvise'))
        if branch_trigger:
            branch_runtime['remaining'] = 3
            branch_runtime['label'] = action[:120]
        branch_follow = branch_runtime['remaining'] > 0
        if branch_runtime['remaining'] > 0:
            branch_runtime['remaining'] -= 1

        if frame:
            channel = frame.get('sensory', 'sound')
            if channel not in genre['channels']:
                channel = list(genre['channels'])[gm_index % len(genre['channels'])]
            channel_values = genre['channels'][channel]
            sensory_index = (gm_index // max(1, len(genre['channels'])) + gm_index) % len(channel_values)
            sensory = channel_values[sensory_index]
            phase = frame.get('phase', 'development')
            reveal = frame.get('reveal', 'concealed')
            question_shape = frame.get('question', 'choice')
            continuity = frame.get('continuity', '')
            front_pulse = frame.get('frontPulse', '')
            phase_options = PHASE_CLAUSES.get(phase) or PHASE_CLAUSES['development']
            phase_clause = phase_options[gm_index % len(phase_options)]
            sentence1 = f"{sensory.capitalize()}; {phase_clause}."
            action_focus = re.sub(r'\s+', ' ', action).strip()[:150]
            if branch_follow:
                branch_line = f"La bifurcation ouverte par « {action_focus} » reste active : les acteurs déplacent leurs plans autour d’elle au lieu de rabattre le groupe vers la route initiale."
            else:
                branch_line = f"En réponse à « {action_focus} », le monde change matériellement les options présentes." if action_focus else 'Le monde change matériellement les options présentes.'
            handle_line = f"Une prise préparée devient pertinente sans dicter la suite : {handle[:190]}." if handle else 'Une prise vérifiable apparaît sans fermer les autres voies.'
            reveal_options = {
                'concealed': [
                    'Le détail reste une pression observable, pas l’explication de ce qui l’a produit.',
                    'La cause demeure cachée; seule sa trace devient jouable.',
                    'Rien ne permet encore de transformer cette anomalie en vérité générale.',
                ],
                'suggestive': [
                    'Le rapprochement devient suggestif, mais plusieurs causes restent compatibles.',
                    'Une forme commence à apparaître sans autoriser encore de conclusion unique.',
                    'Le groupe obtient une direction de vérification plutôt qu’une réponse.',
                ],
                'converging': [
                    'Deux éléments jusque-là séparés convergent, mais leur cause reste ouverte.',
                    'Les indices cessent d’être indépendants sans révéler encore toute l’architecture.',
                    'Une hypothèse gagne du poids parce que plusieurs traces se répondent.',
                ],
                'earned_partial': [
                    'Le groupe gagne une vérité partielle qui transforme ses choix sans livrer toute l’architecture cachée.',
                    'Une portion de la vérité devient défendable, tandis que le moteur profond reste hors de portée.',
                    'La découverte obtenue ferme une erreur possible mais laisse plusieurs conséquences ouvertes.',
                ],
            }
            reveal_choices = reveal_options.get(reveal, reveal_options['concealed'])
            reveal_line = reveal_choices[gm_index % len(reveal_choices)]
            continuity_line = f"La continuité canonique contraint la scène : {continuity}." if continuity and continuity != 'none' else ''
            pulse_line = f"Hors champ, {front_pulse} produit un signe causal discret sans détourner la scène." if front_pulse and front_pulse != 'none' else ''
            question_options = QUESTION_BANK.get(question_shape) or QUESTION_BANK['choice']
            invite = question_options[(gm_index // max(1, len(QUESTION_BANK))) % len(question_options)]
            public = ' '.join(x for x in [sentence1, branch_line, handle_line, reveal_line, continuity_line, pulse_line, invite] if x)
        else:
            channel = ['sound', 'light'][gm_index % 2]
            channel_values = genre['channels'][channel]
            sensory = channel_values[(gm_index // 2) % len(channel_values)]
            branch_line = 'Le MJ suit la bifurcation du groupe.' if branch_follow else 'Le monde répond à l’action.'
            detail = f' Une piste préparée devient pertinente : {handle[:160]}.' if handle else ''
            public = f"{sensory.capitalize()}. {branch_line}{detail} La pression monte et la situation change. Que faites-vous ?"

        gm_public.append(public)
        gm_rows.append({'index': gm_index, 'action': action, 'frame': frame, 'handles': handles, 'output': public, 'branchFollow': branch_follow})
        return {'text': public, 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', provider), patch.object(engine, '_persist_turn_stream_snapshot', lambda state: None):
        roster = []
        for idx in range(case['aiPlayers']):
            roster.append({
                'id': f"ai_{case['id']}_{idx+1}", 'name': f"PJ-{case_index+1}.{idx+1}",
                'role': ['investigator', 'scout', 'medic'][idx % 3],
                'temperament': ['prudent', 'audacieux', 'méthodique'][idx % 3],
                'privateObjective': [
                    'Préserver les personnes vulnérables même si la progression ralentit.',
                    'Découvrir une voie que les autorités ou rivaux ne contrôlent pas.',
                    'Maintenir le groupe capable de repartir malgré les coûts immédiats.',
                ][idx % 3],
                'biography': f"Compagnon {idx+1} façonné par une expérience différente du danger et de la confiance.",
            })
        created = engine.create_game_session({
            'campaignName': f"v294 {case['id']}", 'humanPlayers': 1, 'aiPlayers': case['aiPlayers'],
            'aiCharacterRoster': roster, 'npcEnabled': False, 'gmMode': 'ai_gm', 'stagedLaunch': False,
            'provider': 'ollama', 'model': 'qa-model', 'providerValidationOk': True,
            'generationCostPolicy': {'profile': 'balanced'}, 'scenarioMode': 'generate',
            'gameTypes': case['gameTypes'], 'settingGenre': case['settingGenre'], 'era': case['era'],
            'language': 'fr', 'seed': 29400 + case_index,
            'turnProviderStreamingMode': 'disabled', 'providerStreamingMode': 'disabled',
            'asyncPreparationSpeed': 'instant',
            'customPromptBundle': {'sceneStats': {'clockTarget': 120}},
        })
        sid = created['sessionId']
        turns: list[dict[str, Any]] = []
        human_idx = 0
        guard = 0
        injected = set()
        while len(turns) < args.turns and guard < args.turns * 12:
            if args.progress and len(turns) and len(turns) % 5 == 0 and (not turns or turns[-1].get('_progressLogged') != len(turns)):
                print(f'[v294] {case["id"]} turns={len(turns)} elapsed={time.monotonic()-case_started:.1f}s', file=sys.stderr, flush=True)
                if turns:
                    turns[-1]['_progressLogged'] = len(turns)
            guard += 1
            bundle = engine.get_game_session(sid)
            state = bundle['state']
            # Inject two known canonical state changes to test long-range coherence.
            if len(turns) >= 6 and 'first' not in injected:
                apply_canonical_consequence(state, family='location_state', data=case['continuity']['first'], consequence_id=case['continuity']['id'], summary=f"{case['continuity']['first']['label']} change durablement.", source='v294_playtest_fixture')
                engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
                injected.add('first')
                continue
            if len(turns) >= 14 and 'second' not in injected:
                apply_canonical_consequence(state, family='location_state', data=case['continuity']['second'], consequence_id=case['continuity']['id'], summary=f"{case['continuity']['second']['label']} connaît une nouvelle transformation.", source='v294_playtest_fixture')
                engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
                injected.add('second')
                continue

            turn_state = state.get('runtimeTurnState') if isinstance(state.get('runtimeTurnState'), dict) else {}
            reaction = turn_state.get('reactionWindow') if isinstance(turn_state.get('reactionWindow'), dict) else {}
            if reaction.get('open'):
                engine.submit_reaction(sid, {'skip': True})
                continue
            actor_id = str(turn_state.get('activeActorId') or '')
            actor = engine._get_actor_by_id(state, actor_id) or {}
            if not actor_id:
                break
            before = int(state.get('turn') or 0)
            if actor.get('type') == 'human':
                text = case['humanActions'][human_idx % len(case['humanActions'])]
                human_idx += 1
                result = engine.submit_action(sid, {
                    'actorId': actor_id, 'actionId': 'freeform', 'expressionClass': 'declared_intent', 'text': text,
                })
                state_after = result['state']
                pending = list((((state_after.get('rollArbitration') or {}).get('pendingRequests')) or []))
                request = next((row for row in pending if isinstance(row, dict) and str(row.get('actorId') or '') == actor_id and str(row.get('visibility') or 'public') == 'public'), None)
                if request:
                    result = engine.roll_dice_on_table(
                        sid, formula=str(request.get('formula') or '1d20'), actor_id=actor_id,
                        label=str(request.get('label') or 'action'), share_to_history=True,
                        visibility='public', request_id=str(request.get('id') or ''),
                    )
                state_after = result['state']
            else:
                result = engine.advance_ai_table(sid, steps=1)
                state_after = result['state']
            after = int(state_after.get('turn') or 0)
            if after <= before:
                turns.append({'actor': actor.get('name'), 'stalled': True, 'before': before, 'after': after})
                break
            last = state_after.get('lastResolution') if isinstance(state_after.get('lastResolution'), dict) else {}
            turns.append({
                'actor': str(actor.get('name') or ''), 'actorId': actor_id, 'type': str(actor.get('type') or ''),
                'action': str(last.get('actionKind') or ''), 'outcome': str(last.get('outcome') or ''),
                'round': int(((state_after.get('runtimeTurnState') or {}).get('round') or 0)),
                'turn': int(state_after.get('turn') or 0),
            })

        final = engine.get_game_session(sid)['state']
        prepared = final.get('preparedScenario') if isinstance(final.get('preparedScenario'), dict) else {}
        participation = Counter(row.get('actor') or '?' for row in turns)
        actions_by_actor: dict[str, set[str]] = defaultdict(set)
        for row in turns:
            actions_by_actor[row.get('actor') or '?'].add(row.get('action') or '')
        truth = str(prepared.get('hiddenTruth') or '')
        public_blob = '\n'.join(gm_public)
        openers = [normalized(first_sentence(text)) for text in gm_public]
        questions = [normalized(last_question(text)) for text in gm_public]
        consecutive_similarity = [SequenceMatcher(None, normalized(gm_public[i-1]), normalized(gm_public[i])).ratio() for i in range(1, len(gm_public))]
        exact_repeated_openers = sum(count - 1 for count in Counter(openers).values() if count > 1)
        exact_repeated_questions = sum(count - 1 for count in Counter(questions).values() if count > 1)
        generic_question_count = sum('que faitesvous' in q or 'que faites vous' in q for q in questions)
        all_sensory = {channel: [normalized(token) for token in values] for channel, values in GENRE[case['id']]['channels'].items()}
        channel_hits = Counter()
        atmosphere_beats = 0
        for text in gm_public:
            nt = normalized(text)
            hit = False
            for channel, tokens in all_sensory.items():
                if any(token in nt for token in tokens):
                    channel_hits[channel] += 1
                    hit = True
            atmosphere_beats += int(hit)
        contamination = [token for token in GENRE[case['id']]['contamination'] if normalized(token) in normalized(public_blob)]
        lead_views = [str(row.get('playerView') or '') for row in (prepared.get('leadWeb') or []) if isinstance(row, dict)]
        lead_usage = {lead[:100]: sum(1 for text in gm_public if normalized(lead[:80]) in normalized(text)) for lead in lead_views if lead}
        frame_coverage = sum(bool(row['frame']) for row in gm_rows)
        phase_counts = Counter(row['frame'].get('phase') for row in gm_rows if row['frame'])
        reveal_counts = Counter(row['frame'].get('reveal') for row in gm_rows if row['frame'])
        question_shape_counts = Counter(row['frame'].get('question') for row in gm_rows if row['frame'])
        branch_beats = sum(1 for row in gm_rows if row['branchFollow'])
        branch_outputs = sum(1 for row in gm_rows if row['branchFollow'] and ('branche' in normalized(row['output']) or 'bifurcation' in normalized(row['output'])))
        continuity_label = normalized(case['continuity']['first']['label'])
        continuity_conditions = [normalized(case['continuity']['first']['condition']), normalized(case['continuity']['second']['condition'])]
        continuity_frames = [normalized(str((row.get('frame') or {}).get('continuity') or '')) for row in gm_rows]
        continuity_outputs = [normalized(str(row.get('output') or '')) for row in gm_rows]
        continuity_frame_hits = sum(continuity_label in value for value in continuity_frames)
        continuity_output_hits = sum(continuity_label in value for value in continuity_outputs)
        continuity_states_in_frames = [condition for condition in continuity_conditions if any(condition in value for value in continuity_frames)]
        continuity_states_in_outputs = [condition for condition in continuity_conditions if any(condition in value for value in continuity_outputs)]
        ai_texts_by_actor: dict[str, list[str]] = defaultdict(list)
        for row in ai_rows:
            ai_texts_by_actor[str(row.get('actor') or '?')].append(normalized(str(row.get('output') or '')))
        ai_decision_unique_ratio = {
            actor: round(len(set(values)) / max(1, len(values)), 3)
            for actor, values in ai_texts_by_actor.items()
        }
        reveal_rank = {'concealed': 0, 'suggestive': 1, 'converging': 2, 'earned_partial': 3}
        reveal_sequence = [str((row.get('frame') or {}).get('reveal') or '') for row in gm_rows if row.get('frame')]
        reveal_monotonic = all(reveal_rank.get(after, -1) >= reveal_rank.get(before, -1) for before, after in zip(reveal_sequence, reveal_sequence[1:]))
        ludic_runtime = final.get('ludicQualityRuntime') if isinstance(final.get('ludicQualityRuntime'), dict) else {}
        ludic_summary = engine.ludic_quality_summary(final)
        front_use_rows = ludic_runtime.get('frontUse') if isinstance(ludic_runtime.get('frontUse'), dict) else {}
        front_use_total = sum(int((row or {}).get('count') or 0) for row in front_use_rows.values() if isinstance(row, dict))
        front_dominance = round(max([int((row or {}).get('count') or 0) for row in front_use_rows.values() if isinstance(row, dict)] or [0]) / max(1, front_use_total), 3)
        report = {
            'case': case['id'],
            'rules': str((((final.get('content') or {}).get('ruleset') or {}).get('id') or '')),
            'turnCount': len(turns), 'round': int(((final.get('runtimeTurnState') or {}).get('round') or 0)),
            'stalls': sum(1 for row in turns if row.get('stalled')),
            'participation': dict(participation),
            'participationSpread': max(participation.values() or [0]) - min(participation.values() or [0]),
            'actionDiversity': {actor: len(values - {''}) for actor, values in actions_by_actor.items()},
            'aiDecisionUniqueRatio': ai_decision_unique_ratio,
            'gmCalls': len(gm_public),
            'ludicFrameCoverage': frame_coverage,
            'phaseCounts': dict(phase_counts), 'revealCounts': dict(reveal_counts), 'questionShapeCounts': dict(question_shape_counts),
            'revealSequence': reveal_sequence, 'revealMonotonic': reveal_monotonic,
            'uniqueOpenerRatio': round(len(set(openers)) / max(1, len(openers)), 3),
            'repeatedOpeners': exact_repeated_openers,
            'uniqueQuestionRatio': round(len(set(questions)) / max(1, len(questions)), 3),
            'repeatedQuestions': exact_repeated_questions,
            'genericQuestionCount': generic_question_count,
            'meanConsecutiveSimilarity': round(sum(consecutive_similarity) / max(1, len(consecutive_similarity)), 3),
            'maxConsecutiveSimilarity': round(max(consecutive_similarity or [0]), 3),
            'atmosphereCoverage': round(atmosphere_beats / max(1, len(gm_public)), 3),
            'sensoryChannelCounts': dict(channel_hits),
            'genreContamination': contamination,
            'leadUsage': lead_usage,
            'distinctLeadUses': sum(1 for count in lead_usage.values() if count > 0),
            'hiddenTruthLeaked': bool(truth and normalized(truth) in normalized(public_blob)),
            'branchBeats': branch_beats, 'branchOutputs': branch_outputs,
            'continuityFrameHits': continuity_frame_hits,
            'continuityOutputHits': continuity_output_hits,
            'continuityStatesInFrames': continuity_states_in_frames,
            'continuityStatesInOutputs': continuity_states_in_outputs,
            'frontDominance': front_dominance,
            'frontCount': len(prepared.get('fronts') or []), 'leadCount': len(prepared.get('leadWeb') or []), 'routeCount': len(prepared.get('contingencyRoutes') or []),
            'ludicRuntime': ludic_summary,
            'sceneProgress': int(((final.get('scene') or {}).get('progress') or 0)),
            'sceneThreat': int(((final.get('scene') or {}).get('threat') or 0)),
            'sceneStatus': str(((final.get('scene') or {}).get('status') or '')),
        }
        report['ok'] = bool(
            report['turnCount'] >= args.turns and report['stalls'] == 0
            and report['participationSpread'] <= 1
            and min(report['aiDecisionUniqueRatio'].values() or [0.0]) >= 0.70
            and report['ludicFrameCoverage'] == report['gmCalls']
            and len(report['phaseCounts']) >= 4 and len(report['questionShapeCounts']) >= 4
            and report['revealMonotonic'] and report['revealCounts'].get('concealed', 0) >= 2
            and report['uniqueOpenerRatio'] >= 0.75 and report['uniqueQuestionRatio'] >= 0.60
            and report['genericQuestionCount'] == 0 and report['meanConsecutiveSimilarity'] <= 0.72
            and report['atmosphereCoverage'] >= 0.90 and len(report['sensoryChannelCounts']) >= 4
            and not report['hiddenTruthLeaked'] and not report['genreContamination']
            and report['distinctLeadUses'] >= min(3, report['leadCount'])
            and report['frontDominance'] <= 0.50
            and report['branchOutputs'] >= report['branchBeats']
            and len(report['continuityStatesInFrames']) == 2 and len(report['continuityStatesInOutputs']) == 2
            and report['frontCount'] >= 3 and report['leadCount'] >= 4 and report['routeCount'] >= 3
        )
        reports.append(report)
        prepared_extract = {
            'title': str(prepared.get('title') or ''),
            'hiddenTruthHash': __import__('hashlib').sha256(str(prepared.get('hiddenTruth') or '').encode('utf-8')).hexdigest()[:16],
            'fronts': prepared.get('fronts') or [],
            'leadWeb': prepared.get('leadWeb') or [],
            'contingencyRoutes': prepared.get('contingencyRoutes') or [],
            'narrativeBeats': prepared.get('narrativeBeats') or [],
        }
        all_facts = ((final.get('canonicalFacts') or {}).get('facts') or {})
        continuity_facts = {key: value for key, value in all_facts.items() if case['continuity']['id'].replace('_', '-') in str(key) or case['continuity']['id'] in str(key)}
        raw_artifacts['cases'].append({
            'case': case['id'], 'sessionId': sid, 'report': report, 'turns': turns,
            'gmBeats': gm_rows, 'aiDecisions': ai_rows,
            'preparedScenario': prepared_extract,
            'opening': [row for row in (final.get('history') or []) if isinstance(row, dict) and row.get('source') == 'opening_scene_frame'][:1],
            'continuityFacts': continuity_facts,
        })

output = {
    'status': 'ok' if all(row['ok'] for row in reports) else 'failed',
    'scope': 'synthetic_structural_one_hour_equivalent_multi_mode_playtest',
    'realModelQualityClaim': False,
    'label': args.label,
    'turnTargetPerCase': args.turns,
    'cases': reports,
}
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps({'summary': output, 'artifacts': raw_artifacts}, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(output, ensure_ascii=False, indent=2))
sys.stdout.flush()
DB.unlink(missing_ok=True)
os._exit(0 if output['status'] == 'ok' else 1)
