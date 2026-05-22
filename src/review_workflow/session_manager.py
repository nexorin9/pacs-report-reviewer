"""Review session manager for creating and managing review sessions."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional
import uuid

from .state_machine import ReviewStateMachine, ReviewStatus
from .annotation import Annotation, AnnotationCreate


@dataclass
class ReviewSession:
    """Represents a review session for a report."""
    session_id: str
    report_id: str
    reviewer_id: str
    reviewer_name: str
    created_at: datetime
    updated_at: datetime
    status: ReviewStatus
    annotations: List[Annotation] = field(default_factory=list)
    final_decision: Optional[str] = None
    _state_machine: Optional[ReviewStateMachine] = field(default=None, repr=False)

    def __post_init__(self):
        """Initialize state machine if not provided."""
        if self._state_machine is None:
            self._state_machine = ReviewStateMachine(initial_status=self.status)

    def add_annotation(self, annotation: Annotation) -> None:
        """Add an annotation to this session.

        Args:
            annotation: The annotation to add.
        """
        self.annotations.append(annotation)
        self.updated_at = datetime.now()

    def remove_annotation(self, annotation_id: str) -> bool:
        """Remove an annotation from this session.

        Args:
            annotation_id: ID of the annotation to remove.

        Returns:
            True if annotation was found and removed, False otherwise.
        """
        for i, ann in enumerate(self.annotations):
            if ann.annotation_id == annotation_id:
                self.annotations.pop(i)
                self.updated_at = datetime.now()
                return True
        return False

    def transition_to(self, target_status: ReviewStatus) -> None:
        """Transition the session to a new status.

        Args:
            target_status: The target status.

        Raises:
            InvalidTransitionError: If the transition is invalid.
        """
        self._state_machine.transition(target_status)
        self.status = target_status
        self.updated_at = datetime.now()

    def can_transition_to(self, target_status: ReviewStatus) -> bool:
        """Check if session can transition to target status.

        Args:
            target_status: The target status.

        Returns:
            True if transition is valid.
        """
        return self._state_machine.can_transition(target_status)

    def get_available_transitions(self) -> List[ReviewStatus]:
        """Get available status transitions.

        Returns:
            List of valid target statuses.
        """
        return self._state_machine.get_available_transitions()

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "session_id": self.session_id,
            "report_id": self.report_id,
            "reviewer_id": self.reviewer_id,
            "reviewer_name": self.reviewer_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "status": self.status.value if isinstance(self.status, ReviewStatus) else self.status,
            "annotations": [a.to_dict() if hasattr(a, "to_dict") else a for a in self.annotations],
            "final_decision": self.final_decision,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ReviewSession":
        """Create instance from dictionary."""
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)

        updated_at = data.get("updated_at")
        if isinstance(updated_at, str):
            updated_at = datetime.fromisoformat(updated_at)

        status = data.get("status", "pending")
        if isinstance(status, str):
            status = ReviewStatus(status)

        annotations = []
        for a in data.get("annotations", []):
            if isinstance(a, dict):
                annotations.append(Annotation.from_dict(a))
            else:
                annotations.append(a)

        return cls(
            session_id=data["session_id"],
            report_id=data["report_id"],
            reviewer_id=data["reviewer_id"],
            reviewer_name=data.get("reviewer_name", ""),
            created_at=created_at,
            updated_at=updated_at,
            status=status,
            annotations=annotations,
            final_decision=data.get("final_decision"),
        )


class SessionManager:
    """Manager for review sessions."""

    def __init__(self):
        """Initialize the session manager."""
        self._sessions: Dict[str, ReviewSession] = {}
        self._report_sessions: Dict[str, List[str]] = {}  # report_id -> list of session_ids

    def create_session(
        self,
        report_id: str,
        reviewer_id: str,
        reviewer_name: str,
        session_id: Optional[str] = None,
    ) -> ReviewSession:
        """Create a new review session.

        Args:
            report_id: ID of the report being reviewed.
            reviewer_id: ID of the reviewer.
            reviewer_name: Name of the reviewer.
            session_id: Optional session ID. Auto-generated if not provided.

        Returns:
            The created ReviewSession instance.
        """
        if session_id is None:
            session_id = str(uuid.uuid4())

        now = datetime.now()
        session = ReviewSession(
            session_id=session_id,
            report_id=report_id,
            reviewer_id=reviewer_id,
            reviewer_name=reviewer_name,
            created_at=now,
            updated_at=now,
            status=ReviewStatus.PENDING,
        )

        self._sessions[session_id] = session

        if report_id not in self._report_sessions:
            self._report_sessions[report_id] = []
        self._report_sessions[report_id].append(session_id)

        return session

    def get_session(self, session_id: str) -> Optional[ReviewSession]:
        """Get a session by ID.

        Args:
            session_id: The session ID.

        Returns:
            The session if found, None otherwise.
        """
        return self._sessions.get(session_id)

    def get_sessions_for_report(self, report_id: str) -> List[ReviewSession]:
        """Get all sessions for a specific report.

        Args:
            report_id: The report ID.

        Returns:
            List of sessions for the report.
        """
        session_ids = self._report_sessions.get(report_id, [])
        return [self._sessions[sid] for sid in session_ids if sid in self._sessions]

    def get_all_sessions(self) -> List[ReviewSession]:
        """Get all sessions.

        Returns:
            List of all sessions.
        """
        return list(self._sessions.values())

    def get_sessions_by_status(self, status: ReviewStatus) -> List[ReviewSession]:
        """Get all sessions with a specific status.

        Args:
            status: The status to filter by.

        Returns:
            List of matching sessions.
        """
        return [s for s in self._sessions.values() if s.status == status]

    def save_session(self, session: ReviewSession) -> None:
        """Save or update a session.

        Args:
            session: The session to save.
        """
        self._sessions[session.session_id] = session

    def delete_session(self, session_id: str) -> bool:
        """Delete a session.

        Args:
            session_id: The session ID to delete.

        Returns:
            True if session was deleted, False if not found.
        """
        if session_id not in self._sessions:
            return False

        session = self._sessions[session_id]
        del self._sessions[session_id]

        if session.report_id in self._report_sessions:
            if session_id in self._report_sessions[session.report_id]:
                self._report_sessions[session.report_id].remove(session_id)

        return True

    def count_sessions(self) -> int:
        """Get total number of sessions.

        Returns:
            Total session count.
        """
        return len(self._sessions)