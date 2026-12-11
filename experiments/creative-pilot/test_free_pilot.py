import json
import tempfile
import unittest
from pathlib import Path

from free_pilot import (STAGES, init, next_request, next_review, record_response,
                        status, load, render)


class FreeAuthoringTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name) / "run"
        self.choices = {"genre": "horreur", "players": 2, "dice": "libre"}
        init(self.directory, self.choices, "seed")

    def capture(self, response):
        return record_response(self.directory, next_request(self.directory),
                               response, "fixture", "author", "synthetic")

    def test_free_document_not_rewritten(self):
        source = ("# Système\nLe joueur lance deux D6; le résultat le plus bas "
                  "détermine la réussite. Aucun métier ni caractéristique.\n").encode()
        self.assertEqual(self.capture(source), "rules")
        self.assertEqual(load(self.directory)[1]["rules"].encode(), source)
        self.assertIn("Aucun métier", next_request(self.directory).decode())
        self.assertEqual(status(self.directory)["mechanical_execution"], "not_verified")

    def test_dice_family_choice_and_consistency_without_fixed_mechanics(self):
        prompt = next_request(self.directory).decode()
        self.assertIn("D20, D100 et D6", prompt)
        self.assertIn("choix explicite différent prime", prompt)
        self.assertIn("valeur initiale non nulle", prompt)
        self.assertIn("leur somme est fixée", prompt)
        self.assertIn("commencent à zéro", prompt)
        self.assertIn("exactement un item par liste présente", prompt)
        self.assertIn("active et passive", prompt)
        self.assertIn("sans devoir réinventer une règle pour chaque item", prompt)
        self.assertNotIn("critical_divisor", prompt)
        self.assertIn("Aucun de ces éléments n\'est obligatoire", prompt)
        self.assertNotIn("clamp(", prompt)
        self.assertNotIn("critical_failure_from", prompt)
        for choices in ({"dice": "D20"}, {"dice": "D6"}, {"dice": "sans dés"}):
            self.assertIn(json.dumps(choices["dice"], ensure_ascii=False),
                          render(1, choices, {}, "seed").decode())

    def test_raw_json_or_prose_is_a_proposal(self):
        raw = b'{"auteur":"jeu","resolution":{"inventee":true}}\n'
        self.capture(raw)
        self.assertEqual(load(self.directory)[1]["rules"].encode(), raw)
        self.assertEqual(status(self.directory)["canonical_acceptance"], "not_performed")

    def test_complete_run_does_not_claim_qualification(self):
        for key, _ in STAGES:
            self.assertEqual(self.capture(("Proposition " + key).encode()), key)
        result = status(self.directory)
        self.assertTrue(result["all_proposals_captured"])
        self.assertEqual(result["mechanical_execution"], "not_verified")
        self.assertEqual(result["canonical_acceptance"], "not_performed")
        with self.assertRaises(ValueError):
            next_request(self.directory)

    def test_review_is_independent_and_preserves_author(self):
        self.capture(b"Rules chosen by the author.")
        request = next_review(self.directory)
        self.assertIn(b"Ne fixe pas de nouvelle", request)
        self.assertIn(json.dumps(STAGES[0][1], ensure_ascii=False).encode(), request)
        self.capture(b"World proposal.")
        self.assertEqual(next_review(self.directory), request)
        record_response(self.directory, request, b"An ambiguity to ask the author.",
                        "fixture", "reviewer", "synthetic", review=True)
        self.assertTrue(status(self.directory)["rule_review_recorded"])
        self.assertEqual(load(self.directory)[1]["rules"], "Rules chosen by the author.")
        self.assertEqual(status(self.directory)["mechanical_execution"], "not_verified")
        with self.assertRaises(ValueError):
            next_review(self.directory)

    def test_empty_output_is_not_captured(self):
        for raw in (b"", b"\n  "):
            with self.assertRaises(ValueError):
                self.capture(raw)
        self.assertEqual(status(self.directory)["captured"], [])

    def test_wrong_request_is_not_captured(self):
        with self.assertRaises(ValueError):
            record_response(self.directory, b"wrong", b"proposal", "fixture", "author")
        self.assertEqual(status(self.directory)["captured"], [])

    def test_tampering_is_rejected(self):
        self.capture(b"proposal")
        path = self.directory / "rules.receipt.json"
        value = json.loads(path.read_text())
        value["raw_response"] = "altered"
        path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            load(self.directory)

    def test_tampered_review_is_rejected(self):
        self.capture(b"proposal")
        record_response(self.directory, next_review(self.directory), b"review",
                        "fixture", "reviewer", review=True)
        path = self.directory / "rules.review.json"
        value = json.loads(path.read_text())
        value["previous_receipt_sha256"] = "wrong"
        path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            status(self.directory)

    def test_seed_variation(self):
        a = render(1, self.choices, {}, "one")
        self.assertEqual(a, render(1, self.choices, {}, "one"))
        self.assertNotEqual(a, render(1, self.choices, {}, "two"))


if __name__ == "__main__":
    unittest.main()
