# ⚡ promptopt

[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/redbasecap)

**Local prompt optimizer and token saver for LLM requests.**

Works standalone as a CLI tool — or as a [secretgate](https://github.com/secretgate/secretgate) middleware to automatically optimize every prompt before it reaches an LLM API.

> Cut your LLM costs by 10–40% without changing your workflow.

---

## Features

- **Token Counter** — precise counts for GPT-4o, Claude, Gemini and more (uses `tiktoken` for OpenAI, approximation for others)
- **Deduplicator** — finds identical or near-identical code blocks repeated in the same prompt
- **Compressor** — removes boilerplate phrases, excessive whitespace, and (optionally) code comments
- **Challenge Mode** — scores your prompt 0–100 and tells you exactly what's wasting tokens
- **SecretGate Middleware** — drop-in middleware that auto-optimizes every LLM request
- **Cost Estimator** — shows USD cost before/after, and daily savings at N requests/day

---

## Installation

```bash
pip install git+https://github.com/quantumnic/promptopt.git
```

> Note: `pip install promptopt` on PyPI is an unrelated project.

Or from source:

```bash
git clone https://github.com/quantumnic/promptopt
cd promptopt
pip install -e .
```

---

## CLI Usage

### Count tokens
```bash
echo "your prompt here" | promptopt count
cat prompt.txt | promptopt count --model claude-3-5-sonnet
```

### Analyze
```bash
cat prompt.txt | promptopt analyze
# ┌─ Prompt Analysis ─────────────────────────────────────┐
# │ Tokens:           2,847  (gpt-4o)                     │
# │ Code blocks:      4                                    │
# │ Duplicate blocks: 2  (~540 tokens wasted)             │
# │ Compression potential: ~21%                           │
# └───────────────────────────────────────────────────────┘
```

### Challenge
```bash
cat prompt.txt | promptopt challenge
# ┌─ Prompt Challenge Report ─────────────────────────────┐
# │ Score: 62/100  Grade: C                               │
# │ "Deutliches Optimierungspotential vorhanden"          │
# └───────────────────────────────────────────────────────┘
# 🔴 HIGH: Duplicate code block (-340 tokens)
# 🟡 MEDIUM: 3 boilerplate phrases (-24 tokens)
```

Fail CI if score is below threshold:
```bash
cat prompt.txt | promptopt challenge --fail-below 70
```

### Optimize
```bash
# Optimize and print to stdout
cat prompt.txt | promptopt optimize

# Save to file
cat prompt.txt | promptopt optimize --output optimized.txt

# Aggressive mode (also removes code comments)
cat prompt.txt | promptopt optimize --aggressive

# Dry run — show stats only, don't print optimized prompt
cat prompt.txt | promptopt optimize --dry-run
```

Example output:
```
  ✓  Removed duplicate blocks (−540 tokens)
  ✓  Compressed whitespace/boilerplate (−57 tokens)

  Before: 2,847 tokens  →  After: 2,250 tokens  (−597 tokens, −21.0%)
  Cost saved: $0.0015/request ≈ $0.45/day at 300 calls
```

---

## Python API

```python
from promptopt import analyze, optimize, challenge, count_tokens

# Count tokens
n = count_tokens("your prompt", model="gpt-4o")

# Full analysis
analysis = analyze("your prompt", model="gpt-4o")
print(analysis.total_tokens, analysis.compression_potential)

# Optimize
result = optimize("your prompt", aggressive=False)
print(result.optimized_text)
print(f"Saved {result.tokens_saved} tokens ({result.savings_percent}%)")

# Challenge
c = challenge("your prompt")
print(f"Score: {c.score}/100  Grade: {c.grade}")
for issue in c.issues:
    print(f"[{issue.severity}] {issue.description}")
```

---

## SecretGate Middleware

Drop-in middleware for [secretgate](https://github.com/secretgate/secretgate):

```python
from promptopt import PromptOptMiddleware

middleware = PromptOptMiddleware(
    model="gpt-4o",
    aggressive=False,
    log_savings=True,
)

# Intercept and optimize an OpenAI API request
optimized_body = middleware.process_request(request_body)

# Check session stats
print(middleware.get_stats())
# {
#   "requests_processed": 142,
#   "total_tokens_saved": 18430,
#   "total_cost_saved_usd": 0.046,
#   "optimizations_applied": 89
# }
```

Works with both **OpenAI format** (`messages[].content`) and **Anthropic format** (`prompt` field).

---

## Supported Models & Pricing

| Model | Price (input/1M tokens) |
|---|---|
| gpt-4o | $2.50 |
| gpt-4o-mini | $0.15 |
| claude-3-5-sonnet | $3.00 |
| claude-3-5-haiku | $0.80 |
| claude-3-opus | $15.00 |
| claude-3-haiku | $0.25 |
| gemini-1.5-pro | $1.25 |
| gemini-1.5-flash | $0.075 |

---

## Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
# 123 passed
```

---

## License

MIT
