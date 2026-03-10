#!/usr/bin/env python3
"""
Finance Job Hunting Automator
CLI tool to tailor resumes, generate cover letters,
and track applications — powered by Claude AI.

Usage:
    python main.py new          # Add a new job application
    python main.py list         # List all applications
    python main.py view <id>    # View details of an application
    python main.py tailor <id>  # Tailor resume for an application
    python main.py cover <id>   # Generate cover letter for an application
    python main.py fit <id>     # Analyse job fit
    python main.py status <id>  # Update application status
    python main.py notes <id>   # Add / update notes
    python main.py delete <id>  # Delete an application
    python main.py export <id>  # Export resume & cover letter to text files
"""

import sys
from pathlib import Path

from rich import print as rprint
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

import ai_generator
import db

console = Console()

STATUS_CHOICES = ["draft", "applied", "interview", "offer", "rejected", "withdrawn"]
STATUS_COLORS = {
    "draft": "dim",
    "applied": "blue",
    "interview": "yellow",
    "offer": "green",
    "rejected": "red",
    "withdrawn": "dim",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _status_badge(status: str) -> str:
    color = STATUS_COLORS.get(status, "white")
    return f"[{color}]{status}[/{color}]"


def _read_multiline(prompt_text: str) -> str:
    """Prompt the user to paste multi-line text, ending with a blank line."""
    console.print(f"\n[bold]{prompt_text}[/bold]")
    console.print("[dim]Paste the text below. Press Enter twice (blank line) to finish.[/dim]\n")
    lines: list[str] = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "" and lines and lines[-1] == "":
            break
        lines.append(line)
    # Strip trailing blank lines
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def _require_app(app_id: int):
    app = db.get_application(app_id)
    if not app:
        rprint(f"[red]Application #{app_id} not found.[/red]")
        sys.exit(1)
    return app


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_new():
    """Interactively add a new job application."""
    console.print(Panel("[bold cyan]New Finance Job Application[/bold cyan]"))

    company = Prompt.ask("Company name")
    role = Prompt.ask("Role / position title")
    job_desc = _read_multiline("Job description")

    if not job_desc.strip():
        rprint("[red]Job description cannot be empty.[/red]")
        sys.exit(1)

    app_id = db.add_application(company, role, job_desc)
    rprint(f"\n[green]✓ Application #{app_id} saved for [bold]{role}[/bold] at [bold]{company}[/bold][/green]")
    rprint("[dim]Run `python main.py fit {id}` to analyse your fit, or `python main.py tailor {id}` to tailor your resume.[/dim]")


def cmd_list(status_filter: str | None = None):
    """List all applications, optionally filtered by status."""
    apps = db.list_applications(status_filter)

    if not apps:
        rprint("[dim]No applications found.[/dim]")
        return

    table = Table(title="Finance Job Applications", show_lines=True)
    table.add_column("ID", style="bold", width=4)
    table.add_column("Company", min_width=18)
    table.add_column("Role", min_width=22)
    table.add_column("Status", width=12)
    table.add_column("Applied", width=12)
    table.add_column("Has Resume", width=11)
    table.add_column("Has Cover", width=10)

    for app in apps:
        table.add_row(
            str(app["id"]),
            app["company"],
            app["role"],
            _status_badge(app["status"]),
            (app["applied_at"] or "—")[:10],
            "[green]Yes[/green]" if app["resume"] else "[dim]No[/dim]",
            "[green]Yes[/green]" if app["cover_letter"] else "[dim]No[/dim]",
        )

    console.print(table)


def cmd_view(app_id: int):
    """Show full details of an application."""
    app = _require_app(app_id)

    console.print(Panel(
        f"[bold]{app['role']}[/bold] @ [bold cyan]{app['company']}[/bold cyan]\n"
        f"Status: {_status_badge(app['status'])}  |  Created: {app['created_at'][:10]}  |  Applied: {(app['applied_at'] or '—')[:10]}",
        title=f"Application #{app_id}",
    ))

    sections = [
        ("Job Description", app["job_desc"]),
        ("Tailored Resume", app["resume"]),
        ("Cover Letter", app["cover_letter"]),
        ("Notes", app["notes"]),
    ]
    for title, content in sections:
        if content:
            console.print(f"\n[bold underline]{title}[/bold underline]")
            console.print(content)


def cmd_tailor(app_id: int):
    """Use Claude to tailor the resume for this application."""
    app = _require_app(app_id)

    console.print(f"\n[cyan]Tailoring resume for [bold]{app['role']}[/bold] at [bold]{app['company']}[/bold]…[/cyan]")
    console.print("[dim]This may take 20–60 seconds with extended thinking.[/dim]\n")

    try:
        tailored = ai_generator.tailor_resume(
            job_desc=app["job_desc"],
            company=app["company"],
            role=app["role"],
        )
    except FileNotFoundError as e:
        rprint(f"[red]{e}[/red]")
        sys.exit(1)
    except EnvironmentError as e:
        rprint(f"[red]{e}[/red]")
        sys.exit(1)

    db.save_resume(app_id, tailored)
    rprint("[green]✓ Tailored resume saved.[/green]")
    console.print("\n" + tailored)


def cmd_cover(app_id: int):
    """Use Claude to generate a cover letter for this application."""
    app = _require_app(app_id)

    console.print(f"\n[cyan]Generating cover letter for [bold]{app['role']}[/bold] at [bold]{app['company']}[/bold]…[/cyan]")
    console.print("[dim]This may take 20–40 seconds with extended thinking.[/dim]\n")

    try:
        cover = ai_generator.generate_cover_letter(
            job_desc=app["job_desc"],
            company=app["company"],
            role=app["role"],
            tailored_resume=app["resume"],
        )
    except FileNotFoundError as e:
        rprint(f"[red]{e}[/red]")
        sys.exit(1)
    except EnvironmentError as e:
        rprint(f"[red]{e}[/red]")
        sys.exit(1)

    db.save_cover_letter(app_id, cover)
    rprint("[green]✓ Cover letter saved.[/green]")
    console.print("\n" + cover)


def cmd_fit(app_id: int):
    """Analyse how well the candidate fits the job."""
    app = _require_app(app_id)

    console.print(f"\n[cyan]Analysing fit for [bold]{app['role']}[/bold] at [bold]{app['company']}[/bold]…[/cyan]\n")

    try:
        report = ai_generator.analyze_job_fit(
            job_desc=app["job_desc"],
            company=app["company"],
            role=app["role"],
        )
    except FileNotFoundError as e:
        rprint(f"[red]{e}[/red]")
        sys.exit(1)
    except EnvironmentError as e:
        rprint(f"[red]{e}[/red]")
        sys.exit(1)

    console.print(Markdown(report))


def cmd_status(app_id: int):
    """Update the status of an application."""
    app = _require_app(app_id)
    rprint(f"Current status: {_status_badge(app['status'])}")

    choices_str = " / ".join(STATUS_CHOICES)
    new_status = Prompt.ask(f"New status [{choices_str}]", choices=STATUS_CHOICES)
    db.update_status(app_id, new_status)
    rprint(f"[green]✓ Status updated to {_status_badge(new_status)}[/green]")


def cmd_notes(app_id: int):
    """Add or replace notes on an application."""
    app = _require_app(app_id)

    if app["notes"]:
        console.print(f"\n[dim]Current notes:[/dim]\n{app['notes']}\n")

    notes = _read_multiline("Enter new notes (will replace existing)")
    db.update_notes(app_id, notes)
    rprint("[green]✓ Notes saved.[/green]")


def cmd_delete(app_id: int):
    """Delete an application after confirmation."""
    app = _require_app(app_id)
    confirmed = Confirm.ask(
        f"Delete application #{app_id} ([bold]{app['role']}[/bold] at [bold]{app['company']}[/bold])?"
    )
    if confirmed:
        db.delete_application(app_id)
        rprint("[green]✓ Application deleted.[/green]")
    else:
        rprint("[dim]Aborted.[/dim]")


def cmd_export(app_id: int):
    """Export resume and cover letter to text files."""
    app = _require_app(app_id)

    slug = f"{app['company'].lower().replace(' ', '_')}_{app_id}"
    exported = []

    if app["resume"]:
        path = Path(f"resume_{slug}.txt")
        path.write_text(app["resume"], encoding="utf-8")
        exported.append(str(path))

    if app["cover_letter"]:
        path = Path(f"cover_letter_{slug}.txt")
        path.write_text(app["cover_letter"], encoding="utf-8")
        exported.append(str(path))

    if exported:
        for f in exported:
            rprint(f"[green]✓ Exported:[/green] {f}")
    else:
        rprint("[yellow]Nothing to export yet. Run `tailor` and `cover` first.[/yellow]")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

COMMANDS = {
    "new": (cmd_new, 0),
    "list": (cmd_list, 0),
    "view": (cmd_view, 1),
    "tailor": (cmd_tailor, 1),
    "cover": (cmd_cover, 1),
    "fit": (cmd_fit, 1),
    "status": (cmd_status, 1),
    "notes": (cmd_notes, 1),
    "delete": (cmd_delete, 1),
    "export": (cmd_export, 1),
}


def usage():
    console.print(Markdown(__doc__))


def main():
    db.init_db()

    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help", "help"):
        usage()
        return

    cmd = args[0].lower()

    if cmd == "list":
        status_filter = args[1] if len(args) > 1 else None
        cmd_list(status_filter)
        return

    if cmd not in COMMANDS:
        rprint(f"[red]Unknown command: {cmd}[/red]")
        usage()
        sys.exit(1)

    fn, n_args = COMMANDS[cmd]

    if n_args == 0:
        fn()
    else:
        if len(args) < 2:
            rprint(f"[red]Usage: python main.py {cmd} <id>[/red]")
            sys.exit(1)
        try:
            app_id = int(args[1])
        except ValueError:
            rprint(f"[red]<id> must be an integer, got: {args[1]}[/red]")
            sys.exit(1)
        fn(app_id)


if __name__ == "__main__":
    main()
