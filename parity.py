"""Recorded text token costs. Optional independent comparison with LiteLLM."""
import sys
from marginkit import compare

# openai/openai-cookbook examples/Prompt_Caching101.ipynb
# blob 953014a6779eaeb86e6ae524deb2fad35d53989e
samples = [(1079, 0, 17), (1136, 1024, 64), (1548, 0, 65),
           (1548, 1280, 86), (1548, 0, 29)]


def replay(external=False):
    if external:
        import litellm
        from importlib.metadata import version
        print("LiteLLM", version("litellm"))
    for i, (p, c, o) in enumerate(samples):
        model, rate = ("gpt-4o-mini-2024-07-18", 150) if i < 2 else ("gpt-4o-2024-08-06", 2500)
        rates = {f"openai/{model}/input": rate, f"openai/{model}/cached": rate//2,
                 f"openai/{model}/output": rate*4}
        policy = dict(rates=rates, prices={"demo": 100000000}, margin_bp=0, quality_bp=0, growth_bp=0)
        usage = dict(input_tokens=p, input_tokens_details=dict(cached_tokens=c), output_tokens=o)
        call = dict(provider="openai", model=model, id=str(i), usage=usage)
        data = [dict(task=str(i), account="demo", ok=True, calls=[call])]
        actual = compare(data, data, policy)["demo"]["candidate"]["cost"]
        expected = rate * (2*p - c + 8*o) // 2
        assert actual == expected
        if external:
            response = litellm.ModelResponse(model=model, usage=litellm.Usage(
                prompt_tokens=p, completion_tokens=o, total_tokens=p+o,
                prompt_tokens_details={"cached_tokens": c}))
            other = round(litellm.completion_cost(completion_response=response)*10**9)
            print(i, expected, actual, other)
            assert other == expected, "inspect pricing snapshot and usage parsing"
        else:
            print(i, expected, actual)


if __name__ == "__main__":
    replay("--litellm" in sys.argv)
