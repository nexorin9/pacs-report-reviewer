"""CLI output formatting for statistics using Rich library."""

from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

from .metrics import MetricCollector, StatisticsSummary


class StatisticsCLIReporter:
    """Reporter for outputting statistics in Rich CLI format."""

    def __init__(self, collector: Optional[MetricCollector] = None):
        """Initialize CLI reporter.

        Args:
            collector: Optional MetricCollector instance for immediate reporting.
        """
        self.console = Console()
        self.collector = collector

    def set_collector(self, collector: MetricCollector) -> None:
        """Set the metric collector.

        Args:
            collector: MetricCollector instance.
        """
        self.collector = collector

    def _color_rate(self, rate: float, high_threshold: float = 30.0,
                    medium_threshold: float = 15.0) -> Text:
        """Color code a rate value.

        Args:
            rate: The rate value.
            high_threshold: Threshold for high (red).
            medium_threshold: Threshold for medium (yellow).

        Returns:
            Colored Text object.
        """
        if rate >= high_threshold:
            return Text(f"{rate:.1f}%", style="bold red")
        elif rate >= medium_threshold:
            return Text(f"{rate:.1f}%", style="bold yellow")
        else:
            return Text(f"{rate:.1f}%", style="bold green")

    def print_overall_stats(self, summary: Optional[StatisticsSummary] = None) -> None:
        """Print overall statistics table.

        Args:
            summary: Optional pre-calculated summary. If None, calculates from collector.
        """
        if summary is None and self.collector is not None:
            summary = self.collector.get_summary()
        if summary is None:
            self.console.print("[yellow]No statistics available[/yellow]")
            return

        table = Table(title="📊 PACS影像报告评审 — 总体统计", box=box.ROUNDED)
        table.add_column("指标", style="cyan bold", no_wrap=True)
        table.add_column("数值", justify="right")
        table.add_column("说明", style="dim")

        table.add_row("总报告数", f"{summary.total_reports}", "系统中全部待评审报告")
        table.add_row("修订报告数", f"{summary.revised_reports}", "经高年资审阅后修订的报告")
        table.add_row(
            "漏诊率",
            str(self._color_rate(summary.revision_rate)),
            "修订报告数 / 总报告数"
        )
        table.add_row("总评审意见数", f"{summary.total_annotations}", "所有评审会话中的意见总数")
        table.add_row(
            "采纳率",
            str(self._color_rate(summary.adoption_rate)),
            "评审意见被采纳比例"
        )
        table.add_row(
            "评审价值分",
            f"{summary.value_score:.1f}",
            "基于采纳意见严重程度加权的综合评分"
        )

        self.console.print(table)

        if summary.high_risk_reviewers:
            self.console.print()
            self.highlight_high_risk_reviewers(summary.high_risk_reviewers)

    def print_reviewer_ranking(self, summary: Optional[StatisticsSummary] = None) -> None:
        """Print reviewer ranking table.

        Args:
            summary: Optional pre-calculated summary.
        """
        if summary is None and self.collector is not None:
            summary = self.collector.get_summary()
        if summary is None or not summary.per_reviewer_stats:
            self.console.print("[yellow]无评审人统计数据[/yellow]")
            return

        table = Table(
            title="👨‍⚕️ 评审人排名 — 按漏诊发现数排序",
            box=box.ROUNDED,
            show_lines=True
        )
        table.add_column("排名", justify="center", style="magenta")
        table.add_column("评审人ID", style="cyan")
        table.add_column("评审人数", justify="right")
        table.add_column("采纳数", justify="right", style="green")
        table.add_column("采纳率", justify="right")
        table.add_column("意见数", justify="right", style="yellow")
        table.add_column("漏诊发现", justify="right", style="red")
        table.add_column("价值分", justify="right", style="blue bold")

        sorted_reviewers = sorted(
            summary.per_reviewer_stats.values(),
            key=lambda x: (
                x.get("omission_count", 0) + x.get("contradiction_count", 0) +
                x.get("data_error_count", 0)
            ),
            reverse=True
        )

        for rank, reviewer in enumerate(sorted_reviewers, 1):
            total_issues = (
                reviewer.get("omission_count", 0) +
                reviewer.get("contradiction_count", 0) +
                reviewer.get("data_error_count", 0)
            )
            table.add_row(
                f"#{rank}",
                reviewer["reviewer_id"],
                str(reviewer["total_reviews"]),
                str(reviewer["adopted_reviews"]),
                str(self._color_rate(reviewer["adoption_rate"])),
                str(reviewer["total_annotations"]),
                str(total_issues),
                f"{reviewer['value_score']:.1f}",
            )

        self.console.print(table)

    def print_modality_distribution(self, summary: Optional[StatisticsSummary] = None) -> None:
        """Print imaging modality distribution table.

        Args:
            summary: Optional pre-calculated summary.
        """
        if summary is None and self.collector is not None:
            summary = self.collector.get_summary()
        if summary is None or not summary.per_modality_stats:
            self.console.print("[yellow]无检查类型统计数据[/yellow]")
            return

        table = Table(
            title="🔬 检查类型分布 — 按漏诊率排序",
            box=box.ROUNDED,
            show_lines=True
        )
        table.add_column("检查类型", style="cyan bold", no_wrap=True)
        table.add_column("总报告数", justify="right")
        table.add_column("修订数", justify="right", style="yellow")
        table.add_column("漏诊率", justify="right")
        table.add_column("意见数", justify="right")

        sorted_modalities = sorted(
            summary.per_modality_stats.values(),
            key=lambda x: x["revision_rate"],
            reverse=True
        )

        for mod in sorted_modalities:
            table.add_row(
                mod["modality"],
                str(mod["total_reports"]),
                str(mod["revised_reports"]),
                str(self._color_rate(mod["revision_rate"])),
                str(mod["total_annotations"]),
            )

        self.console.print(table)

    def highlight_high_risk_reviewers(self, high_risk: list) -> None:
        """Print high-risk reviewers with warnings.

        Args:
            high_risk: List of high-risk reviewer data.
        """
        if not high_risk:
            return

        panel_content = []
        for item in high_risk:
            content_line = (
                f"[red bold]⚠️ {item['reviewer_id']}[/red bold] "
                f"(漏诊率: [red]{item['issue_rate']:.1f}%[/red], "
                f"问题数: {item['issue_count']}, "
                f"总意见: {item['total_annotations']})"
            )
            panel_content.append(content_line)

        self.console.print(Panel(
            "\n".join(panel_content),
            title="🚨 高风险评审人预警",
            border_style="red bold",
            box=box.HEAVY
        ))

    def print_full_report(self) -> None:
        """Print complete statistics report with all sections."""
        if self.collector is None:
            self.console.print("[yellow]未设置数据收集器[/yellow]")
            return

        summary = self.collector.get_summary()

        self.console.print(Panel.fit(
            "[bold cyan]PACS影像报告评审统计分析[/cyan]",
            border_style="cyan bold"
        ))
        self.console.print()

        self.print_overall_stats(summary)
        self.console.print()
        self.print_reviewer_ranking(summary)
        self.console.print()
        self.print_modality_distribution(summary)


def create_reporter(collector: Optional[MetricCollector] = None) -> StatisticsCLIReporter:
    """Factory function to create a StatisticsCLIReporter.

    Args:
        collector: Optional MetricCollector instance.

    Returns:
        StatisticsCLIReporter instance.
    """
    return StatisticsCLIReporter(collector)