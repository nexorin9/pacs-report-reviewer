"""Diff engine for PACS report comparison."""

from .diff_result import DiffResult, DiffLine, DiffPosition, ChangeType
from .diff_algorithm import word_level_diff
from .section_aligner import ParagraphAligner
from .structured_diff import StructuredDiffGenerator
from .change_classifier import ChangeClassifier, detect_conclusion_fixes, detect_data_fixes

__all__ = [
    "DiffResult",
    "DiffLine",
    "DiffPosition",
    "ChangeType",
    "word_level_diff",
    "ParagraphAligner",
    "StructuredDiffGenerator",
    "ChangeClassifier",
    "detect_conclusion_fixes",
    "detect_data_fixes",
]