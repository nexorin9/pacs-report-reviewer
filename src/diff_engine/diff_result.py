"""Diff result data models."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class ChangeType(Enum):
    """Classification of changes in diff."""
    NEW_FINDING = "new_finding"
    DELETED_FINDING = "deleted_finding"
    CONCLUSION_FIX = "conclusion_fix"
    DATA_FIX = "data_fix"
    NO_CHANGE = "no_change"


@dataclass
class DiffPosition:
    """Position information for a diff line."""
    line_number_old: Optional[int] = None
    line_number_new: Optional[int] = None
    offset_old: int = 0
    offset_new: int = 0


@dataclass
class DiffLine:
    """Represents a single line in a diff."""
    text: str
    line_type: str  # "added", "removed", "unchanged", "modified"
    position: DiffPosition = field(default_factory=DiffPosition)
    change_type: ChangeType = ChangeType.NO_CHANGE


@dataclass
class DiffResult:
    """Result of comparing two reports."""
    report_id: str
    original_text: str
    revised_text: str
    lines: List[DiffLine] = field(default_factory=list)
    summary: dict = field(default_factory=dict)

    def add_line(self, line: DiffLine):
        """Add a diff line to result."""
        self.lines.append(line)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "report_id": self.report_id,
            "original_text": self.original_text,
            "revised_text": self.revised_text,
            "lines": [
                {
                    "text": line.text,
                    "line_type": line.line_type,
                    "position": {
                        "line_number_old": line.position.line_number_old,
                        "line_number_new": line.position.line_number_new,
                    },
                    "change_type": line.change_type.value,
                }
                for line in self.lines
            ],
            "summary": self.summary,
        }