"""HTML diff view generator for PACS reports."""

import os
from typing import Optional, List
from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..diff_engine.diff_result import DiffResult, DiffLine, DiffPosition, ChangeType
from ..diff_engine.structured_diff import StructuredDiffGenerator
from ..diff_engine.section_aligner import ParagraphAligner


class DiffToHtmlConverter:
    """Converts DiffResult to HTML diff view."""

    def __init__(self, template_dir: Optional[str] = None):
        """Initialize converter with template directory."""
        if template_dir is None:
            # Default to project templates directory
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # src/web/ -> src/ -> project root
            project_root = os.path.dirname(os.path.dirname(current_dir))
            template_dir = os.path.join(project_root, "templates")

        self.template_dir = template_dir
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )

    def convert(self, diff_result: DiffResult, output_path: str) -> None:
        """Generate HTML diff view and save to file."""
        template = self.env.get_template('diff_view.html')

        # Extract description and conclusion sections
        aligner = ParagraphAligner()
        orig_sections = aligner.extract_sections(diff_result.original_text)
        rev_sections = aligner.extract_sections(diff_result.revised_text)

        # Build changes list from diff lines
        changes = self._build_changes_from_diff(diff_result)

        html_content = template.render(
            report_id=diff_result.report_id,
            original_description=orig_sections.get("description", ""),
            original_conclusion=orig_sections.get("conclusion", ""),
            revised_description=rev_sections.get("description", ""),
            revised_conclusion=rev_sections.get("conclusion", ""),
            changes=changes,
            change_summary=diff_result.summary,
            diff_lines=diff_result.lines
        )

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def _build_changes_from_diff(self, diff_result: DiffResult) -> List[dict]:
        """Build changes list from diff lines."""
        changes = []
        for line in diff_result.lines:
            if line.line_type in ('added', 'removed', 'modified'):
                change = {
                    'type': line.change_type.value if line.change_type else 'unknown',
                    'section': 'description',
                    'original': '',
                    'revised': '',
                    'line_start': line.position.line_number_old or 0,
                    'line_end': line.position.line_number_new or 0
                }
                if line.line_type == 'removed':
                    change['original'] = line.text
                elif line.line_type == 'added':
                    change['revised'] = line.text
                else:
                    change['original'] = line.text
                    change['revised'] = line.text
                changes.append(change)
        return changes

    def render_to_string(self, diff_result: DiffResult) -> str:
        """Render diff to HTML string without saving."""
        template = self.env.get_template('diff_view.html')

        aligner = ParagraphAligner()
        orig_sections = aligner.extract_sections(diff_result.original_text)
        rev_sections = aligner.extract_sections(diff_result.revised_text)

        changes = self._build_changes_from_diff(diff_result)

        return template.render(
            report_id=diff_result.report_id,
            original_description=orig_sections.get("description", ""),
            original_conclusion=orig_sections.get("conclusion", ""),
            revised_description=rev_sections.get("description", ""),
            revised_conclusion=rev_sections.get("conclusion", ""),
            changes=changes,
            change_summary=diff_result.summary,
            diff_lines=diff_result.lines
        )


class DiffViewGenerator:
    """Main class for generating diff views from reports."""

    def __init__(self, template_dir: Optional[str] = None):
        """Initialize the generator."""
        self.converter = DiffToHtmlConverter(template_dir)
        self.aligner = ParagraphAligner()

    def generate_diff_view(self, original_text: str, revised_text: str,
                          report_id: str, output_path: str) -> None:
        """Generate diff view between two report texts."""
        # Use structured diff generator
        struct_diff_gen = StructuredDiffGenerator()
        structured = struct_diff_gen.generate_structured_diff(
            original_text, revised_text, report_id
        )

        # Build a DiffResult for the converter
        diff_result = DiffResult(
            report_id=report_id,
            original_text=original_text,
            revised_text=revised_text,
            summary=structured.get("change_summary", {})
        )

        self.converter.convert(diff_result, output_path)

    def generate_from_structured_diff(self, structured_diff: dict,
                                      output_path: str) -> None:
        """Generate diff view from structured diff dictionary."""
        # Reconstruct original and revised texts from structured diff
        original_parts = []
        revised_parts = []

        for section in structured_diff.get("sections", []):
            original_parts.append(section.get("original", ""))
            revised_parts.append(section.get("revised", ""))

        original_text = "\n".join(original_parts)
        revised_text = "\n".join(revised_parts)

        diff_result = DiffResult(
            report_id=structured_diff.get("report_id", ""),
            original_text=original_text,
            revised_text=revised_text,
            summary=structured_diff.get("change_summary", {})
        )

        self.converter.convert(diff_result, output_path)