"""Stats dashboard HTML generator."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import json

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..statistics.metrics import MetricCollector, StatisticsSummary


@dataclass
class ChartData:
    """Container for chart data structure."""
    labels: List[str]
    values: List[Any]
    colors: Optional[List[str]] = None


class StatsDashboardGenerator:
    """Generates HTML statistics dashboard from metrics."""

    MODALITY_COLORS = ['#4facfe', '#00f2fe', '#667eea', '#764ba2']

    RISK_COLORS = {
        'high': '#dc3545',
        'medium': '#ffc107',
        'low': '#28a745'
    }

    def __init__(self, template_dir: str = None):
        """Initialize dashboard generator.

        Args:
            template_dir: Path to templates directory.
        """
        if template_dir is None:
            template_dir = Path(__file__).parent.parent.parent / 'templates'
        else:
            template_dir = Path(template_dir)

        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )

    def _prepare_reviewer_chart_data(self, summary: StatisticsSummary) -> Dict[str, Any]:
        """Prepare data for reviewer ranking bar chart.

        Args:
            summary: Statistics summary.

        Returns:
            Dictionary with chart data.
        """
        per_reviewer = summary.per_reviewer_stats
        if not per_reviewer:
            return {'labels': [], 'values': [], 'colors': []}

        sorted_reviewers = sorted(
            per_reviewer.values(),
            key=lambda x: x.get('adoption_rate', 0),
            reverse=True
        )

        labels = [r.get('reviewer_name', r['reviewer_id']) for r in sorted_reviewers]
        values = [r.get('adoption_rate', 0) for r in sorted_reviewers]
        colors = []
        for r in sorted_reviewers:
            rate = r.get('adoption_rate', 0)
            if rate > 25:
                colors.append(self.RISK_COLORS['high'])
            elif rate > 15:
                colors.append(self.RISK_COLORS['medium'])
            else:
                colors.append(self.RISK_COLORS['low'])

        return {'labels': labels, 'values': values, 'colors': colors}

    def _prepare_modality_chart_data(self, summary: StatisticsSummary) -> Dict[str, Any]:
        """Prepare data for modality distribution pie chart.

        Args:
            summary: Statistics summary.

        Returns:
            Dictionary with chart data.
        """
        per_modality = summary.per_modality_stats
        if not per_modality:
            return {'labels': [], 'values': [], 'colors': []}

        labels = list(per_modality.keys())
        values = [per_modality[m].get('total_reports', 0) for m in labels]
        colors = self.MODALITY_COLORS[:len(labels)]

        return {'labels': labels, 'values': values, 'colors': colors}

    def _prepare_gauge_data(self, summary: StatisticsSummary) -> Dict[str, Any]:
        """Prepare data for revision rate gauge.

        Args:
            summary: Statistics summary.

        Returns:
            Dictionary with gauge data.
        """
        return {
            'value': summary.revision_rate,
            'max': 100,
            'color': '#dc3545' if summary.revision_rate > 25 else
                     '#ffc107' if summary.revision_rate > 15 else '#28a745'
        }

    def _prepare_high_risk_data(self, summary: StatisticsSummary) -> List[Dict[str, Any]]:
        """Prepare high risk reviewers data.

        Args:
            summary: Statistics summary.

        Returns:
            List of high risk reviewer records.
        """
        high_risk = summary.high_risk_reviewers
        result = []
        for hr in high_risk:
            issue_rate = hr.get('issue_rate', 0)
            if issue_rate > 25:
                risk_level = '高危'
            elif issue_rate > 15:
                risk_level = '中危'
            else:
                risk_level = '低危'

            result.append({
                'name': hr.get('reviewer_name', hr.get('reviewer_id', '未知')),
                'reports': hr.get('total_annotations', 0),
                'issues': hr.get('issue_count', 0),
                'rate': issue_rate,
                'risk_level': risk_level
            })
        return result

    def _render_gauge_chart_script(self, value: float, color: str) -> str:
        """Render gauge chart as doughnut chart configuration.

        Args:
            value: Gauge value (0-100).
            color: Color for the value portion.

        Returns:
            JavaScript code for gauge initialization.
        """
        return f"""
        gaugeChart = new Chart(document.getElementById('gaugeChart'), {{
            type: 'doughnut',
            data: {{
                datasets: [{{
                    data: [{value}, {100 - value}],
                    backgroundColor: ['{color}', '#e9ecef']
                }}]
            }},
            options: {{
                responsive: true,
                circumference: 180,
                rotation: 270,
                cutout: '70%',
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        callbacks: {{
                            label: function(context) {{
                                return '漏诊率: ' + context.raw.toFixed(1) + '%';
                            }}
                        }}
                    }}
                }}
            }}
        }});
        """

    def _render_bar_chart_script(self, labels: List[str], values: List[float],
                                 colors: List[str]) -> str:
        """Render bar chart configuration.

        Args:
            labels: Bar labels.
            values: Bar values.
            colors: Bar colors.

        Returns:
            JavaScript code for bar chart initialization.
        """
        labels_json = json.dumps(labels, ensure_ascii=False)
        values_json = json.dumps(values)
        colors_json = json.dumps(colors)

        return f"""
        reviewerChart = new Chart(document.getElementById('reviewerChart'), {{
            type: 'bar',
            data: {{
                labels: {labels_json},
                datasets: [{{
                    label: '漏诊率',
                    data: {values_json},
                    backgroundColor: {colors_json},
                    borderRadius: 5
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{ display: false }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: true,
                        max: 50,
                        ticks: {{
                            callback: value => value + '%'
                        }}
                    }}
                }}
            }}
        }});
        """

    def _render_pie_chart_script(self, labels: List[str], values: List[int]) -> str:
        """Render pie chart configuration.

        Args:
            labels: Pie segment labels.
            values: Pie segment values.

        Returns:
            JavaScript code for pie chart initialization.
        """
        labels_json = json.dumps(labels, ensure_ascii=False)
        values_json = json.dumps(values)
        colors_json = json.dumps(self.MODALITY_COLORS[:len(labels)])

        return f"""
        modalityChart = new Chart(document.getElementById('modalityChart'), {{
            type: 'pie',
            data: {{
                labels: {labels_json},
                datasets: [{{
                    data: {values_json},
                    backgroundColor: {colors_json}
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{
                        position: 'right'
                    }}
                }}
            }}
        }});
        """

    def generate(self, summary: StatisticsSummary,
                 output_path: str = None) -> str:
        """Generate HTML dashboard.

        Args:
            summary: Statistics summary from MetricCollector.
            output_path: Optional path to write HTML file.

        Returns:
            Generated HTML content.
        """
        template = self.env.get_template('stats_dashboard.html')

        reviewer_data = self._prepare_reviewer_chart_data(summary)
        modality_data = self._prepare_modality_chart_data(summary)
        gauge_data = self._prepare_gauge_data(summary)
        high_risk = self._prepare_high_risk_data(summary)

        gauge_script = self._render_gauge_chart_script(
            gauge_data['value'], gauge_data['color']
        )
        bar_script = self._render_bar_chart_script(
            reviewer_data['labels'],
            reviewer_data['values'],
            reviewer_data['colors']
        )
        pie_script = self._render_pie_chart_script(
            modality_data['labels'],
            modality_data['values']
        )

        high_risk_rows = ''
        if high_risk:
            for hr in high_risk:
                high_risk_rows += f"""
                <tr>
                    <td>{hr['name']}</td>
                    <td>{hr['reports']}</td>
                    <td>{hr['issues']}</td>
                    <td><span class="text-danger">{hr['rate']:.1f}%</span></td>
                    <td><span class="high-risk-badge">{hr['risk_level']}</span></td>
                </tr>
                """
        else:
            high_risk_rows = """
                <tr>
                    <td colspan="5" class="text-center text-muted">暂无高风险数据</td>
                </tr>
            """

        html = template.render(
            total_reports=summary.total_reports,
            revision_rate=summary.revision_rate,
            adoption_rate=summary.adoption_rate,
            value_score=summary.value_score,
            gauge_script=gauge_script,
            bar_script=bar_script,
            pie_script=pie_script,
            high_risk_rows=high_risk_rows
        )

        if output_path:
            Path(output_path).write_text(html, encoding='utf-8')

        return html

    def generate_from_collector(self, collector: MetricCollector,
                                 output_path: str = None) -> str:
        """Generate HTML dashboard from metric collector.

        Args:
            collector: MetricCollector with data.
            output_path: Optional path to write HTML file.

        Returns:
            Generated HTML content.
        """
        summary = collector.get_summary()
        return self.generate(summary, output_path)