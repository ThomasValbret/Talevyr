import json
import tempfile
import unittest
from pathlib import Path
from copy import deepcopy

from make_cases import A
from pilot import STAGES
from run_pilot import init, next_request, accept, load, export_case


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name) / "run"
        init(self.directory, A["choices"], "seed-A")

    def admit(self, key, obj=None):
        value = A[key] if obj is None else obj
        return accept(self.directory, json.dumps(value, ensure_ascii=False).encode(),
                      next_request(self.directory), "fixture", "illustrative-A", "synthetic")

    def test_complete_resume_and_export(self):
        for key, _ in STAGES:
            self.assertEqual(self.admit(key), key)
        meta, prior, receipts, _ = load(self.directory)
        self.assertEqual(prior, {key: A[key] for key, _ in STAGES})
        self.assertEqual(len(set(receipts)), 5)
        result = export_case(self.directory, A["players"], A["checks"])
        self.assertEqual(result["qualification"]["outcomes_checked"], 9100)
        self.assertEqual(result["receipt_sha256"], receipts)
        with self.assertRaises(ValueError):
            next_request(self.directory)

    def test_wrong_request_is_not_committed(self):
        raw = json.dumps(A["rules"]).encode()
        with self.assertRaises(ValueError):
            accept(self.directory, raw, b"wrong", "fixture", "m", "synthetic")
        self.assertFalse((self.directory / "rules.receipt.json").exists())
        self.admit("rules")

    def test_bad_json_rejected_without_receipt(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'not JSON'):
            with self.assertRaises(ValueError):
                accept(self.directory, raw, next_request(self.directory), "fixture", "m")
        self.assertEqual(load(self.directory)[1], {})

    def test_bad_reference_rejected_and_retry(self):
        self.admit("rules")
        self.admit("world")
        wrong = deepcopy(A["depth"])
        wrong["relations"][0]["to"] = "unknown"
        with self.assertRaises(ValueError):
            self.admit("depth", wrong)
        self.assertEqual(list(load(self.directory)[1]), ["rules", "world"])
        self.admit("depth")

    def test_tampered_receipt_refused(self):
        self.admit("rules")
        path = self.directory / "rules.receipt.json"
        record = json.loads(path.read_text())
        record["raw_response"] += " "
        path.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            next_request(self.directory)

    def test_changed_metadata_refused(self):
        self.admit("rules")
        path = self.directory / "run.json"
        record = json.loads(path.read_text())
        record["seed"] = "other"
        path.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            load(self.directory)

    def test_gap_refused(self):
        self.admit("rules")
        self.admit("world")
        (self.directory / "rules.receipt.json").unlink()
        with self.assertRaises(ValueError):
            load(self.directory)

    def test_original_request_cannot_be_reused_for_next_stage(self):
        request = next_request(self.directory)
        self.admit("rules")
        with self.assertRaises(ValueError):
            accept(self.directory, json.dumps(A["world"]).encode(),
                   request, "fixture", "m")


if __name__ == "__main__":
    unittest.main()
