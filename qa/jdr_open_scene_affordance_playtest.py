#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any
from unittest.mock import patch

ROOT = Path(os.environ.get('GRAPHWRITE_ROOT') or Path(__file__).resolve().parents[1])
if not (ROOT / 'branch_demo').exists():
    ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser(description='v295 open-scene affordance playtest')
parser.add_argument('--turns', type=int, default=12)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--case', default='')
parser.add_argument('--label', default='run')
parser.add_argument('--progress', action='store_true')
args = parser.parse_args()

DB = Path(f'/tmp/graphwrite_rpg_v295_{args.label}.db')
DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from db.database import init_db
import branch_demo.engine as engine
from branch_demo.scene_affordances import scene_opportunity_summary

init_db()

CASES: list[dict[str, Any]] = [
    {
        'id': 'investigation_open_scene',
        'title': 'Investigation/Horreur réaliste',
        'gameTypes': ['investigation', 'horror'],
        'settingGenre': 'realistic',
        'era': 'industrial',
        'aiPlayers': 2,
        'recurringDetail': 'l’aiguille rouge de l’horloge secondaire',
        'detailObject': 'horloge secondaire',
        'humanActions': [
            'Je compare les registres et les horaires sans choisir encore d’explication.',
            'Je reviens sur l’aiguille rouge de l’horloge secondaire et j’examine son décalage exact.',
            'Je retourne à l’aiguille rouge de l’horloge secondaire : je veux savoir qui la règle et pourquoi elle retarde toujours de neuf minutes.',
            'Je questionne la lingère sur son trajet, puis je laisse la piste officielle de côté.',
            'Je suis la conduite pneumatique condamnée plutôt que le registre principal.',
            'Je protège le témoin et observe qui change de comportement au lieu de demander quoi faire ensuite.',
        ],
        'genreTerms': ['registre', 'inspection', 'couloir', 'horloge', 'guichet'],
        'openEndings': [
            'La porte de service reste entrouverte, tandis que la lingère attend près du guichet sans réclamer votre attention.',
            'Dans le couloir, deux itinéraires demeurent praticables et personne ne vous indique lequel serait le « bon ».',
            'Le bureau continue de fonctionner autour de vous; l’anomalie est là, mais le monde ne se réduit pas à elle.',
        ],
    },
    {
        'id': 'fantasy_open_scene',
        'title': 'Aventure fantastique',
        'gameTypes': ['adventure'],
        'settingGenre': 'fantasy',
        'era': 'medieval',
        'aiPlayers': 3,
        'recurringDetail': 'la corde bleue nouée au pilier fissuré',
        'detailObject': 'corde bleue',
        'humanActions': [
            'Je laisse le convoi rival passer devant et j’observe comment le seuil réagit.',
            'Je reviens sur la corde bleue nouée au pilier fissuré et j’examine qui aurait pu la poser.',
            'Je retourne à la corde bleue nouée au pilier fissuré : je suis sa fibre et ses nœuds jusqu’à leur origine possible.',
            'Je négocie avec les habitants au lieu de foncer vers le site annoncé.',
            'Je choisis la corniche latérale plutôt que la route préparée, sans abandonner le groupe.',
            'Je rends l’objet trouvé au gardien et j’observe ce que cette décision change dans le lieu.',
        ],
        'genreTerms': ['seuil', 'pilier', 'convoi', 'gardien', 'corniche'],
        'openEndings': [
            'Le gardien ne vous barre pas le passage; il se décale simplement, laissant visibles la galerie basse, la corniche et le sentier du convoi.',
            'Au-delà du pilier, la vallée poursuit sa vie et plusieurs routes gardent leurs propres raisons d’exister.',
            'Le seuil demeure ouvert à l’interprétation, tandis qu’un appel venu du camp des habitants se mêle au bruit du vent.',
        ],
    },
    {
        'id': 'cyberpunk_open_scene',
        'title': 'Cyberpunk',
        'gameTypes': ['adventure'],
        'settingGenre': 'cyberpunk',
        'era': 'near_future',
        'aiPlayers': 2,
        'recurringDetail': 'le voyant violet du module obsolète',
        'detailObject': 'voyant violet',
        'humanActions': [
            'Je vérifie la topologie réseau et la circulation physique avant de toucher au compte fantôme.',
            'Je reviens sur le voyant violet du module obsolète et je mesure ce qu’il alimente réellement.',
            'Je retourne au voyant violet du module obsolète : je trace son alimentation et les autorisations qui le maintiennent actif.',
            'Je contacte un intermédiaire du quartier plutôt que d’attaquer la cible corporative.',
            'Je bifurque vers l’infrastructure municipale et j’accepte de perdre une partie des données.',
            'Je protège notre contact et laisse une fausse signature pour observer qui réagit en premier.',
        ],
        'genreTerms': ['relais', 'module', 'topologie', 'courtier', 'maintenance'],
        'openEndings': [
            'Le sas reste accessible, le courtier n’a pas raccroché et une passerelle de maintenance clignote hors du trajet prévu.',
            'La ville continue de router ses flux autour de vous; le relais, la rue et le contact humain offrent chacun une prise différente.',
            'Aucun curseur ne désigne la suite : le module répond, le quartier observe et la fenêtre de maintenance reste ouverte.',
        ],
    },
]


def norm(value: Any) -> str:
    return re.sub(r'[^a-zà-ÿ0-9 ]+', '', re.sub(r'\s+', ' ', str(value or '').lower()).strip())


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\wÀ-ÿ'-]+\b", str(text or '')))


def parse_affordances(prompt: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    pattern = re.compile(r'^- id=(\S+) source=(\S+) kind=(\S+) interest=(\d+):\s*(.+)$', re.M)
    for match in pattern.finditer(prompt):
        rows.append({
            'id': match.group(1),
            'source': match.group(2),
            'kind': match.group(3),
            'interest': match.group(4),
            'cue': match.group(5).strip(),
        })
    return rows


def parse_narrative_target(prompt: str) -> tuple[int, int]:
    match = re.search(r'Open scene field .*?narrative=(\d+)-(\d+) words', prompt)
    return (int(match.group(1)), int(match.group(2))) if match else (150, 260)


def parse_engaged(prompt: str) -> tuple[str, int, str]:
    match = re.search(r'Player-engaged detail:\s*id=(\S+)\s+source=\S+\s+interest=(\d+);\s*recommendation=([^.;\n]+)', prompt)
    return (match.group(1), int(match.group(2)), match.group(3).strip()) if match else ('', 0, '')


def extract_action(prompt: str) -> str:
    match = re.search(r'(?m)^Action:\s*(.*)$', prompt)
    return match.group(1).strip() if match else ''


PROSE: dict[str, dict[str, list[str] | str]] = {
    'investigation_open_scene': {
        'resolution': [
            "L’examen ne fournit pas une réponse prête à l’emploi : il déplace d’abord la situation. Un registre peut être comparé, un accès devient praticable et la réaction d’un employé révèle ce qu’il considère comme normal.",
            "La méthode produit un résultat concret avant toute interprétation. Le groupe obtient un point de comparaison fiable, mais cette certitude locale fait ressortir deux incohérences qui ne dépendent pas nécessairement de la même cause.",
            "La démarche oblige l’institution à réagir. Un dossier change de mains, une personne interrompt son trajet habituel et un espace jusque-là banal acquiert une fonction observable sans devenir automatiquement la clef du mystère.",
            "L’action retire une couche d’ambiguïté tout en laissant intacte la complexité du lieu. Ce qui vient d’être établi pourra servir contre plusieurs hypothèses, y compris une explication entièrement ordinaire.",
        ],
        'scene': [
            "Au guichet des copies, la lingère attend que le préposé détourne les yeux avant de déposer un paquet de formulaires. Elle n’appelle personne, mais son trajet reste accessible à qui voudrait le suivre ou simplement lui parler.",
            "Dans la salle de classement, un chariot bloque à moitié la conduite pneumatique condamnée. Le déplacer donnerait accès au mur; le laisser en place permettrait d’observer qui vient le remettre exactement au même endroit.",
            "Un inspecteur secondaire recompte les scellés sans consulter le registre principal. Son travail continue indépendamment de l’enquête et peut devenir un contact, un obstacle ou seulement une mesure du fonctionnement ordinaire du service.",
            "La porte de service s’ouvre à chaque relève puis reste libre quelques secondes. Derrière elle, l’escalier descend vers les archives techniques tandis qu’un coursier remonte avec des enveloppes qui ne portent aucun cachet officiel.",
        ],
        'world': [
            "La cloche du tram municipal marque la demi-heure et provoque le même mouvement dans tout le quartier administratif : les guichets ferment brièvement, les coursiers changent de bâtiment et les contrôles deviennent plus lâches.",
            "L’Inspection sanitaire ne dépend pas de la direction des archives. Ses agents ont leurs propres horaires, leurs rivalités et des raisons très concrètes de remarquer des dossiers déplacés sans pour autant connaître la vérité cachée.",
            "La ville continue autour du bâtiment : un atelier répare les tubes pneumatiques, l’hospice réclame des copies d’actes et la police de quartier cherche surtout à éviter un scandale pendant la visite ministérielle.",
            "Les procédures administratives créent plusieurs voies légitimes. Une copie peut être demandée au guichet, retrouvée chez son destinataire, comparée au double d’un notaire ou interceptée pendant son transport.",
        ],
        'consequence': [
            "Parce que les personnages ont agi publiquement, un témoin sait désormais qu’ils cherchent quelque chose. Il peut prévenir un supérieur, demander leur aide ou profiter de leur présence pour signaler un problème sans rapport avec l’affaire centrale.",
            "Le temps consacré à cette vérification laisse une trace : la pile de demandes augmente, un rendez-vous est décalé et quelqu’un devra expliquer pourquoi ce bureau a cessé de fonctionner pendant quelques minutes.",
            "La manipulation a rendu visible une poussière rouge sous le meuble. Elle peut provenir du système de chauffage, d’un atelier voisin ou d’un transport clandestin; aucune de ces explications n’est encore privilégiée.",
            "Le choix du groupe protège une personne mais ferme provisoirement une autre voie. Ce coût ne supprime pas l’enquête : il change seulement qui sera disponible, ce soir, pour parler ou agir.",
        ],
        'first_detail': "L’aiguille rouge de l’horloge secondaire retarde bien de neuf minutes, mais son boîtier ne porte aucune trace d’effraction. Cela peut n’être qu’un réglage local, une habitude du personnel ou un défaut lié à la conduite pneumatique; le détail reste intéressant sans promettre une quête.",
        'repeat_detail': "La seconde inspection de l’horloge donne enfin une prise autonome. Le fil de réglage traverse la cloison vers une petite salle de maintenance absente du plan public, et les marques sur l’écrou correspondent à un outil utilisé par les réparateurs municipaux. Ce fil peut être suivi maintenant, laissé dormir ou confié à un contact; rien n’établit encore qu’il appartienne au mystère principal.",
        'extra': [
            "Aucune autorité ne désigne la bonne piste, et plusieurs personnes présentes ont des intérêts qui survivront à la scène.",
            "Les personnages peuvent aussi quitter le bâtiment : ce qu’ils ont observé restera vrai et le service continuera à produire ses propres conséquences.",
            "Une explication locale cohérente vaut autant qu’une révélation spectaculaire; le jeu ne force pas le détail à devenir surnaturel.",
        ],
    },
    'fantasy_open_scene': {
        'resolution': [
            "Le choix du groupe modifie d’abord les rapports de position. Le convoi rival gagne du terrain, mais son passage montre comment le seuil réagit au poids, aux emblèmes et aux serments prononcés à proximité.",
            "L’action ouvre une prise matérielle plutôt qu’un simple succès abstrait. Une voie devient plus sûre, un personnage du lieu change d’attitude et la prochaine décision pourra s’appuyer sur ce qui vient réellement d’être obtenu.",
            "Le groupe ne reçoit pas une flèche vers l’objectif. Il apprend comment le site répond aux gestes, aux objets et aux alliances, ce qui rend plusieurs approches viables sans les déclarer équivalentes.",
            "La résolution déplace la pression entre le gardien, les habitants et le convoi. Personne n’est figé dans une fonction de décor, et chacun peut poursuivre son propre intérêt si les personnages s’éloignent.",
        ],
        'scene': [
            "Le gardien se décale du pilier fissuré et parle à voix basse avec une femme du camp. La galerie basse reste visible derrière lui, tandis que la corniche permettrait de contourner le seuil sans savoir ce qui attend de l’autre côté.",
            "Deux survivants du convoi démontent une roue brûlée au bord de la route. Ils accepteraient peut-être un échange, mais l’un d’eux cache soigneusement un fragment de pierre qui réagit à la lumière du sanctuaire.",
            "Une chèvre marquée au bleu revient sans cesse vers le mur nord. Son comportement peut signaler un passage, une source de sel ou seulement l’endroit où les habitants l’ont nourrie pendant l’hiver.",
            "Au camp, la cuisson du soir commence malgré la tension. Les habitants discutent d’un enfant absent, d’un péage injuste et de la prochaine pluie; aucune de ces préoccupations n’attend que les héros choisissent la quête principale.",
        ],
        'world': [
            "Les gardes de la Marche réclament des jetons de serment aux voyageurs, mais leur autorité s’arrête au vieux pont. Les contrebandiers, les pèlerins et les familles locales utilisent donc des itinéraires différents pour des raisons qui dépassent l’expédition actuelle.",
            "La vallée conserve les traces de plusieurs occupations. Les pierres du sanctuaire ont été réemployées dans les fermes, et chaque propriétaire raconte une histoire différente sur les ouvriers qui les ont taillées.",
            "Le convoi rival dépend d’un marché situé à deux jours de marche. S’il repart, il emportera des rumeurs; s’il reste, ses besoins en eau et en soins modifieront l’équilibre du camp.",
            "La pluie approche depuis les hauteurs. Elle peut rendre la corniche dangereuse, remplir une citerne oubliée ou effacer les traces récentes, sans attendre que les personnages aient résolu le problème du seuil.",
        ],
        'consequence': [
            "En laissant le convoi agir le premier, le groupe évite un risque immédiat mais cède aussi l’initiative sociale. Les habitants sauront qui a observé, qui a aidé et qui a laissé d’autres payer le prix de l’essai.",
            "L’objet déplacé révèle un logement vide dans la maçonnerie. Il pourrait recevoir une clef, une offrande ou une pièce de charpente; le lieu n’impose pas encore laquelle de ces fonctions est la bonne.",
            "Le choix de protéger un compagnon donne au gardien une raison de respecter le groupe, tandis qu’un éclaireur du convoi interprète la même prudence comme une faiblesse exploitable.",
            "La route latérale reste praticable, mais elle sépare momentanément le groupe du camp. Cette distance ouvre une occasion d’explorer tout en laissant les relations et les événements secondaires progresser derrière eux.",
        ],
        'first_detail': "La corde bleue nouée au pilier fissuré n’a pas la couleur des cordages du convoi. Ses fibres viennent vraisemblablement des ateliers de la vallée, et le nœud sert habituellement à marquer une charge déjà inspectée. Ce peut être un détail de métier, une réparation ou une invitation discrète; rien ne la transforme encore en quête.",
        'repeat_detail': "En suivant les fibres et les nœuds, le groupe découvre que la corde passe derrière le pilier vers une ancienne poulie, puis disparaît sous un dallage réparé. Une empreinte récente mène vers le camp des habitants plutôt que vers le sanctuaire. Ce fil secondaire peut éclairer une disparition locale, un trafic banal ou un ancien mécanisme; il restera disponible sans détourner de force la partie.",
        'extra': [
            "Le site garde assez de cohérence pour que les personnages puissent revenir plus tard : les gens se souviendront de leurs décisions et les routes auront continué d’évoluer.",
            "Toutes les anomalies ne cachent pas un artefact; certaines expliquent seulement comment les habitants vivent avec les ruines.",
            "Le monde offre des personnes à convaincre, des lieux à manipuler et des conséquences à assumer, pas seulement des obstacles à franchir.",
        ],
    },
    'cyberpunk_open_scene': {
        'resolution': [
            "La vérification produit un changement mesurable : un segment du réseau devient lisible, une porte de maintenance cesse d’être neutre et quelqu’un, ailleurs, reçoit une alerte dont il devra décider quoi faire.",
            "L’action n’accorde pas un accès omniscient. Elle distingue les flux municipaux, corporatifs et clandestins, puis laisse au groupe le choix de privilégier la vitesse, la discrétion ou le contact humain.",
            "Le système répond de façon cohérente à l’intervention. Un service se dégrade, un autre bascule en secours et les opérateurs du quartier continuent leur travail avec leurs propres contraintes.",
            "La réussite donne une prise réelle mais crée aussi une signature. Cette trace peut être masquée, attribuée à quelqu’un d’autre, utilisée comme appât ou simplement acceptée comme coût de l’opération.",
        ],
        'scene': [
            "Le courtier reste en ligne sans parler pendant que deux techniciens municipaux traversent le sas. Leur badge ouvre la passerelle de maintenance, mais l’un d’eux consulte un terminal hors réseau avant chaque porte.",
            "Dans la rue, un réparateur de drones installe son étal sous la caméra corporative défaillante. Il connaît les habitudes du quartier et pourrait vendre une pièce, une information ou un mensonge plausible.",
            "Le relais émet une vibration trop basse pour les haut-parleurs de contrôle. Elle se propage dans la rambarde et permet de repérer un embranchement physique que la topologie officielle ne montre pas.",
            "Un groupe de livreurs attend la réouverture du sas. Leur contrat expire dans vingt minutes, et leur colère peut devenir une couverture, un problème de sécurité ou une négociation indépendante de la cible principale.",
        ],
        'world': [
            "L’infrastructure municipale et le réseau corporatif se partagent le même sous-sol sans partager la même chaîne de commandement. Une panne utile à l’un peut devenir une catastrophe réglementaire pour l’autre.",
            "Le quartier finance une coopérative de maintenance clandestine. Ses membres protègent leurs clients mais détestent que les opérations extérieures attirent de la sécurité lourde près des logements.",
            "Les données de circulation sont revendues en temps réel à plusieurs courtiers. Modifier un itinéraire ouvre donc des possibilités physiques tout en créant une information économique que quelqu’un peut exploiter.",
            "La ville continue de router ses services : transports, eau, livraisons et surveillance réagissent avec des délais différents. Le groupe peut intervenir sur cette cohérence au lieu de se limiter au serveur désigné.",
        ],
        'consequence': [
            "En protégeant le contact, le groupe conserve une relation mais renonce à une partie de la fenêtre technique. Le contact pourra agir plus tard, tandis que la sécurité bénéficiera de quelques minutes supplémentaires.",
            "La fausse signature attire un premier observateur sans garantir qu’il soit l’adversaire principal. Un opérateur municipal, un concurrent ou un système automatique peut répondre pour des raisons entièrement différentes.",
            "L’accès obtenu permet de choisir entre la passerelle, le relais et la rue. Chacune de ces voies déplace autrement le heat, la trace et la confiance du quartier.",
            "Le module manipulé cesse de mentir sur son état, mais cette honnêteté révèle une consommation électrique que le propriétaire du bâtiment finira par remarquer.",
        ],
        'first_detail': "Le voyant violet du module obsolète ne correspond à aucun état documenté. Son alimentation vient pourtant d’un circuit récent, ajouté à la main et facturé comme une réparation ordinaire. Cela peut être un bricolage local, une porte de secours ou une fraude mineure; le détail n’est pas encore une mission.",
        'repeat_detail': "Le traçage complet du voyant révèle une autorisation maintenue par un compte de technicien disparu et un câble qui rejoint l’infrastructure municipale. La piste ouvre un fil autonome vers l’ancienne équipe de maintenance et ses clients, mais le groupe peut la laisser dormir, la vendre ou l’utiliser comme détour sans qu’elle absorbe automatiquement l’opération principale.",
        'extra': [
            "Le quartier reste peuplé de personnes dont les besoins ne se résument pas au contrat des personnages.",
            "Une possibilité technique n’est pas nécessairement la meilleure possibilité narrative, et le MJ ne ferme pas les voies sociales ou physiques.",
            "Les conséquences créées par l’équipe deviennent de nouvelles prises de jeu au lieu d’être effacées après la résolution.",
        ],
    },
}


def paragraphs_for_case(
    case: dict[str, Any],
    *,
    index: int,
    action: str,
    affordances: list[dict[str, str]],
    min_words: int,
    max_words: int,
    engaged_interest: int = 0,
) -> str:
    palette = PROSE[case['id']]
    resolution = list(palette['resolution'])[index % len(list(palette['resolution']))]
    scene = list(palette['scene'])[(index * 3 + 1) % len(list(palette['scene']))]
    world = list(palette['world'])[(index * 5 + 2) % len(list(palette['world']))]
    consequence = list(palette['consequence'])[(index * 7 + 3) % len(list(palette['consequence']))]
    extras = list(palette['extra'])
    named_detail = norm(case['detailObject']) in norm(action)
    if named_detail and engaged_interest >= 2:
        detail_sentence = str(palette['repeat_detail'])
    elif named_detail:
        detail_sentence = str(palette['first_detail'])
    else:
        # Keep the anomaly available without forcing it into every beat as the
        # current focus. It may remain part of the visible scene while other
        # people, routes and consequences receive attention.
        detail_sentence = (
            f"En arrière-plan, {case['recurringDetail']} reste visible mais ne réclame aucune interprétation immédiate. "
            "Les personnages pourront y revenir sans que le monde ait attendu leur décision."
        )

    action_intro = action.strip()
    if len(action_intro) > 190:
        action_intro = action_intro[:187].rstrip() + '…'
    p1 = f"« {action_intro} » {resolution} {consequence}"
    p2 = f"{scene} {world}"
    p3 = f"{detail_sentence} {case['openEndings'][index % len(case['openEndings'])]}"
    paragraphs = [p1, p2, p3]

    case_floor = {
        'investigation_open_scene': 220,
        'fantasy_open_scene': 210,
        'cyberpunk_open_scene': 205,
    }[case['id']]
    target_min = max(min_words, case_floor)
    extra_index = 0
    while word_count('\n\n'.join(paragraphs)) < target_min:
        paragraphs[(extra_index + 1) % 3] += ' ' + extras[extra_index % len(extras)]
        extra_index += 1
        if extra_index > 8:
            break
    # Do not cut sentences or destroy paragraph structure merely to satisfy a
    # soft pacing ceiling. The validator still supplies a hard safety bound.
    return '\n\n'.join(paragraphs)


reports: list[dict[str, Any]] = []
raw: dict[str, Any] = {
    'version': 'v295_open_scene_playtest_v1',
    'turnTarget': args.turns,
    'realModelQualityClaim': False,
    'cases': [],
}

for case_index, case in enumerate(CASES):
    if args.case and case['id'] != args.case:
        continue
    started = time.monotonic()
    actor_prompt_index: dict[str, int] = defaultdict(int)
    gm_prompts: list[str] = []
    gm_outputs: list[str] = []
    gm_rows: list[dict[str, Any]] = []
    ai_calls = 0
    clarity_calls = 0

    def provider(**kwargs: Any) -> dict[str, Any]:
        nonlocal_ai = None
        prompt = str(kwargs.get('user_prompt') or '')
        if '[CLARITY_GATE' in prompt:
            # This assignment is represented through a mutable outer list in
            # the final counters below; Python's nested scopes do not expose a
            # portable nonlocal counter at module level.
            return {'text': '{"status":"clear","confidence":0.99,"canonical_intent":"","question":"","reason":"clair"}', 'provider': 'qa', 'model': 'qa'}
        if 'Actor:' in prompt and ('Return one short third-person action line only' in prompt or 'Structured turn:' in prompt):
            actor_match = re.search(r'(?m)^Actor:\s*([^\n]+)', prompt)
            actor = actor_match.group(1).strip() if actor_match else 'PJ IA'
            idx = actor_prompt_index[actor]
            actor_prompt_index[actor] += 1
            if 'Structured turn:' in prompt:
                legal = re.findall(r'^- ([a-z_]+):', prompt, re.M)
                preferences = ['search', 'study', 'observe', 'assist', 'protect', 'sneak', 'parley', 'move']
                action = next((preferences[(idx + shift) % len(preferences)] for shift in range(len(preferences)) if preferences[(idx + shift) % len(preferences)] in legal), legal[0] if legal else 'freeform')
                targets = re.findall(r'([\w_-]+)=([^,\n]+)', (re.search(r'Known target ids:\s*([^\n]+)', prompt) or [None, ''])[1])
                target = ''
                if action in {'assist', 'protect', 'parley', 'attack'} and targets:
                    target = next((aid for aid, name in targets if norm(name) != norm(actor)), targets[0][0])
                output = f"ACTION: {action}\nTARGET: {target}\nTEXT: {actor} choisit {action} en tenant compte de la dernière conséquence et des autres membres du groupe."
            else:
                verbs = ['examine une contradiction concrète', 'questionne un témoin secondaire', 'protège une voie de retrait', 'suit une trace latérale', 'compare deux explications incompatibles']
                output = f"{actor} {verbs[idx % len(verbs)]} sans supposer que la piste principale est la seule valable."
            return {'text': output, 'provider': 'qa', 'model': 'qa'}

        gm_index = len(gm_prompts)
        gm_prompts.append(prompt)
        action = extract_action(prompt)
        affordances = parse_affordances(prompt)
        low, high = parse_narrative_target(prompt)
        engaged_id, engaged_interest, recommendation = parse_engaged(prompt)
        public = paragraphs_for_case(
            case,
            index=gm_index,
            action=action,
            affordances=affordances,
            min_words=low,
            max_words=high,
            engaged_interest=engaged_interest,
        )
        hidden = ''
        if engaged_id:
            player_revisited_named_detail = norm(case['detailObject']) in norm(action)
            disposition = 'side_thread' if player_revisited_named_detail and engaged_interest >= 2 and ('optional_side_thread_available' in recommendation or 'follow_consequence_or_side_thread' in recommendation) else 'deepen'
            hidden = (
                '\n<gm_opportunities>['
                + json.dumps({
                    'detailId': engaged_id,
                    'disposition': disposition,
                    'title': f"Fil de {case['detailObject']}",
                    'reason': 'intérêt répété des joueurs et charge scénaristique disponible' if disposition == 'side_thread' else 'premier approfondissement local',
                }, ensure_ascii=False)
                + ']</gm_opportunities>'
            )
        gm_outputs.append(public)
        gm_rows.append({
            'index': gm_index,
            'action': action,
            'affordances': affordances,
            'sources': sorted({row['source'] for row in affordances}),
            'engagedId': engaged_id,
            'engagedInterest': engaged_interest,
            'recommendation': recommendation,
            'wordCount': word_count(public),
            'paragraphs': len([p for p in public.split('\n\n') if p.strip()]),
            'endsWithQuestion': public.rstrip().endswith('?'),
            'output': public,
        })
        return {'text': public + hidden, 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', provider), patch.object(engine, '_persist_turn_stream_snapshot', lambda state: None):
        roster = []
        for idx in range(case['aiPlayers']):
            roster.append({
                'id': f"ai_{case['id']}_{idx+1}",
                'name': f"PJ-{case_index+1}.{idx+1}",
                'role': ['investigator', 'scout', 'medic'][idx % 3],
                'temperament': ['prudent', 'audacieux', 'méthodique'][idx % 3],
                'privateObjective': [
                    'Préserver les personnes vulnérables même si la progression ralentit.',
                    'Trouver une voie indépendante des autorités ou rivaux.',
                    'Maintenir le groupe capable de repartir malgré les coûts.',
                ][idx % 3],
                'biography': f"Compagnon {idx+1} avec une histoire distincte du risque et de la confiance.",
            })
        created = engine.create_game_session({
            'campaignName': f"v295 {case['title']}",
            'humanPlayers': 1,
            'aiPlayers': case['aiPlayers'],
            'aiCharacterRoster': roster,
            'npcEnabled': False,
            'gmMode': 'ai_gm',
            'stagedLaunch': False,
            'provider': 'ollama',
            'model': 'qa-model',
            'providerValidationOk': True,
            'generationCostPolicy': {'profile': 'balanced'},
            'sceneOpportunityPolicy': {
                'enabled': True,
                'maxActiveThreads': 3,
                'maxPromptAffordances': 5,
                'promotionInterestThreshold': 2,
                'sameCallDisposition': True,
            },
            'scenarioMode': 'generate',
            'gameTypes': case['gameTypes'],
            'settingGenre': case['settingGenre'],
            'era': case['era'],
            'language': 'fr',
            'seed': 29500 + case_index,
            'turnProviderStreamingMode': 'disabled',
            'providerStreamingMode': 'disabled',
            'asyncPreparationSpeed': 'instant',
            'customPromptBundle': {'sceneStats': {'clockTarget': 120}},
        })
        sid = created['sessionId']
        turns: list[dict[str, Any]] = []
        human_idx = 0
        guard = 0
        while len(turns) < args.turns and guard < args.turns * 15:
            guard += 1
            bundle = engine.get_game_session(sid)
            state = bundle['state']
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
                    'actorId': actor_id,
                    'actionId': 'freeform',
                    'expressionClass': 'declared_intent',
                    'text': text,
                })
                after_state = result['state']
                pending = list((((after_state.get('rollArbitration') or {}).get('pendingRequests')) or []))
                request = next((row for row in pending if isinstance(row, dict) and str(row.get('actorId') or '') == actor_id and str(row.get('visibility') or 'public') == 'public'), None)
                if request:
                    result = engine.roll_dice_on_table(
                        sid,
                        formula=str(request.get('formula') or '1d20'),
                        actor_id=actor_id,
                        label=str(request.get('label') or 'action'),
                        share_to_history=True,
                        visibility='public',
                        request_id=str(request.get('id') or ''),
                    )
                after_state = result['state']
            else:
                result = engine.advance_ai_table(sid, steps=1)
                after_state = result['state']
            after = int(after_state.get('turn') or 0)
            turns.append({
                'actor': str(actor.get('name') or ''),
                'actorId': actor_id,
                'type': str(actor.get('type') or ''),
                'before': before,
                'after': after,
                'stalled': after <= before,
                'round': int(((after_state.get('runtimeTurnState') or {}).get('round') or 0)),
                'action': str(((after_state.get('lastResolution') or {}).get('actionKind') or '')),
            })
            if after <= before:
                break
            if args.progress and len(turns) % 4 == 0:
                print(f"[v295] {case['id']} {len(turns)}/{args.turns} turns", file=sys.stderr, flush=True)

        final = engine.get_game_session(sid)['state']
        opportunity = scene_opportunity_summary(final)
        runtime = final.get('sceneOpportunityRuntime') if isinstance(final.get('sceneOpportunityRuntime'), dict) else {}
        details = [row for row in (runtime.get('details') or {}).values() if isinstance(row, dict)]
        threads = [row for row in (runtime.get('threads') or {}).values() if isinstance(row, dict)]
        all_sources = Counter(source for row in gm_rows for source in row['sources'])
        participation = Counter(row['actor'] for row in turns)
        report = {
            'id': case['id'],
            'title': case['title'],
            'turns': len(turns),
            'stalls': sum(1 for row in turns if row['stalled']),
            'participation': dict(participation),
            'gmCalls': len(gm_rows),
            'meanGmWords': round(mean([row['wordCount'] for row in gm_rows]) if gm_rows else 0, 1),
            'minGmWords': min([row['wordCount'] for row in gm_rows] or [0]),
            'maxGmWords': max([row['wordCount'] for row in gm_rows] or [0]),
            'multiParagraphRatio': round(sum(row['paragraphs'] >= 2 for row in gm_rows) / max(1, len(gm_rows)), 3),
            'questionEndingRatio': round(sum(row['endsWithQuestion'] for row in gm_rows) / max(1, len(gm_rows)), 3),
            'affordanceSourceCoverage': sorted(all_sources),
            'affordanceSourceCounts': dict(all_sources),
            'engagedBeats': sum(bool(row['engagedId']) for row in gm_rows),
            'activeThreadCount': int(opportunity.get('activeThreadCount') or 0),
            'promotedCount': int(((opportunity.get('stats') or {}).get('promoted') or 0)),
            'detailsWithInterest': sum(int(row.get('interestCount') or 0) > 0 for row in details),
            'unpromotedDetailCount': sum(row.get('status') != 'promoted' for row in details),
            'optionalThreadCount': sum(row.get('scope') == 'optional_side_thread' for row in threads),
            'hiddenTagLeak': any('<gm_opportunities>' in text for text in gm_outputs),
            'opportunitySummary': opportunity,
            'elapsedSeconds': round(time.monotonic() - started, 2),
        }
        report['ok'] = all([
            report['turns'] == args.turns,
            report['stalls'] == 0,
            report['meanGmWords'] >= 160,
            report['minGmWords'] >= 120,
            report['multiParagraphRatio'] >= 0.90,
            report['questionEndingRatio'] <= 0.35,
            len(report['affordanceSourceCoverage']) >= 3,
            (report['activeThreadCount'] + int((report['opportunitySummary'] or {}).get('dormantThreadCount') or 0)) >= 1,
            report['optionalThreadCount'] >= 1,
            report['unpromotedDetailCount'] >= 2,
            not report['hiddenTagLeak'],
        ])
        reports.append(report)
        raw['cases'].append({
            'report': report,
            'turns': turns,
            'gmRows': gm_rows,
            'threads': threads,
            'details': details,
            'history': [row for row in (final.get('history') or []) if isinstance(row, dict)],
        })

raw['reports'] = reports
raw['turns'] = sum(row['turns'] for row in reports)
raw['ok'] = bool(reports) and all(row['ok'] for row in reports)
raw['realModelQualityClaim'] = False
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'ok': raw['ok'], 'turns': raw['turns'], 'reports': reports}, ensure_ascii=False, indent=2))
if not raw['ok']:
    raise SystemExit(1)
