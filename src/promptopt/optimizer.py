"""Core prompt optimization pipeline."""

from __future__ import annotations
from dataclasses import dataclass, field

from .tokenizer import count_tokens, estimate_cost
from .deduplicator import deduplicate
from .compressor import compress_code_blocks


@dataclass
class OptimizationResult:
    original_text: str
    optimized_text: str
    original_tokens: int
    optimized_tokens: int
    tokens_saved: int
    savings_percent: float
    cost_saved_usd: float
    steps_applied: list[str] = field(default_factory=list)


def optimize(
    text: str,
    model: str = "gpt-4o",
    remove_duplicates: bool = True,
    aggressive: bool = False,
    remove_boilerplate: bool = True,
    max_savings_percent: float = 60.0,
) -> OptimizationResult:
    """Run full optimization pipeline."""
    original_tokens = count_tokens(text, model)
    result = text
    steps: list[str] = []
    total_saved = 0

    if remove_duplicates:
        deduped, saved = deduplicate(result, min_lines=3)
        if saved > 0:
            result = deduped
            total_saved += saved
            steps.append(f"Removed duplicate blocks (−{saved} tokens)")

    result, saved = compress_code_blocks(result, aggressive=aggressive)
    if saved > 0:
        total_saved += saved
        steps.append(f"Compressed whitespace/boilerplate (−{saved} tokens)")

    # Safety: don't over-optimize
    optimized_tokens = count_tokens(result, model)
    actual_savings = original_tokens - optimized_tokens
    actual_pct = (actual_savings / max(original_tokens, 1)) * 100

    if actual_pct > max_savings_percent:
        # Revert to original — something went wrong
        result = text
        optimized_tokens = original_tokens
        actual_savings = 0
        steps = [f"⚠ Safety limit ({max_savings_percent}%) would be exceeded — no changes applied"]

    cost_orig = estimate_cost(original_tokens, model)["cost_usd"]
    cost_opt = estimate_cost(optimized_tokens, model)["cost_usd"]

    return OptimizationResult(
        original_text=text,
        optimized_text=result,
        original_tokens=original_tokens,
        optimized_tokens=optimized_tokens,
        tokens_saved=max(0, actual_savings),
        savings_percent=round(max(0, actual_pct), 1),
        cost_saved_usd=round(cost_orig - cost_opt, 6),
        steps_applied=steps,
    )
