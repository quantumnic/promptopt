"""Tests for tokenizer module."""

from promptopt.tokenizer import count_tokens, estimate_cost, MODEL_PRICES_PER_1M_INPUT, daily_cost, supported_models


class TestCountTokens:
    def test_empty_string(self):
        assert count_tokens("") >= 0

    def test_hello_world_gpt4o(self):
        tokens = count_tokens("Hello world", "gpt-4o")
        assert 1 <= tokens <= 4

    def test_hello_world_gpt35(self):
        tokens = count_tokens("Hello world", "gpt-3.5-turbo")
        assert 1 <= tokens <= 4

    def test_longer_text_gpt4o(self):
        text = "The quick brown fox jumps over the lazy dog."
        tokens = count_tokens(text, "gpt-4o")
        assert 5 <= tokens <= 15

    def test_claude_approximation(self):
        text = "Hello world, this is a test"
        tokens = count_tokens(text, "claude-3-5-sonnet")
        assert tokens > 0

    def test_gemini_approximation(self):
        text = "Testing gemini token counting"
        tokens = count_tokens(text, "gemini-1.5-pro")
        assert tokens > 0

    def test_code_tokens(self):
        code = "def hello():\n    print('hello world')\n    return True"
        tokens = count_tokens(code, "gpt-4o")
        assert tokens > 5

    def test_large_text(self):
        text = "word " * 1000
        tokens = count_tokens(text, "gpt-4o")
        assert tokens > 100

    def test_single_char(self):
        assert count_tokens("a", "gpt-4o") >= 1

    def test_unicode(self):
        tokens = count_tokens("こんにちは世界", "gpt-4o")
        assert tokens > 0

    def test_newlines(self):
        tokens = count_tokens("line1\nline2\nline3", "gpt-4o")
        assert tokens > 0

    def test_unknown_model_uses_approx(self):
        tokens = count_tokens("Hello world", "unknown-model-xyz")
        assert tokens > 0


class TestEstimateCost:
    def test_zero_tokens(self):
        result = estimate_cost(0, "gpt-4o")
        assert result["cost_usd"] == 0.0
        assert result["tokens"] == 0

    def test_gpt4o_cost(self):
        result = estimate_cost(1_000_000, "gpt-4o")
        assert result["cost_usd"] == 2.50

    def test_gpt4o_mini_cost(self):
        result = estimate_cost(1_000_000, "gpt-4o-mini")
        assert result["cost_usd"] == 0.15

    def test_claude_cost(self):
        result = estimate_cost(1_000_000, "claude-3-5-sonnet")
        assert result["cost_usd"] == 3.00

    def test_small_token_count(self):
        result = estimate_cost(100, "gpt-4o")
        assert result["cost_usd"] > 0
        assert result["cost_usd"] < 0.01

    def test_unknown_model_uses_default(self):
        result = estimate_cost(1_000_000, "unknown-model")
        assert result["cost_usd"] == 2.50

    def test_result_structure(self):
        result = estimate_cost(500, "gpt-4o")
        assert "tokens" in result
        assert "cost_usd" in result
        assert "model" in result
        assert result["model"] == "gpt-4o"
        assert result["tokens"] == 500

    def test_all_models_have_pricing(self):
        for model in MODEL_PRICES_PER_1M_INPUT:
            result = estimate_cost(1000, model)
            assert result["cost_usd"] >= 0


class TestDailyCost:
    def test_basic(self):
        cost = daily_cost(1000, 100, "gpt-4o")
        assert cost > 0

    def test_zero_requests(self):
        assert daily_cost(1000, 0, "gpt-4o") == 0.0


class TestSupportedModels:
    def test_returns_list(self):
        models = supported_models()
        assert isinstance(models, list)
        assert "gpt-4o" in models
        assert len(models) >= 5
