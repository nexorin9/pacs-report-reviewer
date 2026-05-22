"""Data models for PACS reports and review sessions."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class ReviewStatus(Enum):
    """Review status enumeration."""
    PENDING = "pending"
    IN_REVIEW = "in_review"
    ADOPTED = "adopted"
    REJECTED = "rejected"


class Severity(Enum):
    """Annotation severity level."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ChangeType(Enum):
    """Type of change in a report revision."""
    NEW_FINDING = "new_finding"
    DELETED_FINDING = "deleted_finding"
    CONCLUSION_FIX = "conclusion_fix"
    DATA_FIX = "data_fix"
    NONE = "none"


@dataclass
class PACSReport:
    """Represents a PACS imaging report."""
    report_id: str
    patient_id: str
    doctor_id: str
    doctor_name: str
    report_time: datetime
    modality: str  # CT, MR, DR, XR, etc.
    department: str
    description: str
    conclusion: str
    revision: Optional[str] = None
    revision_time: Optional[datetime] = None
    revised_by: Optional[str] = None
    status: ReviewStatus = ReviewStatus.PENDING

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "report_id": self.report_id,
            "patient_id": self.patient_id,
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor_name,
            "report_time": self.report_time.isoformat() if self.report_time else None,
            "modality": self.modality,
            "department": self.department,
            "description": self.description,
            "conclusion": self.conclusion,
            "revision": self.revision,
            "revision_time": self.revision_time.isoformat() if self.revision_time else None,
            "revised_by": self.revised_by,
            "status": self.status.value if isinstance(self.status, ReviewStatus) else self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PACSReport":
        """Create instance from dictionary."""
        report_time = data.get("report_time")
        if isinstance(report_time, str):
            report_time = datetime.fromisoformat(report_time)

        revision_time = data.get("revision_time")
        if isinstance(revision_time, str):
            revision_time = datetime.fromisoformat(revision_time)

        status = data.get("status", "pending")
        if isinstance(status, str):
            status = ReviewStatus(status)

        return cls(
            report_id=data["report_id"],
            patient_id=data["patient_id"],
            doctor_id=data["doctor_id"],
            doctor_name=data.get("doctor_name", ""),
            report_time=report_time,
            modality=data["modality"],
            department=data.get("department", ""),
            description=data.get("description", ""),
            conclusion=data.get("conclusion", ""),
            revision=data.get("revision"),
            revision_time=revision_time,
            revised_by=data.get("revised_by"),
            status=status,
        )


@dataclass
class ReviewAnnotation:
    """Represents an annotation on a report during review."""
    annotation_id: str
    report_id: str
    reviewer_id: str
    reviewer_name: str
    created_at: datetime
    location_start: int
    location_end: int
    annotation_text: str
    category: str  # e.g., "omission", "contradiction", "data_error"
    severity: Severity
    comment: str
    reference: Optional[str] = None  # Reference to standard/guide

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "annotation_id": self.annotation_id,
            "report_id": self.report_id,
            "reviewer_id": self.reviewer_id,
            "reviewer_name": self.reviewer_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "location_start": self.location_start,
            "location_end": self.location_end,
            "annotation_text": self.annotation_text,
            "category": self.category,
            "severity": self.severity.value if isinstance(self.severity, Severity) else self.severity,
            "comment": self.comment,
            "reference": self.reference,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ReviewAnnotation":
        """Create instance from dictionary."""
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)

        severity = data.get("severity", "medium")
        if isinstance(severity, str):
            severity = Severity(severity)

        return cls(
            annotation_id=data["annotation_id"],
            report_id=data["report_id"],
            reviewer_id=data["reviewer_id"],
            reviewer_name=data.get("reviewer_name", ""),
            created_at=created_at,
            location_start=data["location_start"],
            location_end=data["location_end"],
            annotation_text=data.get("annotation_text", ""),
            category=data.get("category", ""),
            severity=severity,
            comment=data.get("comment", ""),
            reference=data.get("reference"),
        )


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
    annotations: list = field(default_factory=list)
    final_decision: Optional[str] = None  # "adopted" or "rejected"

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
                annotations.append(ReviewAnnotation.from_dict(a))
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