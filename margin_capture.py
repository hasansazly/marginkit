"""Allowlist billing metadata only. No provider imports or network requests."""
import json


def mapping(obj):
    if hasattr(obj, "model_dump"):
        obj = obj.model_dump()
    if not isinstance(obj, dict):
        raise ValueError("expected SDK response or dict")
    return obj


def count(obj, key):
    n = obj[key]
    if type(n) is not int or n < 0:
        raise ValueError("invalid token count")
    return n


def capture(provider, response):
    """Extract numeric usage and response identity from final text results."""
    raw = mapping(response)
    src = mapping(raw["usage"])
    uid, model = raw["id"], raw["model"]
    if not all(isinstance(x, str) and x.strip() for x in (uid, model)):
        raise ValueError("expected response ID and model")
    if provider == "openai":
        a, b = ("prompt_tokens", "completion_tokens") if "prompt_tokens" in src else (
            "input_tokens", "output_tokens")
        details = mapping(src[a + "_details"])
        cached = count(details, "cached_tokens")
        if cached > count(src, a):
            raise ValueError("cached exceeds total input")
        usage = dict(input_tokens=src[a], output_tokens=count(src, b),
                     input_tokens_details=dict(cached_tokens=cached))
    elif provider == "anthropic":
        usage = {k: count(src, k) for k in ("input_tokens", "output_tokens",
                 "cache_read_input_tokens", "cache_creation_input_tokens")}
        if src.get("cache_creation") is not None or usage["cache_creation_input_tokens"]:
            split = mapping(src["cache_creation"])
            usage["cache_creation"] = {k: count(split, k) for k in (
                "ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens")}
            if sum(usage["cache_creation"].values()) != usage["cache_creation_input_tokens"]:
                raise ValueError("cache creation split mismatch")
    else:
        raise ValueError("unsupported provider")
    return dict(id=uid, provider=provider, model=model, usage=usage)


class Trace:
    """Collect all responses and tool events for one evaluated task."""
    def __init__(self, account, task):
        self.account = account
        self.task = task
        self.calls = []
        self.events = []

    def record(self, provider, response):
        self.calls.append(capture(provider, response))
        return response

    def tool(self, event_id, meter, units):
        if type(units) is not int or units < 0:
            raise ValueError("invalid tool units")
        self.events.append([event_id, meter, units])

    def write(self, stream, *, ok):
        if type(ok) is not bool or not (self.calls or self.events):
            raise ValueError("expected outcome and usage")
        row = dict(account=self.account, task=self.task, ok=ok, events=self.events)
        if self.calls:
            row["calls"] = self.calls
        stream.write(json.dumps(row, separators=(",", ":")) + "\n")
