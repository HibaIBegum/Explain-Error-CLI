import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from .analyzer import analyze_error, AnalyzerError

app = typer.Typer(add_completion=False)
console = Console()

MAX_CHARS = 12000

def _read_input(path: Optional[Path]) -> str:
    if path is not None:
        if not path.exists():
            console.print(f"[red]File not found:[/red] {path}")
            raise typer.Exit(code=1)
        text = path.read_text(errors="replace")
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        console.print(
            "[red]No input.[/red] Pass a file — [bold]explain-error app.log[/bold] — "
            "or pipe one in — [bold]cat app.log | explain-error[/bold]"
        )
        raise typer.Exit(code=1)

    text = text.strip()
    if not text:
        console.print("[red]Input is empty — nothing to analyze.[/red]")
        raise typer.Exit(code=1)

    if len(text) > MAX_CHARS:
        text = text[-MAX_CHARS:]
        console.print(f"[dim]Input truncated to the last {MAX_CHARS} characters.[/dim]")

    return text


@app.command()
def main(
    file: Optional[Path] = typer.Argument(
        None, help="Path to a log or traceback file. Omit to read from stdin."
    ),
    json_output: bool = typer.Option(
        False, "--json", help="Print machine-readable JSON instead of formatted output."
    ),
    model: str = typer.Option("claude-sonnet-4-6", "--model", help="Claude model to use."),
):
    """
    Paste a stack trace or error log, get the root cause and a fix.

    Works on any language's traceback format - Python, Java, Node, Go, whatever
    lands in your logs.
    """
    text = _read_input(file)

    with console.status("Analyzing traceback...", spinner="dots"):
        try:
            result = analyze_error(text, model=model)
        except AnalyzerError as e:
            console.print(f"[red]{e}[/red]")
            raise typer.Exit(code=1)

    if json_output:
        console.print_json(result.model_dump_json())
        return

    console.print()
    console.print(
        Panel(
            Text(result.root_cause, style="bold white"),
            title="[bold red]ROOT CAUSE[/bold red]",
            border_style="red",
        )
    )
    console.print(
        Panel(
            Text(result.suggested_fix, style="white"),
            title="[bold green]SUGGESTED FIX[/bold green]",
            border_style="green",
        )
    )
    if result.confidence:
        console.print(f"[dim]Confidence: {result.confidence}[/dim]")


if __name__ == "__main__":
    app()