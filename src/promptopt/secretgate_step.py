"""
SecretGate pipeline step for promptopt.

Add to secretgate config (~/.secretgate/config.yaml):

  steps:
    - name: promptopt
      module: promptopt.secretgate_step
      config:
        model: gpt-4o
        aggressive: false
        verbose: true

Or register programmatically:
  from promptopt.secretgate_step import PromptOptStep
"""

from __future__ import annotations
from .optimizer import optimize
from .tokenizer import count_tokens


class PromptOptStep:
    """
    SecretGate-compatible pipeline step.
    Optimizes prompts before they reach the LLM API.
    """

    name = "promptopt"

    def __init__(
        self,
        model: str = "gpt-4o",
        aggressive: bool = False,
        verbose: bool = True,
        min_tokens: int = 50,
    ):
        self.model = model
        self.aggressive = aggressive
        self.verbose = verbose
        self.min_tokens = min_tokens
        self._total_saved = 0
        self._requests = 0

    def process(self, request_body: dict) -> dict:
        """Process a request body. Called by the secretgate pipeline."""
        self._requests += 1

        # OpenAI messages format
        if "messages" in request_body:
            new_messages = []
            for msg in request_body["messages"]:
                content = msg.get("content", "")
                if isinstance(content, str) and count_tokens(content, self.model) >= self.min_tokens:
                    result = optimize(
                        content,
                        model=self.model,
                        aggressive=self.aggressive,
                    )
                    if result.tokens_saved > 0:
                        self._total_saved += result.tokens_saved
                        if self.verbose:
                            print(
                                f"[promptopt] {result.original_tokens}→{result.optimized_tokens} "
                                f"tokens (−{result.tokens_saved})"
                            )
                        msg = {**msg, "content": result.optimized_text}
                new_messages.append(msg)
            request_body = {**request_body, "messages": new_messages}

        # Anthropic prompt format
        elif "prompt" in request_body and isinstance(request_body["prompt"], str):
            if count_tokens(request_body["prompt"], self.model) >= self.min_tokens:
                result = optimize(
                    request_body["prompt"],
                    model=self.model,
                    aggressive=self.aggressive,
                )
                if result.tokens_saved > 0:
                    self._total_saved += result.tokens_saved
                    request_body = {**request_body, "prompt": result.optimized_text}

        return request_body

    @property
    def stats(self) -> dict:
        return {
            "requests": self._requests,
            "total_tokens_saved": self._total_saved,
        }

    def __repr__(self) -> str:
        return f"PromptOptStep(model={self.model!r}, aggressive={self.aggressive})"


# SecretGate plugin interface
def create_step(config: dict | None = None) -> PromptOptStep:
    """Factory function called by secretgate when loading the step."""
    cfg = config or {}
    return PromptOptStep(
        model=cfg.get("model", "gpt-4o"),
        aggressive=cfg.get("aggressive", False),
        verbose=cfg.get("verbose", True),
        min_tokens=cfg.get("min_tokens", 50),
    )
