#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'qa' / 'artifacts' / 'v295'
DEFAULTS = [
    ART / 'investigation_open_scene.json',
    ART / 'fantasy_open_scene.json',
    ART / 'cyberpunk_open_scene.json',
]


def load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding='utf-8'))
    cases = data.get('cases') if isinstance(data.get('cases'), list) else []
    if len(cases) != 1 or not isinstance(cases[0], dict):
        raise ValueError(f'{path}: expected one case')
    return cases[0]


def render(case: dict[str, Any]) -> str:
    report = case.get('report') if isinstance(case.get('report'), dict) else {}
    turns = [row for row in (case.get('turns') or []) if isinstance(row, dict)]
    gm_rows = [row for row in (case.get('gmRows') or []) if isinstance(row, dict)]
    threads = [row for row in (case.get('threads') or []) if isinstance(row, dict)]
    lines = [
        f"# Transcript v295 — {report.get('title') or report.get('id')}",
        '',
        '> Provider scripté et instrumenté. Ce transcript valide le contrat du runtime, pas la qualité subjective d’un modèle réel.',
        '',
        '## Résumé QA',
        '',
        f"- Tours : **{report.get('turns')}** ; blocages : **{report.get('stalls')}**.",
        f"- Narration MJ : **{report.get('meanGmWords')} mots en moyenne**, minimum {report.get('minGmWords')}, maximum {report.get('maxGmWords')}.",
        f"- Beats multiparagraphes : **{report.get('multiParagraphRatio')}** ; fins interrogatives : **{report.get('questionEndingRatio')}**.",
        f"- Sources d’ouverture mobilisées : {', '.join(report.get('affordanceSourceCoverage') or [])}.",
        f"- Fils facultatifs : **{report.get('optionalThreadCount')}** ; détails non promus : **{report.get('unpromotedDetailCount')}**.",
        '',
        '## Fils facultatifs créés',
        '',
    ]
    if threads:
        for row in threads:
            lines.append(
                f"- **{row.get('title') or row.get('id')}** — statut `{row.get('status')}`, origine `{row.get('originSource')}`, "
                f"optionnel={str(row.get('optional')).lower()}, canonique={str(row.get('canonical')).lower()}."
            )
    else:
        lines.append('- Aucun.')
    lines.extend(['', '## Partie', ''])
    for index, gm in enumerate(gm_rows):
        turn = turns[index] if index < len(turns) else {}
        lines.extend([
            f"### Beat {index + 1} — {turn.get('actor') or 'Acteur'}",
            '',
            f"**Déclaration / action :** {gm.get('action') or turn.get('action') or '—'}",
            '',
            f"**Sources disponibles au MJ :** {', '.join(gm.get('sources') or []) or '—'}",
            '',
        ])
        if gm.get('engagedId'):
            lines.extend([
                f"**Détail suivi :** `{gm.get('engagedId')}` · intérêt {gm.get('engagedInterest')} · recommandation `{gm.get('recommendation')}`",
                '',
            ])
        lines.extend([
            '**Narration MJ :**',
            '',
            str(gm.get('output') or '').strip(),
            '',
        ])
    return '\n'.join(lines).rstrip() + '\n'


def main() -> int:
    parser = argparse.ArgumentParser(description='Render readable v295 open-scene transcripts.')
    parser.add_argument('--input', action='append', type=Path, dest='inputs')
    parser.add_argument('--output-dir', type=Path, default=ART)
    args = parser.parse_args()
    inputs = args.inputs or DEFAULTS
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for path in inputs:
        case = load(path)
        case_id = str(((case.get('report') or {}).get('id') or path.stem))
        output = args.output_dir / f'{case_id}_transcript.md'
        output.write_text(render(case), encoding='utf-8')
        try:
            input_ref = path.resolve().relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            input_ref = str(path)
        try:
            output_ref = output.resolve().relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            output_ref = str(output)
        manifest.append({'case': case_id, 'input': input_ref, 'output': output_ref})
    (args.output_dir / 'transcript_manifest.json').write_text(
        json.dumps({'version': 'v295_transcript_manifest_v1', 'items': manifest}, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
    print(json.dumps({'ok': True, 'items': manifest}, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
