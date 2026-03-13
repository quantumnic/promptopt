"""promptopt CLI entry point."""

from __future__ import annotations
import sys
import click
from rich.console import Console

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
    from .report import print_analysis
    text = open(file).read() if file else sys.stdin.read()
    if not text.strip():
        console.print("[red]Error: empty input[/red]")
        raise SystemExit(1)
    result = do_analyze(text, model=model)
    print_analysis(result)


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
