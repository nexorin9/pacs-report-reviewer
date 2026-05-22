"""Tests for review workflow storage and statistics."""

import pytest
import json
import tempfile
from pathlib import Path

from src.review_workflow.storage import Storage
from src.review_workflow.session_manager import SessionManager, ReviewSession
from src.review_workflow.state_machine import ReviewStatus
from src.review_workflow.annotation import Annotation, Severity
from datetime import datetime


class TestStorageWithStatistics:
    """Tests for storage with statistics functionality."""

    def test_save_and_load_session(self, tmp_path):
        """Test saving and loading a single session."""
        storage = Storage(storage_dir=str(tmp_path / "sessions"))
        storage.ensure_storage_dir()

        session = ReviewSession(
            session_id="TEST001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Test",
            created_at=datetime(2026, 5, 22, 10, 0, 0),
            updated_at=datetime(2026, 5, 22, 11, 0, 0),
            status=ReviewStatus.PENDING,
        )

        storage.save_session(session)
        loaded = storage.load_session("TEST001")

        assert loaded is not None
        assert loaded.session_id == "TEST001"
        assert loaded.report_id == "RPT001"

    def test_load_nonexistent_session(self, tmp_path):
        """Test loading a session that doesn't exist."""
        storage = Storage(storage_dir=str(tmp_path / "sessions"))
        result = storage.load_session("NONEXISTENT")
        assert result is None

    def test_delete_session(self, tmp_path):
        """Test deleting a session."""
        storage = Storage(storage_dir=str(tmp_path / "sessions"))
        storage.ensure_storage_dir()

        session = ReviewSession(
            session_id="TEST001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Test",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=ReviewStatus.PENDING,
        )

        storage.save_session(session)
        assert storage.load_session("TEST001") is not None

        result = storage.delete_session("TEST001")
        assert result is True
        assert storage.load_session("TEST001") is None

    def test_save_and_load_manager(self, tmp_path):
        """Test saving and loading all sessions via manager."""
        storage = Storage(storage_dir=str(tmp_path / "sessions"))

        manager = SessionManager()
        s1 = manager.create_session("RPT001", "REV001", "Dr. A")
        s2 = manager.create_session("RPT002", "REV002", "Dr. B")

        storage.save_manager(manager)

        loaded_manager = storage.load_manager()
        assert loaded_manager.count_sessions() == 2
        assert loaded_manager.get_session(s1.session_id) is not None
        assert loaded_manager.get_session(s2.session_id) is not None

    def test_import_export_sessions(self, tmp_path):
        """Test importing and exporting sessions."""
        storage = Storage(storage_dir=str(tmp_path / "sessions"))

        sessions_data = {
            "S001": {
                "session_id": "S001",
                "report_id": "RPT001",
                "reviewer_id": "REV001",
                "reviewer_name": "Dr. Test",
                "created_at": "2026-05-22T10:00:00",
                "updated_at": "2026-05-22T10:00:00",
                "status": "pending",
                "annotations": [],
            }
        }

        export_file = tmp_path / "export.json"
        with open(export_file, "w", encoding="utf-8") as f:
            json.dump(sessions_data, f)

        count = storage.import_sessions(str(export_file))
        assert count == 1

        exported = tmp_path / "exported.json"
        storage.export_sessions(str(exported))
        with open(exported, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert "S001" in data

    def test_get_session_count(self, tmp_path):
        """Test getting session count."""
        storage = Storage(storage_dir=str(tmp_path / "sessions"))
        storage.ensure_storage_dir()

        assert storage.get_session_count() == 0

        session = ReviewSession(
            session_id="TEST001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Test",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=ReviewStatus.PENDING,
        )
        storage.save_session(session)

        assert storage.get_session_count() == 1


class TestReviewHistoryTimeline:
    """Tests for review history timeline functionality."""

    def test_session_transition_history(self):
        """Test that session records transition history."""
        session = ReviewSession(
            session_id="TEST001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Test",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=ReviewStatus.PENDING,
        )

        # Start review
        session.transition_to(ReviewStatus.IN_REVIEW)
        # Adopt review
        session.transition_to(ReviewStatus.ADOPTED)

        history = session._state_machine.transition_history
        assert ReviewStatus.PENDING in history
        assert ReviewStatus.IN_REVIEW in history
        assert ReviewStatus.ADOPTED in history

    def test_session_timeline_serialization(self):
        """Test that timeline is preserved in serialization."""
        session = ReviewSession(
            session_id="TEST001",
            report_id="RPT001",
            reviewer_id="REV001",
            reviewer_name="Dr. Test",
            created_at=datetime(2026, 5, 22, 10, 0, 0),
            updated_at=datetime(2026, 5, 22, 12, 0, 0),
            status=ReviewStatus.IN_REVIEW,
        )
        session.transition_to(ReviewStatus.PENDING)
        session.transition_to(ReviewStatus.IN_REVIEW)
        session.transition_to(ReviewStatus.ADOPTED)

        data = session.to_dict()
        loaded = ReviewSession.from_dict(data)

        assert loaded.status == ReviewStatus.ADOPTED

    def test_get_timeline_for_report(self):
        """Test getting full timeline for a report."""
        manager = SessionManager()

        # First review cycle
        s1 = manager.create_session("RPT001", "REV001", "Dr. A")
        s1.transition_to(ReviewStatus.IN_REVIEW)
        s1.transition_to(ReviewStatus.ADOPTED)

        # Second review cycle
        s2 = manager.create_session("RPT001", "REV002", "Dr. B")

        sessions = manager.get_sessions_for_report("RPT001")
        assert len(sessions) == 2

        # Sort by created_at to get chronological order
        timeline = sorted(sessions, key=lambda s: s.created_at)
        assert timeline[0].reviewer_id == "REV001"
        assert timeline[1].reviewer_id == "REV002"


class TestPerReviewerStatistics:
    """Tests for per-reviewer statistics."""

    def test_per_reviewer_stats_from_sessions(self):
        """Test calculating per-reviewer stats from sessions."""
        manager = SessionManager()

        # Reviewer A: 2 reviews, both adopted
        s1 = manager.create_session("RPT001", "REVA", "Dr. A")
        s1.transition_to(ReviewStatus.IN_REVIEW)
        s1.transition_to(ReviewStatus.ADOPTED)

        s2 = manager.create_session("RPT002", "REVA", "Dr. A")
        s2.transition_to(ReviewStatus.IN_REVIEW)
        s2.transition_to(ReviewStatus.ADOPTED)

        # Reviewer B: 1 review, rejected
        s3 = manager.create_session("RPT003", "REVB", "Dr. B")
        s3.transition_to(ReviewStatus.IN_REVIEW)
        s3.transition_to(ReviewStatus.REJECTED)

        # Calculate stats
        all_sessions = manager.get_all_sessions()
        reviewer_stats = {}
        for session in all_sessions:
            rid = session.reviewer_id
            if rid not in reviewer_stats:
                reviewer_stats[rid] = {"total": 0, "adopted": 0, "rejected": 0}
            reviewer_stats[rid]["total"] += 1
            if session.status == ReviewStatus.ADOPTED:
                reviewer_stats[rid]["adopted"] += 1
            elif session.status == ReviewStatus.REJECTED:
                reviewer_stats[rid]["rejected"] += 1

        assert reviewer_stats["REVA"]["total"] == 2
        assert reviewer_stats["REVA"]["adopted"] == 2
        assert reviewer_stats["REVA"]["rejected"] == 0
        assert reviewer_stats["REVB"]["total"] == 1
        assert reviewer_stats["REVB"]["rejected"] == 1

    def test_reviewer_load_calculation(self):
        """Test calculating current load per reviewer."""
        manager = SessionManager()

        # Assign 3 sessions to reviewer A
        manager.create_session("RPT001", "REVA", "Dr. A")
        manager.create_session("RPT002", "REVA", "Dr. A")
        manager.create_session("RPT003", "REVA", "Dr. A")

        # Assign 1 session to reviewer B
        manager.create_session("RPT004", "REVB", "Dr. B")

        # Count active (pending or in_review) sessions per reviewer
        active_sessions = manager.get_sessions_by_status(ReviewStatus.PENDING)
        active_sessions.extend(manager.get_sessions_by_status(ReviewStatus.IN_REVIEW))

        reviewer_load = {}
        for session in active_sessions:
            rid = session.reviewer_id
            reviewer_load[rid] = reviewer_load.get(rid, 0) + 1

        assert reviewer_load["REVA"] == 3
        assert reviewer_load["REVB"] == 1

    def test_adoption_rate_per_reviewer(self):
        """Test calculating adoption rate per reviewer."""
        manager = SessionManager()

        # Reviewer A: 5 reviews, 4 adopted
        for i in range(5):
            s = manager.create_session(f"RPT{i:03d}", "REVA", "Dr. A")
            if i < 4:
                s.transition_to(ReviewStatus.IN_REVIEW)
                s.transition_to(ReviewStatus.ADOPTED)

        # Calculate adoption rate
        sessions = manager.get_all_sessions()
        reviewer_sessions = [s for s in sessions if s.reviewer_id == "REVA"]
        adopted = sum(1 for s in reviewer_sessions if s.status == ReviewStatus.ADOPTED)
        rate = adopted / len(reviewer_sessions) if reviewer_sessions else 0

        assert rate == 0.8  # 4/5 = 80%


class TestPerModalityStatistics:
    """Tests for per-modality statistics."""

    def test_modality_stats_from_reports(self, tmp_path):
        """Test calculating per-modality stats from report data."""
        # Create mock reports with different modalities
        reports_data = [
            {"report_id": "RPT001", "modality": "CT", "status": "adopted"},
            {"report_id": "RPT002", "modality": "CT", "status": "adopted"},
            {"report_id": "RPT003", "modality": "MR", "status": "pending"},
            {"report_id": "RPT004", "modality": "DR", "status": "adopted"},
        ]

        # Group by modality
        modality_stats = {}
        for report in reports_data:
            mod = report["modality"]
            if mod not in modality_stats:
                modality_stats[mod] = {"total": 0, "adopted": 0}
            modality_stats[mod]["total"] += 1
            if report["status"] == "adopted":
                modality_stats[mod]["adopted"] += 1

        assert modality_stats["CT"]["total"] == 2
        assert modality_stats["CT"]["adopted"] == 2
        assert modality_stats["MR"]["total"] == 1
        assert modality_stats["DR"]["total"] == 1

    def test_omission_rate_by_modality(self):
        """Test calculating omission detection rate by modality."""
        # Simulate reports with omissions detected
        reports = [
            {"modality": "CT", "has_omission": True, "detected": True},
            {"modality": "CT", "has_omission": True, "detected": True},
            {"modality": "CT", "has_omission": False, "detected": False},
            {"modality": "MR", "has_omission": True, "detected": False},
            {"modality": "MR", "has_omission": True, "detected": True},
        ]

        # Calculate detection rate per modality
        modality_rates = {}
        for report in reports:
            mod = report["modality"]
            if mod not in modality_rates:
                modality_rates[mod] = {"total_omissions": 0, "detected": 0}
            if report["has_omission"]:
                modality_rates[mod]["total_omissions"] += 1
                if report["detected"]:
                    modality_rates[mod]["detected"] += 1

        assert modality_rates["CT"]["total_omissions"] == 2
        assert modality_rates["CT"]["detected"] == 2  # 100% detection
        assert modality_rates["MR"]["detected"] == 1  # 50% detection