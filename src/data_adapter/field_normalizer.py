"""Field normalizer for standardizing PACS report fields."""

from datetime import datetime
from typing import Dict, Any, Optional

from .models import PACSReport, ReviewStatus


class FieldNormalizer:
    """Normalizes field names and values for consistency."""

    # Standard modality codes
    MODALITY_MAP = {
        "CT": "CT",
        "MR": "MR",
        "MRI": "MR",
        "DR": "DR",
        "XR": "XR",
        "XRAY": "XR",
        "X-RAY": "XR",
        "CR": "DR",
        "US": "US",
        "ULTRASOUND": "US",
        "NM": "NM",
        "PET": "PET",
    }

    # Standard status values
    STATUS_MAP = {
        "pending": ReviewStatus.PENDING,
        "wait": ReviewStatus.PENDING,
        "waiting": ReviewStatus.PENDING,
        "in_review": ReviewStatus.IN_REVIEW,
        "reviewing": ReviewStatus.IN_REVIEW,
        "adopted": ReviewStatus.ADOPTED,
        "approved": ReviewStatus.ADOPTED,
        "accepted": ReviewStatus.ADOPTED,
        "rejected": ReviewStatus.REJECTED,
        "denied": ReviewStatus.REJECTED,
    }

    @classmethod
    def normalize_modality(cls, modality: str) -> str:
        """Normalize modality code.

        Args:
            modality: Raw modality string

        Returns:
            Standardized modality code
        """
        if not modality:
            return "UNKNOWN"
        upper = modality.upper().strip()
        return cls.MODALITY_MAP.get(upper, upper)

    @classmethod
    def normalize_status(cls, status: str) -> ReviewStatus:
        """Normalize status string.

        Args:
            status: Raw status string

        Returns:
            ReviewStatus enum value
        """
        if isinstance(status, ReviewStatus):
            return status
        if not status:
            return ReviewStatus.PENDING
        lower = status.lower().strip()
        return cls.STATUS_MAP.get(lower, ReviewStatus.PENDING)

    @classmethod
    def normalize_datetime(cls, dt: Any) -> Optional[datetime]:
        """Normalize datetime from various formats.

        Args:
            dt: Datetime in string or datetime format

        Returns:
            Normalized datetime or None
        """
        if dt is None:
            return None
        if isinstance(dt, datetime):
            return dt
        if isinstance(dt, str):
            # Try various common formats
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y/%m/%d %H:%M:%S",
                "%Y-%m-%d",
                "%Y/%m/%d",
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(dt, fmt)
                except ValueError:
                    continue
        return None

    @classmethod
    def normalize_report(cls, report: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize all fields in a report dictionary.

        Args:
            report: Raw report dictionary

        Returns:
            Normalized report dictionary
        """
        normalized = report.copy()

        # Normalize modality
        if "modality" in normalized:
            normalized["modality"] = cls.normalize_modality(normalized["modality"])

        # Normalize status
        if "status" in normalized:
            normalized["status"] = cls.normalize_status(normalized["status"])

        # Normalize datetime fields
        for dt_field in ["report_time", "revision_time", "created_at", "updated_at"]:
            if dt_field in normalized and normalized[dt_field]:
                normalized[dt_field] = cls.normalize_datetime(normalized[dt_field])

        return normalized

    @classmethod
    def normalize_field(cls, field_name: str, value: Any) -> Any:
        """Normalize a single field.

        Args:
            field_name: Name of the field
            value: Raw value

        Returns:
            Normalized value
        """
        if field_name == "modality":
            return cls.normalize_modality(value)
        elif field_name in ("status", "review_status"):
            return cls.normalize_status(value)
        elif field_name in ("report_time", "revision_time", "created_at", "updated_at"):
            return cls.normalize_datetime(value)
        else:
            return value


def normalize_fields(report: Dict[str, Any]) -> Dict[str, Any]:
    """Convenience function to normalize all fields in a report.

    Args:
        report: Raw report dictionary

    Returns:
        Normalized report dictionary
    """
    return FieldNormalizer.normalize_report(report)