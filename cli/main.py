"""Main CLI entry point for PACS Report Reviewer.

Usage: python -m cli.main <command>
"""

import click
from pathlib import Path

from src.data_adapter import DataLoader
from src.diff_engine import word_level_diff
from src.statistics import MetricCollector
from .commands import list_reports, show_diff, submit_review, show_stats, export_data
from .export_commands import export_html


@click.group()
@click.version_option(version="0.1.0")
@click.pass_context
def cli(ctx):
    """PACS Report Reviewer - Code Review System for Medical Imaging Reports.

    A tool for senior radiologists to review junior doctors' reports,
    detect omissions, and quantify review value.
    """
    # Initialize data context
    ctx.ensure_object(dict)
    data_dir = Path(__file__).parent.parent / "data"
    loader = DataLoader(str(data_dir))
    ctx.obj["loader"] = loader
    ctx.obj["data_dir"] = str(data_dir)


# Register commands
cli.add_command(list_reports)
cli.add_command(show_diff)
cli.add_command(submit_review)
cli.add_command(show_stats)
cli.add_command(export_data)
cli.add_command(export_html)


if __name__ == "__main__":
    cli()