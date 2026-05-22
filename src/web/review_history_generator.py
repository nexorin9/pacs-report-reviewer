"""Review history HTML generator."""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import os

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..review_workflow.storage import Storage
from ..review_workflow.session_manager import ReviewSession


@dataclass
class TimelineItem:
    """Single timeline item for review history."""
    report_id: str
    patient_id: str
    modality: str
    reviewer: str
    reviewer_id: str
    status: str
    timestamp: str
    original_report: str
    revised_report: str
    review_comment: str


class ReviewHistoryGenerator:
    """Generates HTML review history timeline from review sessions."""

    STATUS_COLORS = {
        'adopted': ('#28a745', '#d4edda'),
        'rejected': ('#dc3545', '#f8d7da'),
        'pending': ('#ffc107', '#fff3cd')
    }

    STATUS_LABELS = {
        'adopted': '已采纳',
        'rejected': '已驳回',
        'pending': '待处理'
    }

    def __init__(self, template_dir: str = None, data_dir: str = None):
        """Initialize review history generator.

        Args:
            template_dir: Path to templates directory.
            data_dir: Path to data directory for loading reports.
        """
        if template_dir is None:
            template_dir = Path(__file__).parent.parent.parent / 'templates'
        else:
            template_dir = Path(template_dir)

        if data_dir is None:
            data_dir = Path(__file__).parent.parent.parent / 'data'
        else:
            data_dir = Path(data_dir)

        self.data_dir = data_dir
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )

    def _load_reports_map(self) -> Dict[str, dict]:
        """Load reports from mock_reports.json for enriching session data.

        Returns:
            Dictionary mapping report_id to report data.
        """
        reports_file = self.data_dir / 'mock_reports.json'
        if not reports_file.exists():
            return {}

        try:
            with open(reports_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                reports = data.get('reports', [])
                return {r['report_id']: r for r in reports}
        except (json.JSONDecodeError, IOError, KeyError):
            return {}

    def _load_review_records(self) -> List[dict]:
        """Load review records from mock_review_records.json.

        Returns:
            List of review record dictionaries.
        """
        records_file = self.data_dir / 'mock_review_records.json'
        if not records_file.exists():
            return []

        try:
            with open(records_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('reviews', [])
        except (json.JSONDecodeError, IOError, KeyError):
            return []

    def _session_to_timeline_item(self, session: ReviewSession,
                                   reports_map: Dict[str, dict] = None) -> TimelineItem:
        """Convert a review session to a timeline item.

        Args:
            session: Review session.
            reports_map: Optional pre-loaded reports dictionary.

        Returns:
            TimelineItem data.
        """
        # Get report data from session
        report_id = session.report_id
        patient_id = getattr(session, 'patient_id', '') or ''
        modality = getattr(session, 'modality', '') or ''

        # Enrich from reports_map if available
        if reports_map and report_id in reports_map:
            report = reports_map[report_id]
            patient_id = report.get('patient_id', patient_id)
            modality = report.get('modality', modality)

        # Get reviewer info
        reviewer_id = session.reviewer_id
        reviewer_name = session.reviewer_name

        # Get status
        status = session.status.value if hasattr(session.status, 'value') else session.status

        # Get timestamps
        created_at = session.created_at
        timestamp = created_at.isoformat() if created_at else ""

        # Get original and revised text from session attributes or reports
        original_report = getattr(session, 'original_text', '') or ''
        revised_report = getattr(session, 'revised_text', '') or ''

        # If session doesn't have original/revised text, try to get from reports
        if not original_report and reports_map and report_id in reports_map:
            original_report = reports_map[report_id].get('description', '')

        if not revised_report and reports_map and report_id in reports_map:
            report = reports_map[report_id]
            if report.get('revision'):
                original_report = report.get('description', '')
                revised_report = report.get('revision', '')

        # Get review comment from annotations
        annotations = session.annotations if hasattr(session, 'annotations') else []
        review_comment = ''
        if annotations:
            ann = annotations[0]
            if hasattr(ann, 'comment'):
                review_comment = ann.comment
            elif isinstance(ann, dict):
                review_comment = ann.get('comment', '')

        return TimelineItem(
            report_id=report_id,
            patient_id=patient_id,
            modality=modality,
            reviewer=reviewer_name,
            reviewer_id=reviewer_id,
            status=status,
            timestamp=timestamp,
            original_report=original_report,
            revised_report=revised_report,
            review_comment=review_comment
        )

    def _load_timeline_items(self, storage_dir: str = "data/sessions") -> List[TimelineItem]:
        """Load timeline items from storage and review records.

        Args:
            storage_dir: Storage directory path.

        Returns:
            List of timeline items sorted by timestamp.
        """
        reports_map = self._load_reports_map()
        items = []

        # Load from sessions stored by SessionManager
        storage = Storage(storage_dir)
        sessions = storage.load_all_sessions()

        for session_data in sessions.values():
            try:
                session = ReviewSession.from_dict(session_data)
                item = self._session_to_timeline_item(session, reports_map)
                items.append(item)
            except (KeyError, ValueError, AttributeError):
                # Skip invalid session data
                continue

        # Also load from mock_review_records.json (legacy format)
        review_records = self._load_review_records()
        existing_report_ids = {item.report_id for item in items}

        for record in review_records:
            try:
                report_id = record.get('report_id', '')
                if report_id in existing_report_ids:
                    continue

                # Convert legacy format to timeline item
                report_data = reports_map.get(report_id, {})
                item = TimelineItem(
                    report_id=report_id,
                    patient_id=report_data.get('patient_id', ''),
                    modality=report_data.get('modality', ''),
                    reviewer=record.get('reviewer_name', ''),
                    reviewer_id=record.get('reviewer_id', ''),
                    status=record.get('decision', 'pending'),
                    timestamp=record.get('created_at', ''),
                    original_report=report_data.get('description', ''),
                    revised_report=report_data.get('revision', ''),
                    review_comment=''
                )
                items.append(item)
            except (KeyError, ValueError, AttributeError):
                continue

        # Sort by timestamp descending (most recent first)
        items.sort(key=lambda x: x.timestamp, reverse=True)
        return items

    def _render_timeline_item(self, item: TimelineItem) -> str:
        """Render a single timeline item HTML.

        Args:
            item: Timeline item data.

        Returns:
            HTML string for the item.
        """
        status_color = self.STATUS_COLORS.get(item.status, ('#6c757d', '#e9ecef'))
        status_label = self.STATUS_LABELS.get(item.status, item.status)
        initials = item.reviewer[:2] if item.reviewer else "??"

        comment_html = ""
        if item.review_comment:
            comment_html = f"<div class='mt-2'><div class='small text-muted'>评审意见</div><div class='p-2 border-start border-primary'>{item.review_comment}</div></div>"

        return f'''
        <div class="timeline-item {item.status}">
            <div class="timeline-card">
                <div class="card-header">
                    <div>
                        <span class="card-title">{item.report_id}</span>
                        <span class="card-meta ms-2">{item.patient_id} | {item.modality}</span>
                    </div>
                    <span class="status-badge {item.status}">{status_label}</span>
                </div>
                <div class="reviewer-info">
                    <div class="reviewer-avatar">{initials}</div>
                    <div>
                        <div class="fw-bold">{item.reviewer}</div>
                        <div class="small text-muted">{item.timestamp}</div>
                    </div>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-6">
                            <div class="small text-muted mb-1">初报</div>
                            <div class="p-2 bg-light rounded">{item.original_report or '(无)'}</div>
                        </div>
                        <div class="col-6">
                            <div class="small text-muted mb-1">修订</div>
                            <div class="p-2 bg-light rounded">{item.revised_report or '(无)'}</div>
                        </div>
                    </div>
                    {comment_html}
                </div>
            </div>
        </div>
        '''

    def generate(self, storage_dir: str = "data/sessions",
                output_path: str = None) -> str:
        """Generate HTML review history timeline.

        Args:
            storage_dir: Directory containing review session data.
            output_path: Optional path to write HTML file.

        Returns:
            Generated HTML content.
        """
        template = self.env.get_template('review_history.html')

        items = self._load_timeline_items(storage_dir)

        # Build timeline HTML
        timeline_html = ""
        for item in items:
            timeline_html += self._render_timeline_item(item)

        # If no items, show empty state
        if not timeline_html:
            timeline_html = '''
            <div class="text-center mt-4">
                <i class="bi bi-inbox" style="font-size: 3rem; color: #ccc;"></i>
                <p class="text-muted mt-2">暂无评审记录</p>
            </div>
            '''

        html = template.render(
            timeline_items=timeline_html,
            total_count=len(items)
        )

        if output_path:
            Path(output_path).write_text(html, encoding='utf-8')

        return html

    def generate_from_sessions(self, sessions: List[ReviewSession],
                               reports_map: Dict[str, dict] = None,
                               output_path: str = None) -> str:
        """Generate HTML timeline from a list of sessions.

        Args:
            sessions: List of ReviewSession objects.
            reports_map: Optional pre-loaded reports dictionary for enrichment.
            output_path: Optional path to write HTML file.

        Returns:
            Generated HTML content.
        """
        template = self.env.get_template('review_history.html')

        items = []
        for session in sessions:
            try:
                item = self._session_to_timeline_item(session, reports_map)
                items.append(item)
            except (KeyError, ValueError, AttributeError):
                continue

        # Sort by timestamp descending
        items.sort(key=lambda x: x.timestamp, reverse=True)

        timeline_html = ""
        for item in items:
            timeline_html += self._render_timeline_item(item)

        if not timeline_html:
            timeline_html = '''
            <div class="text-center mt-4">
                <i class="bi bi-inbox" style="font-size: 3rem; color: #ccc;"></i>
                <p class="text-muted mt-2">暂无评审记录</p>
            </div>
            '''

        html = template.render(
            timeline_items=timeline_html,
            total_count=len(items)
        )

        if output_path:
            Path(output_path).write_text(html, encoding='utf-8')

        return html