import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmark_openhands import pair, replay, units


class TestOpenHandsReplay(unittest.TestCase):
    def test_pairs_drop_null_and_reject_unmatched(self):
        baseline = {"a__1": {"cost": 0, "resolved": None},
                    "a__2": {"cost": 1, "resolved": True}}
        candidate = {"a__1": {"cost": 2, "resolved": True},
                     "a__2": {"cost": 2, "resolved": False}}
        groups, omitted = pair(baseline, candidate)
        self.assertEqual(omitted, ["a__1"])
        self.assertEqual(groups, {"a": [("a__2", True, 10**9, False, 2*10**9)]})
        with self.assertRaises(ValueError):
            pair(baseline, {"a__2": candidate["a__2"]})
        with self.assertRaises(ValueError):
            units(True)

    def test_growth_and_clean_control_use_same_fixture(self):
        with TemporaryDirectory() as root:
            root = Path(root)
            base = {"a__1": {"cost": 20, "resolved": True},
                    "b__1": {"cost": 20, "resolved": True}}
            candidate = {"a__1": {"cost": 23, "resolved": True},
                         "b__1": {"cost": 22, "resolved": True}}
            for label, rows in (("base", base), ("candidate", candidate)):
                (root / label).write_text(json.dumps(rows), encoding="utf-8")
            out = root / "out"
            result = replay(root / "base", root / "candidate", out)
            self.assertEqual(result["marginkit"]["control"]["blocked"], [])
            self.assertEqual(result["marginkit"]["candidate"]["blocked"], ["a"])
            config = json.loads((out / "promptfoo.json").read_text())
            self.assertEqual(config["providers"], ["echo"])
            self.assertEqual(len(config["tests"]), 4)
