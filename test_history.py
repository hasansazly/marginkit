import json
import sqlite3
import unittest
from margin_history import replay, save
from test_core import P, row


class History(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.save("start", P, 30)

    def save(self, name, policy, price):
        save(self.db, name, json.dumps(policy).encode(), json.dumps(row(price)).encode())

    def test_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.save("start", P, 90)
        self.assertEqual(replay(self.db, "start", "start")["a"]["candidate"]["cost"], 30)

    def test_corrupt(self):
        self.db.execute("UPDATE runs SET trace_hash='bad'")
        with self.assertRaises(ValueError):
            replay(self.db, "start", "start")

    def test_reprice(self):
        self.save("next", dict(P, rates={"x": 2}), 70)
        with self.assertRaises(ValueError):
            replay(self.db, "start", "next")
        result = replay(self.db, "start", "next", P)["a"]
        self.assertIn("margin", result["failures"])
        self.assertEqual(result["delta_by_meter"]["x"], 40)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.save("invalid", P, -1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM runs").fetchone()[0], 1)
