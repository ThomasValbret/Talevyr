"""Source excerpts and manually derived oracles; no provider calls."""
import unittest
from copy import deepcopy

from state_probe import qualify, translation_prompt, oracle_prompt, digest

ALLOC = "Répartir le budget d’attributs entre les quatre attributs, chacun de 1 à 5."
TALENT = "Répartir le budget de talents entre les talents; chaque talent va de 0 à cap."
CHOICE = "Sélectionner exactement un item de la liste Formation. Appliquer ses bonus dans l’ordre déclaré, après la répartition initiale."
CAP = "Les bonus ne peuvent dépasser le maximum d’un attribut ni le cap d’un talent; les points excédentaires sont perdus."
DATA = '{"attributes":{"min":1,"max":5,"budget":12},"talents":{"budget":8,"cap":3},"atelier":{"attribute_bonuses":{"esprit":1},"talent_bonuses":{"mecanique":1}},"terrain":{"attribute_bonuses":{"adresse":1},"talent_bonuses":{"discretion":1}}}'
OMISSION = "Les prérequis d’un item de liste sont vérifiés sur les valeurs avant application de ses bonus. Aucun item de la liste actuelle n’a de prérequis."
LUNA = ("\n".join((ALLOC, TALENT, CHOICE, CAP, DATA, OMISSION)) + "\n").encode()
ATTRS = ["adresse", "esprit", "force", "sang_froid"]
TALENTS = sorted(("mecanique", "enquete", "medecine", "discretion", "tir",
                  "corps_a_corps", "volonte", "occultisme"))


def v(n):
    return ["var", n]


def get(x, k):
    return ["get", x, k]


def let(n, expr, quote):
    return {"kind": "let", "name": n, "expr": expr, "evidence": quote}


def guard(expr, quote, reason):
    return {"kind": "guard", "expr": expr, "evidence": quote, "reason": reason}


def state(expr, quote):
    return {"kind": "state", "expr": expr, "evidence": quote}


def allocation_checks(binding, ids, low, high, total, quote):
    values = ["values", v(binding)]
    return [
        guard(["same", ["keys", v(binding)], ["array", *ids]], quote, "wrong items"),
        guard(["all_int", values], quote, "integer allocation required"),
        guard(["and", ["le", low, ["min_of", values]],
               ["le", ["max_of", values], high], ["eq", ["sum", values], total]],
              quote, "allocation out of bounds"),
    ]


def creation():
    return {
        "source_sha256": digest(LUNA), "scope": "partial_formation",
        "actions": {"create": {"steps": [
            let("a", get(v("args"), "attributes"), ALLOC),
            let("t", get(v("args"), "talents"), TALENT),
            *allocation_checks("a", ATTRS, 1, 5, 12, DATA),
            *allocation_checks("t", TALENTS, 0, 3, 8, DATA),
            let("choice", get(v("args"), "formation"), CHOICE),
            guard(["contains", ["array", "atelier", "terrain"], v("choice")], CHOICE,
                  "outside translated formations"),
            let("aid", get({"atelier": "esprit", "terrain": "adresse"}, v("choice")), DATA),
            let("tid", get({"atelier": "mecanique", "terrain": "discretion"}, v("choice")), DATA),
            let("aa", ["put", v("a"), v("aid"), ["min", 5, ["add", get(v("a"), v("aid")), 1]]], CAP),
            let("tt", ["put", v("t"), v("tid"), ["min", 3, ["add", get(v("t"), v("tid")), 1]]], CAP),
            state(["put", ["put", ["put", v("state"), "attributes", v("aa")],
                           "talents", v("tt")], "formation", v("choice")], CHOICE),
        ]}},
        "untranslated": [{"evidence": CHOICE, "reason": "Soins and archives not translated in this partial scope."},
                         {"evidence": OMISSION, "reason": "No prerequisite on these source items."}],
    }


def allocated():
    return {"attributes": {"force": 3, "adresse": 3, "esprit": 5, "sang_froid": 1},
            "talents": {**dict.fromkeys(TALENTS, 0), "mecanique": 3, "enquete": 3, "medecine": 2},
            "formation": "atelier"}


def oracle(source, program, cases):
    return {"source_sha256": digest(source), "scope": program["scope"],
            "origin": "manual source-derived examples", "cases": cases}


def case(ident, action, initial, args, expected, quote, status="applied"):
    return {"id": ident, "action": action, "state": initial, "args": args,
            "expected": {"status": status, "state": expected}, "evidence": quote}


# Synthetic witness, not a reconstruction of Luna's equipment rules.
PRE = "A lens may be used if focus is at least 2 and a charge remains."
USE = "Use consumes one charge and increases strain by 2."
LIMIT = "If the resulting strain exceeds 5, refuse the use in full."
PASSIVE = "Observation without use never consumes a charge."
SYN = " ".join((PRE, USE, LIMIT, PASSIVE)).encode()


def equipment():
    return {"source_sha256": digest(SYN), "scope": "synthetic_lens",
            "actions": {
                "use": {"steps": [
                    guard(["and", ["le", 2, get(v("state"), "focus")],
                           ["lt", 0, get(v("state"), "charges")]], PRE, "prerequisite"),
                    state(["put", v("state"), "charges", ["sub", get(v("state"), "charges"), 1]], USE),
                    state(["put", v("state"), "strain", ["add", get(v("state"), "strain"), 2]], USE),
                    guard(["le", get(v("state"), "strain"), 5], LIMIT, "strain limit"),
                ]},
                "observe": {"steps": [state(v("state"), PASSIVE)]},
            }, "untranslated": []}


class StateProbeTests(unittest.TestCase):
    def test_creation_cap_and_preserve_unrelated_state(self):
        p = creation()
        a = allocated()
        initial = {"name": "Joueur"}
        o = oracle(LUNA, p, [case("cap", "create", initial, a, {**initial, **a}, CAP)])
        result = qualify(LUNA, p, o)
        self.assertEqual(result["status"], "probes_passed")
        self.assertEqual(result["semantic_equivalence"], "not_established")
        self.assertEqual(result["canonical_acceptance"], "not_performed")
        self.assertEqual(result["untranslated"], p["untranslated"])

    def test_uncapped_old_translation_is_caught(self):
        p = creation()
        a = allocated()
        for step in p["actions"]["create"]["steps"]:
            if step.get("name") == "aa":
                step["expr"] = ["put", v("a"), v("aid"), ["add", get(v("a"), v("aid")), 1]]
        o = oracle(LUNA, p, [case("cap", "create", {}, a, a, CAP)])
        self.assertEqual(qualify(LUNA, p, o)["status"], "counterexample")

    def test_other_formation_and_no_input_mutation(self):
        p = creation()
        a = allocated()
        a["formation"] = "terrain"
        a["attributes"]["adresse"] = 2
        a["attributes"]["force"] = 4
        expected = deepcopy(a)
        expected["attributes"]["adresse"] = 3
        expected["talents"]["discretion"] = 1
        o = oracle(LUNA, p, [case("terrain", "create", {}, a, expected, DATA)])
        before = deepcopy((p, o))
        self.assertEqual(qualify(LUNA, p, o)["status"], "probes_passed")
        self.assertEqual((p, o), before)

    def test_invalid_budget_refused(self):
        p = creation()
        a = allocated()
        a["attributes"]["force"] += 1
        initial = {"untouched": True}
        o = oracle(LUNA, p, [case("budget", "create", initial, a, initial, ALLOC, "refused")])
        self.assertEqual(qualify(LUNA, p, o)["status"], "probes_passed")

    def test_invalid_items_and_boolean_allocation_refused(self):
        p = creation()
        bad = allocated()
        bad["attributes"]["sang_froid"] = True
        missing = allocated()
        del missing["talents"]["tir"]
        o = oracle(LUNA, p, [
            case("boolean", "create", {}, bad, {}, ALLOC, "refused"),
            case("missing", "create", {}, missing, {}, TALENT, "refused"),
        ])
        self.assertEqual(qualify(LUNA, p, o)["status"], "probes_passed")

    def test_object_use_and_passive_observation(self):
        p = equipment()
        initial = {"focus": 2, "charges": 2, "strain": 3}
        o = oracle(SYN, p, [
            case("use", "use", initial, {}, {"focus": 2, "charges": 1, "strain": 5}, USE),
            case("passive", "observe", initial, {}, initial, PASSIVE),
        ])
        self.assertEqual(qualify(SYN, p, o)["status"], "probes_passed")

    def test_prerequisite_and_atomic_rollback_after_writes(self):
        p = equipment()
        cases = []
        for ident, initial, quote in [
            ("focus", {"focus": 1, "charges": 2, "strain": 0}, PRE),
            ("empty", {"focus": 3, "charges": 0, "strain": 0}, PRE),
            ("rollback", {"focus": 3, "charges": 2, "strain": 4}, LIMIT),
        ]:
            cases.append(case(ident, "use", initial, {}, initial, quote, "refused"))
        self.assertEqual(qualify(SYN, p, oracle(SYN, p, cases))["status"], "probes_passed")

    def test_execution_error_is_not_valid_refusal(self):
        p = equipment()
        p["actions"]["use"]["steps"][2]["expr"] = ["floordiv", 1, 0]
        initial = {"focus": 3, "charges": 2, "strain": 4}
        o = oracle(SYN, p, [case("rollback", "use", initial, {}, initial, LIMIT, "refused")])
        r = qualify(SYN, p, o)
        self.assertEqual(r["status"], "counterexample")
        self.assertEqual(r["results"][0]["actual"]["state"], initial)
        self.assertEqual(r["results"][0]["actual"]["status"], "execution_error")

    def test_unknown_operator_even_in_dead_branch(self):
        p = equipment()
        p["actions"]["observe"]["steps"][0]["expr"] = ["if", True, v("state"), ["exec", "x"]]
        self.assertEqual(qualify(SYN, p, oracle(SYN, p, []))["status"], "unsupported")

    def test_invalid_source_evidence_and_expected_state(self):
        p = equipment()
        initial = {"focus": 2, "charges": 1, "strain": 0}
        o = oracle(SYN, p, [case("passive", "observe", initial, {}, initial, PASSIVE)])
        self.assertEqual(qualify(SYN+b" ", p, o)["status"], "invalid_probe")
        p["actions"]["observe"]["steps"][0]["evidence"] = "not in source"
        self.assertEqual(qualify(SYN, p, o)["status"], "invalid_probe")
        p = equipment()
        o["cases"][0]["expected"].pop("state")
        self.assertEqual(qualify(SYN, p, o)["status"], "invalid_probe")

    def test_oracle_has_no_translation_operators(self):
        self.assertIn(digest(SYN), translation_prompt(SYN, "lens"))
        self.assertNotIn('"min_of"', oracle_prompt(SYN, "lens", "use -> state"))

    def test_boolean_and_integer_states_are_not_equal(self):
        p = equipment()
        initial = {"focus": 2, "charges": 1, "strain": 0}
        wrong = {**initial, "charges": True}
        o = oracle(SYN, p, [case("passive", "observe", initial, {}, wrong, PASSIVE)])
        self.assertEqual(qualify(SYN, p, o)["status"], "counterexample")


if __name__ == "__main__":
    unittest.main()
