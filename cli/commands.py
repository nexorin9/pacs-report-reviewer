"""CLI commands for PACS Report Reviewer."""

import json
import click
from pathlib import Path
from datetime import datetime

from src.data_adapter import DataLoader, PACSReport, ReviewSession, ReviewAnnotation, ReviewStatus
from src.diff_engine import word_level_diff, StructuredDiffGenerator, ChangeClassifier
from src.statistics import MetricCollector, StatisticsSummary

from .formatters import (
    console, StatusBadge, TableFormatter, DiffFormatter,
    print_error, print_success, print_header
)


@click.command(name="list")
@click.option("--reviewer", "-r", help="Filter by reviewer ID")
@click.option("--modality", "-m", help="Filter by modality (CT/MR/DR/XR)")
@click.option("--status", "-s", help="Filter by status (pending/adopted/rejected)")
@click.option("--from-date", help="Filter from date (YYYY-MM-DD)")
@click.option("--to-date", help="Filter to date (YYYY-MM-DD)")
@click.pass_context
def list_reports(ctx, reviewer, modality, status, from_date, to_date):
    """List all reports with optional filters.

    Examples:
        pr list                          # List all reports
        pr list -r R01                   # Reports by reviewer R01
        pr list -m CT                    # CT reports only
        pr list -s pending               # Pending reports
        pr list --from-date 2026-01-01   # Reports from date
    """
    loader = ctx.obj["loader"]

    try:
        reports = loader.load_reports("mock_reports.json")
    except FileNotFoundError:
        print_error("mock_reports.json not found. Run: python data/generate_mock_reports.py")
        return

    # Apply filters
    if reviewer:
        reports = [r for r in reports if r.doctor_id == reviewer]
    if modality:
        reports = [r for r in reports if r.modality == modality]
    if status:
        try:
            status_enum = ReviewStatus(status)
            reports = [r for r in reports if r.status == status_enum]
        except ValueError:
            print_error(f"Invalid status '{status}'. Use: pending, adopted, rejected")
            return
    if from_date:
        try:
            from_dt = datetime.strptime(from_date, "%Y-%m-%d")
            reports = [r for r in reports if r.report_time >= from_dt]
        except ValueError:
            print_error("Invalid date format. Use YYYY-MM-DD")
            return
    if to_date:
        try:
            to_dt = datetime.strptime(to_date, "%Y-%m-%d")
            reports = [r for r in reports if r.report_time <= to_dt]
        except ValueError:
            print_error("Invalid date format. Use YYYY-MM-DD")
            return

    # Display reports with Rich table
    if not reports:
        print_error("No reports found matching criteria.")
        return

    TableFormatter.print_report_table(reports, f"Reports ({len(reports)} found)")


@click.command(name="diff")
@click.argument("report_id")
@click.option("--format", "-f", type=click.Choice(["text", "json"]), default="text", help="Output format")
@click.pass_context
def show_diff(ctx, report_id, format):
    """Show diff between original and revised report.

    Examples:
        pr diff RPT001              # Show diff for report RPT001
        pr diff RPT001 --format json  # Output as JSON
    """
    loader = ctx.obj["loader"]

    try:
        reports = loader.load_reports("mock_reports.json")
    except FileNotFoundError:
        print_error("mock_reports.json not found.")
        return

    report = None
    for r in reports:
        if r.report_id == report_id:
            report = r
            break

    if not report:
        print_error(f"Report '{report_id}' not found.")
        return

    if not report.revision:
        print_error(f"Report '{report_id}' has no revision. Nothing to diff.")
        return

    # Perform diff
    diff_result = word_level_diff(report.description, report.revision, report_id)

    if format == "json":
        click.echo(json.dumps(diff_result.to_dict(), indent=2, ensure_ascii=False))
        return

    # Use Rich colored diff formatter
    change_classifier = ChangeClassifier()
    DiffFormatter.print_diff(report, diff_result, change_classifier)

    # Show conclusion if present
    if report.conclusion:
        console.print("\n[bold cyan]CONCLUSION:[/bold cyan]")
        console.print(f"  {report.conclusion}")


@click.command(name="review")
@click.argument("report_id")
@click.option("--comment", "-c", required=True, help="Review comment")
@click.option("--severity", "-s", type=click.Choice(["low", "medium", "high", "critical"]), default="medium", help="Severity level")
@click.option("--category", "-t", type=click.Choice(["omission", "contradiction", "data_error"]), default="omission", help="Issue category")
@click.pass_context
def submit_review(ctx, report_id, comment, severity, category):
    """Submit a review for a report.

    Examples:
        pr review RPT001 -c "Missing mention of lung nodule" -s high -t omission
        pr review RPT002 -c "Conclusion contradicts description" -s critical -t contradiction
    """
    loader = ctx.obj["loader"]
    data_dir = Path(ctx.obj["data_dir"])

    try:
        reports = loader.load_reports("mock_reports.json")
    except FileNotFoundError:
        print_error("mock_reports.json not found.")
        return

    report = None
    for r in reports:
        if r.report_id == report_id:
            report = r
            break

    if not report:
        print_error(f"Report '{report_id}' not found.")
        return

    # Create review session
    session_id = f"SES_{len(report_id)}_{datetime.now().strftime('%Y%m%d%H%M%S')}"

    # Determine reviewer (for demo, use revised_by or default)
    reviewer_id = report.revised_by if report.revised_by else "REVIEWER_01"
    reviewer_name = "Senior Reviewer"

    session = ReviewSession(
        session_id=session_id,
        report_id=report_id,
        reviewer_id=reviewer_id,
        reviewer_name=reviewer_name,
        created_at=datetime.now(),
        updated_at=datetime.now(),
        status=ReviewStatus.ADOPTED,
        annotations=[],
        final_decision="adopted",
    )

    # Create annotation
    from src.data_adapter.models import Severity as SevEnum
    severity_enum = SevEnum[severity.upper()]

    annotation = ReviewAnnotation(
        annotation_id=f"ANN_{len(report_id)}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        report_id=report_id,
        reviewer_id=reviewer_id,
        reviewer_name=reviewer_name,
        created_at=datetime.now(),
        location_start=0,
        location_end=len(report.description),
        annotation_text=comment,
        category=category,
        severity=severity_enum,
        comment=comment,
        reference=f"Auto-generated review for {report_id}",
    )

    session.annotations.append(annotation)

    # Save to file
    sessions_file = data_dir / "mock_review_records.json"
    sessions = []

    if sessions_file.exists():
        with open(sessions_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            sessions = data if isinstance(data, list) else data.get("reviews", [])

    sessions.append(session.to_dict())

    with open(sessions_file, "w", encoding="utf-8") as f:
        # Preserve format if original was dict with "reviews" key
        if isinstance(data, dict):
            json.dump({"reviews": sessions}, f, indent=2, ensure_ascii=False)
        else:
            json.dump(sessions, f, indent=2, ensure_ascii=False)

    print_success(f"Review submitted for report {report_id}")
    console.print(f"  Session ID: {session_id}")
    console.print(f"  Category: [yellow]{category}[/yellow]")
    console.print(f"  Severity: [red]{severity}[/red]")
    console.print(f"  Comment: {comment}")


@click.command(name="stats")
@click.option("--reviewer", "-r", help="Filter by reviewer ID")
@click.option("--modality", "-m", help="Filter by modality")
@click.option("--output", "-o", type=click.Choice(["text", "json"]), default="text", help="Output format")
@click.pass_context
def show_stats(ctx, reviewer, modality, output):
    """Show review statistics.

    Examples:
        pr stats                # Show overall statistics
        pr stats -r R01         # Statistics for reviewer R01
        pr stats --output json  # Output as JSON
    """
    loader = ctx.obj["loader"]
    data_dir = Path(ctx.obj["data_dir"])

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
            # Handle both list and dict with "reviews" key
            sessions_data = data if isinstance(data, list) else data.get("reviews", [])
            for s in sessions_data:
                if isinstance(s, dict):
                    # Convert from old format to new format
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

    # Apply filters
    if reviewer:
        sessions = [s for s in sessions if s.reviewer_id == reviewer]
    if modality:
        report_ids = {r.report_id for r in reports if r.modality == modality}
        sessions = [s for s in sessions if s.report_id in report_ids]

    # Calculate metrics
    collector = MetricCollector(reports, sessions)
    summary = collector.get_summary()

    if output == "json":
        result = {
            "total_reports": summary.total_reports,
            "revised_reports": summary.revised_reports,
            "revision_rate": summary.revision_rate,
            "total_annotations": summary.total_annotations,
            "adoption_rate": summary.adoption_rate,
            "value_score": summary.value_score,
            "per_reviewer": list(summary.per_reviewer_stats.values()),
            "per_modality": list(summary.per_modality_stats.values()),
        }
        click.echo(json.dumps(result, indent=2, ensure_ascii=False))
        return

    # Use Rich formatted output
    print_header("PACS REPORT REVIEW STATISTICS")

    console.print("\n[bold cyan]OVERALL METRICS:[/bold cyan]")
    console.print(f"  Total Reports:      [white]{summary.total_reports}[/white]")
    console.print(f"  Revised Reports:   [yellow]{summary.revised_reports}[/yellow]")
    console.print(f"  Revision Rate:     [yellow]{summary.revision_rate:.1f}%[/yellow]")
    console.print(f"  Total Annotations: [cyan]{summary.total_annotations}[/cyan]")
    console.print(f"  Adoption Rate:     [green]{summary.adoption_rate:.1f}%[/green]")
    console.print(f"  Value Score:       [magenta]{summary.value_score:.1f}[/magenta]")

    if summary.per_reviewer_stats:
        console.print("\n[bold cyan]BY REVIEWER:[/bold cyan]")
        for reviewer_id, stats in summary.per_reviewer_stats.items():
            console.print(f"  [yellow]{stats['reviewer_name']}[/yellow] ({reviewer_id}):")
            console.print(f"    Reviews: {stats['total_reviews']}, "
                          f"Annotations: {stats['total_annotations']}, "
                          f"Adoption: [green]{stats['adoption_rate']:.1f}%[/green]")

    if summary.per_modality_stats:
        console.print("\n[bold cyan]BY MODALITY:[/bold cyan]")
        for modality, stats in summary.per_modality_stats.items():
            console.print(f"  [cyan]{modality}[/cyan]: "
                          f"Reports: {stats['total_reports']}, "
                          f"Revision Rate: [yellow]{stats['revision_rate']:.1f}%[/yellow]")

    if summary.high_risk_reviewers:
        console.print("\n[bold red]HIGH RISK REVIEWERS:[/bold red]")
        for hr in summary.high_risk_reviewers:
            console.print(f"  [red]{hr['reviewer_name']}: {hr['issue_rate']:.1f}% issue rate[/red]")


@click.command(name="export")
@click.option("--format", "-f", type=click.Choice(["csv", "json"]), default="json", help="Export format")
@click.option("--output", "-o", default="export", help="Output file prefix")
@click.pass_context
def export_data(ctx, format, output):
    """Export reports and review data.

    Examples:
        pr export                    # Export as JSON
        pr export -f csv -o reports   # Export as CSV
    """
    loader = ctx.obj["loader"]

    try:
        reports = loader.load_reports("mock_reports.json")
    except FileNotFoundError:
        print_error("mock_reports.json not found.")
        return

    if format == "json":
        output_file = f"{output}.json"
        data = [r.to_dict() for r in reports]
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print_success(f"Exported {len(reports)} reports to {output_file}")
    else:
        import csv
        output_file = f"{output}.csv"
        with open(output_file, "w", newline="", encoding="utf-8") as f:
            if reports:
                writer = csv.DictWriter(f, fieldnames=reports[0].to_dict().keys())
                writer.writeheader()
                for r in reports:
                    writer.writerow(r.to_dict())
        print_success(f"Exported {len(reports)} reports to {output_file}")