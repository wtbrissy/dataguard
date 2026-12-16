import tempfile
import unittest
from pathlib import Path

from dataguard.core import drift, load_contract, profile, read_csv, validate


class ContractTest(unittest.TestCase):
    def test_examples(self):
        contract = load_contract("examples/contract.yaml")
        self.assertTrue(validate("examples/good.csv", contract)["passed"])
        report = validate("examples/bad.csv", contract)
        self.assertFalse(report["passed"])
        rules = {i["rule"] for i in report["issues"]}
        self.assertTrue({"duplicate_value", "invalid_type", "above_maximum", "not_in_allowed_values",
                         "null_fraction_exceeded"}.issubset(rules))
        self.assertNotIn("WEST", str(report))

    def test_profile_and_drift(self):
        before = profile("examples/good.csv")
        self.assertEqual(before["columns"]["event_id"]["type"], "integer")
        result = drift(before, profile("examples/bad.csv"))
        self.assertFalse(result["passed"])
        self.assertIn("type", {x["change"] for x in result["changes"]})

    def test_malformed_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            path.write_text("x,y\n1\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Malformed"):
                read_csv(path)

    def test_invalid_contract(self):
        with self.assertRaises(ValueError):
            validate("examples/good.csv", {"columns": {"x": {"type": "number", "min": 5, "max": 1}}})
