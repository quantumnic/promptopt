"""
Auto-optimizing reverse proxy.
Sits between your AI tool and the LLM API (or secretgate).
Every prompt is optimized before it's forwarded.
"""

from __future__ import annotations
import json
import os
import subprocess
import sys
import httpx
from fastapi import FastAPI, Request, Response
import uvicorn

from .optimizer import optimize
from .tokenizer import count_tokens


# LLM API endpoints to intercept
PROVIDER_UPSTREAMS = {
    "openai": "https://api.openai.com",
    "anthropic": "https://api.anthropic.com",
    "ollama": "http://localhost:11434",
}


def _optimize_body(body: dict, model: str, aggressive: bool) -> tuple[dict, int, int]:
    """Optimize messages or prompt in a request body. Returns (body, orig_tokens, new_tokens)."""
    orig_tokens = 0
    new_tokens = 0

    # OpenAI format: messages[].content
    if "messages" in body:
        new_messages = []
        for msg in body["messages"]:
            content = msg.get("content", "")
            if isinstance(content, str) and len(content) > 50:
                orig = count_tokens(content, model)
                orig_tokens += orig
                result = optimize(content, model=model, aggressive=aggressive)
                new_tokens += result.optimized_tokens
                msg = {**msg, "content": result.optimized_text}
            new_messages.append(msg)
        body = {**body, "messages": new_messages}

    # Anthropic format: messages or prompt
    elif "prompt" in body and isinstance(body["prompt"], str):
        orig_tokens = count_tokens(body["prompt"], model)
        result = optimize(body["prompt"], model=model, aggressive=aggressive)
        new_tokens = result.optimized_tokens
        body = {**body, "prompt": result.optimized_text}

    return body, orig_tokens, new_tokens


def create_proxy_app(
    upstream: str,
    model: str = "gpt-4o",
    aggressive: bool = False,
    verbose: bool = True,
) -> FastAPI:
    """Create a FastAPI reverse proxy that auto-optimizes prompts."""
    app = FastAPI(title="promptopt proxy")
    client = httpx.AsyncClient(base_url=upstream, timeout=120)

    @app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    async def proxy(request: Request, path: str):
        body_bytes = await request.body()
        headers = dict(request.headers)
        headers.pop("host", None)
        headers.pop("content-length", None)

        # Try to optimize JSON body
        if body_bytes and headers.get("content-type", "").startswith("application/json"):
            try:
                body_dict = json.loads(body_bytes)
                req_model = body_dict.get("model", model)
                optimized_dict, orig_tok, new_tok = _optimize_body(body_dict, req_model, aggressive)
                saved = orig_tok - new_tok
                if saved > 0 and verbose:
                    print(
                        f"[promptopt] ✓ {orig_tok}→{new_tok} tokens (−{saved}) "
                        f"on /{path}",
                        flush=True,
                    )
                body_bytes = json.dumps(optimized_dict).encode()
                headers["content-length"] = str(len(body_bytes))
            except (json.JSONDecodeError, Exception):
                pass  # Pass through unmodified if we can't parse

        # Forward to upstream
        resp = await client.request(
            method=request.method,
            url=f"/{path}",
            headers=headers,
            content=body_bytes,
            params=dict(request.query_params),
        )
        return Response(
            content=resp.content,
            status_code=resp.status_code,
            headers=dict(resp.headers),
        )

    return app


def serve(
    upstream: str = "https://api.openai.com",
    port: int = 8766,
    host: str = "127.0.0.1",
    model: str = "gpt-4o",
    aggressive: bool = False,
    verbose: bool = True,
) -> None:
    """Start the auto-optimizing proxy server."""
    app = create_proxy_app(upstream=upstream, model=model, aggressive=aggressive, verbose=verbose)
    print(f"[promptopt] 🚀 Proxy listening on http://{host}:{port}")
    print(f"[promptopt]    Upstream: {upstream}")
    print(f"[promptopt]    Model hint: {model}  Aggressive: {aggressive}")
    uvicorn.run(app, host=host, port=port, log_level="warning")


def wrap_command(
    cmd: list[str],
    upstream: str = "https://api.openai.com",
    port: int = 8766,
    model: str = "gpt-4o",
    aggressive: bool = False,
) -> None:
    """
    Run a command with HTTPS_PROXY / OPENAI_BASE_URL pointing to the local proxy.
    Like: promptopt wrap -- claude
          promptopt wrap -- secretgate wrap -- cursor
    """
    import threading

    app = create_proxy_app(upstream=upstream, model=model, aggressive=aggressive, verbose=True)

    def run_server():
        uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")

    t = threading.Thread(target=run_server, daemon=True)
    t.start()

    # Give server a moment to start
    import time
    time.sleep(0.8)

    env = os.environ.copy()
    proxy_url = f"http://127.0.0.1:{port}"
    env["OPENAI_BASE_URL"] = proxy_url
    env["ANTHROPIC_BASE_URL"] = proxy_url
    env["HTTPS_PROXY"] = proxy_url
    env["HTTP_PROXY"] = proxy_url

    print(f"[promptopt] ⚡ Wrapping '{' '.join(cmd)}' — all LLM traffic auto-optimized")
    result = subprocess.run(cmd, env=env)
    sys.exit(result.returncode)
