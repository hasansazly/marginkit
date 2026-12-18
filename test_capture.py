import io
import json
import unittest
from margin_capture import Trace, capture
from test_usage import A, O, cost


class Response:
    def model_dump(self):
        return dict(id="r", model="m", output="secret", usage=dict(
            prompt_tokens=100, completion_tokens=10, private="secret",
            prompt_tokens_details=dict(cached_tokens=80, private="secret")))


class Capture(unittest.TestCase):
    def test_roundtrip(self):
        t = Trace("a", "b")
        response = Response()
        self.assertIs(t.record("openai", response), response)
        t.record("anthropic", A)
        t.tool("x", "search", 1)
        stream = io.StringIO()
        t.write(stream, ok=False)
        self.assertNotIn("secret", stream.getvalue())
        row = json.loads(stream.getvalue())
        self.assertEqual(cost(*row["calls"]), 1080)
        self.assertFalse(row["ok"])
        self.assertEqual(row["events"], [["x", "search", 1]])

    def test_responses(self):
        self.assertEqual(capture("openai", O), O)

    def test_missing(self):
        with self.assertRaises(KeyError):
            capture("openai", dict(O, usage={}))
        with self.assertRaises(ValueError):
            Trace("a", "b").write(io.StringIO(), ok=True)
