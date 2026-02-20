"""RootMapper CLI — Extract causal chains from support tickets."""

from __future__ import annotations

import sys
import webbrowser

import typer
from rich.console import Console
from rich.table import Table

from rootmapper import __version__
from rootmapper.config import LLMProvider, configure_logging, get_settings

app = typer.Typer(
    name="rootmapper",
    help="🗺️  RootMapper — Extract causal chains from support tickets.",
    add_completion=False,
    no_args_is_help=True,
)
console = Console()


def version_callback(value: bool) -> None:
    if value:
        typer.echo(f"rootmapper {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(False, "--version", "-V", callback=version_callback, is_eager=True),
) -> None:
    """RootMapper — Stop treating symptoms. Fix root causes."""


@app.command()
def analyze(
    input_path: str = typer.Option(..., "--input", "-i", help="Path to ticket CSV or JSON file"),
    min_tickets: int = typer.Option(10, "--min-tickets", help="Minimum tickets required"),
    graph: bool = typer.Option(False, "--graph", "-g", help="Open interactive causal graph"),
    top_n: int = typer.Option(5, "--top", "-n", help="Number of top root causes to show"),
) -> None:
    """Run full root cause analysis on a ticket corpus."""
    settings = get_settings()
    configure_logging(settings.log_level)

    # 1. Load tickets
    console.print(f"\n📂 [bold]Loading tickets from[/bold] {input_path}...")
    try:
        from rootmapper.data.loader import load_tickets
        corpus = load_tickets(input_path)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)

    console.print(f"   {corpus.n_tickets} tickets loaded\n")

    # 2. Validate
    from rootmapper.data.validator import validate_corpus
    validation = validate_corpus(corpus, min_tickets=min_tickets)
    if not validation.is_valid:
        for err in validation.errors:
            console.print(f"[red]✗[/red] {err}")
        raise typer.Exit(code=1)
    for warn in validation.warnings:
        console.print(f"[yellow]⚠[/yellow] {warn}")

    # 3. Extract problems via LLM
    console.print("🧠 [bold]Extracting structured problems via LLM...[/bold]")
    from rootmapper.llm.adapter import LLMAdapter
    from rootmapper.llm.prompts import EXTRACTION_SYSTEM_PROMPT, format_extraction_prompt
    from rootmapper.extraction.parser import parse_extraction, Problem

    llm = LLMAdapter(settings)
    problems: list[Problem] = []
    failures = 0

    for ticket in corpus.tickets:
        if not ticket.text.strip():
            continue
        prompt = format_extraction_prompt(ticket.text)
        try:
            raw = llm.complete(prompt, system=EXTRACTION_SYSTEM_PROMPT, format_json=True)
            result = parse_extraction(raw, ticket.id, ticket.timestamp)
            if result.success and result.problem:
                problems.append(result.problem)
            else:
                failures += 1
        except Exception:
            failures += 1

    console.print(f"   Extracted {len(problems)} problems ({failures} failures)\n")

    if not problems:
        console.print("[red]No problems extracted. Check LLM connection.[/red]")
        raise typer.Exit(code=1)

    # 4. Cluster similar problems
    console.print("📊 [bold]Clustering similar problems...[/bold]")
    from rootmapper.clustering.cluster import cluster_problems
    clustered = cluster_problems(problems)
    console.print(f"   {len(clustered)} unique problem types\n")

    # 5. Discover causal edges
    console.print("🔗 [bold]Discovering causal chains...[/bold]")
    from rootmapper.causal.discovery import discover_causal_edges
    edges = discover_causal_edges(
        clustered,
        min_cooccurrence=settings.min_cooccurrence,
        min_confidence=settings.min_confidence,
    )
    console.print(f"   {len(edges)} causal edges found\n")

    # 6. Find root causes
    console.print("🎯 [bold]Identifying root causes...[/bold]")
    from rootmapper.impact.quantifier import find_root_causes, build_causal_graph
    root_causes = find_root_causes(clustered, edges)

    # 7. Print report
    _print_report(root_causes[:top_n], edges)

    # 8. Graph
    if graph and edges:
        G = build_causal_graph(clustered, edges)
        from rootmapper.graph.visualizer import render_causal_graph
        out = render_causal_graph(G, root_causes)
        webbrowser.open(str(out))


def _print_report(root_causes: list, edges: list) -> None:
    """Pretty-print the root cause analysis report."""
    console.print("\n" + "=" * 56)
    console.print("[bold]=== RootMapper Analysis Report ===[/bold]")
    console.print("=" * 56 + "\n")

    if not root_causes:
        console.print("[yellow]No root causes identified. Try lowering confidence threshold.[/yellow]")
        return

    console.print(f"[bold]Top {len(root_causes)} Root Causes by Impact:[/bold]\n")

    for i, rc in enumerate(root_causes, 1):
        console.print(f"[bold red]{i}. {rc.problem.problem_type.upper()}[/bold red]")
        console.print(f"   Description: {rc.problem.description}")
        console.print(f"   Downstream problems: {len(rc.downstream_problems)}")
        console.print(f"   Total tickets impacted: [bold]{rc.total_ticket_count}[/bold]")
        console.print(f"   Average severity: {rc.avg_severity}")
        if rc.downstream_problems:
            chain = " → ".join([rc.problem.problem_type] + rc.downstream_problems)
            console.print(f"   Causal chain: {chain}")
        if rc.recommended_fix:
            console.print(f"   Recommended fix: {rc.recommended_fix}")
        console.print()


@app.command()
def providers() -> None:
    """Show available LLM providers."""
    table = Table(title="Supported LLM Providers")
    table.add_column("Provider", style="cyan")
    table.add_column("Config", style="green")
    for p in LLMProvider:
        env = f"{p.value.upper()}_API_KEY" if p != LLMProvider.OLLAMA else "(local, no key)"
        table.add_row(p.value, env)
    console.print(table)
