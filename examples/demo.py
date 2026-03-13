#!/usr/bin/env python3
"""Demo script showing promptopt usage."""

from promptopt.tokenizer import count_tokens, estimate_cost
from promptopt.analyzer import analyze
from promptopt.optimizer import optimize
from promptopt.challenger import challenge

EXAMPLE = """
As an AI language model, I'd be happy to help!

Please note that the following code needs fixing:

```python
def add(a, b):
    # Add two numbers together
    # Returns the sum
    result = a + b  # compute sum
    return result
```

Please note that the function above is correct. Here is the same function:

```python
def add(a, b):
    # Add two numbers together
    # Returns the sum
    result = a + b  # compute sum
    return result
```

Feel free to ask if you have any questions!
"""

if __name__ == "__main__":
    print("=== Token Count ===")
    tokens = count_tokens(EXAMPLE)
    cost = estimate_cost(tokens)
    print(f"Tokens: {tokens}, Cost: ${cost['cost_usd']:.6f}")

    print("\n=== Analysis ===")
    analysis = analyze(EXAMPLE)
    print(f"Total tokens: {analysis.total_tokens}")
    print(f"Duplicate ratio: {analysis.duplicate_ratio:.1%}")
    print(f"Compression potential: {analysis.compression_potential:.1%}")
    for issue in analysis.issues:
        print(f"  ⚠ {issue}")

    print("\n=== Challenge ===")
    ch = challenge(EXAMPLE)
    print(f"Score: {ch.score}/100 Grade: {ch.grade}")
    print(f"Verdict: {ch.verdict}")

    print("\n=== Optimization ===")
    result = optimize(EXAMPLE)
    print(f"Before: {result.original_tokens} → After: {result.optimized_tokens}")
    print(f"Saved: {result.tokens_saved} tokens ({result.savings_percent:.1f}%)")
    for step in result.steps_applied:
        print(f"  ✓ {step}")
