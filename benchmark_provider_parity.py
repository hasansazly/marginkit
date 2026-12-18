"""Offline OpenAI and Anthropic token-cost parity on pinned text rates."""
import argparse
from importlib.metadata import version
import json
import os
from random import Random

from marginkit import compare

OPENAI = "gpt-4o-2024-08-06"
ANTHROPIC = "claude-3-5-sonnet-20241022"
LITELLM = "1.80.11"
RATES = {
    f"openai/{OPENAI}/input": 2500,
    f"openai/{OPENAI}/cached": 1250,
    f"openai/{OPENAI}/output": 10000,
    f"anthropic/{ANTHROPIC}/input": 3000,
    f"anthropic/{ANTHROPIC}/cached": 300,
    f"anthropic/{ANTHROPIC}/write5m": 3750,
    f"anthropic/{ANTHROPIC}/write1h": 6000,
    f"anthropic/{ANTHROPIC}/output": 15000,
}


def reference_prices(values):
    uncached, cached, output, incoming, read, short, long, out = values
    return (2500 * uncached + 1250 * cached + 10000 * output,
            3000 * incoming + 300 * read + 3750 * short + 6000 * long + 15000 * out)


def recorded_calls(values):
    uncached, cached, output, incoming, read, short, long, out = values
    return [
        dict(provider="openai", model=OPENAI, id="openai",
             usage=dict(input_tokens=uncached + cached, output_tokens=output,
                        input_tokens_details=dict(cached_tokens=cached))),
        dict(provider="anthropic", model=ANTHROPIC, id="anthropic",
             usage=dict(input_tokens=incoming, output_tokens=out,
                        cache_read_input_tokens=read,
                        cache_creation_input_tokens=short + long,
                        cache_creation=dict(ephemeral_5m_input_tokens=short,
                                            ephemeral_1h_input_tokens=long))),
    ]


def litellm_price(litellm, values):
    uncached, cached, output, incoming, read, short, long, out = values
    prices = []
    for provider, model, prompt, generated, details in [
        ("openai", OPENAI, uncached + cached, output, dict(cached_tokens=cached)),
        ("anthropic", ANTHROPIC, incoming + read + short + long, out,
         dict(cached_tokens=read, cache_creation_tokens=short + long,
              cache_creation_token_details=dict(ephemeral_5m_input_tokens=short,
                                                ephemeral_1h_input_tokens=long))),
    ]:
        usage = litellm.Usage(prompt_tokens=prompt, completion_tokens=generated,
                              total_tokens=prompt + generated,
                              prompt_tokens_details=details)
        prices.append(round(sum(litellm.cost_per_token(
            model=model, custom_llm_provider=provider, prompt_tokens=prompt,
            completion_tokens=generated, usage_object=usage)) * 10**9))
    return tuple(prices)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--litellm", action="store_true")
    args = parser.parse_args()
    external = None
    if args.litellm:
        if version("litellm") != LITELLM:
            parser.error(f"expected LiteLLM {LITELLM}")
        os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
        import litellm as external

    rng = Random(72829)
    cases = [(0, 1024, 10, 1, 1536, 0, 0, 3),
             (40, 0, 12, 30, 0, 1024, 1024, 1),
             (1, 2, 3, 4, 5, 6, 7, 8)]
    cases.extend(tuple(rng.randrange(4096) for _ in range(8)) for _ in range(997))
    rows = [dict(account=str(i), task="1", ok=True, calls=recorded_calls(values))
            for i, values in enumerate(cases)]
    base = [dict(account=row["account"], task="1", ok=True,
                 events=[["empty", "empty", 0]]) for row in rows]
    policy = dict(rates={**RATES, "empty": 0}, prices={str(i): 10**9 for i in range(len(rows))},
                  margin_bp=0, quality_bp=0, growth_bp=0)
    report = compare(base, rows, policy)
    mismatches = []
    for i, values in enumerate(cases):
        expected = reference_prices(values)
        row = report[str(i)]
        actual = tuple(sum(cost for meter, cost in row["delta_by_meter"].items()
                           if meter.startswith(provider + "/"))
                       for provider in ("openai", "anthropic"))
        other = litellm_price(external, values) if external else None
        if (actual != expected or row["candidate"]["cost"] != sum(expected)
                or (external and other != expected)):
            mismatches.append(dict(case=i, expected=expected, marginkit=actual,
                                   litellm=other))
    print(json.dumps(dict(cases=len(cases), calls=len(cases) * 2,
                          litellm=LITELLM if external else None,
                          mismatch_count=len(mismatches), first_mismatches=mismatches[:10]),
                     indent=2))
    return bool(mismatches)


if __name__ == "__main__":
    raise SystemExit(main())
