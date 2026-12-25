import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pairbootwitness import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pairbootwitness",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "pairbootwitness", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_constant_deltas(self):
        r = analyze(GOOD, ROOT)["summary"]
        self.assertEqual((r["ci_lower"], r["ci_upper"]), (1, 1))

    def test_mismatched_units(self):
        self.assertEqual(analyze(BAD, ROOT)["details"]["missing_after"], ["b"])

    def test_order_invariance(self):
        self.assertEqual(
            analyze(GOOD, ROOT), analyze(dict(GOOD, before=GOOD["before"][::-1]), ROOT)
        )

    def test_ci_reproducible_nonconstant(self):
        d = dict(GOOD, after=[{"id": "a", "value": 4}, {"id": "b", "value": 4}])
        a = analyze(d, ROOT)
        b = analyze(d, ROOT)
        self.assertEqual(a, b)
        self.assertEqual(a["summary"]["mean_delta"], 1.5)
