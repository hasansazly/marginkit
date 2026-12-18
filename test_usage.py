import unittest
from marginkit import compare

O = dict(provider="openai", id="r", model="m", usage=dict(
    input_tokens=100, input_tokens_details=dict(cached_tokens=80), output_tokens=10))
A = dict(provider="anthropic", id="a", model="m", usage=dict(
    input_tokens=20, output_tokens=10, cache_read_input_tokens=80,
    cache_creation_input_tokens=8, cache_creation=dict(
        ephemeral_5m_input_tokens=5, ephemeral_1h_input_tokens=3)))


def cost(*calls):
    rates = {f"{p}/m/{k}": v for p in ("openai", "anthropic")
             for k, v in dict(input=10, cached=1, output=20, write5m=12, write1h=20).items()}
    policy = dict(rates=rates, prices={"x": 5000}, margin_bp=0, quality_bp=0, growth_bp=0)
    rows = [dict(account="x", task="1", ok=True, calls=list(calls))]
    return compare(rows, rows, policy)["x"]["candidate"]["cost"]


class UsageTests(unittest.TestCase):
    def test_openai(self):
        self.assertEqual(cost(O), 480)

    def test_anthropic(self):
        self.assertEqual(cost(A), 600)

    def test_duplicate_and_retry(self):
        self.assertEqual(cost(A, O, O, dict(O, id="retry")), 1560)

    def test_inconsistent(self):
        for call in (dict(O, usage=dict(O["usage"], input_tokens=1)),
                     dict(A, usage=dict(A["usage"], cache_creation_input_tokens=9)),
                     dict(O, provider="other")):
            with self.assertRaises(ValueError):
                cost(call)

    def test_conflicting(self):
        with self.assertRaises(ValueError):
            cost(O, dict(O, model="another"))
