"""Paragraph alignment for report sections."""

from typing import List, Tuple


class ParagraphAligner:
    """Aligns description and conclusion paragraphs between reports."""

    def __init__(self):
        self.description_markers = [
            "CT平扫显示：", "胸CT平扫显示：", "腹部CT平扫显示：", "颅脑CT平扫显示：",
            "腰椎MRI平扫显示：", "胸部正侧位片显示：", "MRI平扫显示：", "CT显示：",
        ]
        self.conclusion_markers = ["结论：", "印象：", "诊断："]

    def align_paragraphs(self, original: str, revised: str) -> List[Tuple[str, str, str]]:
        """
        Align paragraphs between original and revised texts.

        Returns:
            List of (section_type, original_content, revised_content) tuples.
        """
        original_sections = self._split_paragraphs(original)
        revised_sections = self._split_paragraphs(revised)

        aligned = []
        for i, (label, content) in enumerate(original_sections):
            # Find corresponding paragraph in revised
            matched_content = revised_sections[i][1] if i < len(revised_sections) else ""
            aligned.append((label, content, matched_content))

        return aligned

    def _split_paragraphs(self, text: str) -> List[Tuple[str, str]]:
        """Split text into paragraphs by section (description/conclusion)."""
        paragraphs = []

        # Try to split by conclusion markers first
        for marker in self.conclusion_markers:
            if marker in text:
                parts = text.split(marker, 1)
                if parts[0].strip():
                    paragraphs.append(("描述", parts[0].strip()))
                if len(parts) > 1 and parts[1].strip():
                    paragraphs.append(("结论", parts[1].strip()))
                return paragraphs

        # If no conclusion marker, treat entire text as description
        if text.strip():
            paragraphs.append(("描述", text.strip()))

        return paragraphs

    def extract_sections(self, text: str) -> dict:
        """Extract description and conclusion sections from report text."""
        sections = {"description": "", "conclusion": ""}

        for marker in self.conclusion_markers:
            if marker in text:
                parts = text.split(marker, 1)
                sections["description"] = parts[0].strip()
                sections["conclusion"] = parts[1].strip() if len(parts) > 1 else ""
                return sections

        sections["description"] = text.strip()
        return sections