#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

TITLES = {
    'investigation_horror': 'Investigation / horreur — survie inter-scène',
    'fantasy_adventure': 'Aventure fantastique — survie inter-scène',
    'cyberpunk': 'Cyberpunk — survie inter-scène',
}


def render(payload: dict[str, Any]) -> str:
    case = str(payload.get('case') or '')
    summary = payload.get('summary') if isinstance(payload.get('summary'), dict) else {}
    lines = [
        f"# {TITLES.get(case, case)}",
        '',
        f"- Ouverture : **{payload.get('openingLocation')}**",
        f"- Retour final : **{payload.get('finalLocation')}**",
        f"- Temps écoulé : **{((summary.get('clock') or {}).get('elapsedMinutes') or 0)} minutes**",
        f"- Scènes archivées : **{summary.get('archivedSceneCount') or 0}**",
        f"- Appels LLM supplémentaires : **{payload.get('providerCalls') or 0}**",
        '',
    ]
    for frame in payload.get('transitions') or []:
        if not isinstance(frame, dict):
            continue
        clock = frame.get('clock') if isinstance(frame.get('clock'), dict) else {}
        lines.extend([
            f"## Transition {frame.get('transitionIndex')} — {frame.get('locationName')}",
            '',
            f"**Horloge :** jour {clock.get('dayIndex')} · {int(clock.get('hour') or 0):02d}:{int(clock.get('minute') or 0):02d}  ",
            f"**Durée de transition :** {frame.get('elapsedMinutes')} minutes  ",
            f"**Première visite :** {'oui' if frame.get('firstVisit') else 'non'}  ",
            f"**PNJ présents :** {', '.join(frame.get('presentNpcNames') or []) or 'aucun'}  ",
            f"**Éléments restaurés :** {frame.get('restoredCount') or 0}",
            '',
            str(frame.get('publicText') or '').strip(),
            '',
            '<details>',
            '<summary>Coulisses de continuité</summary>',
            '',
            str(frame.get('gmText') or '').strip(),
            '',
            '</details>',
            '',
        ])
    stats = summary.get('stats') if isinstance(summary.get('stats'), dict) else {}
    lines.extend([
        '## État final', '',
        f"- Fronts ayant progressé : **{stats.get('frontAdvances') or 0}**",
        f"- Actions PNJ hors champ : **{stats.get('npcOffscreenActions') or 0}**",
        f"- Retours dans un lieu : **{stats.get('locationRevisits') or 0}**",
        f"- Éléments persistants à l’origine : **{payload.get('persistentOriginElementCount') or 0}**",
        f"- Éléments transitoires expirés : **{payload.get('expiredElementCount') or 0}**",
        '',
        '> Ce transcript utilise un monde scripté et déterministe. Il démontre le câblage temporel, causal et épistémique ; il ne revendique pas la qualité subjective d’un vrai modèle.',
        '',
    ])
    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', action='append', required=True)
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for path in args.input:
        payload = json.loads(Path(path).read_text(encoding='utf-8'))
        case = str(payload.get('case') or Path(path).stem)
        target = out / f'{case}_inter_scene_transcript.md'
        target.write_text(render(payload), encoding='utf-8')
        print(target)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
