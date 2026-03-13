"""Token counting for various LLM models."""

from __future__ import annotations

MODEL_PRICES_PER_1M_INPUT = {
    "gpt-4o": 2.50,
    "gpt-4o-mini": 0.15,
    "gpt-4-turbo": 10.00,
    "gpt-3.5-turbo": 0.50,
    "claude-3-5-sonnet": 3.00,
    "claude-3-5-haiku": 0.80,
    "claude-3-opus": 15.00,
    "claude-3-haiku": 0.25,
    "gemini-1.5-pro": 1.25,
    "gemini-1.5-flash": 0.075,
}

OPENAI_MODELS = {"gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"}


def count_tokens(text: str, model: str = "gpt-4o") -> int:
    """Count tokens for a given model."""
    if model in OPENAI_MODELS:
        try:
            import tiktoken
            enc = tiktoken.encoding_for_model(model)
            return len(enc.encode(text))
        except Exception:
            pass
    # Fallback: ~4 chars per token (works for Claude, Gemini, unknown models)
    words = len(text.split())
    chars = len(text)
    # Blend word-count and char-count estimates
    return max(1, round((words * 1.3 + chars / 4) / 2))


def estimate_cost(tokens: int, model: str = "gpt-4o") -> dict:
    """Estimate cost in USD for input tokens."""
    price = MODEL_PRICES_PER_1M_INPUT.get(model, 2.50)
    cost = (tokens / 1_000_000) * price
    return {"tokens": tokens, "cost_usd": round(cost, 6), "model": model}


def daily_cost(tokens_per_request: int, requests_per_day: int, model: str = "gpt-4o") -> float:
    """Estimate daily cost in USD."""
    total_tokens = tokens_per_request * requests_per_day
    return estimate_cost(total_tokens, model)["cost_usd"]


def supported_models() -> list[str]:
    return list(MODEL_PRICES_PER_1M_INPUT.keys())
