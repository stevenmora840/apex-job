"""
APEX Job — CLI entry point.

Usage:
  python main.py dashboard     Launch the web dashboard
  python main.py schedule      Start the background scheduler
  python main.py discover      Run job discovery once
  python main.py match         Score unmatched jobs
  python main.py apply         Run auto-apply pass
  python main.py followups     Send due follow-up emails
  python main.py status        Show pipeline summary
  python main.py init          Initialize/reset the database
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
import click

console = Console()


@click.group()
def cli():
    """APEX Job — Automated Professional Employment Exchange"""
    pass


@cli.command()
@click.option("--host", default="127.0.0.1", help="Host to bind to")
@click.option("--port", default=8000, help="Port to listen on")
@click.option("--reload", is_flag=True, default=False, help="Enable auto-reload (dev mode)")
def dashboard(host, port, reload):
    """Launch the web dashboard."""
    from apex.database import init_db
    init_db()
    print(f"\nAPEX Job Dashboard")
    print(f"-> Open: http://{host}:{port}\n")
    import uvicorn
    uvicorn.run("apex.dashboard.server:app", host=host, port=port, reload=reload)


@cli.command()
def schedule():
    """Start the background scheduler daemon."""
    import scheduler as sched
    sched.main()


@cli.command()
@click.option("--sources", default=None, help="Comma-separated list of sources (e.g. indeed,usajobs)")
def discover(sources):
    """Run job discovery across all enabled sources."""
    from apex.database import init_db
    from apex.discovery.watchlist_scraper import run_all_scrapers
    init_db()

    source_filter = None
    if sources:
        enabled = {s.strip(): True for s in sources.split(",")}
        source_filter = {s: s in enabled for s in
                         ["indeed","usajobs","clearance_jobs","linkedin","wellfound","direct_careers"]}

    console.print("[blue]Running discovery...[/blue]")
    counts = run_all_scrapers(source_filter)
    total = sum(counts.values())

    table = Table(title=f"Discovery Results — {total} new jobs")
    table.add_column("Source", style="cyan")
    table.add_column("New Jobs", justify="right")
    for src, count in counts.items():
        table.add_row(src, str(count))
    console.print(table)


@cli.command()
@click.option("--batch", default=50, help="Number of jobs to score per run")
def match(batch):
    """Score unmatched jobs using Claude API."""
    from apex.database import init_db
    from apex.intelligence.matcher import run_matching_pass
    init_db()
    console.print("[blue]Scoring jobs...[/blue]")
    result = run_matching_pass(batch_size=batch)
    console.print(Panel(
        f"Processed: [bold]{result['processed']}[/bold]\n"
        f"Queued: [green]{result['queued']}[/green]\n"
        f"Skipped: [yellow]{result['skipped']}[/yellow]\n"
        f"Errors: [red]{result.get('errors', 0)}[/red]",
        title="Matching Results"
    ))


@cli.command()
def apply():
    """Run auto-apply pass (requires auto_mode=True in settings)."""
    from apex.database import init_db, get_setting
    init_db()
    if not get_setting("system.auto_mode", False):
        console.print("[yellow]Auto mode is OFF. Enable it in the dashboard settings or toggle manually.[/yellow]")
        if click.confirm("Run auto-apply anyway?"):
            pass
        else:
            return
    from apex.pipeline.tracker import auto_apply_pass
    result = auto_apply_pass()
    console.print(f"[green]Auto-applied:[/green] {result.get('auto_applied', 0)} jobs")


@cli.command()
def followups():
    """Send follow-up emails for unresponsive applications."""
    from apex.database import init_db
    from apex.pipeline.tracker import run_followups
    init_db()
    console.print("[blue]Checking follow-ups...[/blue]")
    result = run_followups()
    console.print(f"[green]Day-5 follow-ups sent:[/green] {result['followup_1_sent']}")
    console.print(f"[green]Day-10 follow-ups sent:[/green] {result['followup_2_sent']}")


@cli.command()
def status():
    """Show pipeline summary."""
    from apex.database import init_db, get_stats
    init_db()
    data = get_stats()

    console.print(Panel(
        f"[bold]Application Funnel[/bold]\n"
        f"  Discovered:  {data.get('total_discovered', 0)}\n"
        f"  Matched:     {data.get('total_matched', 0)}\n"
        f"  Applied:     [blue]{data.get('total_applied', 0)}[/blue]\n"
        f"  Responded:   [green]{data.get('total_responded', 0)} ({data.get('response_rate', 0)}%)[/green]\n"
        f"  Interviews:  [magenta]{data.get('total_interview', 0)}[/magenta]\n"
        f"  Offers:      [yellow]{data.get('total_offer', 0)}[/yellow]",
        title="APEX Job Status"
    ))

    if data.get("skill_gaps"):
        console.print("\n[bold]Top Skill Gaps (stretch roles):[/bold]")
        for g in data["skill_gaps"][:5]:
            console.print(f"  {g['skill']}: {g['count']} jobs")


@cli.command()
def init():
    """Initialize the database and seed config."""
    from apex.database import init_db
    init_db()
    print("+ Database initialized")
    print(f"DB location: data/apex_job.db")


if __name__ == "__main__":
    cli()
