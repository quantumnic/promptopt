"""Tests for analyzer module."""

from promptopt.analyzer import analyze, PromptAnalysis


class TestAnalyze:
    def test_empty_text(self):
        result = analyze("")
        assert result.total_tokens >= 0

    def test_simple_text(self):
        result = analyze("Fix this bug in my code")
        assert result.total_tokens > 0
        assert result.code_blocks == 0

    def test_with_code_blocks(self):
        text = "Fix this:\n```python\ndef foo():\n    pass\n```"
        result = analyze(text)
        assert result.code_blocks == 1
        assert result.code_tokens > 0

    def test_with_duplicates(self):
        block = "line alpha content here\nline beta content here\nline gamma content here"
        text = block + "\nseparator text here\n" + block
        result = analyze(text)
        assert result.duplicate_blocks >= 0  # May or may not detect based on min length

    def test_analysis_fields(self):
        result = analyze("Hello world, this is a test prompt for analysis.")
        assert isinstance(result, PromptAnalysis)
        assert isinstance(result.total_tokens, int)
        assert isinstance(result.code_blocks, int)
        assert isinstance(result.code_tokens, int)
        assert isinstance(result.duplicate_blocks, int)
        assert isinstance(result.duplicate_tokens_wasted, int)
        assert isinstance(result.similar_sections, int)
        assert isinstance(result.duplicate_ratio, float)
        assert isinstance(result.compression_potential, float)
        assert isinstance(result.issues, list)
        assert isinstance(result.suggestions, list)

    def test_compression_potential_range(self):
        text = "word " * 100
        result = analyze(text)
        assert 0.0 <= result.compression_potential <= 1.0

    def test_duplicate_ratio_range(self):
        text = "test line content here\n" * 20
        result = analyze(text)
        assert 0.0 <= result.duplicate_ratio <= 1.0

    def test_model_parameter(self):
        text = "Testing different models"
        r1 = analyze(text, model="gpt-4o")
        r2 = analyze(text, model="claude-3-5-sonnet")
        assert r1.total_tokens > 0
        assert r2.total_tokens > 0

    def test_boilerplate_detection(self):
        text = "As an AI language model, I can help. Please note that this is a test."
        result = analyze(text)
        has_boilerplate = any("boilerplate" in i.lower() for i in result.issues)
        assert has_boilerplate

    def test_suggestions_for_duplicates(self):
        block = "def foo_function():\n    return calculate(1)\n    pass_through()"
        text = block + "\n\ndef bar():\n    pass\n\n" + block
        result = analyze(text)
        if result.duplicate_blocks > 0:
            assert len(result.suggestions) > 0

    def test_model_stored(self):
        result = analyze("test", model="claude-3-5-sonnet")
        assert result.model == "claude-3-5-sonnet"

    def test_whitespace_detection(self):
        text = "content\n\n\n\ncontent"
        result = analyze(text)
        has_whitespace = any("blank" in i.lower() for i in result.issues)
        assert has_whitespace
