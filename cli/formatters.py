"""Rich formatting utilities for CLI output."""

from typing import Optional
from rich.console import Console
from rich.table import Table, Column
from rich.panel import Panel
from rich.text import Text
from rich.box import Box, ROUNDED

from src.data_adapter import PACSReport, ReviewSession
from src.data_adapter.models import ReviewStatus


console = Console()


class StatusBadge:
    """Status badge with color coding."""

    STATUS_COLORS = {
        ReviewStatus.PENDING: "yellow",
        ReviewStatus.IN_REVIEW: "blue",
        ReviewStatus.ADOPTED: "green",
        ReviewStatus.REJECTED: "red",
    }

    @classmethod
    def get_color(cls, status: ReviewStatus) -> str:
        """Get color for status."""
        if isinstance(status, str):
            try:
                status = ReviewStatus(status)
            except ValueError:
                return "white"
        return cls.STATUS_COLORS.get(status, "white")

    @classmethod
    def format_status(cls, status: ReviewStatus) -> Text:
        """Format status as colored badge."""
        color = cls.get_color(status)
        status_str = status.value if isinstance(status, ReviewStatus) else status
        return Text(f"[{status_str.upper()}]", style=color)


class TableFormatter:
    """Formatter for report tables."""

    @classmethod
    def format_report_table(cls, reports: list[PACSReport], title: str = "Reports") -> Table:
        """Format list of reports as a Rich table."""
        table = Table(
            title=title,
            box=ROUNDED,
            show_header=True,
            header_style="bold cyan",
            expand=False,
        )
        table.add_column("Report ID", style="white", no_wrap=False)
        table.add_column("Doctor", style="white")
        table.add_column("Modality", style="magenta", no_wrap=True)
        table.add_column("Status", style="white", no_wrap=True)
        table.add_column("Revised", style="white", no_wrap=True)

        for r in reports:
            status = r.status if isinstance(r.status, ReviewStatus) else ReviewStatus.PENDING
            status_color = StatusBadge.STATUS_COLORS.get(status, "white")

            revised = "Yes" if r.revision else "No"
            revised_style = "green" if r.revision else "dim"

            # Highlight high-risk reports (have revisions)
            row_style = None
            if r.revision:
                row_style = "on dark_green"

            table.add_row(
                Text(r.report_id, style=row_style or "white"),
                Text(r.doctor_id, style=row_style or "white"),
                Text(r.modality, style="magenta" + ("" if row_style else "")),
                Text(status.value.upper(), style=status_color),
                Text(revised, style=revised_style),
            )

        return table

    @classmethod
    def print_report_table(cls, reports: list[PACSReport], title: str = "Reports"):
        """Print report table to console."""
        table = cls.format_report_table(reports, title)
        console.print(table)


class DiffFormatter:
    """Formatter for diff views."""

    @classmethod
    def format_diff_panel(cls, report: PACSReport, diff_lines: list) -> Panel:
        """Format diff as a Rich panel with color-coded changes."""
        lines = []
        for line in diff_lines:
            if line.line_type == "added":
                lines.append(Text(f"  + {line.text}", style="green"))
            elif line.line_type == "removed":
                lines.append(Text(f"  - {line.text}", style="red"))
            elif line.line_type == "modified":
                lines.append(Text(f"  ~ {line.text}", style="yellow"))
            else:
                lines.append(Text(f"      {line.text}", style="dim"))

        content = "\n".join([str(t) for t in lines]) if lines else "No changes"

        panel = Panel(
            content,
            title=f"Diff: {report.report_id}",
            box=ROUNDED,
            expand=False,
        )
        return panel

    @classmethod
    def print_diff(cls, report: PACSReport, diff_result, change_classifier=None):
        """Print formatted diff to console."""
        from src.diff_engine.diff_result import DiffResult

        if not isinstance(diff_result, DiffResult):
            # Convert dict to DiffResult if needed
            diff_result = DiffResult.from_dict(diff_result)

        console.print(Panel(
            f"[bold]Report:[/bold] {report.report_id}\n"
            f"[bold]Doctor:[/bold] {report.doctor_id} | [bold]Modality:[/bold] {report.modality}",
            box=ROUNDED,
        ))

        console.print("\n[bold cyan]DESCRIPTION DIFF:[/bold cyan]")
        console.print("-" * 40)

        for line in diff_result.lines:
            if line.line_type == "added":
                console.print(Text(f"  [+]", style="green"), Text(line.text, style="green"))
            elif line.line_type == "removed":
                console.print(Text(f"  [-]", style="red"), Text(line.text, style="red"))
            elif line.line_type == "modified":
                console.print(Text(f"  [~]", style="yellow"), Text(line.text, style="yellow"))
            else:
                console.print(Text(f"      {line.text}", style="dim"))

        console.print("\n[bold cyan]SUMMARY:[/bold cyan]")
        console.print(f"  Additions: [green]{diff_result.summary.get('additions', 0)}[/green]")
        console.print(f"  Deletions: [red]{diff_result.summary.get('deletions', 0)}[/red]")
        console.print(f"  Unchanged: [dim]{diff_result.summary.get('unchanged', 0)}[/dim]")

        # Show change type classification if available
        if change_classifier:
            classified = change_classifier.classify(diff_result)
            if classified:
                console.print("\n[bold cyan]CHANGE TYPES:[/bold cyan]")
                for ct in classified:
                    color = {
                        "new_finding": "green",
                        "deleted_finding": "red",
                        "conclusion_fix": "yellow",
                        "data_fix": "blue",
                    }.get(ct, "white")
                    console.print(Text(f"  • {ct}", style=color))


class ReviewHistoryFormatter:
    """Formatter for review history."""

    @classmethod
    def format_session_card(cls, session: ReviewSession) -> Panel:
        """Format a review session as a card."""
        status = session.status if isinstance(session.status, ReviewStatus) else ReviewStatus.PENDING
        status_color = StatusBadge.get_color(status)

        content = (
            f"[bold]Session:[/bold] {session.session_id}\n"
            f"[bold]Report:[/bold] {session.report_id}\n"
            f"[bold]Reviewer:[/bold] {session.reviewer_name} ({session.reviewer_id})\n"
            f"[bold]Status:[/bold] [{status.value.upper()}]"
        )

        return Panel(
            content,
            title=f"Review {session.report_id}",
            box=ROUNDED,
            style=status_color,
        )

    @classmethod
    def print_session(cls, session: ReviewSession):
        """Print session card."""
        panel = cls.format_session_card(session)
        console.print(panel)


def print_error(message: str):
    """Print error message in red."""
    console.print(Panel(
        f"[bold red]ERROR[/bold red] {message}",
        box=ROUNDED,
    ))


def print_success(message: str):
    """Print success message in green."""
    console.print(Panel(
        f"[bold green]SUCCESS[/bold green] {message}",
        box=ROUNDED,
    ))


def print_header(title: str):
    """Print header panel."""
    console.print(Panel(
        f"[bold cyan]{title}[/bold cyan]",
        box=ROUNDED,
        style="cyan",
    ))