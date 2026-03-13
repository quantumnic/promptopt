"""Challenge mode: critically rate a prompt's efficiency."""

from __future__ import annotations
from dataclasses import dataclass, field

from .analyzer import analyze
from .tokenizer import estimate_cost


@dataclass
class ChallengeIssue:
    severity: str       # "high", "medium", "low"
    category: str       # "duplicate", "verbose", "boilerplate", "structure"
    description: str
    tokens_wasted: int
    fix: str


@dataclass
class Challenge:
    score: int              # 0-100
    grade: str              # A-F
    verdict: str
    issues: list[ChallengeIssue] = field(default_factory=list)
    quick_wins: list[str] = field(default_factory=list)
    total_tokens: int = 0
    potential_tokens: int = 0
    cost_now: float = 0.0
    cost_optimized: float = 0.0


def _grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 60:
        return "C"
    if score >= 45:
        return "D"
    return "F"


def _verdict(score: int) -> str:
    if score >= 90:
        return "Sehr effizient — kaum Optimierungspotential"
    if score >= 75:
        return "Gut — kleine Verbesserungen möglich"
    if score >= 60:
        return "OK — deutliches Optimierungspotential vorhanden"
    if score >= 45:
        return "Verbesserungswürdig — viele unnötige Tokens"
    return "Token-Verschwendung! Dringend optimieren"


def challenge(text: str, model: str = "gpt-4o") -> Challenge:
    """Critically analyze and score a prompt."""
    a = analyze(text, model)
    issues: list[ChallengeIssue] = []
    deductions = 0

    # Duplicate blocks
    if a.duplicate_blocks > 0:
        sev = "high" if a.duplicate_tokens_wasted > 100 else "medium"
        issues.append(ChallengeIssue(
            severity=sev,
            category="duplicate",
            description=f"{a.duplicate_blocks} duplicate block(s) — {a.duplicate_tokens_wasted} tokens wasted",
            tokens_wasted=a.duplicate_tokens_wasted,
            fix="Run: promptopt optimize --file <prompt>"
        ))
        deductions += 25 if sev == "high" else 12

    # Similar sections
    if a.similar_sections > 0:
        issues.append(ChallengeIssue(
            severity="medium",
            category="duplicate",
            description=f"{a.similar_sections} highly similar section(s) detected",
            tokens_wasted=a.similar_sections * 30,
            fix="Review and merge similar sections"
        ))
        deductions += 8

    # Boilerplate
    import re
    bp = sum(len(re.findall(p, text, re.IGNORECASE)) for p in [
        r"please note that", r"as an ai", r"it is important to note", r"always respond in"
    ])
    if bp > 0:
        issues.append(ChallengeIssue(
            severity="medium",
            category="boilerplate",
            description=f"{bp} boilerplate phrase(s) — unnecessary filler",
            tokens_wasted=bp * 8,
            fix="Remove boilerplate: promptopt optimize --file <prompt>"
        ))
        deductions += 10

    # Very long prompt without code
    if a.total_tokens > 2000 and a.code_blocks == 0:
        issues.append(ChallengeIssue(
            severity="low",
            category="verbose",
            description=f"Large prose prompt ({a.total_tokens} tokens) — consider summarizing",
            tokens_wasted=0,
            fix="Trim prompt to essential context only"
        ))
        deductions += 5

    # Whitespace
    blank = len(re.findall(r"\n{3,}", text))
    if blank > 2:
        issues.append(ChallengeIssue(
            severity="low",
            category="structure",
            description=f"{blank} excessive blank line groups",
            tokens_wasted=blank * 2,
            fix="promptopt optimize normalizes whitespace automatically"
        ))
        deductions += 3

    score = max(0, min(100, 100 - deductions))
    potential_saved = sum(i.tokens_wasted for i in issues)
    potential_tokens = max(0, a.total_tokens - potential_saved)

    quick_wins = [i.fix for i in sorted(issues, key=lambda x: x.tokens_wasted, reverse=True)[:3]]

    return Challenge(
        score=score,
        grade=_grade(score),
        verdict=_verdict(score),
        issues=issues,
        quick_wins=list(dict.fromkeys(quick_wins)),  # deduplicate
        total_tokens=a.total_tokens,
        potential_tokens=potential_tokens,
        cost_now=estimate_cost(a.total_tokens, model)["cost_usd"],
        cost_optimized=estimate_cost(potential_tokens, model)["cost_usd"],
    )
