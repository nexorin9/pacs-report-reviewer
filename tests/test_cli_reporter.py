"""Unit tests for the CLI reporter module."""

import pytest
from unittest.mock import MagicMock, patch
from io import StringIO

from src.statistics.cli_reporter import (
    StatisticsCLIReporter,
    create_reporter,
)
from src.statistics.metrics import StatisticsSummary, MetricCollector


@pytest.fixture
def mock_summary():
    """Create a mock StatisticsSummary for testing."""
    return StatisticsSummary(
        total_reports=100,
        revised_reports=23,
        revision_rate=23.0,
        total_annotations=45,
        adopted_annotations=38,
        adoption_rate=84.4,
        value_score=127.5,
        per_reviewer_stats={
            "R01": {
                "reviewer_id": "R01",
                "reviewer_name": "张医师",
                "total_reviews": 20,
                "adopted_reviews": 17,
                "total_annotations": 10,
                "adoption_rate": 85.0,
                "value_score": 35.0,
                "omission_count": 4,
                "contradiction_count": 3,
                "data_error_count": 1,
            },
            "R02": {
                "reviewer_id": "R02",
                "reviewer_name": "李医师",
                "total_reviews": 15,
                "adopted_reviews": 12,
                "total_annotations": 8,
                "adoption_rate": 80.0,
                "value_score": 22.0,
                "omission_count": 2,
                "contradiction_count": 2,
                "data_error_count": 1,
            },
        },
        per_modality_stats={
            "CT": {
                "modality": "CT",
                "total_reports": 40,
                "revised_reports": 12,
                "revision_rate": 30.0,
                "total_annotations": 20,
            },
            "MR": {
                "modality": "MR",
                "total_reports": 25,
                "revised_reports": 6,
                "revision_rate": 24.0,
                "total_annotations": 12,
            },
            "DR": {
                "modality": "DR",
                "total_reports": 35,
                "revised_reports": 5,
                "revision_rate": 14.3,
                "total_annotations": 13,
            },
        },
        high_risk_reviewers=[
            {
                "reviewer_id": "R01",
                "reviewer_name": "张医师",
                "issue_count": 8,
                "issue_rate": 80.0,
                "total_annotations": 10,
            }
        ],
    )


class TestStatisticsCLIReporter:
    """Tests for StatisticsCLIReporter class."""

    def test_init(self):
        """Test reporter initialization."""
        reporter = StatisticsCLIReporter()
        assert reporter.collector is None
        assert reporter.console is not None

    def test_init_with_collector(self, mock_summary):
        """Test reporter initialization with a collector."""
        collector = MagicMock(spec=MetricCollector)
        collector.get_summary.return_value = mock_summary
        reporter = StatisticsCLIReporter(collector)
        assert reporter.collector is collector

    def test_set_collector(self):
        """Test setting collector after initialization."""
        reporter = StatisticsCLIReporter()
        collector = MagicMock(spec=MetricCollector)
        reporter.set_collector(collector)
        assert reporter.collector is collector

    def test_color_rate_high(self):
        """Test _color_rate returns red for high values."""
        reporter = StatisticsCLIReporter()
        result = reporter._color_rate(35.0, high_threshold=30.0, medium_threshold=15.0)
        assert result.style == "bold red"

    def test_color_rate_medium(self):
        """Test _color_rate returns yellow for medium values."""
        reporter = StatisticsCLIReporter()
        result = reporter._color_rate(20.0, high_threshold=30.0, medium_threshold=15.0)
        assert result.style == "bold yellow"

    def test_color_rate_low(self):
        """Test _color_rate returns green for low values."""
        reporter = StatisticsCLIReporter()
        result = reporter._color_rate(10.0, high_threshold=30.0, medium_threshold=15.0)
        assert result.style == "bold green"

    def test_print_overall_stats_no_data(self):
        """Test print_overall_stats with no data."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print') as mock_print:
            reporter.print_overall_stats(None)
        # Should print "No statistics available" message

    def test_print_overall_stats_with_summary(self, mock_summary):
        """Test print_overall_stats with a pre-calculated summary."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print'):
            reporter.print_overall_stats(mock_summary)

    def test_print_reviewer_ranking(self, mock_summary):
        """Test print_reviewer_ranking with data."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print'):
            reporter.print_reviewer_ranking(mock_summary)

    def test_print_reviewer_ranking_no_data(self):
        """Test print_reviewer_ranking with no data."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print') as mock_print:
            reporter.print_reviewer_ranking(None)
        # Should print "无评审人统计数据"

    def test_print_modality_distribution(self, mock_summary):
        """Test print_modality_distribution with data."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print'):
            reporter.print_modality_distribution(mock_summary)

    def test_print_modality_distribution_no_data(self):
        """Test print_modality_distribution with no data."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print') as mock_print:
            reporter.print_modality_distribution(None)
        # Should print "无检查类型统计数据"

    def test_highlight_high_risk_reviewers(self, mock_summary):
        """Test high-risk reviewer warning display."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print'):
            reporter.highlight_high_risk_reviewers(mock_summary.high_risk_reviewers)

    def test_highlight_high_risk_reviewers_empty(self):
        """Test high-risk reviewer warning with empty list."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print') as mock_print:
            reporter.highlight_high_risk_reviewers([])
        # Should not print anything

    def test_print_full_report_no_collector(self):
        """Test print_full_report with no collector set."""
        reporter = StatisticsCLIReporter()
        with patch.object(reporter.console, 'print') as mock_print:
            reporter.print_full_report()

    def test_print_full_report_with_data(self, mock_summary):
        """Test print_full_report with collector containing data."""
        collector = MagicMock(spec=MetricCollector)
        collector.get_summary.return_value = mock_summary
        reporter = StatisticsCLIReporter(collector)
        with patch.object(reporter.console, 'print'):
            reporter.print_full_report()


class TestCreateReporter:
    """Tests for create_reporter factory function."""

    def test_create_reporter_no_args(self):
        """Test create_reporter without arguments."""
        reporter = create_reporter()
        assert isinstance(reporter, StatisticsCLIReporter)
        assert reporter.collector is None

    def test_create_reporter_with_collector(self, mock_summary):
        """Test create_reporter with a collector."""
        collector = MagicMock(spec=MetricCollector)
        collector.get_summary.return_value = mock_summary
        reporter = create_reporter(collector)
        assert isinstance(reporter, StatisticsCLIReporter)
        assert reporter.collector is collector