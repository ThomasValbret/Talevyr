#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'qa' / 'artifacts' / 'v294'


def render(path: Path, output: Path) -> None:
    data: dict[str, Any] = json.loads(path.read_text(encoding='utf-8'))
    summary = data['summary']['cases'][0]
    artifact = data['artifacts']['cases'][0]
    turns = artifact.get('turns') or []
    beats = artifact.get('gmBeats') or []
    ai = artifact.get('aiDecisions') or []
    lines = [
        f"# Transcript QA v294 — {summary['case']}",
        '',
        '> Fournisseur scripté et instrumenté. Ce transcript valide le câblage, la variation, la causalité et les garde-fous ; il ne constitue pas une évaluation subjective d’un modèle réel.',
        '',
        f"- Règles : `{summary['rules']}`",
        f"- Tours : **{summary['turnCount']}**",
        f"- Round final : **{summary['round']}**",
        f"- Participation : `{summary['participation']}`",
        f"- Phases : `{summary['phaseCounts']}`",
        f"- Révélations : `{summary['revealCounts']}`",
        f"- Questions génériques : **{summary['genericQuestionCount']}**",
        f"- Fuite de vérité cachée : **{summary['hiddenTruthLeaked']}**",
        '',
        '## Tours et beats MJ',
        '',
    ]
    for idx, turn in enumerate(turns):
        beat = beats[idx] if idx < len(beats) else {}
        frame = beat.get('frame') or {}
        lines.extend([
            f"### Tour {idx + 1} — {turn.get('actor')}",
            '',
            f"- Action moteur : `{turn.get('action')}` · issue `{turn.get('outcome')}` · round `{turn.get('round')}`",
            f"- Déclaration : {beat.get('action') or '[non capturée]'}",
            f"- Cadre : phase `{frame.get('phase')}` · sensation `{frame.get('sensory')}` · révélation `{frame.get('reveal')}` · invitation `{frame.get('question')}`",
            f"- Continuité : {frame.get('continuity') or 'none'}",
            f"- Pistes proposées au MJ : {' | '.join(beat.get('handles') or []) or 'aucune'}",
            '',
            str(beat.get('output') or ''),
            '',
        ])
    lines.extend(['## Décisions des PJ IA', ''])
    for row in ai:
        lines.extend([
            f"- **{row.get('actor')}** — décision {row.get('promptIndex')}: `{str(row.get('output') or '').replace(chr(10), ' / ')}`",
        ])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--artifact-dir', type=Path, default=ARTIFACTS)
    args = parser.parse_args()
    mapping = {
        'investigation_horror_one_hour.json': 'investigation_horror_transcript.md',
        'fantasy_adventure_one_hour.json': 'fantasy_adventure_transcript.md',
        'cyberpunk_one_hour.json': 'cyberpunk_transcript.md',
    }
    for source, dest in mapping.items():
        render(args.artifact_dir / source, args.artifact_dir / dest)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
