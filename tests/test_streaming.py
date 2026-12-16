import tempfile
import unittest
from pathlib import Path
from dataguard import validate
from dataguard.report import render_html

class StreamingTest(unittest.TestCase):
    def test_pattern_and_dataset_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"events.csv"
            path.write_text("id\nAB-01\nsecret-value\n")
            result=validate(path,{"min_rows":3,"columns":{"id":{"type":"string","pattern":"[A-Z]{2}-[0-9]{2}"}}})
            self.assertFalse(result["passed"])
            self.assertEqual({x["rule"] for x in result["issues"]},{"below_min_rows","pattern_mismatch"})
            self.assertNotIn("secret-value", render_html(result))
            self.assertEqual(result["engine"],"streaming_csv")
