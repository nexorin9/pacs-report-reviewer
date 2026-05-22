"""Review annotation data models."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Severity(Enum):
    """Annotation severity level."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AnnotationCategory(Enum):
    """Categories for review annotations."""
    OMISSION = "omission"
    CONTRADICTION = "contradiction"
    DATA_ERROR = "data_error"
    NORMAL_VARIANT = "normal_variant"
    OTHER = "other"


@dataclass
class Annotation:
    """Represents an annotation on a report during review."""
    annotation_id: str
    report_id: str
    reviewer_id: str
    reviewer_name: str
    created_at: datetime
    location_start: int
    location_end: int
    annotation_text: str
    category: str
    severity: Severity
    comment: str
    reference: Optional[str] = None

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
    def from_dict(cls, data: dict) -> "Annotation":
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
class AnnotationCreate:
    """Data required to create a new annotation."""
    report_id: str
    reviewer_id: str
    reviewer_name: str
    location_start: int
    location_end: int
    annotation_text: str
    category: str
    severity: str
    comment: str
    reference: Optional[str] = None

    def to_annotation(self, annotation_id: str) -> Annotation:
        """Create an Annotation instance from this data.

        Args:
            annotation_id: Unique ID for the annotation.

        Returns:
            A new Annotation instance.
        """
        return Annotation(
            annotation_id=annotation_id,
            report_id=self.report_id,
            reviewer_id=self.reviewer_id,
            reviewer_name=self.reviewer_name,
            created_at=datetime.now(),
            location_start=self.location_start,
            location_end=self.location_end,
            annotation_text=self.annotation_text,
            category=self.category,
            severity=Severity(self.severity),
            comment=self.comment,
            reference=self.reference,
        )