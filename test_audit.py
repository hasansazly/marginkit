import unittest
from margin_audit import reconcile
from test_core import P, row


class Audit(unittest.TestCase):
    def test_offsetting(self):
        invoice = dict(x=30, y=20)
        r = reconcile([row()], P, invoice)
        self.assertEqual(r["x"]["status"], "variance")
        self.assertEqual(r["y"]["status"], "untracked")

    def test_missing(self):
        self.assertEqual(reconcile([row()], P, dict(y=50), 100)["x"]["status"],
                         "missing_invoice_line")

    def test_tolerance(self):
        for n in (49, 50, 51):
            self.assertEqual(reconcile([row()], P, dict(x=n), 1)["x"]["status"], "matched")

    def test_bool(self):
        with self.assertRaises(ValueError):
            reconcile([row()], P, dict(x=True))
