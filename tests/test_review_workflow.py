"""Unit tests for review workflow module."""

import pytest
from datetime import datetime
from src.review_workflow.state_machine import (
    ReviewStateMachine,
    ReviewStatus,
    InvalidTransitionError,
)
from src.review_workflow.annotation import (
    Annotation,
    AnnotationCreate,
    Severity,
    AnnotationCategory,
)
from src.review_workflow.session_manager import ReviewSession, SessionManager
from src.review_workflow.reviewer import Reviewer, ReviewerAssignment
from src.review_workflow.storage import Storage
import tempfile
import os


class TestReviewStateMachine:
    """Tests for ReviewStateMachine."""

    def test_initial_status(self):
        """Test initial status is PENDING."""
        sm = ReviewStateMachine()
        assert sm.current_status == ReviewStatus.PENDING

    def test_valid_transition_pending_to_in_review(self):
        """Test PENDING -> IN_REVIEW transition."""
        sm = ReviewStateMachine()
        sm.transition(ReviewStatus.IN_REVIEW)
        assert sm.current_status == ReviewStatus.IN_REVIEW

    def test_valid_transition_in_review_to_adopted(self):
        """Test IN_REVIEW -> ADOPTED transition."""
        sm = ReviewStateMachine(initial_status=ReviewStatus.IN_REVIEW)
        sm.transition(ReviewStatus.ADOPTED)
        assert sm.current_status == ReviewStatus.ADOPTED

    def test_valid_transition_in_review_to_rejected(self):
        """Test IN_REVIEW -> REJECTED transition."""
        sm = ReviewStateMachine(initial_status=ReviewStatus.IN_REVIEW)
        sm.transition(ReviewStatus.REJECTED)
        assert sm.current_status == ReviewStatus.REJECTED

    def test_invalid_transition_pending_to_adopted(self):
        """Test invalid PENDING -> ADOPTED transition raises error."""
        sm = ReviewStateMachine()
        with pytest.raises(InvalidTransitionError):
            sm.transition(ReviewStatus.ADOPTED)

    def test_invalid_transition_adopted_to_in_review(self):
        """Test invalid ADOPTED -> IN_REVIEW transition raises error."""
        sm = ReviewStateMachine(initial_status=ReviewStatus.ADOPTED)
        with pytest.raises(InvalidTransitionError):
            sm.transition(ReviewStatus.IN_REVIEW)

    def test_get_available_transitions_from_pending(self):
        """Test available transitions from PENDING."""
        sm = ReviewStateMachine()
        available = sm.get_available_transitions()
        assert available == [ReviewStatus.IN_REVIEW]

    def test_get_available_transitions_from_in_review(self):
        """Test available transitions from IN_REVIEW."""
        sm = ReviewStateMachine(initial_status=ReviewStatus.IN_REVIEW)
        available = sm.get_available_transitions()
        assert ReviewStatus.ADOPTED in available
        assert ReviewStatus.REJECTED in available
        assert ReviewStatus.PENDING in available

    def test_transition_history(self):
        """Test transition history is recorded."""
        sm = ReviewStateMachine()
        sm.transition(ReviewStatus.IN_REVIEW)
        sm.transition(ReviewStatus.ADOPTED)
        assert sm.transition_history == [
            ReviewStatus.PENDING,
            ReviewStatus.IN_REVIEW,
            ReviewStatus.ADOPTED,
        ]


class TestAnnotation:
    """Tests for Annotation data model."""

    def test_annotation_to_dict(self):
        """Test annotation serialization."""
        ann = Annotation(
            annotation_id="ANN001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            created_at=datetime(2024, 1, 15, 10, 30),
            location_start=0,
            location_end=100,
            annotation_text="Possible omission",
            category="omission",
            severity=Severity.HIGH,
            comment="Should check liver",
            reference="Radiology handbook p.50",
        )
        data = ann.to_dict()
        assert data["annotation_id"] == "ANN001"
        assert data["severity"] == "high"
        assert data["category"] == "omission"

    def test_annotation_from_dict(self):
        """Test annotation deserialization."""
        data = {
            "annotation_id": "ANN001",
            "report_id": "RPT001",
            "reviewer_id": "REV001",
            "reviewer_name": "Dr. Smith",
            "created_at": "2024-01-15T10:30:00",
            "location_start": 0,
            "location_end": 100,
            "annotation_text": "Possible omission",
            "category": "omission",
            "severity": "high",
            "comment": "Should check liver",
            "reference": "Radiology handbook p.50",
        }
        ann = Annotation.from_dict(data)
        assert ann.annotation_id == "ANN001"
        assert ann.severity == Severity.HIGH

    def test_annotation_create_to_annotation(self):
        """Test AnnotationCreate to Annotation conversion."""
        create = AnnotationCreate(
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            location_start=0,
            location_end=100,
            annotation_text="Possible omission",
            category="omission",
            severity="high",
            comment="Should check liver",
        )
        ann = create.to_annotation("ANN001")
        assert ann.annotation_id == "ANN001"
        assert ann.report_id == "RPT001"


class TestReviewSession:
    """Tests for ReviewSession."""

    def test_session_creation(self):
        """Test session creation with auto state machine."""
        session = ReviewSession(
            session_id="S001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=ReviewStatus.PENDING,
        )
        assert session.status == ReviewStatus.PENDING
        assert session._state_machine is not None

    def test_session_add_annotation(self):
        """Test adding annotation to session."""
        session = ReviewSession(
            session_id="S001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=ReviewStatus.PENDING,
        )
        ann = Annotation(
            annotation_id="ANN001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            created_at=datetime.now(),
            location_start=0,
            location_end=100,
            annotation_text="Test",
            category="omission",
            severity=Severity.MEDIUM,
            comment="Test comment",
        )
        session.add_annotation(ann)
        assert len(session.annotations) == 1
        assert session.annotations[0].annotation_id == "ANN001"

    def test_session_remove_annotation(self):
        """Test removing annotation from session."""
        session = ReviewSession(
            session_id="S001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=ReviewStatus.PENDING,
        )
        ann = Annotation(
            annotation_id="ANN001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            created_at=datetime.now(),
            location_start=0,
            location_end=100,
            annotation_text="Test",
            category="omission",
            severity=Severity.MEDIUM,
            comment="Test comment",
        )
        session.add_annotation(ann)
        assert session.remove_annotation("ANN001") is True
        assert len(session.annotations) == 0

    def test_session_transition_to(self):
        """Test session status transition."""
        session = ReviewSession(
            session_id="S001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=ReviewStatus.PENDING,
        )
        session.transition_to(ReviewStatus.IN_REVIEW)
        assert session.status == ReviewStatus.IN_REVIEW

    def test_session_to_dict_from_dict(self):
        """Test session serialization and deserialization."""
        now = datetime.now()
        session = ReviewSession(
            session_id="S001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            created_at=now,
            updated_at=now,
            status=ReviewStatus.PENDING,
        )
        data = session.to_dict()
        restored = ReviewSession.from_dict(data)
        assert restored.session_id == session.session_id
        assert restored.report_id == session.report_id


class TestSessionManager:
    """Tests for SessionManager."""

    def test_create_session(self):
        """Test session creation via manager."""
        manager = SessionManager()
        session = manager.create_session(
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
        )
        assert session.report_id == "RPT001"
        assert session.reviewer_id == "REV001"
        assert session.status == ReviewStatus.PENDING

    def test_get_session(self):
        """Test getting session by ID."""
        manager = SessionManager()
        session = manager.create_session(
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            session_id="S001",
        )
        retrieved = manager.get_session("S001")
        assert retrieved is not None
        assert retrieved.session_id == "S001"

    def test_get_sessions_for_report(self):
        """Test getting all sessions for a report."""
        manager = SessionManager()
        manager.create_session(
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            session_id="S001",
        )
        manager.create_session(
            report_id="RPT001",
            reviewer_id="REV002",
            reviewer_name="Dr. Jones",
            session_id="S002",
        )
        sessions = manager.get_sessions_for_report("RPT001")
        assert len(sessions) == 2

    def test_get_sessions_by_status(self):
        """Test filtering sessions by status."""
        manager = SessionManager()
        manager.create_session(
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            session_id="S001",
        )
        s2 = manager.create_session(
            report_id="RPT002",
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            session_id="S002",
        )
        s2.transition_to(ReviewStatus.IN_REVIEW)
        sessions = manager.get_sessions_by_status(ReviewStatus.IN_REVIEW)
        assert len(sessions) == 1
        assert sessions[0].session_id == "S002"


class TestReviewerAssignment:
    """Tests for ReviewerAssignment."""

    def test_register_and_get_reviewer(self):
        """Test registering and retrieving a reviewer."""
        assignment = ReviewerAssignment()
        reviewer = Reviewer(
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            seniority="senior",
            department="Radiology",
        )
        assignment.register_reviewer(reviewer)
        retrieved = assignment.get_reviewer("REV001")
        assert retrieved is not None
        assert retrieved.reviewer_name == "Dr. Smith"

    def test_assign_reviewer(self):
        """Test assigning a reviewer to a report."""
        assignment = ReviewerAssignment()
        reviewer = Reviewer(
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            seniority="senior",
            department="Radiology",
            max_concurrent_reviews=2,
        )
        assignment.register_reviewer(reviewer)
        result = assignment.assign_reviewer("RPT001", "REV001")
        assert result is True
        assert assignment.get_assigned_reviewer("RPT001") == "REV001"

    def test_assign_reviewer_exceeds_load(self):
        """Test that assignment fails when reviewer is at max load."""
        assignment = ReviewerAssignment()
        reviewer = Reviewer(
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            seniority="senior",
            department="Radiology",
            max_concurrent_reviews=1,
        )
        assignment.register_reviewer(reviewer)
        assignment.assign_reviewer("RPT001", "REV001")
        result = assignment.assign_reviewer("RPT002", "REV001")
        assert result is False

    def test_get_available_reviewers(self):
        """Test getting available reviewers."""
        assignment = ReviewerAssignment()
        r1 = Reviewer(
            reviewer_id="REV001",
            reviewer_name="Dr. Smith",
            seniority="senior",
            department="Radiology",
            max_concurrent_reviews=1,
        )
        r2 = Reviewer(
            reviewer_id="REV002",
            reviewer_name="Dr. Jones",
            seniority="mid",
            department="Radiology",
            max_concurrent_reviews=5,
        )
        assignment.register_reviewer(r1)
        assignment.register_reviewer(r2)
        assignment.assign_reviewer("RPT001", "REV001")  # r1 at capacity
        available = assignment.get_available_reviewers()
        assert len(available) == 1
        assert available[0].reviewer_id == "REV002"


class TestStorage:
    """Tests for Storage."""

    def test_save_and_load_session(self):
        """Test saving and loading a session."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage = Storage(storage_dir=tmpdir)
            session = ReviewSession(
                session_id="S001",
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. Smith",
                created_at=datetime.now(),
                updated_at=datetime.now(),
                status=ReviewStatus.PENDING,
            )
            storage.save_session(session)
            loaded = storage.load_session("S001")
            assert loaded is not None
            assert loaded.session_id == "S001"
            assert loaded.report_id == "RPT001"

    def test_load_nonexistent_session(self):
        """Test loading a session that doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage = Storage(storage_dir=tmpdir)
            loaded = storage.load_session("NONEXISTENT")
            assert loaded is None

    def test_delete_session(self):
        """Test deleting a session."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage = Storage(storage_dir=tmpdir)
            session = ReviewSession(
                session_id="S001",
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. Smith",
                created_at=datetime.now(),
                updated_at=datetime.now(),
                status=ReviewStatus.PENDING,
            )
            storage.save_session(session)
            assert storage.delete_session("S001") is True
            assert storage.load_session("S001") is None

    def test_save_and_load_manager(self):
        """Test saving and loading a session manager."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage = Storage(storage_dir=tmpdir)
            manager = SessionManager()
            manager.create_session(
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. Smith",
                session_id="S001",
            )
            manager.create_session(
                report_id="RPT002",
                reviewer_id="REV002",
                reviewer_name="Dr. Jones",
                session_id="S002",
            )
            storage.save_manager(manager)

            loaded_manager = storage.load_manager()
            assert loaded_manager.get_session("S001") is not None
            assert loaded_manager.get_session("S002") is not None
            assert loaded_manager.count_sessions() == 2

    def test_import_export_sessions(self):
        """Test importing and exporting sessions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage = Storage(storage_dir=tmpdir)
            export_file = os.path.join(tmpdir, "exported.json")

            manager = SessionManager()
            manager.create_session(
                report_id="RPT001",
                reviewer_id="REV001",
                reviewer_name="Dr. Smith",
                session_id="S001",
            )
            storage.save_manager(manager)
            storage.export_sessions(export_file)

            storage2 = Storage(storage_dir=os.path.join(tmpdir, "2"))
            count = storage2.import_sessions(export_file)
            assert count == 1
            assert storage2.get_session_count() == 1