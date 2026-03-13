"""promptopt CLI entry point."""

from __future__ import annotations
import sys
import click
from rich.console import Console
from .report import GRADE_COLORS

console = Console()


@click.group()
@click.version_option("0.1.0", prog_name="promptopt")
def main():
    """⚡ promptopt — local prompt optimizer and token saver."""


@main.command()
@click.option("--file", "-f", type=click.Path(exists=True), help="Read prompt from file")
@click.option("--model", "-m", default="gpt-4o", show_default=True, help="Target model for token counting")
def analyze(file, model):
    """Analyze a prompt for token usage and optimization potential."""
    from .analyzer import analyze as do_analyze
    from .challenger import challenge as do_challenge
    from .report import print_analysis
    text = open(file).read() if file else sys.stdin.read()
    if not text.strip():
        console.print("[red]Error: empty input[/red]")
        raise SystemExit(1)
    result = do_analyze(text, model=model)
    print_analysis(result)
    # Always show quality score in analyze
    c = do_challenge(text, model=model)
    gc = GRADE_COLORS.get(c.grade, "white")
    console.print(f"\n  [bold]Quality Score:[/bold] [{gc}]{c.grade} {c.score}/100[/{gc}] — {c.verdict}")


@main.command()
@click.option("--file", "-f", type=click.Path(exists=True), help="Read prompt from file")
@click.option("--model", "-m", default="gpt-4o", show_default=True)
@click.option("--aggressive", "-a", is_flag=True, help="Also remove code comments")
@click.option("--output", "-o", type=click.Path(), help="Write optimized prompt to file (default: stdout)")
@click.option("--dry-run", is_flag=True, help="Show stats only, don't print optimized prompt")
def optimize(file, model, aggressive, output, dry_run):
    """Optimize a prompt to reduce token count."""
    from .optimizer import optimize as do_optimize
    from .report import print_optimization
    text = open(file).read() if file else sys.stdin.read()
    if not text.strip():
        console.print("[red]Error: empty input[/red]")
        raise SystemExit(1)
    result = do_optimize(text, model=model, aggressive=aggressive)
    print_optimization(result)
    if not dry_run:
        if output:
            open(output, "w").write(result.optimized_text)
            console.print(f"\n[green]Saved to {output}[/green]")
        else:
            print(result.optimized_text)


@main.command()
@click.option("--file", "-f", type=click.Path(exists=True), help="Read prompt from file")
@click.option("--model", "-m", default="gpt-4o", show_default=True)
@click.option("--fail-below", type=int, default=0, help="Exit with code 1 if score < N (useful in CI)")
def challenge(file, model, fail_below):
    """Challenge a prompt: score its efficiency and find issues."""
    from .challenger import challenge as do_challenge
    from .report import print_challenge
    text = open(file).read() if file else sys.stdin.read()
    if not text.strip():
        console.print("[red]Error: empty input[/red]")
        raise SystemExit(1)
    result = do_challenge(text, model=model)
    print_challenge(result)
    if fail_below and result.score < fail_below:
        raise SystemExit(1)


@main.command()
@click.option("--file", "-f", type=click.Path(exists=True), help="Read prompt from file")
@click.option("--model", "-m", default="gpt-4o", show_default=True)
def count(file, model):
    """Count tokens in a prompt."""
    from .tokenizer import count_tokens, estimate_cost
    text = open(file).read() if file else sys.stdin.read()
    n = count_tokens(text, model)
    cost = estimate_cost(n, model)
    console.print(f"[bold]{n:,}[/bold] tokens  ({model})  ≈ [dim]${cost['cost_usd']:.4f}/request[/dim]")


@main.command()
@click.option("--upstream", "-u", default="https://api.openai.com", show_default=True,
              help="Upstream LLM API (or secretgate proxy)")
@click.option("--port", "-p", default=8766, show_default=True, help="Local port to listen on")
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--model", "-m", default="gpt-4o", show_default=True)
@click.option("--aggressive", "-a", is_flag=True, help="Also remove code comments")
@click.option("--quiet", "-q", is_flag=True, help="Suppress per-request logging")
def serve(upstream, port, host, model, aggressive, quiet):
    """Start the auto-optimizing reverse proxy.

    All LLM requests are optimized before being forwarded upstream.

    \b
    Examples:
      # Proxy in front of OpenAI
      promptopt serve --upstream https://api.openai.com

      # Proxy in front of secretgate
      promptopt serve --upstream http://localhost:8080

    Then point your tool at http://127.0.0.1:8766 instead of the LLM API.
    """
    from .proxy import serve as do_serve
    do_serve(upstream=upstream, port=port, host=host, model=model,
             aggressive=aggressive, verbose=not quiet)


@main.command(context_settings={"ignore_unknown_options": True, "allow_extra_args": True})
@click.argument("cmd", nargs=-1, type=click.UNPROCESSED)
@click.option("--upstream", "-u", default="https://api.openai.com", show_default=True)
@click.option("--port", "-p", default=8766, show_default=True)
@click.option("--model", "-m", default="gpt-4o", show_default=True)
@click.option("--aggressive", "-a", is_flag=True)
def wrap(cmd, upstream, port, model, aggressive):
    """Run a command with all LLM traffic auto-optimized.

    \b
    Examples:
      promptopt wrap -- claude
      promptopt wrap -- cursor
      promptopt wrap -- secretgate wrap -- claude
      promptopt wrap --upstream http://localhost:8080 -- claude
    """
    if not cmd:
        console.print("[red]Error: specify a command after --[/red]")
        console.print("  Example: promptopt wrap -- claude")
        raise SystemExit(1)
    from .proxy import wrap_command
    wrap_command(list(cmd), upstream=upstream, port=port, model=model, aggressive=aggressive)
