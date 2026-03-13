"""Rich CLI output for analysis, optimization, and challenge reports."""

from __future__ import annotations
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from .analyzer import PromptAnalysis
from .optimizer import OptimizationResult
from .challenger import Challenge

console = Console()


def print_analysis(a: PromptAnalysis) -> None:
    table = Table(box=box.ROUNDED, show_header=False, padding=(0, 1))
    table.add_column("Key", style="bold cyan", width=28)
    table.add_column("Value")

    table.add_row("Tokens", f"[bold]{a.total_tokens:,}[/bold]  ({a.model})")
    table.add_row("Code blocks", str(a.code_blocks))
    if a.code_tokens:
        table.add_row("Code tokens", str(a.code_tokens))
    if a.duplicate_blocks:
        table.add_row("Duplicate blocks", f"[red]{a.duplicate_blocks}[/red]  (~{a.duplicate_tokens_wasted} tokens wasted)")
    if a.similar_sections:
        table.add_row("Similar sections", f"[yellow]{a.similar_sections}[/yellow]")
    savings_pct = round(a.compression_potential * 100)
    color = "green" if savings_pct < 10 else "yellow" if savings_pct < 30 else "red"
    table.add_row("Compression potential", f"[{color}]~{savings_pct}%[/{color}]")

    console.print(Panel(table, title="[bold]Prompt Analysis[/bold]", border_style="blue"))

    for issue in a.issues:
        console.print(f"  [yellow]⚠[/yellow]  {issue}")
    for sug in a.suggestions:
        console.print(f"  [cyan]💡[/cyan]  {sug}")


def _quality_color(score: int) -> str:
    if score >= 80:
        return "green"
    if score >= 60:
        return "yellow"
    return "red"


def print_optimization(r: OptimizationResult) -> None:
    for step in r.steps_applied:
        console.print(f"  [green]✓[/green]  {step}")
    if not r.steps_applied:
        console.print("  [dim]No optimizations applied — prompt is already lean.[/dim]")
    console.print()

    tok_color = "green" if r.savings_percent < 10 else "yellow" if r.savings_percent < 30 else "cyan"
    console.print(
        f"  [bold]Tokens:[/bold]  {r.original_tokens:,} → {r.optimized_tokens:,}  "
        f"[{tok_color}](−{r.tokens_saved}, −{r.savings_percent}%)[/{tok_color}]"
    )
    if r.cost_saved_usd > 0:
        daily = r.cost_saved_usd * 300
        console.print(
            f"  [dim]Cost:    ${r.cost_saved_usd:.4f}/request ≈ ${daily:.2f}/day at 300 calls[/dim]"
        )

    # Quality score before/after
    if r.quality_before >= 0 and r.quality_after >= 0:
        cb = _quality_color(r.quality_before)
        ca = _quality_color(r.quality_after)
        if r.quality_after > r.quality_before:
            arrow = "[green]↑[/green]"
        elif r.quality_after < r.quality_before:
            arrow = "[red]↓[/red]"
        else:
            arrow = "→"
        console.print(
            f"  [bold]Quality:[/bold] [{cb}]{r.grade_before} {r.quality_before}/100[/{cb}] "
            f"→ [{ca}]{r.grade_after} {r.quality_after}/100[/{ca}] {arrow}"
        )


SEVERITY_ICONS = {"high": "[red]🔴[/red]", "medium": "[yellow]🟡[/yellow]", "low": "[green]🟢[/green]"}
GRADE_COLORS = {"A": "green", "B": "cyan", "C": "yellow", "D": "red", "F": "bold red"}


def print_challenge(c: Challenge) -> None:
    color = GRADE_COLORS.get(c.grade, "white")
    table = Table(box=box.ROUNDED, show_header=False, padding=(0, 1))
    table.add_column("Key", style="bold cyan", width=20)
    table.add_column("Value")
    table.add_row("Score", f"[{color}]{c.score}/100  Grade: {c.grade}[/{color}]")
    table.add_row("Verdict", c.verdict)
    table.add_row("Tokens now", f"{c.total_tokens:,}")
    if c.potential_tokens < c.total_tokens:
        table.add_row("Tokens after opt.", f"[green]{c.potential_tokens:,}[/green]")
    if c.cost_now > c.cost_optimized:
        table.add_row("Cost saved/req", f"${c.cost_now - c.cost_optimized:.4f}")

    console.print(Panel(table, title="[bold]Prompt Challenge Report[/bold]", border_style="magenta"))

    for issue in c.issues:
        icon = SEVERITY_ICONS.get(issue.severity, "•")
        console.print(f"  {icon} [bold]{issue.description}[/bold]")
        console.print(f"     [dim]→ {issue.fix}[/dim]")

    if c.quick_wins:
        console.print("\n  [bold cyan]Quick Wins:[/bold cyan]")
        for i, win in enumerate(c.quick_wins, 1):
            console.print(f"  {i}. {win}")
