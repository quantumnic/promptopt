"""promptopt — local prompt optimizer and token saver."""

from .analyzer import analyze, PromptAnalysis
from .optimizer import optimize, OptimizationResult
from .challenger import challenge, Challenge
from .tokenizer import count_tokens, estimate_cost
from .middleware import PromptOptMiddleware
from .secretgate_step import PromptOptStep

__version__ = "0.1.0"
__all__ = [
    "analyze", "PromptAnalysis",
    "optimize", "OptimizationResult",
    "challenge", "Challenge",
    "count_tokens", "estimate_cost",
    "PromptOptMiddleware",
    "PromptOptStep",
]
