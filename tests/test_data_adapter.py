"""Unit tests for data adapter module."""

import pytest
from datetime import datetime

from src.data_adapter.models import (
    PACSReport, ReviewSession, ReviewAnnotation,
    ReviewStatus, Severity, ChangeType
)
from src.data_adapter.loader import DataLoader, load_from_json
from src.data_adapter.field_normalizer import FieldNormalizer, normalize_fields


class TestPACSReport:
    """Tests for PACSReport model."""

    def test_create_report(self):
        """Test creating a basic report."""
        report = PACSReport(
            report_id="RPT001",
            patient_id="P001",
            doctor_id="D001",
            doctor_name="Dr. Zhang",
            report_time=datetime(2024, 1, 15, 10, 30),
            modality="CT",
            department="Radiology",
            description="No abnormalities found.",
            conclusion="Normal study"
        )
        assert report.report_id == "RPT001"
        assert report.modality == "CT"
        assert report.status == ReviewStatus.PENDING

    def test_report_to_dict(self):
        """Test serialization to dictionary."""
        report = PACSReport(
            report_id="RPT001",
            patient_id="P001",
            doctor_id="D001",
            doctor_name="Dr. Zhang",
            report_time=datetime(2024, 1, 15, 10, 30),
            modality="CT",
            department="Radiology",
            description="No abnormalities found.",
            conclusion="Normal study"
        )
        d = report.to_dict()
        assert d["report_id"] == "RPT001"
        assert d["status"] == "pending"

    def test_report_from_dict(self):
        """Test deserialization from dictionary."""
        data = {
            "report_id": "RPT001",
            "patient_id": "P001",
            "doctor_id": "D001",
            "doctor_name": "Dr. Zhang",
            "report_time": "2024-01-15T10:30:00",
            "modality": "CT",
            "department": "Radiology",
            "description": "No abnormalities found.",
            "conclusion": "Normal study",
            "status": "pending"
        }
        report = PACSReport.from_dict(data)
        assert report.report_id == "RPT001"
        assert report.status == ReviewStatus.PENDING


class TestReviewAnnotation:
    """Tests for ReviewAnnotation model."""

    def test_create_annotation(self):
        """Test creating an annotation."""
        annotation = ReviewAnnotation(
            annotation_id="ANN001",
            report_id="RPT001",
            reviewer_id="R001",
            reviewer_name="Dr. Li",
            created_at=datetime(2024, 1, 15, 11, 0),
            location_start=10,
            location_end=50,
            annotation_text="Possible missed finding",
            category="omission",
            severity=Severity.MEDIUM,
            comment="Please review this area"
        )
        assert annotation.annotation_id == "ANN001"
        assert annotation.severity == Severity.MEDIUM

    def test_annotation_to_dict(self):
        """Test annotation serialization."""
        annotation = ReviewAnnotation(
            annotation_id="ANN001",
            report_id="RPT001",
            reviewer_id="R001",
            reviewer_name="Dr. Li",
            created_at=datetime(2024, 1, 15, 11, 0),
            location_start=10,
            location_end=50,
            annotation_text="Possible missed finding",
            category="omission",
            severity=Severity.MEDIUM,
            comment="Please review"
        )
        d = annotation.to_dict()
        assert d["severity"] == "medium"


class TestReviewSession:
    """Tests for ReviewSession model."""

    def test_create_session(self):
        """Test creating a review session."""
        session = ReviewSession(
            session_id="S001",
            report_id="RPT001",
            reviewer_id="R001",
            reviewer_name="Dr. Li",
            created_at=datetime(2024, 1, 15, 11, 0),
            updated_at=datetime(2024, 1, 15, 11, 30),
            status=ReviewStatus.IN_REVIEW
        )
        assert session.session_id == "S001"
        assert session.status == ReviewStatus.IN_REVIEW

    def test_session_with_annotations(self):
        """Test session with annotations."""
        annotation = ReviewAnnotation(
            annotation_id="ANN001",
            report_id="RPT001",
            reviewer_id="R001",
            reviewer_name="Dr. Li",
            created_at=datetime(2024, 1, 15, 11, 0),
            location_start=10,
            location_end=50,
            annotation_text="Finding",
            category="omission",
            severity=Severity.MEDIUM,
            comment="Comment"
        )
        session = ReviewSession(
            session_id="S001",
            report_id="RPT001",
            reviewer_id="R001",
            reviewer_name="Dr. Li",
            created_at=datetime(2024, 1, 15, 11, 0),
            updated_at=datetime(2024, 1, 15, 11, 30),
            status=ReviewStatus.IN_REVIEW,
            annotations=[annotation]
        )
        assert len(session.annotations) == 1


class TestFieldNormalizer:
    """Tests for FieldNormalizer."""

    def test_normalize_modality(self):
        """Test modality normalization."""
        assert FieldNormalizer.normalize_modality("ct") == "CT"
        assert FieldNormalizer.normalize_modality("MRI") == "MR"
        assert FieldNormalizer.normalize_modality("X-RAY") == "XR"
        assert FieldNormalizer.normalize_modality("unknown") == "UNKNOWN"

    def test_normalize_status(self):
        """Test status normalization."""
        assert FieldNormalizer.normalize_status("pending") == ReviewStatus.PENDING
        assert FieldNormalizer.normalize_status("approved") == ReviewStatus.ADOPTED
        assert FieldNormalizer.normalize_status("rejected") == ReviewStatus.REJECTED

    def test_normalize_datetime(self):
        """Test datetime normalization."""
        dt = FieldNormalizer.normalize_datetime("2024-01-15T10:30:00")
        assert dt == datetime(2024, 1, 15, 10, 30, 0)

        dt2 = FieldNormalizer.normalize_datetime("2024-01-15")
        assert dt2 == datetime(2024, 1, 15, 0, 0, 0)

        assert FieldNormalizer.normalize_datetime(None) is None

    def test_normalize_report(self):
        """Test full report normalization."""
        report = {
            "modality": "mri",
            "status": "approved",
            "report_time": "2024-01-15T10:30:00"
        }
        normalized = FieldNormalizer.normalize_report(report)
        assert normalized["modality"] == "MR"
        assert normalized["status"] == ReviewStatus.ADOPTED


class TestDataLoader:
    """Tests for DataLoader."""

    def test_loader_initialization(self):
        """Test loader can be initialized."""
        loader = DataLoader("data")
        assert loader.data_dir.name == "data"


def test_normalize_fields_convenience():
    """Test the convenience function."""
    report = {"modality": "Ct", "status": "pending"}
    normalized = normalize_fields(report)
    assert normalized["modality"] == "CT"
    assert normalized["status"] == ReviewStatus.PENDING


if __name__ == "__main__":
    pytest.main([__file__, "-v"])