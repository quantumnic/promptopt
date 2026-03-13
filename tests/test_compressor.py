"""Tests for compressor module."""

from promptopt.compressor import (
    compress_code_blocks,
    compress_whitespace,
    remove_boilerplate,
    remove_inline_comments,
    remove_block_comments,
)


class TestCompressWhitespace:
    def test_multiple_blank_lines(self):
        text = "line1\n\n\n\n\nline2"
        result, saved = compress_whitespace(text)
        assert "\n\n\n" not in result
        assert "line1" in result
        assert "line2" in result

    def test_trailing_whitespace(self):
        text = "hello   \nworld   "
        result, saved = compress_whitespace(text)
        assert not any(line.endswith("   ") for line in result.split("\n"))

    def test_trailing_blank_lines(self):
        text = "content\n\n\n\n"
        result, saved = compress_whitespace(text)
        assert not result.endswith("\n\n")

    def test_no_change_for_clean_text(self):
        text = "clean\ntext\nhere"
        result, saved = compress_whitespace(text)
        assert result == text

    def test_strips_leading_trailing(self):
        text = "\n\n  content  \n\n"
        result, saved = compress_whitespace(text)
        assert result == "content"


class TestRemoveInlineComments:
    def test_python_comments(self):
        text = '```python\n# This is a comment\ndef foo():\n    return True\n```'
        result, saved = remove_inline_comments(text)
        assert "This is a comment" not in result
        assert "return True" in result

    def test_js_comments(self):
        text = '```javascript\n// comment here\nconst x = 1;\n```'
        result, saved = remove_inline_comments(text)
        assert "comment here" not in result
        assert "const x = 1" in result

    def test_preserves_code_logic(self):
        text = '```python\ndef add(a, b):\n    return a + b\n```'
        result, _ = remove_inline_comments(text)
        assert "def add(a, b):" in result
        assert "return a + b" in result

    def test_no_code_blocks(self):
        text = "Just plain text with no code"
        result, saved = remove_inline_comments(text)
        assert saved == 0


class TestRemoveBlockComments:
    def test_c_style_block_comment(self):
        text = "```java\n/* This is\na block comment */\npublic void main() {}\n```"
        result, _ = remove_block_comments(text)
        assert "public void main" in result

    def test_python_docstring(self):
        text = '```python\n"""This is a docstring"""\ndef foo():\n    pass\n```'
        result, _ = remove_block_comments(text)
        assert "def foo" in result


class TestRemoveBoilerplate:
    def test_removes_ai_mention(self):
        text = "As an AI language model, I can help you with coding."
        result, saved = remove_boilerplate(text)
        assert "As an AI" not in result
        assert saved > 0

    def test_removes_please_note(self):
        text = "Please note that this is important. The code works."
        result, saved = remove_boilerplate(text)
        assert "Please note that" not in result

    def test_keeps_meaningful_content(self):
        text = "def fibonacci(n):\n    if n <= 1: return n\n    return fibonacci(n-1) + fibonacci(n-2)"
        result, saved = remove_boilerplate(text)
        assert "fibonacci" in result
        assert saved == 0

    def test_empty_text(self):
        result, saved = remove_boilerplate("")
        assert saved == 0

    def test_important_to_note(self):
        text = "It is important to note that this works fine."
        result, saved = remove_boilerplate(text)
        assert "important to note" not in result


class TestCompressCodeBlocks:
    def test_non_aggressive(self):
        text = '```python\n# comment\ndef foo():\n    return True\n```'
        result, saved = compress_code_blocks(text, aggressive=False)
        # Non-aggressive still does whitespace + boilerplate
        assert isinstance(result, str)

    def test_aggressive_removes_comments(self):
        text = '```python\n# This is a comment\ndef foo():\n    # Another comment\n    return True\n```'
        result, saved = compress_code_blocks(text, aggressive=True)
        assert "return True" in result

    def test_empty_text(self):
        result, saved = compress_code_blocks("")
        assert result == ""

    def test_returns_tuple(self):
        result = compress_code_blocks("test text")
        assert isinstance(result, tuple)
        assert len(result) == 2
