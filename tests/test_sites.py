"""Regression cases for sites."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import pairbootwitness as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="sites"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class SitesTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("sites.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "sites.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_site_estimand_and_interval(self):
        result = check()
        self.assertEqual([g["mean_delta"] for g in result["details"]["cluster_means"]], [4, -2])
        self.assertEqual(result["summary"]["mean_delta"], 1)
        self.assertEqual(result["summary"]["ci_lower"], -2)
        self.assertTrue(check(min_lower=-2)["ok"])
        data = load()
        del data["clusters"]
        self.assertEqual(tool.analyze(data, EXAMPLES)["summary"]["mean_delta"], 2)

    def test_site_and_unit_order(self):
        data = load()
        self.assertEqual(
            check(before=data["before"][::-1], clusters=dict(reversed(data["clusters"].items()))),
            check(),
        )

    def test_bad_memberships(self):
        for labels in (
            {},
            [],
            None,
            dict(a="x", b="x", c="x"),
            dict(a=" ", b="x", c="y"),
            dict(a="x", b="x", c=1),
            dict(a="x", b="x", c="y", d="z"),
        ):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                check(clusters=labels)

    def test_unpaired_still_reports_id_delta(self):
        self.assertEqual(check(after=load()["after"][:-1])["details"]["missing_after"], ["c"])

    def test_extreme_difference(self):
        rows = load()["before"]
        rows[0]["value"] = -1e308
        after = load()["after"]
        after[0]["value"] = 1e308
        with self.assertRaisesRegex(ValueError, "difference"):
            check(before=rows, after=after)
