"""Observed clarification loop: quoted question must not erase a present attempt.
No provider, storage, game mutation or identity required by this pure contract.
"""
import pytest
from branch_demo import table_intents as ti

OBSERVED='Je confirme : je veux examiner maintenant, avec l’accord et l’aide d’Aster, un exemple dans le registre pour vérifier si les journées promises sont distinguées des journées effectuées. « Aster, pouvez-vous ouvrir le registre et m’aider à lire ces inscriptions ? »'

@pytest.mark.parametrize('text',[
 OBSERVED,
 'Je vérifie les marques sur la lettre. « Savez-vous qui l’a portée ? »',
 '« Pourquoi cette porte est-elle fermée ? » Je regarde la serrure sans la toucher.',
])
def test_quoted_question_does_not_erase_the_unquoted_present_attempt(text):
 r=ti.interpret_contribution(text,'declared_intent')
 assert r['status']=='ready' and r['retainedClass']=='declared_intent',r
 assert r['intentionText'] and r['spokenText']
 assert '?' not in r['intentionText']

@pytest.mark.parametrize('text',[
 'Puis-je examiner les inscriptions ?',
 '« Je déverrouille la porte », affirme le garde.',
 'Je vérifierai la lettre demain. « Qui l’a portée ? »',
])
def test_question_quote_or_future_alone_is_not_an_immediate_attempt(text):
 r=ti.interpret_contribution(text,'auto')
 assert r['retainedClass']=='roleplay_utterance' and not r['intentionText']
