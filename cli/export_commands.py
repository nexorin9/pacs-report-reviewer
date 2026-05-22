"""HTML export commands for PACS Report Reviewer."""

import click
import json
from pathlib import Path
from datetime import datetime

from src.data_adapter import DataLoader, ReviewSession, ReviewStatus
from src.diff_engine import word_level_diff, ChangeClassifier
from src.statistics import MetricCollector
from src.web.diff_view_generator import DiffToHtmlConverter
from src.web.stats_dashboard_generator import StatsDashboardGenerator
from src.web.review_history_generator import ReviewHistoryGenerator

from .formatters import print_error, print_success, print_header


def _ensure_output_dir(output_dir: str) -> Path:
    """Ensure output directory exists."""
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _get_report_ids_from_file(reports_file: Path) -> list:
    """Get all report IDs from reports file."""
    if not reports_file.exists():
        return []
    with open(reports_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        reports = data if isinstance(data, list) else data.get('reports', [])
        return [r['report_id'] for r in reports]


@click.command(name="export-html")
@click.option("--output-dir", "-o", default="output", help="Output directory for HTML files")
@click.option("--type", "-t", multiple=True,
              type=click.Choice(["diff", "stats", "history"]),
              default=["diff", "stats", "history"],
              help="Type of export (can specify multiple)")
@click.option("--report-id", "-r", help="Specific report ID to export (for diff only)")
@click.pass_context
def export_html(ctx, output_dir, type, report_id):
    """Export reports as HTML files.

    Examples:
        pr export-html                        # Export all types to ./output/
        pr export-html -o ./html_output       # Custom output directory
        pr export-html -t diff -t stats       # Only diff and stats
        pr export-html -r RPT001              # Single report diff only
        pr export-html -t diff -r RPT001       # Specific report diff
    """
    loader = ctx.obj["loader"]
    data_dir = Path(ctx.obj["data_dir"])

    output_path = _ensure_output_dir(output_dir)

    # Ensure diff, stats, history subdirectories
    diff_dir = output_path / "diff"
    stats_dir = output_path / "stats"
    history_dir = output_path / "history"
    diff_dir.mkdir(parents=True, exist_ok=True)
    stats_dir.mkdir(parents=True, exist_ok=True)
    history_dir.mkdir(parents=True, exist_ok=True)

    exported_count = 0

    # Export diff views
    if "diff" in type:
        try:
            reports = loader.load_reports("mock_reports.json")
        except FileNotFoundError:
            print_error("mock_reports.json not found. Run: python data/generate_mock_reports.py")
            return

        target_reports = []
        if report_id:
            for r in reports:
                if r.report_id == report_id:
                    target_reports.append(r)
                    break
            if not target_reports:
                print_error(f"Report '{report_id}' not found.")
                return
        else:
            target_reports = [r for r in reports if r.revision]

        if target_reports:
            converter = DiffToHtmlConverter()
            change_classifier = ChangeClassifier()

            for report in target_reports:
                diff_result = word_level_diff(
                    report.description,
                    report.revision,
                    report.report_id
                )
                html_output = diff_dir / f"{report.report_id}_diff.html"
                converter.convert(diff_result, str(html_output))
                exported_count += 1

            print_success(f"Exported {len(target_reports)} diff views to {diff_dir}/")
        else:
            print_error("No reports with revisions found to export.")

    # Export stats dashboard
    if "stats" in type:
        try:
            reports = loader.load_reports("mock_reports.json")
        except FileNotFoundError:
            print_error("mock_reports.json not found.")
            return

        sessions = []
        sessions_file = data_dir / "mock_review_records.json"
        if sessions_file.exists():
            with open(sessions_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                sessions_data = data if isinstance(data, list) else data.get("reviews", [])
                for s in sessions_data:
                    if isinstance(s, dict):
                        session = ReviewSession(
                            session_id=s.get("session_id", ""),
                            report_id=s.get("report_id", ""),
                            reviewer_id=s.get("reviewer_id", ""),
                            reviewer_name=s.get("reviewer_name", ""),
                            created_at=datetime.fromisoformat(s.get("created_at", "2026-01-01T00:00:00")),
                            updated_at=datetime.fromisoformat(s.get("created_at", "2026-01-01T00:00:00")),
                            status=ReviewStatus.ADOPTED if s.get("decision") == "adopted" else ReviewStatus.REJECTED,
                            annotations=[],
                            final_decision=s.get("decision", "rejected"),
                        )
                        sessions.append(session)

        collector = MetricCollector(reports, sessions)
        generator = StatsDashboardGenerator()

        html_output = stats_dir / "dashboard.html"
        generator.generate_from_collector(collector, str(html_output))
        exported_count += 1

        print_success(f"Exported stats dashboard to {html_output}")

    # Export review history
    if "history" in type:
        generator = ReviewHistoryGenerator(
            template_dir=str(Path(__file__).parent.parent / "templates"),
            data_dir=str(data_dir)
        )

        html_output = history_dir / "review_history.html"
        generator.generate(storage_dir=str(history_dir), output_path=str(html_output))
        exported_count += 1

        print_success(f"Exported review history to {html_output}")

    print_header("Export Complete")
    console.print(f"  Output directory: [cyan]{output_dir}[/cyan]")
    console.print(f"  Types exported: [yellow]{', '.join(type)}[/yellow]")
    console.print(f"  Total files: [green]{exported_count}[/green]")


# Import console for print_header
from .formatters import console