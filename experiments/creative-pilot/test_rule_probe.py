import unittest
from copy import deepcopy

from rule_probe import digest, qualify, translation_prompt, oracle_prompt

# Verbatim excerpts from Luna's raw-rules.json proposals.resolution_d100 and
# proposals.creation, archived 11 December. Scope is deliberately partial.
FORMULA = "Calculer la cible: attribut × 10 + talent × 5, si un talent s’applique, puis ajouter ou soustraire les modificateurs convenus."
BOUND = "Limiter la cible à 5–95. Difficulté proposée: facile +20, ordinaire +0, difficile −20, extrême −40."
CRITICAL = "Un résultat réussi de 01 à 05 est une réussite critique. Un résultat échoué de 96 à 100 est un échec critique. Les autres résultats sont ordinaires."
CAP = "Les bonus ne peuvent dépasser le maximum d’un attribut ni le cap d’un talent; les points excédentaires sont perdus."
LUNA = ("\n".join((FORMULA, BOUND, CRITICAL, CAP,
                   '"critical_floor": 5, "critical_divisor": 5')) + "\n").encode()


def var(key):
    return ["var", key]


def luna_program():
    return {
        "source_sha256": digest(LUNA), "scope": "threshold_only",
        "inputs": ["attribute", "talent", "modifier"],
        "bindings": [
            {"name": "base", "expr": ["add", ["mul", var("attribute"), 10],
                                     ["mul", var("talent"), 5], var("modifier")],
             "evidence": FORMULA},
            {"name": "threshold", "expr": ["min", 95, ["max", 5, var("base")]],
             "evidence": BOUND},
        ],
        "outputs": ["threshold"],
        "untranslated": [
            {"evidence": CRITICAL, "reason": "Critique fixe dans la prose; divisor 5 dans le JSON. Auteur à consulter."},
            {"evidence": CAP, "reason": "Création et plafonnement non exercés par cette sonde."},
        ],
    }


def luna_oracle():
    # Hand-calculated expected outputs, separate from the interpreter.
    return {"source_sha256": digest(LUNA), "scope": "threshold_only",
            "origin": "manual arithmetic from quoted clauses, not a model call",
            "cases": [
                {"id": "reported_mismatch", "inputs": {"attribute": 4, "talent": 3, "modifier": -20},
                 "expected": {"threshold": 35}, "evidence": FORMULA},
                {"id": "lower_bound", "inputs": {"attribute": 1, "talent": 0, "modifier": -40},
                 "expected": {"threshold": 5}, "evidence": BOUND},
                {"id": "upper_bound", "inputs": {"attribute": 5, "talent": 3, "modifier": 50},
                 "expected": {"threshold": 95}, "evidence": BOUND},
                {"id": "no_talent", "inputs": {"attribute": 3, "talent": 0, "modifier": 0},
                 "expected": {"threshold": 30}, "evidence": FORMULA},
            ]}


class EquivalenceTests(unittest.TestCase):
    def test_source_specific_threshold(self):
        report = qualify(LUNA, luna_program(), luna_oracle())
        self.assertEqual(report["status"], "probes_passed")
        self.assertEqual(report["results"][0]["actual"], {"threshold": 35})
        self.assertEqual(report["semantic_equivalence"], "not_established")
        self.assertEqual(report["canonical_acceptance"], "not_performed")
        self.assertEqual(len(report["untranslated"]), 2)
        self.assertEqual(report["coverage"], "selected_cases_only")
        self.assertEqual(report["case_count"], 4)
        self.assertEqual(report["results"][0]["evidence"], FORMULA)

    def test_old_pilot_formula_is_counterexample(self):
        p = luna_program()
        p["bindings"][0]["expr"] = ["add", var("attribute"), var("talent"), var("modifier")]
        report = qualify(LUNA, p, luna_oracle())
        self.assertEqual(report["status"], "counterexample")
        self.assertEqual(report["results"][0]["actual"], {"threshold": 5})

    def test_no_silent_source_replacement(self):
        self.assertEqual(qualify(LUNA + b" ", luna_program(), luna_oracle())["status"],
                         "invalid_probe")

    def test_fake_evidence_rejected(self):
        p = luna_program()
        p["bindings"][0]["evidence"] = "made up"
        self.assertEqual(qualify(LUNA, p, luna_oracle())["status"], "invalid_probe")

    def test_unimplemented_operator_is_not_game_invalidity(self):
        p = luna_program()
        p["bindings"][0]["expr"] = ["invented_operator", 1]
        r = qualify(LUNA, p, luna_oracle())
        self.assertEqual(r["status"], "unsupported")
        self.assertEqual(r["semantic_equivalence"], "not_established")

    def test_hidden_branch_validated_without_execution(self):
        p = luna_program()
        p["bindings"][0]["expr"] = ["if", True, 30, ["import", "os"]]
        self.assertEqual(qualify(LUNA, p, luna_oracle())["status"], "unsupported")

    def test_oracle_must_bind_source_and_all_outputs(self):
        o = luna_oracle()
        o["source_sha256"] = "other"
        self.assertEqual(qualify(LUNA, luna_program(), o)["status"], "invalid_probe")
        o = luna_oracle()
        o["cases"][0]["expected"] = {}
        self.assertEqual(qualify(LUNA, luna_program(), o)["status"], "invalid_probe")

    def test_no_mutation(self):
        p, o = luna_program(), luna_oracle()
        before = deepcopy((p, o))
        qualify(LUNA, p, o)
        self.assertEqual((p, o), before)

    def test_other_mechanism_not_a_d100_template(self):
        clause = "Synthetic example: use the lower of two dice; success if it exceeds resistance."
        source = clause.encode()
        p = {"source_sha256": digest(source), "scope": "synthetic_two_dice",
             "inputs": ["first", "second", "resistance"],
             "bindings": [{"name": "result", "expr": ["lt", var("resistance"),
                                                      ["min", var("first"), var("second")]],
                           "evidence": clause}],
             "outputs": ["result"], "untranslated": []}
        o = {"source_sha256": digest(source), "scope": p["scope"], "origin": "synthetic",
             "cases": [{"id": "equal", "inputs": {"first": 6, "second": 3, "resistance": 3},
                        "expected": {"result": False}, "evidence": clause},
                       {"id": "success", "inputs": {"first": 5, "second": 4, "resistance": 3},
                        "expected": {"result": True}, "evidence": clause}]}
        self.assertEqual(qualify(source, p, o)["status"], "probes_passed")
        o["cases"][0]["expected"]["result"] = 0
        self.assertEqual(qualify(source, p, o)["status"], "counterexample")

    def test_lazy_branches_and_arithmetic_errors(self):
        p = luna_program()
        p["bindings"][0]["expr"] = ["if", True, 35, ["floordiv", 1, 0]]
        self.assertTrue(qualify(LUNA, p, luna_oracle())["results"][0]["passed"])
        p["bindings"][0]["expr"] = ["floordiv", 1, 0]
        self.assertEqual(qualify(LUNA, p, luna_oracle())["status"], "counterexample")

    def test_bounded_expressions(self):
        p = luna_program()
        expr = 1
        for _ in range(40):
            expr = ["abs", expr]
        p["bindings"][0]["expr"] = expr
        self.assertEqual(qualify(LUNA, p, luna_oracle())["status"], "invalid_probe")

    def test_separate_prompt_roles(self):
        translation = translation_prompt(LUNA, "threshold_only")
        oracle = oracle_prompt(LUNA, "threshold_only", "attribute, talent, modifier -> threshold")
        self.assertIn(digest(LUNA), translation)
        self.assertIn(digest(LUNA), oracle)
        self.assertIn("N'invente pas", translation)
        self.assertIn("Ne tranche pas", oracle)
        self.assertNotIn('"floordiv"', oracle)


if __name__ == "__main__":
    unittest.main()
