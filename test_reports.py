from unittest import TestCase
from marginkit import summary, usd, dashboard, compare
from test_core import P, row


class Reports(TestCase):
    def setUp(self):
        self.report = compare([row()], [row(60)], P)
        self.report["<script>"] = self.report.pop("a")

    def test_escape(self):
        html = dashboard(self.report)
        self.assertIn("&lt;script&gt;", html)
        self.assertEqual(html.count("<script>"), 1)

    def test_anonymous(self):
        md = summary(self.report)
        self.assertNotIn("<script>", md)
        self.assertIn("1 of 1 accounts blocked", md)

    def test_units(self):
        self.assertEqual(usd(-1), "-$0.000000001")
        self.assertEqual(usd(10000000000), "$10")
