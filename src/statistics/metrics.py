"""Metrics calculation for report review analytics."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any

from ..data_adapter.models import PACSReport, ReviewSession, ReviewAnnotation, ReviewStatus, Severity


@dataclass
class StatisticsSummary:
    """Container for overall statistics."""
    total_reports: int = 0
    revised_reports: int = 0
    revision_rate: float = 0.0
    total_annotations: int = 0
    adopted_annotations: int = 0
    adoption_rate: float = 0.0
    value_score: float = 0.0
    per_reviewer_stats: Dict[str, dict] = field(default_factory=dict)
    per_modality_stats: Dict[str, dict] = field(default_factory=dict)
    high_risk_reviewers: List[dict] = field(default_factory=list)


class MetricCollector:
    """Collects and calculates review metrics from reports and sessions."""

    SEVERITY_WEIGHTS = {
        Severity.LOW: 1.0,
        Severity.MEDIUM: 2.0,
        Severity.HIGH: 3.0,
        Severity.CRITICAL: 5.0,
    }

    def __init__(self, reports: Optional[List[PACSReport]] = None,
                 sessions: Optional[List[ReviewSession]] = None):
        """Initialize metric collector.

        Args:
            reports: List of PACS reports.
            sessions: List of review sessions.
        """
        self.reports = reports or []
        self.sessions = sessions or []

    def add_report(self, report: PACSReport) -> None:
        """Add a report to the collection."""
        self.reports.append(report)

    def add_session(self, session: ReviewSession) -> None:
        """Add a session to the collection."""
        self.sessions.append(session)

    def calculate_revision_rate(self) -> float:
        """Calculate revision rate: revised_reports / total_reports.

        Returns:
            Revision rate as a percentage (0-100).
        """
        if not self.reports:
            return 0.0
        revised = sum(1 for r in self.reports if r.revision is not None)
        return (revised / len(self.reports)) * 100

    def calculate_adoption_rate(self) -> float:
        """Calculate adoption rate: adopted sessions / total sessions.

        Returns:
            Adoption rate as a percentage (0-100).
        """
        if not self.sessions:
            return 0.0
        adopted = sum(1 for s in self.sessions if s.status == ReviewStatus.ADOPTED)
        return (adopted / len(self.sessions)) * 100

    def calculate_value_score(self) -> float:
        """Calculate review value score based on annotations and their severity.

        Returns:
            Value score reflecting评审价值 (higher = more valuable).
        """
        score = 0.0
        for session in self.sessions:
            if session.status == ReviewStatus.ADOPTED:
                for annotation in session.annotations:
                    weight = self.SEVERITY_WEIGHTS.get(
                        annotation.severity if isinstance(annotation.severity, Severity) else Severity.MEDIUM,
                        2.0
                    )
                    score += weight
        return score

    def calculate_per_reviewer_stats(self) -> Dict[str, dict]:
        """Calculate statistics grouped by reviewer.

        Returns:
            Dictionary mapping reviewer_id to reviewer statistics.
        """
        stats: Dict[str, dict] = {}
        for session in self.sessions:
            reviewer_id = session.reviewer_id
            if reviewer_id not in stats:
                stats[reviewer_id] = {
                    "reviewer_id": reviewer_id,
                    "reviewer_name": session.reviewer_name,
                    "total_reviews": 0,
                    "adopted_reviews": 0,
                    "total_annotations": 0,
                    "adoption_rate": 0.0,
                    "value_score": 0.0,
                    "omission_count": 0,
                    "contradiction_count": 0,
                    "data_error_count": 0,
                }
            stats[reviewer_id]["total_reviews"] += 1
            if session.status == ReviewStatus.ADOPTED:
                stats[reviewer_id]["adopted_reviews"] += 1
            stats[reviewer_id]["total_annotations"] += len(session.annotations)
            for annotation in session.annotations:
                category = annotation.category.lower()
                if category == "omission":
                    stats[reviewer_id]["omission_count"] += 1
                elif category == "contradiction":
                    stats[reviewer_id]["contradiction_count"] += 1
                elif category == "data_error":
                    stats[reviewer_id]["data_error_count"] += 1
        for reviewer_id, data in stats.items():
            if data["total_reviews"] > 0:
                data["adoption_rate"] = (data["adopted_reviews"] / data["total_reviews"]) * 100
            if data["total_annotations"] > 0:
                weight = 0.0
                for session in self.sessions:
                    if session.reviewer_id == reviewer_id and session.status == ReviewStatus.ADOPTED:
                        for annotation in session.annotations:
                            w = self.SEVERITY_WEIGHTS.get(
                                annotation.severity if isinstance(annotation.severity, Severity) else Severity.MEDIUM,
                                2.0
                            )
                            weight += w
                data["value_score"] = weight
        return stats

    def calculate_per_modality_stats(self) -> Dict[str, dict]:
        """Calculate statistics grouped by imaging modality.

        Returns:
            Dictionary mapping modality to modality statistics.
        """
        stats: Dict[str, dict] = {}
        for report in self.reports:
            modality = report.modality
            if modality not in stats:
                stats[modality] = {
                    "modality": modality,
                    "total_reports": 0,
                    "revised_reports": 0,
                    "revision_rate": 0.0,
                    "total_annotations": 0,
                }
            stats[modality]["total_reports"] += 1
            if report.revision is not None:
                stats[modality]["revised_reports"] += 1
        for session in self.sessions:
            for report in self.reports:
                if report.report_id == session.report_id:
                    modality = report.modality
                    if modality in stats:
                        stats[modality]["total_annotations"] += len(session.annotations)
        for modality, data in stats.items():
            if data["total_reports"] > 0:
                data["revision_rate"] = (data["revised_reports"] / data["total_reports"]) * 100
        return stats

    def identify_high_risk_reviewers(self, threshold: float = 30.0) -> List[dict]:
        """Identify reviewers with high omission/contradiction rates.

        Args:
            threshold: Risk threshold percentage.

        Returns:
            List of high-risk reviewer statistics.
        """
        high_risk = []
        per_reviewer = self.calculate_per_reviewer_stats()
        for reviewer_id, data in per_reviewer.items():
            total_issues = data.get("omission_count", 0) + data.get("contradiction_count", 0)
            if data["total_annotations"] > 0:
                issue_rate = (total_issues / data["total_annotations"]) * 100
                if issue_rate > threshold:
                    high_risk.append({
                        "reviewer_id": reviewer_id,
                        "reviewer_name": data["reviewer_name"],
                        "issue_count": total_issues,
                        "issue_rate": issue_rate,
                        "total_annotations": data["total_annotations"],
                    })
        high_risk.sort(key=lambda x: x["issue_rate"], reverse=True)
        return high_risk

    def get_summary(self) -> StatisticsSummary:
        """Calculate all statistics and return a summary object.

        Returns:
            StatisticsSummary containing all calculated metrics.
        """
        total_reports = len(self.reports)
        revised_reports = sum(1 for r in self.reports if r.revision is not None)
        revision_rate = self.calculate_revision_rate()
        total_annotations = sum(len(s.annotations) for s in self.sessions)
        adopted_annotations = sum(
            len(s.annotations) for s in self.sessions if s.status == ReviewStatus.ADOPTED
        )
        adoption_rate = self.calculate_adoption_rate()
        value_score = self.calculate_value_score()
        per_reviewer_stats = self.calculate_per_reviewer_stats()
        per_modality_stats = self.calculate_per_modality_stats()
        high_risk_reviewers = self.identify_high_risk_reviewers()
        return StatisticsSummary(
            total_reports=total_reports,
            revised_reports=revised_reports,
            revision_rate=revision_rate,
            total_annotations=total_annotations,
            adopted_annotations=adopted_annotations,
            adoption_rate=adoption_rate,
            value_score=value_score,
            per_reviewer_stats=per_reviewer_stats,
            per_modality_stats=per_modality_stats,
            high_risk_reviewers=high_risk_reviewers,
        )

    def get_stats_by_date_range(self, start_date: datetime, end_date: datetime) -> StatisticsSummary:
        """Calculate statistics within a date range.

        Args:
            start_date: Start of date range.
            end_date: End of date range.

        Returns:
            StatisticsSummary for the date range.
        """
        filtered_reports = [
            r for r in self.reports
            if r.report_time and start_date <= r.report_time <= end_date
        ]
        filtered_sessions = [
            s for s in self.sessions
            if s.created_at and start_date <= s.created_at <= end_date
        ]
        collector = MetricCollector(filtered_reports, filtered_sessions)
        return collector.get_summary()