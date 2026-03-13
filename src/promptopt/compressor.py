"""Compress prompts by removing comments, whitespace, boilerplate."""

from __future__ import annotations
import re


BOILERPLATE_PATTERNS = [
    r"(please note that[^\n]*\n?)",
    r"(as an ai(?: language model)?[^\n]*\n?)",
    r"(i (must|need to) (remind|note|mention) you[^\n]*\n?)",
    r"(it('s| is) important to note[^\n]*\n?)",
    r"(always respond in[^\n]*\n?){2,}",  # Repeated only
    r"(remember that[^\n]*\n?){2,}",
]


def compress_whitespace(text: str) -> tuple[str, int]:
    """Remove trailing whitespace and collapse multiple blank lines."""
    original_len = len(text.split())
    # Trailing spaces per line
    text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)
    # 3+ blank lines → 1 blank line
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Strip leading/trailing
    text = text.strip()
    saved = max(0, original_len - len(text.split()))
    return text, saved


def remove_inline_comments(text: str, language: str = "auto") -> tuple[str, int]:
    """Remove // and # inline comments from code blocks."""
    original_words = len(text.split())

    def strip_comments_from_block(code: str, lang: str) -> str:
        if lang in ("python", "ruby", "shell", "bash", "auto"):
            code = re.sub(r"(?m)^(\s*)#(?!!).*$", r"\1", code)  # Keep shebangs
            code = re.sub(r"(?m)\s+#[^'\"\n]*$", "", code)
        if lang in ("javascript", "typescript", "java", "cpp", "c", "go", "rust", "auto"):
            code = re.sub(r"//[^\n]*", "", code)
            code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)
        return code

    def process_code_block(m: re.Match) -> str:
        lang_hint = m.group(2).lower().strip() if m.group(2) else language
        code = m.group(3)
        return f"```{m.group(2)}\n{strip_comments_from_block(code, lang_hint)}```"

    result = re.sub(r"(```+)(\w*)\n(.*?)\1", process_code_block, text, flags=re.DOTALL)
    saved = max(0, original_words - len(result.split()))
    return result, saved


def remove_block_comments(text: str) -> tuple[str, int]:
    """Remove block comments (docstrings, /* ... */) from code blocks."""
    original_words = len(text.split())

    def strip_block_comments(m: re.Match) -> str:
        code = m.group(3)
        # Python docstrings
        code = re.sub(r'""".*?"""', '""""""', code, flags=re.DOTALL)
        code = re.sub(r"'''.*?'''", "''''''", code, flags=re.DOTALL)
        # C-style
        code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)
        return f"```{m.group(2)}\n{code}```"

    result = re.sub(r"(```+)(\w*)\n(.*?)\1", strip_block_comments, text, flags=re.DOTALL)
    saved = max(0, original_words - len(result.split()))
    return result, saved


def remove_boilerplate(text: str) -> tuple[str, int]:
    """Remove common LLM prompt boilerplate phrases."""
    original_words = len(text.split())
    result = text
    for pattern in BOILERPLATE_PATTERNS:
        result = re.sub(pattern, "", result, flags=re.IGNORECASE | re.DOTALL)
    result = re.sub(r"\n{3,}", "\n\n", result).strip()
    saved = max(0, original_words - len(result.split()))
    return result, saved


def compress_code_blocks(text: str, aggressive: bool = False) -> tuple[str, int]:
    """Apply all code compressions. aggressive=True also removes comments."""
    total_saved = 0
    text, s = compress_whitespace(text)
    total_saved += s
    text, s = remove_boilerplate(text)
    total_saved += s
    if aggressive:
        text, s = remove_inline_comments(text)
        total_saved += s
        text, s = remove_block_comments(text)
        total_saved += s
    return text, total_saved
