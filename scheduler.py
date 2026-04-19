"""
APEX Job Scheduler — background daemon.
Runs discovery + matching + follow-ups on a schedule.
Start with: python scheduler.py
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from rich.console import Console
from rich.table import Table

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

console = Console()


def job_discovery():
    console.print(f"[blue]▶ Discovery run started[/blue] [{datetime.now().strftime('%H:%M')}]")
    try:
        from apex.discovery.watchlist_scraper import run_all_scrapers
        counts = run_all_scrapers()
        total = sum(counts.values())
        console.print(f"[green]✓ Discovery complete:[/green] {total} new jobs found")
        for src, count in counts.items():
            if count > 0:
                console.print(f"  {src}: {count}")
        return counts
    except Exception as e:
        console.print(f"[red]✗ Discovery error:[/red] {e}")
        return {}


def job_matching():
    console.print(f"[blue]▶ Matching run started[/blue] [{datetime.now().strftime('%H:%M')}]")
    try:
        from apex.intelligence.matcher import run_matching_pass
        result = run_matching_pass(batch_size=50)
        console.print(
            f"[green]✓ Matching complete:[/green] "
            f"{result['processed']} scored, {result['queued']} queued, {result['skipped']} skipped"
        )
        return result
    except Exception as e:
        console.print(f"[red]✗ Matching error:[/red] {e}")
        return {}


def job_auto_apply():
    from apex.database import get_setting
    if not get_setting("system.auto_mode", False):
        return
    console.print(f"[blue]▶ Auto-apply pass[/blue] [{datetime.now().strftime('%H:%M')}]")
    try:
        from apex.pipeline.tracker import auto_apply_pass
        result = auto_apply_pass()
        if result.get("auto_applied", 0) > 0:
            console.print(f"[green]✓ Auto-applied:[/green] {result['auto_applied']} jobs")
    except Exception as e:
        console.print(f"[red]✗ Auto-apply error:[/red] {e}")


def job_followups():
    console.print(f"[blue]▶ Follow-up pass[/blue] [{datetime.now().strftime('%H:%M')}]")
    try:
        from apex.pipeline.tracker import run_followups
        result = run_followups()
        total = result.get("followup_1_sent", 0) + result.get("followup_2_sent", 0)
        if total > 0:
            console.print(f"[green]✓ Follow-ups sent:[/green] {total}")
    except Exception as e:
        console.print(f"[red]✗ Follow-up error:[/red] {e}")


def job_daily_digest():
    console.print(f"[blue]▶ Sending daily digest[/blue]")
    try:
        from apex.database import get_stats, get_connection
        from apex.notifications.gmail_client import send_daily_digest, notify_new_queue_items
        stats = get_stats()
        with get_connection() as conn:
            new_jobs = conn.execute("""
                SELECT * FROM jobs WHERE status='queued'
                ORDER BY match_score DESC LIMIT 10
            """).fetchall()
        new_jobs_list = [dict(j) for j in new_jobs]
        send_daily_digest(stats, new_jobs_list)

        # Also send a queue alert if there are high-scoring new matches
        high_score = [j for j in new_jobs_list if (j.get("match_score") or 0) >= 80]
        if high_score:
            notify_new_queue_items(len(high_score), high_score)

        console.print("[green]✓ Daily digest sent[/green]")
    except Exception as e:
        console.print(f"[red]✗ Digest error:[/red] {e}")


def main():
    from apex.database import init_db, get_setting

    console.print("\n[bold blue]APEX Job Scheduler[/bold blue]")
    console.print("[dim]Automated Professional Employment Exchange[/dim]\n")

    # Init DB
    init_db()

    interval_hours = get_setting("system.discovery_interval_hours", 6)
    digest_time = get_setting("notifications.digest_time", "08:00")
    digest_hour, digest_min = map(int, digest_time.split(":"))

    scheduler = BlockingScheduler(timezone="America/Los_Angeles")

    # Discovery + matching every N hours
    scheduler.add_job(
        job_discovery, IntervalTrigger(hours=interval_hours),
        id="discovery", name="Job Discovery",
        misfire_grace_time=300
    )
    scheduler.add_job(
        job_matching, IntervalTrigger(hours=interval_hours, minutes=15),
        id="matching", name="Job Matching",
        misfire_grace_time=300
    )

    # Auto-apply pass every hour (only does work if auto_mode=True)
    scheduler.add_job(
        job_auto_apply, IntervalTrigger(hours=1),
        id="auto_apply", name="Auto Apply Pass",
        misfire_grace_time=120
    )

    # Follow-ups twice daily
    scheduler.add_job(
        job_followups, CronTrigger(hour="9,17", minute=0, timezone="America/Los_Angeles"),
        id="followups", name="Follow-up Emails"
    )

    # Daily digest at configured time
    scheduler.add_job(
        job_daily_digest,
        CronTrigger(hour=digest_hour, minute=digest_min, timezone="America/Los_Angeles"),
        id="digest", name="Daily Digest Email"
    )

    table = Table(title="Scheduled Jobs")
    table.add_column("Job", style="cyan")
    table.add_column("Schedule")
    table.add_row("Discovery + Matching", f"Every {interval_hours} hours")
    table.add_row("Auto Apply Pass", "Every 1 hour (when auto_mode=True)")
    table.add_row("Follow-up Emails", "9am and 5pm PT")
    table.add_row("Daily Digest", f"{digest_time} PT")
    console.print(table)

    console.print("\n[green]Scheduler running. Press Ctrl+C to stop.[/green]\n")

    # Run discovery + matching immediately on start
    job_discovery()
    job_matching()

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        console.print("\n[yellow]Scheduler stopped.[/yellow]")


if __name__ == "__main__":
    main()
