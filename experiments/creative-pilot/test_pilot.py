import json
import unittest
from copy import deepcopy
from pathlib import Path
from pilot import build_sheet, check, prompt, resolve, validate_case, validate_rules

ROOT=Path(__file__).parent
A=json.loads((ROOT/'case_a.json').read_text())
B=json.loads((ROOT/'case_b.json').read_text())

class PilotTests(unittest.TestCase):
    def test_examples(self):
        for case in (A,B):
            self.assertEqual(validate_case(case)['outcomes_checked'],9100)
    def test_priority(self):
        d=A['rules']['dice']
        self.assertEqual([resolve(d,70,0,x)['outcome'] for x in (1,5,14,15,70,71,95,96,100)],
            ['critical_success']*3+['success']*2+['failure']*2+['critical_failure']*2)
        self.assertEqual(resolve(d,0,-30,5)['outcome'],'critical_success')
        self.assertEqual(resolve(d,100,30,96)['outcome'],'critical_failure')
    def test_unknown_parent(self):
        r=deepcopy(A['rules']);r['talents']['items'][0]['parent']='absent'
        with self.assertRaises(ValueError):validate_rules(r)
    def test_bad_allocation(self):
        p=deepcopy(A['players'][0]);p['attributes']['corps']+=1
        with self.assertRaises(ValueError):build_sheet(A['rules'],**p)
    def test_ineligible(self):
        p=deepcopy(A['players'][1]);p['selections']['empreinte']='resonant'
        with self.assertRaises(ValueError):build_sheet(A['rules'],**p)
    def test_missing_choice(self):
        p=deepcopy(A['players'][0]);del p['selections']['empreinte']
        with self.assertRaises(ValueError):build_sheet(A['rules'],**p)
    def test_bad_reference(self):
        c=deepcopy(A);c['scenario']['hooks'][0]['refs']=['unknown']
        with self.assertRaises(ValueError):validate_case(c)
    def test_prompt_variation(self):
        p=prompt(1,A['choices'],{},'x')
        self.assertEqual(p,prompt(1,A['choices'],{},'x'))
        self.assertNotEqual(p,prompt(1,A['choices'],{},'y'))
    def test_no_mutation(self):
        a=deepcopy(A);validate_case(a);self.assertEqual(a,A)

if __name__=='__main__':unittest.main()
