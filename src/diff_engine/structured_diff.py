"""Structured diff generation for PACS reports."""

from typing import List, Optional
from .diff_result import DiffResult, DiffLine, ChangeType
from .section_aligner import ParagraphAligner


class StructuredDiffGenerator:
    """Generates structured diff output for PACS reports."""

    def __init__(self):
        self.aligner = ParagraphAligner()

    def generate_structured_diff(self, original: str, revised: str,
                                 report_id: str = "") -> dict:
        """
        Generate structured diff between original and revised reports.

        Returns a dictionary with:
        - report_id
        - description_diff: diff for description section
        - conclusion_diff: diff for conclusion section
        - change_summary: statistics of changes
        """
        # First align paragraphs
        aligned_paragraphs = self.aligner.align_paragraphs(original, revised)

        result = {
            "report_id": report_id,
            "sections": [],
            "change_summary": {
                "new_findings": 0,
                "deleted_findings": 0,
                "conclusion_fixes": 0,
                "data_fixes": 0,
            }
        }

        for section_type, orig_content, rev_content in aligned_paragraphs:
            section_diff = self._diff_section(orig_content, rev_content, section_type)
            result["sections"].append(section_diff)

            # Update summary counts
            result["change_summary"]["new_findings"] += section_diff["additions"]
            result["change_summary"]["deleted_findings"] += section_diff["deletions"]

        # Detect conclusion fixes
        orig_sections = self.aligner.extract_sections(original)
        rev_sections = self.aligner.extract_sections(revised)

        if orig_sections["conclusion"] != rev_sections["conclusion"]:
            result["change_summary"]["conclusion_fixes"] = 1

        return result

    def _diff_section(self, original: str, revised: str, section_type: str) -> dict:
        """Diff a single section (description or conclusion)."""
        from .diff_algorithm import word_level_diff

        diff_result = word_level_diff(original, revised)

        return {
            "type": section_type,
            "original": original,
            "revised": revised,
            "lines": [line.to_dict() if hasattr(line, 'to_dict') else line for line in diff_result.lines],
            "additions": diff_result.summary.get("additions", 0),
            "deletions": diff_result.summary.get("deletions", 0),
            "unchanged": diff_result.summary.get("unchanged", 0),
        }

    def classify_changes(self, diff_result: DiffResult) -> DiffResult:
        """Classify each change in diff result with change type."""
        for line in diff_result.lines:
            if line.line_type == "added":
                # Check if this is a new finding (medical finding in description)
                line.change_type = ChangeType.NEW_FINDING
            elif line.line_type == "removed":
                line.change_type = ChangeType.DELETED_FINDING

        return diff_result