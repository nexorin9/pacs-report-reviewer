"""Change classifier for diff results."""

import re
from typing import List, Optional
from .diff_result import DiffResult, DiffLine, DiffPosition, ChangeType


class ChangeClassifier:
    """Classifies changes in PACS report diffs."""

    # Patterns for detecting different change types
    MEASUREMENT_PATTERN = re.compile(r'(\d+\.?\d*)\s*(mm|cm|ml|mg|%|[kK]?[vV])')
    NORMAL_VARIANT_KEYWORDS = ['未见异常', '未见明显异常', '正常变异', '请结合临床', '必要时复查']
    FINDING_KEYWORDS = ['可见', '发现', '提示', '考虑', '符合', '伴有', '呈', '为']

    def classify_diff_result(self, diff_result: DiffResult) -> DiffResult:
        """Classify all changes in a diff result."""
        for line in diff_result.lines:
            if line.line_type == "added":
                line.change_type = self._classify_added_line(line)
            elif line.line_type == "removed":
                line.change_type = self._classify_removed_line(line)
            elif line.line_type == "modified":
                line.change_type = self._classify_modified_line(line)
        return diff_result

    def _classify_added_line(self, line: DiffLine) -> ChangeType:
        """Classify an added line."""
        text = line.text

        # Check for measurement/data fix
        if self._is_measurement_change(text):
            return ChangeType.DATA_FIX

        # Check for new medical finding
        if self._is_new_finding(text):
            return ChangeType.NEW_FINDING

        # Check for normal variant or correction
        if any(kw in text for kw in self.NORMAL_VARIANT_KEYWORDS):
            return ChangeType.CONCLUSION_FIX

        return ChangeType.NEW_FINDING

    def _classify_removed_line(self, line: DiffLine) -> ChangeType:
        """Classify a removed line."""
        text = line.text

        # Check if it was measurement that got corrected
        if self._is_measurement_change(text):
            return ChangeType.DATA_FIX

        # Check for deleted finding
        if self._is_finding(text):
            return ChangeType.DELETED_FINDING

        return ChangeType.DELETED_FINDING

    def _classify_modified_line(self, line: DiffLine) -> ChangeType:
        """Classify a modified line."""
        return ChangeType.DATA_FIX

    def _is_measurement_change(self, text: str) -> bool:
        """Check if text contains measurement data."""
        return bool(self.MEASUREMENT_PATTERN.search(text))

    def _is_new_finding(self, text: str) -> bool:
        """Check if text describes a new finding."""
        return any(kw in text for kw in self.FINDING_KEYWORDS)

    def _is_finding(self, text: str) -> bool:
        """Check if text is a finding description."""
        return any(kw in text for kw in self.FINDING_KEYWORDS)


def detect_conclusion_fixes(original: str, revised: str) -> bool:
    """
    Detect if conclusion was fixed without description change.

    Returns True if conclusion changed but description sections are similar.
    """
    aligner = _get_aligner()
    orig_sections = aligner.extract_sections(original)
    rev_sections = aligner.extract_sections(revised)

    # Conclusion changed
    if orig_sections["conclusion"] != rev_sections["conclusion"]:
        # Check if description is largely unchanged
        desc_similarity = _calculate_similarity(
            orig_sections["description"],
            rev_sections["description"]
        )
        # If description is >70% similar, this was likely a conclusion fix
        return desc_similarity > 0.7

    return False


def detect_data_fixes(original: str, revised: str) -> List[dict]:
    """
    Detect data/measurement fixes between reports.

    Returns list of dicts with old_value, new_value, and context.
    """
    data_fixes = []
    aligner = _get_aligner()
    orig_sections = aligner.extract_sections(original)
    rev_sections = aligner.extract_sections(revised)

    # Compare description sections for numeric changes
    orig_measurements = _extract_measurements(orig_sections["description"])
    rev_measurements = _extract_measurements(rev_sections["description"])

    for orig_val, orig_context in orig_measurements:
        # Strip the measurement value from context for comparison
        orig_context_stripped = orig_context.replace(orig_val, "Xmm")
        for rev_val, rev_context in rev_measurements:
            # Strip the measurement value from context for comparison
            rev_context_stripped = rev_context.replace(rev_val, "Xmm")
            if orig_context_stripped == rev_context_stripped and orig_val != rev_val:
                data_fixes.append({
                    "old_value": orig_val,
                    "new_value": rev_val,
                    "context": orig_context_stripped,
                    "change_type": ChangeType.DATA_FIX
                })

    return data_fixes


def _get_aligner():
    """Get paragraph aligner instance."""
    from .section_aligner import ParagraphAligner
    return ParagraphAligner()


def _calculate_similarity(text1: str, text2: str) -> float:
    """Calculate simple similarity ratio between two texts."""
    if not text1 and not text2:
        return 1.0
    if not text1 or not text2:
        return 0.0

    words1 = set(text1.split())
    words2 = set(text2.split())

    if not words1 and not words2:
        return 1.0
    if not words1 or not words2:
        return 0.0

    intersection = len(words1 & words2)
    union = len(words1 | words2)

    return intersection / union if union > 0 else 0.0


def _extract_measurements(text: str) -> List[tuple]:
    """Extract measurements with context from text."""
    pattern = re.compile(r'([\d]+\.?\d*)\s*(mm|cm|ml|mg|%|[kK]?[vV])')
    measurements = []

    for match in pattern.finditer(text):
        value = match.group(1)
        unit = match.group(2)
        # Get surrounding context (±30 chars) to capture Chinese descriptors
        start = max(0, match.start() - 30)
        end = min(len(text), match.end() + 30)
        context = text[start:end].strip()

        measurements.append((f"{value}{unit}", context))

    return measurements