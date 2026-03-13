"""SecretGate-compatible middleware for prompt optimization."""

from __future__ import annotations
from dataclasses import dataclass
from .optimizer import optimize, OptimizationResult


@dataclass
class SessionStats:
    requests_processed: int = 0
    total_tokens_saved: int = 0
    total_cost_saved_usd: float = 0.0
    optimizations_applied: int = 0


class PromptOptMiddleware:
    """
    Intercepts LLM API request bodies and optimizes prompts before forwarding.
    Compatible with OpenAI and Anthropic message formats.
    """

    def __init__(
        self,
        model: str = "gpt-4o",
        aggressive: bool = False,
        challenge_threshold: int = 0,
        log_savings: bool = True,
    ):
        self.model = model
        self.aggressive = aggressive
        self.challenge_threshold = challenge_threshold
        self.log_savings = log_savings
        self.stats = SessionStats()

    def _optimize_text(self, text: str) -> tuple[str, OptimizationResult]:
        result = optimize(text, model=self.model, aggressive=self.aggressive)
        return result.optimized_text, result

    def process_request(self, body: dict) -> dict:
        """Process an OpenAI/Anthropic API request body. Returns modified body."""
        self.stats.requests_processed += 1

        # OpenAI format: messages[].content
        if "messages" in body:
            new_messages = []
            for msg in body["messages"]:
                if isinstance(msg.get("content"), str) and len(msg["content"]) > 50:
                    optimized, result = self._optimize_text(msg["content"])
                    if result.tokens_saved > 0:
                        msg = {**msg, "content": optimized}
                        self.stats.total_tokens_saved += result.tokens_saved
                        self.stats.total_cost_saved_usd += result.cost_saved_usd
                        self.stats.optimizations_applied += 1
                        if self.log_savings:
                            print(
                                f"[promptopt] Optimized message: "
                                f"{result.original_tokens}→{result.optimized_tokens} tokens "
                                f"(−{result.tokens_saved}, −${result.cost_saved_usd:.4f})"
                            )
                new_messages.append(msg)
            body = {**body, "messages": new_messages}

        # Anthropic format: prompt string
        elif "prompt" in body and isinstance(body["prompt"], str):
            optimized, result = self._optimize_text(body["prompt"])
            if result.tokens_saved > 0:
                body = {**body, "prompt": optimized}
                self.stats.total_tokens_saved += result.tokens_saved
                self.stats.total_cost_saved_usd += result.cost_saved_usd
                self.stats.optimizations_applied += 1

        return body

    def get_stats(self) -> dict:
        return {
            "requests_processed": self.stats.requests_processed,
            "total_tokens_saved": self.stats.total_tokens_saved,
            "total_cost_saved_usd": round(self.stats.total_cost_saved_usd, 4),
            "optimizations_applied": self.stats.optimizations_applied,
        }

    def reset_stats(self) -> None:
        self.stats = SessionStats()
