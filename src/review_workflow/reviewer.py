"""Reviewer assignment logic."""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Reviewer:
    """Represents a reviewer in the system."""
    reviewer_id: str
    reviewer_name: str
    seniority: str  # "junior", "mid", "senior"
    department: str
    max_concurrent_reviews: int = 5

    def can_accept_review(self, current_load: int) -> bool:
        """Check if reviewer can accept more reviews.

        Args:
            current_load: Current number of active reviews.

        Returns:
            True if reviewer can accept more.
        """
        return current_load < self.max_concurrent_reviews


class ReviewerAssignment:
    """Logic for assigning reviewers to reports."""

    def __init__(self):
        """Initialize the assignment logic."""
        self._reviewers: Dict[str, Reviewer] = {}
        self._active_reviews: Dict[str, str] = {}  # report_id -> reviewer_id

    def register_reviewer(self, reviewer: Reviewer) -> None:
        """Register a reviewer.

        Args:
            reviewer: The reviewer to register.
        """
        self._reviewers[reviewer.reviewer_id] = reviewer

    def get_reviewer(self, reviewer_id: str) -> Optional[Reviewer]:
        """Get a reviewer by ID.

        Args:
            reviewer_id: The reviewer ID.

        Returns:
            The reviewer if found.
        """
        return self._reviewers.get(reviewer_id)

    def get_all_reviewers(self) -> List[Reviewer]:
        """Get all registered reviewers.

        Returns:
            List of all reviewers.
        """
        return list(self._reviewers.values())

    def get_available_reviewers(self) -> List[Reviewer]:
        """Get reviewers who can accept more reviews.

        Returns:
            List of available reviewers.
        """
        available = []
        for reviewer in self._reviewers.values():
            load = self.get_reviewer_load(reviewer.reviewer_id)
            if reviewer.can_accept_review(load):
                available.append(reviewer)
        return available

    def get_reviewer_load(self, reviewer_id: str) -> int:
        """Get current review load for a reviewer.

        Args:
            reviewer_id: The reviewer ID.

        Returns:
            Number of active reviews.
        """
        return sum(1 for rid in self._active_reviews.values() if rid == reviewer_id)

    def assign_reviewer(self, report_id: str, reviewer_id: str) -> bool:
        """Assign a reviewer to a report.

        Args:
            report_id: The report ID.
            reviewer_id: The reviewer ID.

        Returns:
            True if assignment succeeded.
        """
        reviewer = self._reviewers.get(reviewer_id)
        if reviewer is None:
            return False

        current_load = self.get_reviewer_load(reviewer_id)
        if not reviewer.can_accept_review(current_load):
            return False

        self._active_reviews[report_id] = reviewer_id
        return True

    def unassign_reviewer(self, report_id: str) -> bool:
        """Unassign reviewer from a report.

        Args:
            report_id: The report ID.

        Returns:
            True if unassignment succeeded.
        """
        if report_id in self._active_reviews:
            del self._active_reviews[report_id]
            return True
        return False

    def get_assigned_reviewer(self, report_id: str) -> Optional[str]:
        """Get reviewer assigned to a report.

        Args:
            report_id: The report ID.

        Returns:
            The reviewer ID if assigned.
        """
        return self._active_reviews.get(report_id)

    def get_reports_by_reviewer(self, reviewer_id: str) -> List[str]:
        """Get all report IDs assigned to a reviewer.

        Args:
            reviewer_id: The reviewer ID.

        Returns:
            List of report IDs.
        """
        return [
            rid for rid, rid2 in self._active_reviews.items()
            if rid2 == reviewer_id
        ]