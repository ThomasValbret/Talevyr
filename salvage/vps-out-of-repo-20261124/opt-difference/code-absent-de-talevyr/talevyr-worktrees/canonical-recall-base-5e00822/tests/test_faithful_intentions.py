"""Pure server interpretation contract; not proof of engine effects or model quality.

All storage/identity/provider paths are isolated before application imports.
The source text is input, never canonical arrival/success evidence.
"""
import os
from pathlib import Path
import tempfile

ROOT = Path(tempfile.mkdtemp(prefix='talevyr-faithful-intentions-classifier-'))
os.environ.update(
    DB_PATH=str(ROOT/'game.sqlite'),
    TALEVYR_BETA_ROOT=str(ROOT/'control'),
    TALEVYR_BETA_SPACES=str(ROOT/'spaces'),
    TALEVYR_BETA_TRANSPORT_ROOT=str(ROOT/'transport'),
    TALEVYR_REGIE_DB=str(ROOT/'regie.sqlite'),
    TALEVYR_CREDENTIALS_FILE=str(ROOT/'absent-credentials.json'),
    TALEVYR_SERVER_PROFILE='rpg',
    TALEVYR_INFERENCE_PAUSED='1',
)

import pytest
from branch_demo import table_intents as ti

HISTORICAL = ('Avec les précautions expliquées sur place, je reprends le joint de la '
              'vanne sans déplacer les repères, en conservant la cale pendant le travail.')
WITHOUT_PREAMBLE = ('Je reprends le joint de la vanne sans déplacer les repères, '
                    'en conservant la cale pendant le travail.')


@pytest.mark.parametrize('text', [HISTORICAL, WITHOUT_PREAMBLE,
    'Après avoir vérifié les appuis, je remets la courroie en tension.',
    'Sans toucher aux repères, je resserre la bride avec ma pince.',
])
def test_a_preamble_does_not_turn_a_present_attempt_into_speech(text):
    result = ti.interpret_contribution(text)
    assert result['origin'] == 'automatic'
    assert result['mode'] == 'auto'
    assert result['retainedClass'] == 'declared_intent'
    assert result['status'] == 'ready'
    assert result['intentionText']


@pytest.mark.parametrize('text,spoken,action', [
    ('Je préviens le groupe : « Je m’en occupe », puis je cale le support.',
     'Je m’en occupe', 'je cale le support'),
    ('« Écartez-vous », je reprends le joint en conservant la cale.',
     'Écartez-vous', 'je reprends le joint'),
    ('Je dis : « Je veux essayer », puis je remets la courroie.',
     'Je veux essayer', 'je remets la courroie'),
])
def test_b_mixed_contribution_keeps_speech_and_one_main_attempt(text, spoken, action):
    result = ti.interpret_contribution(text)
    assert result['retainedClass'] == 'declared_intent'
    assert result['status'] == 'ready'
    assert spoken in [excerpt.strip() for excerpt in result['spokenText']]
    assert action.lower() in result['intentionText'].lower()
    assert isinstance(result['intentionText'], str), 'One contribution, no synthesized command list'


@pytest.mark.parametrize('text', [
    'Je dis à Aster que j’ai réparé la vanne.',
    'Je raconte avoir remis la pompe en marche.',
    '« Je répare la vanne », dit le veilleur.',
])
def test_c_report_or_quote_is_not_an_asserted_current_material_attempt(text):
    result = ti.interpret_contribution(text)
    assert result['retainedClass'] == 'roleplay_utterance'
    assert not result['intentionText']
    assert ti.intent_kind(text) == 'freeform'


@pytest.mark.parametrize('text', [
    'Je réparerai la vanne demain si tu apportes les pièces.',
    'Je rétablirai la circulation.',
    'Je réparerais le treuil avec des pièces.',
    'Demain, si le temps le permet, je regarderai le treuil.',
    'Si tu apportes les pièces demain, je répare la vanne.',
])
def test_d_future_or_conditional_plan_is_not_a_current_execution(text):
    result = ti.interpret_contribution(text)
    assert result['retainedClass'] != 'declared_intent' or result['status'] == 'clarify'
    assert not result['intentionText']


@pytest.mark.parametrize('mode', ['auto', 'roleplay_utterance', 'declared_intent'])
def test_e_social_speech_retains_the_need_for_rules(mode):
    text = 'Je dis à la gardienne : « Laissez-nous examiner la pompe », pour la convaincre.'
    result = ti.interpret_contribution(text, mode)
    assert result['retainedClass'] == 'declared_intent'
    assert ti.social_aim(text)
    # This is an uncertainty hint, not a roll or success grant. Integration
    # separately proves that engine opposition and authority remain effective.
    assert ti.uncertain_action('Je tente de convaincre la gardienne.')
    assert ti.intent_kind('Je tente de convaincre la gardienne.') == 'parley'
    assert not ({'success','roll','effects','canonicalConsequences'} & result.keys())


def test_f_explicit_action_does_not_require_a_roll_for_an_innocuous_gesture():
    result = ti.interpret_contribution('Je pose ma tasse sur le rebord.', 'declared_intent')
    assert result['retainedClass'] == 'declared_intent'
    assert result['origin'] == 'explicit'
    assert not ti.uncertain_action('Je pose ma tasse sur le rebord.')
    assert 'roll' not in result


@pytest.mark.parametrize('text', [
    'Puis-je réparer la vanne avec ces outils ?',
    'Où se trouve le treuil ?',
])
def test_g_question_without_asserted_action_stays_a_question(text):
    result = ti.interpret_contribution(text)
    assert result['retainedClass'] == 'roleplay_utterance'
    assert not result['intentionText']


@pytest.mark.parametrize('text', [
    'Je pourrais reprendre le joint.',
    'Je devrais peut-être remettre la courroie.',
])
def test_g_materially_ambiguous_conditional_gets_a_useful_clarification(text):
    result = ti.interpret_contribution(text)
    assert result['status'] == 'clarify'
    assert result['question']
    assert not result['intentionText']


@pytest.mark.parametrize('text', [
    'Je dis que j’ai réparé la vanne.',
    'Je réparerai le treuil demain.',
    'Puis-je tenter la réparation ?',
])
def test_explicit_action_cannot_convert_report_plan_or_question_into_a_done_effect(text):
    result = ti.interpret_contribution(text, 'declared_intent')
    assert result['origin'] == 'explicit'
    assert result['status'] == 'clarify'
    assert result['question']
    assert not result['intentionText']


def test_explicit_speech_stays_speech_except_for_social_rules():
    result = ti.interpret_contribution('Je reprends le joint.', 'roleplay_utterance')
    assert result['origin'] == 'explicit'
    assert result['mode'] == 'roleplay_utterance'
    assert result['retainedClass'] == 'roleplay_utterance'
    assert result['spokenText'] == ['Je reprends le joint.']
    assert not result['intentionText']


@pytest.mark.parametrize('mode,origin', [('auto','automatic'), ('table_talk','explicit')])
def test_ooc_choice_and_automatic_markers_have_distinct_origins(mode, origin):
    result = ti.interpret_contribution('/ooc je répare la vanne', mode)
    assert result['origin'] == origin
    assert result['retainedClass'] == 'table_talk'
    assert not result['intentionText']


def test_legacy_received_class_has_non_attested_origin_without_inventing_a_mode():
    result = ti.interpret_contribution(HISTORICAL, legacy_class='roleplay_utterance')
    assert result['origin'] == 'legacy_non_attested'
    assert result['mode'] == 'legacy'
    assert result['retainedClass'] == 'roleplay_utterance'
    assert not result['intentionText']


def test_invalid_mode_is_not_silently_normalized():
    with pytest.raises(ValueError):
        ti.interpret_contribution('Je reprends le joint.', 'owner_override')


@pytest.mark.parametrize('text', [
 'Que dois-je dire pour la convaincre ?',
 'Comment pourrais-je procéder pour le convaincre ?',
])
@pytest.mark.parametrize('mode', ['auto','roleplay_utterance'])
def test_review_social_question_is_not_an_executed_influence(text,mode):
 r=ti.interpret_contribution(text,mode)
 assert r['retainedClass']=='roleplay_utterance'
 assert not ti.social_aim(text)


def test_review_quoted_action_and_conditional_remain_unexecuted():
 assert ti.interpret_contribution('« Je répare la vanne. »','declared_intent')['status']=='clarify'
 for mode in ('auto','declared_intent'):
  r=ti.interpret_contribution('Demain, je répare la vanne puis je teste le mécanisme.',mode)
  assert r['retainedClass']!='declared_intent' or r['status']=='clarify'
  r=ti.interpret_contribution('Si tu apportes les pièces, je répare la vanne.',mode)
  assert r['status']=='clarify' and not r['intentionText']


def test_played_mixed_report_excerpt_does_not_label_later_action_as_spoken():
 text='Je dis que la cale doit rester en place, puis je reprends le joint de la vanne et vérifie son fonctionnement.'
 r=ti.interpret_contribution(text)
 assert r['retainedClass']=='declared_intent' and 'reprends le joint' in r['intentionText']
 assert r['spokenText']==['Je dis que la cale doit rester en place']
 assert all('reprends le joint' not in part for part in r['spokenText'])
