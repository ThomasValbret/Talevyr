from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v262_table_hides_technical_auto_reply_label_behind_details():
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'tabletop-narrative-reply' in table_js
    assert 'tabletop-regie-details' in table_js
    assert 'Afficher la régie technique' in table_js

    # The visible narrative reply should not expose transport/runtime labels such as
    # "Réponse automatique après message" directly in the turn card.
    assert 'Réponse automatique après message' not in table_js
    assert '<strong>MJ</strong>' in table_js
    assert '<strong>Dernière réponse MJ/PNJ :</strong>' in table_js


def test_v262_table_copy_keeps_turn_loop_ambient():
    table_html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    assert 'garde le rythme de table' in table_html
    assert 'chef de salle minimal' not in table_html

    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert '.tabletop-narrative-reply' in css
    assert '.tabletop-regie-details' in css
