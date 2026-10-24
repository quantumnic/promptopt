"""Tests for optimizer module."""

from promptopt.optimizer import optimize, OptimizationResult


class TestOptimize:
    def test_empty_text(self):
        result = optimize("")
        assert result.tokens_saved == 0

    def test_clean_text_minimal_change(self):
        text = "Fix the bug on line 5 of app.py"
        result = optimize(text)
        assert result.optimized_tokens > 0
        assert "Fix the bug" in result.optimized_text

    def test_removes_boilerplate(self):
        # Mix boilerplate with enough real content to stay under safety limit
        text = "Please note that the code works.\n\n\n\n\n" + "x = 1\n" * 20
        result = optimize(text)
        # Should at least normalize whitespace
        assert result.tokens_saved >= 0
        assert len(result.steps_applied) > 0

    def test_whitespace_normalization(self):
        text = "line1   \n\n\n\n\nline2   \n\n\n"
        result = optimize(text)
        assert "\n\n\n" not in result.optimized_text

    def test_aggressive_mode(self):
        text = '```python\n# This is a comment\ndef foo():\n    # Another comment\n    return True\n```'
        result = optimize(text, aggressive=True)
        assert "return True" in result.optimized_text

    def test_non_aggressive_keeps_comments(self):
        text = '```python\n# Important comment\ndef foo():\n    return True\n```'
        result = optimize(text, aggressive=False)
        assert "Important comment" in result.optimized_text

    def test_result_structure(self):
        result = optimize("Test text for structure validation")
        assert isinstance(result, OptimizationResult)
        assert isinstance(result.original_text, str)
        assert isinstance(result.optimized_text, str)
        assert isinstance(result.original_tokens, int)
        assert isinstance(result.optimized_tokens, int)
        assert isinstance(result.tokens_saved, int)
        assert isinstance(result.savings_percent, (int, float))
        assert isinstance(result.cost_saved_usd, float)
        assert isinstance(result.steps_applied, list)

    def test_max_savings_safety(self):
        text = "As an AI language model, please note that " * 30 + "actual content"
        result = optimize(text, max_savings_percent=5.0)
        # Should either be within limit or reverted entirely
        assert result.savings_percent <= 6.0 or result.tokens_saved == 0

    def test_safety_revert_reports_zero_percent(self):
        text = "As an AI language model, please note that " * 30 + "actual content"
        result = optimize(text, max_savings_percent=5.0)
        if result.tokens_saved == 0:
            assert result.savings_percent == 0.0
            assert result.optimized_text == text

    def test_does_not_corrupt_content(self):
        text = "Important: x = 42\nCritical: y = 'hello'\nKeep this: z = True"
        result = optimize(text)
        assert "x = 42" in result.optimized_text
        assert "y = 'hello'" in result.optimized_text
        assert "z = True" in result.optimized_text

    def test_steps_applied_populated(self):
        text = "As an AI language model, help me.\n\n\n\n\nEnd."
        result = optimize(text)
        assert len(result.steps_applied) > 0

    def test_cost_saved_non_negative(self):
        text = "As an AI language model, I'd be happy to help! " * 5
        result = optimize(text)
        assert result.cost_saved_usd >= 0

    def test_model_parameter(self):
        text = "Test prompt with some content"
        r1 = optimize(text, model="gpt-4o")
        r2 = optimize(text, model="claude-3-5-sonnet")
        assert r1.original_tokens > 0
        assert r2.original_tokens > 0

    def test_savings_percent_non_negative(self):
        result = optimize("any text here")
        assert result.savings_percent >= 0

    def test_original_text_preserved(self):
        text = "Original text content here"
        result = optimize(text)
        assert result.original_text == text

    def test_optimized_tokens_lte_original(self):
        text = "As an AI, please note that " * 5
        result = optimize(text)
        assert result.optimized_tokens <= result.original_tokens


class TestMiddleware:
    """Tests for middleware module."""

    def test_middleware_init(self):
        from promptopt.middleware import PromptOptMiddleware
        mw = PromptOptMiddleware()
        assert mw.model == "gpt-4o"

    def test_process_request_openai_format(self):
        from promptopt.middleware import PromptOptMiddleware
        mw = PromptOptMiddleware()
        body = {
            "model": "gpt-4o",
            "messages": [
                {"role": "user", "content": "As an AI language model, please note that " * 5 + "help me code"}
            ]
        }
        result = mw.process_request(body)
        assert "messages" in result
        stats = mw.get_stats()
        assert stats["requests_processed"] == 1

    def test_process_empty_messages(self):
        from promptopt.middleware import PromptOptMiddleware
        mw = PromptOptMiddleware()
        body = {"messages": []}
        result = mw.process_request(body)
        assert result["messages"] == []

    def test_get_stats(self):
        from promptopt.middleware import PromptOptMiddleware
        mw = PromptOptMiddleware()
        stats = mw.get_stats()
        assert stats["requests_processed"] == 0
        assert stats["total_tokens_saved"] == 0

    def test_reset_stats(self):
        from promptopt.middleware import PromptOptMiddleware
        mw = PromptOptMiddleware()
        mw.process_request({"messages": [{"role": "user", "content": "As an AI language model, " * 10 + "help"}]})
        mw.reset_stats()
        stats = mw.get_stats()
        assert stats["requests_processed"] == 0

    def test_process_request_no_messages(self):
        from promptopt.middleware import PromptOptMiddleware
        mw = PromptOptMiddleware()
        body = {"prompt": "short"}
        result = mw.process_request(body)
        assert isinstance(result, dict)

    def test_aggressive_middleware(self):
        from promptopt.middleware import PromptOptMiddleware
        mw = PromptOptMiddleware(aggressive=True)
        assert mw.aggressive is True

    def test_stats_accumulate(self):
        from promptopt.middleware import PromptOptMiddleware
        mw = PromptOptMiddleware()
        for _ in range(3):
            mw.process_request({"messages": [{"role": "user", "content": "Please note that as an AI, " * 5 + "code"}]})
        stats = mw.get_stats()
        assert stats["requests_processed"] == 3


BLOATED_Q = (
    "Please note that as an AI, I want to help.\n\n\n\n"
    "```python\ndef foo():\n    x = 1\n    return x\n```\n\n\n\n"
    "```python\ndef foo():\n    x = 1\n    return x\n```\n"
    "Please note that as an AI, I want to help.\n"
) * 2
CLEAN_Q = "Fix the bug on line 42."

def test_optimize_quality_score_present():
    r = optimize(BLOATED_Q, include_quality_score=True)
    assert r.quality_before >= 0
    assert r.quality_after >= 0
    assert r.grade_before in ("A", "B", "C", "D", "F")
    assert r.grade_after in ("A", "B", "C", "D", "F")


def test_optimize_quality_score_improves():
    r = optimize(BLOATED_Q, include_quality_score=True)
    # After optimization quality should be same or better
    assert r.quality_after >= r.quality_before


def test_optimize_no_quality_score():
    r = optimize(CLEAN_Q, include_quality_score=False)
    assert r.quality_before == -1
    assert r.quality_after == -1
