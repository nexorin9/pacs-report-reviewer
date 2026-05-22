"""Tests for statistics module."""

import pytest
from datetime import datetime

from src.statistics.metrics import MetricCollector, StatisticsSummary
from src.data_adapter.models import PACSReport, ReviewSession, ReviewAnnotation, ReviewStatus, Severity


class TestMetricCollector:
    """Tests for MetricCollector class."""

    def test_revision_rate_empty(self):
        """Test revision rate with no reports."""
        collector = MetricCollector()
        assert collector.calculate_revision_rate() == 0.0

    def test_revision_rate_all_revised(self):
        """Test revision rate when all reports are revised."""
        reports = [
            PACSReport(
                report_id="RPT001",
                patient_id="P001",
                doctor_id="D001",
                doctor_name="Dr. A",
                report_time=datetime(2026, 5, 20),
                modality="CT",
                department="Radiology",
                description="Normal brain CT",
                conclusion="No acute finding",
                revision="Revised conclusion",
            ),
            PACSReport(
                report_id="RPT002",
                patient_id="P002",
                doctor_id="D001",
                doctor_name="Dr. A",
                report_time=datetime(2026, 5, 21),
                modality="MR",
                department="Radiology",
                description="Normal spine MR",
                conclusion="No acute finding",
            ),
        ]
        collector = MetricCollector(reports=reports)
        assert collector.calculate_revision_rate() == 50.0

    def test_adoption_rate_empty(self):
        """Test adoption rate with no sessions."""
        collector = MetricCollector()
        assert collector.calculate_adoption_rate() == 0.0

    def test_adoption_rate_calculation(self):
        """Test adoption rate calculation."""
        sessions = [
            ReviewSession(
                session_id="S001",
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. Reviewer",
                created_at=datetime(2026, 5, 20),
                updated_at=datetime(2026, 5, 20),
                status=ReviewStatus.ADOPTED,
            ),
            ReviewSession(
                session_id="S002",
                report_id="RPT002",
                reviewer_id="REV001",
                reviewer_name="Dr. Reviewer",
                created_at=datetime(2026, 5, 21),
                updated_at=datetime(2026, 5, 21),
                status=ReviewStatus.REJECTED,
            ),
        ]
        collector = MetricCollector(sessions=sessions)
        assert collector.calculate_adoption_rate() == 50.0

    def test_value_score_empty(self):
        """Test value score with no sessions."""
        collector = MetricCollector()
        assert collector.calculate_value_score() == 0.0

    def test_value_score_with_annotations(self):
        """Test value score calculation with severity weights."""
        sessions = [
            ReviewSession(
                session_id="S001",
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. Reviewer",
                created_at=datetime(2026, 5, 20),
                updated_at=datetime(2026, 5, 20),
                status=ReviewStatus.ADOPTED,
                annotations=[
                    ReviewAnnotation(
                        annotation_id="ANN001",
                        report_id="RPT001",
                        reviewer_id="REV001",
                        reviewer_name="Dr. Reviewer",
                        created_at=datetime(2026, 5, 20),
                        location_start=0,
                        location_end=100,
                        annotation_text="Missing finding",
                        category="omission",
                        severity=Severity.HIGH,
                        comment="Critical omission",
                    ),
                    ReviewAnnotation(
                        annotation_id="ANN002",
                        report_id="RPT001",
                        reviewer_id="REV001",
                        reviewer_name="Dr. Reviewer",
                        created_at=datetime(2026, 5, 20),
                        location_start=100,
                        location_end=200,
                        annotation_text="Minor issue",
                        category="data_error",
                        severity=Severity.LOW,
                        comment="Minor",
                    ),
                ],
            ),
        ]
        collector = MetricCollector(sessions=sessions)
        score = collector.calculate_value_score()
        assert score == 4.0  # HIGH=3 + LOW=1

    def test_per_reviewer_stats(self):
        """Test per-reviewer statistics calculation."""
        sessions = [
            ReviewSession(
                session_id="S001",
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. A",
                created_at=datetime(2026, 5, 20),
                updated_at=datetime(2026, 5, 20),
                status=ReviewStatus.ADOPTED,
                annotations=[
                    ReviewAnnotation(
                        annotation_id="ANN001",
                        report_id="RPT001",
                        reviewer_id="REV001",
                        reviewer_name="Dr. A",
                        created_at=datetime(2026, 5, 20),
                        location_start=0,
                        location_end=50,
                        annotation_text="Omission",
                        category="omission",
                        severity=Severity.MEDIUM,
                        comment="Test",
                    ),
                ],
            ),
        ]
        collector = MetricCollector(sessions=sessions)
        stats = collector.calculate_per_reviewer_stats()
        assert "REV001" in stats
        assert stats["REV001"]["reviewer_name"] == "Dr. A"
        assert stats["REV001"]["total_reviews"] == 1
        assert stats["REV001"]["omission_count"] == 1

    def test_per_modality_stats(self):
        """Test per-modality statistics calculation."""
        reports = [
            PACSReport(
                report_id="RPT001",
                patient_id="P001",
                doctor_id="D001",
                doctor_name="Dr. A",
                report_time=datetime(2026, 5, 20),
                modality="CT",
                department="Radiology",
                description="CT scan",
                conclusion="Normal",
                revision="Revised",
            ),
            PACSReport(
                report_id="RPT002",
                patient_id="P002",
                doctor_id="D001",
                doctor_name="Dr. A",
                report_time=datetime(2026, 5, 21),
                modality="MR",
                department="Radiology",
                description="MR scan",
                conclusion="Normal",
            ),
            PACSReport(
                report_id="RPT003",
                patient_id="P003",
                doctor_id="D001",
                doctor_name="Dr. A",
                report_time=datetime(2026, 5, 22),
                modality="CT",
                department="Radiology",
                description="CT scan 2",
                conclusion="Normal",
            ),
        ]
        collector = MetricCollector(reports=reports)
        stats = collector.calculate_per_modality_stats()
        assert "CT" in stats
        assert "MR" in stats
        assert stats["CT"]["total_reports"] == 2
        assert stats["CT"]["revised_reports"] == 1
        assert stats["MR"]["total_reports"] == 1

    def test_high_risk_reviewers(self):
        """Test high-risk reviewer identification."""
        sessions = [
            ReviewSession(
                session_id="S001",
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. HighRisk",
                created_at=datetime(2026, 5, 20),
                updated_at=datetime(2026, 5, 20),
                status=ReviewStatus.ADOPTED,
                annotations=[
                    ReviewAnnotation(
                        annotation_id="ANN001",
                        report_id="RPT001",
                        reviewer_id="REV001",
                        reviewer_name="Dr. HighRisk",
                        created_at=datetime(2026, 5, 20),
                        location_start=0,
                        location_end=50,
                        annotation_text="Omission 1",
                        category="omission",
                        severity=Severity.MEDIUM,
                        comment="Test",
                    ),
                    ReviewAnnotation(
                        annotation_id="ANN002",
                        report_id="RPT001",
                        reviewer_id="REV001",
                        reviewer_name="Dr. HighRisk",
                        created_at=datetime(2026, 5, 20),
                        location_start=50,
                        location_end=100,
                        annotation_text="Omission 2",
                        category="omission",
                        severity=Severity.MEDIUM,
                        comment="Test",
                    ),
                    ReviewAnnotation(
                        annotation_id="ANN003",
                        report_id="RPT001",
                        reviewer_id="REV001",
                        reviewer_name="Dr. HighRisk",
                        created_at=datetime(2026, 5, 20),
                        location_start=100,
                        location_end=150,
                        annotation_text="Omission 3",
                        category="omission",
                        severity=Severity.MEDIUM,
                        comment="Test",
                    ),
                ],
            ),
        ]
        collector = MetricCollector(sessions=sessions)
        high_risk = collector.identify_high_risk_reviewers(threshold=30.0)
        assert len(high_risk) == 1
        assert high_risk[0]["reviewer_id"] == "REV001"

    def test_get_summary(self):
        """Test summary generation."""
        reports = [
            PACSReport(
                report_id="RPT001",
                patient_id="P001",
                doctor_id="D001",
                doctor_name="Dr. A",
                report_time=datetime(2026, 5, 20),
                modality="CT",
                department="Radiology",
                description="CT scan",
                conclusion="Normal",
                revision="Revised",
            ),
        ]
        sessions = [
            ReviewSession(
                session_id="S001",
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. Reviewer",
                created_at=datetime(2026, 5, 20),
                updated_at=datetime(2026, 5, 20),
                status=ReviewStatus.ADOPTED,
            ),
        ]
        collector = MetricCollector(reports=reports, sessions=sessions)
        summary = collector.get_summary()
        assert isinstance(summary, StatisticsSummary)
        assert summary.total_reports == 1
        assert summary.revised_reports == 1
        assert summary.revision_rate == 100.0


class TestStatisticsSummary:
    """Tests for StatisticsSummary dataclass."""

    def test_default_values(self):
        """Test default values for StatisticsSummary."""
        summary = StatisticsSummary()
        assert summary.total_reports == 0
        assert summary.revision_rate == 0.0
        assert summary.per_reviewer_stats == {}
        assert summary.per_modality_stats == {}
        assert summary.high_risk_reviewers == []