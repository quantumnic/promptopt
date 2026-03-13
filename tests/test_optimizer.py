from promptopt.optimizer import optimize


CLEAN = "Fix the bug on line 42."
BLOATED = (
    "Please note that as an AI, I want to help.\n\n\n\n"
    "```python\ndef foo():\n    x = 1\n    return x\n```\n\n\n\n"
    "```python\ndef foo():\n    x = 1\n    return x\n```\n"
    "Please note that as an AI, I want to help.\n"
) * 2


def test_optimize_returns_result():
    r = optimize(CLEAN)
    assert r.original_text == CLEAN
    assert isinstance(r.optimized_text, str)


def test_optimize_clean_no_savings():
    r = optimize(CLEAN)
    assert r.tokens_saved >= 0
    assert r.savings_percent >= 0


def test_optimize_bloated_saves_tokens():
    r = optimize(BLOATED)
    assert r.tokens_saved > 0


def test_optimize_savings_percent_range():
    r = optimize(BLOATED)
    assert 0.0 <= r.savings_percent <= 100.0


def test_optimize_safety_limit():
    # Even with heavy input, safety limit must hold
    r = optimize(BLOATED, max_savings_percent=5.0)
    assert r.savings_percent <= 5.0 or "Safety" in " ".join(r.steps_applied)


def test_optimize_steps_applied():
    r = optimize(BLOATED)
    assert isinstance(r.steps_applied, list)


def test_optimize_cost_saved():
    r = optimize(BLOATED)
    assert r.cost_saved_usd >= 0.0


def test_optimize_token_counts_consistent():
    r = optimize(BLOATED)
    assert r.original_tokens >= r.optimized_tokens


def test_optimize_aggressive():
    text = "```python\ndef foo():\n    x = 1  # set x\n    return x\n```"
    r_normal = optimize(text, aggressive=False)
    r_aggr = optimize(text, aggressive=True)
    assert r_aggr.optimized_tokens <= r_normal.optimized_tokens


def test_optimize_empty():
    r = optimize("")
    assert r.tokens_saved == 0


def test_optimize_preserves_unique_content():
    text = "Important: fix IndexError in utils.py line 42\n\n\n\nPlease note that as an AI I help."
    r = optimize(text)
    assert "IndexError" in r.optimized_text
    assert "utils.py" in r.optimized_text
