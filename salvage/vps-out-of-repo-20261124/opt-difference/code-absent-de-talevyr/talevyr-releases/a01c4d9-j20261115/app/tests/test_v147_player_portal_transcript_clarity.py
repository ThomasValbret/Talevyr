from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_table_portal_html_mentions_transcript_clarity() -> None:
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    assert 'Transcript utile' in html
    assert 'parole, la déclaration, l’arbitrage MJ, le jet visible et la résolution' in html


def test_table_portal_js_derives_transcript_categories() -> None:
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'function transcriptLineMeta(entry)' in js
    assert 'Tentative annoncée' in js
    assert 'Arbitrage MJ' in js
    assert 'Jet visible' in js
    assert 'Réponse du monde' in js
    assert 'transcript-line-' in js


def test_table_portal_css_styles_transcript_kinds() -> None:
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert '.transcript-line-attempt' in css
    assert '.transcript-line-arbitration' in css
    assert '.transcript-line-roll' in css
    assert '.transcript-line-world' in css


def test_manifest_and_docs_expose_player_portal_transcript_clarity_guide() -> None:
    manifest = (ROOT / 'branch_demo' / 'generation_manifest.py').read_text(encoding='utf-8')
    guide = (ROOT / 'docs' / 'jdr_player_portal_transcript_clarity_guide.md').read_text(encoding='utf-8')
    assert 'playerPortalTranscriptClarityGuide' in manifest
    assert 'tabletop sequence' in guide
    assert 'reading-layer polish' in guide
