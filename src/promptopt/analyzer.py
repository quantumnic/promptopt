"""Analyze a prompt for token usage, redundancy, and optimization potential."""

from __future__ import annotations
import re
from dataclasses import dataclass, field

from .tokenizer import count_tokens
from .deduplicator import find_duplicates, find_similar_sections


@dataclass
class PromptAnalysis:
    total_tokens: int
    code_blocks: int
    code_tokens: int
    duplicate_blocks: int
    duplicate_tokens_wasted: int
    similar_sections: int
    duplicate_ratio: float
    compression_potential: float  # 0.0-1.0
    issues: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    model: str = "gpt-4o"


def _count_code_tokens(text: str, model: str) -> tuple[int, int]:
    """Returns (code_block_count, code_token_count)."""
    blocks = re.findall(r"```[\w]*\n(.*?)```", text, re.DOTALL)
    total = sum(count_tokens(b, model) for b in blocks)
    return len(blocks), total


def analyze(text: str, model: str = "gpt-4o") -> PromptAnalysis:
    """Full analysis of a prompt."""
    total = count_tokens(text, model)
    code_count, code_tok = _count_code_tokens(text, model)

    dupes = find_duplicates(text, min_lines=3)
    dup_tokens = sum(d.tokens_approx for d in dupes)
    similar = find_similar_sections(text, threshold=0.85)

    dup_ratio = round(dup_tokens / max(total, 1), 2)

    issues: list[str] = []
    suggestions: list[str] = []

    if dupes:
        issues.append(f"{len(dupes)} duplicate code block(s) found")
        suggestions.append(f"Remove {len(dupes)} duplicate block(s) → save ~{dup_tokens} tokens")

    if similar:
        issues.append(f"{len(similar)} highly similar section(s) detected")
        suggestions.append("Review similar sections — possible redundancy")

    boilerplate_patterns = [
        r"please note that",
        r"as an ai",
        r"it is important to note",
        r"always respond in",
    ]
    bp_count = sum(
        len(re.findall(p, text, re.IGNORECASE)) for p in boilerplate_patterns
    )
    if bp_count > 0:
        est = bp_count * 8
        issues.append(f"{bp_count} boilerplate phrase(s) detected")
        suggestions.append(f"Remove boilerplate phrases → save ~{est} tokens")

    blank_lines = len(re.findall(r"\n{3,}", text))
    if blank_lines > 0:
        issues.append(f"{blank_lines} excessive blank line group(s)")
        suggestions.append("Normalize whitespace → save ~5-15 tokens")

    # Estimate compression potential
    potential_savings = dup_tokens + bp_count * 8 + blank_lines * 2
    compression_potential = round(min(0.9, potential_savings / max(total, 1)), 2)

    return PromptAnalysis(
        total_tokens=total,
        code_blocks=code_count,
        code_tokens=code_tok,
        duplicate_blocks=len(dupes),
        duplicate_tokens_wasted=dup_tokens,
        similar_sections=len(similar),
        duplicate_ratio=dup_ratio,
        compression_potential=compression_potential,
        issues=issues,
        suggestions=suggestions,
        model=model,
    )
