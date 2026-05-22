"""Tests for diff engine module."""

import pytest
from src.diff_engine import (
    DiffResult, DiffLine, DiffPosition, ChangeType,
    word_level_diff, ParagraphAligner, StructuredDiffGenerator
)


class TestDiffResult:
    """Test DiffResult data class."""

    def test_diff_result_creation(self):
        """Test creating a DiffResult."""
        result = DiffResult(
            report_id="RPT001",
            original_text="原始文本",
            revised_text="修订文本"
        )
        assert result.report_id == "RPT001"
        assert len(result.lines) == 0

    def test_add_line(self):
        """Test adding lines to DiffResult."""
        result = DiffResult(report_id="RPT001", original_text="", revised_text="")
        line = DiffLine(text="测试", line_type="unchanged")
        result.add_line(line)
        assert len(result.lines) == 1

    def test_to_dict(self):
        """Test converting DiffResult to dictionary."""
        result = DiffResult(report_id="RPT001", original_text="原始", revised_text="修订")
        result.add_line(DiffLine(text="原始", line_type="unchanged"))
        d = result.to_dict()
        assert d["report_id"] == "RPT001"
        assert len(d["lines"]) == 1


class TestWordLevelDiff:
    """Test word-level diff algorithm."""

    def test_simple_diff(self):
        """Test simple text diff."""
        result = word_level_diff("你好世界", "你好新世界", "RPT001")
        assert result.report_id == "RPT001"
        assert result.summary["total_changes"] >= 1

    def test_no_change(self):
        """Test identical texts."""
        result = word_level_diff("相同文本", "相同文本", "RPT001")
        assert result.summary["unchanged"] > 0

    def test_complete_replacement(self):
        """Test completely different texts."""
        result = word_level_diff("旧文本", "新文本", "RPT001")
        assert result.summary["total_changes"] == 2  # One deletion, one addition

    def test_chinese_text_diff(self):
        """Test Chinese medical report diff."""
        original = "CT平扫显示：脑实质内未见明显异常密度影。"
        revised = "CT平扫显示：脑实质内未见明显异常密度影。左侧颞叶可见一类圆形低密度影。"
        result = word_level_diff(original, revised, "RPT001")
        assert result.summary["additions"] >= 1


class TestParagraphAligner:
    """Test paragraph alignment."""

    def test_split_paragraphs_with_conclusion(self):
        """Test splitting text with conclusion marker."""
        aligner = ParagraphAligner()
        text = "CT平扫显示：脑实质未见异常。结论：未见明确异常。"
        paragraphs = aligner._split_paragraphs(text)
        assert len(paragraphs) == 2
        assert paragraphs[0][0] == "描述"
        assert paragraphs[1][0] == "结论"

    def test_split_paragraphs_no_conclusion(self):
        """Test splitting text without conclusion marker."""
        aligner = ParagraphAligner()
        text = "CT平扫显示：脑实质未见异常。"
        paragraphs = aligner._split_paragraphs(text)
        assert len(paragraphs) == 1
        assert paragraphs[0][0] == "描述"

    def test_extract_sections(self):
        """Test extracting sections."""
        aligner = ParagraphAligner()
        text = "CT平扫显示：脑实质未见异常。结论：未见明确异常。"
        sections = aligner.extract_sections(text)
        assert "未见明确异常" in sections["conclusion"]

    def test_align_paragraphs(self):
        """Test aligning paragraphs between original and revised."""
        aligner = ParagraphAligner()
        original = "CT平扫显示：脑实质未见异常。结论：未见明确异常。"
        revised = "CT平扫显示：脑实质未见异常。左侧颞叶可见低密度影。结论：左侧颞叶异常，建议MRI检查。"
        aligned = aligner.align_paragraphs(original, revised)
        assert len(aligned) == 2  # description and conclusion


class TestStructuredDiffGenerator:
    """Test structured diff generation."""

    def test_generate_structured_diff(self):
        """Test generating structured diff."""
        generator = StructuredDiffGenerator()
        original = "CT平扫显示：脑实质未见异常。结论：未见明确异常。"
        revised = "CT平扫显示：脑实质未见异常。左侧颞叶可见低密度影。结论：左侧颞叶异常，建议MRI检查。"
        result = generator.generate_structured_diff(original, revised, "RPT001")
        assert result["report_id"] == "RPT001"
        assert len(result["sections"]) == 2
        assert result["change_summary"]["new_findings"] >= 1

    def test_classify_changes(self):
        """Test classifying changes in diff result."""
        generator = StructuredDiffGenerator()
        result = word_level_diff("旧发现", "新发现", "RPT001")
        classified = generator.classify_changes(result)
        assert classified.lines[0].change_type in [ChangeType.NEW_FINDING, ChangeType.DELETED_FINDING]


class TestChangeType:
    """Test ChangeType enum."""

    def test_change_type_values(self):
        """Test ChangeType enum values."""
        assert ChangeType.NEW_FINDING.value == "new_finding"
        assert ChangeType.DELETED_FINDING.value == "deleted_finding"
        assert ChangeType.CONCLUSION_FIX.value == "conclusion_fix"
        assert ChangeType.DATA_FIX.value == "data_fix"
        assert ChangeType.NO_CHANGE.value == "no_change"


class TestChangeClassifier:
    """Test ChangeClassifier for diff change classification."""

    def test_classifier_import(self):
        """Test that ChangeClassifier can be imported."""
        from src.diff_engine import ChangeClassifier
        classifier = ChangeClassifier()
        assert classifier is not None

    def test_classify_new_finding(self):
        """Test classifying new finding."""
        from src.diff_engine import ChangeClassifier, DiffResult, DiffLine, ChangeType
        classifier = ChangeClassifier()
        result = DiffResult(report_id="RPT001", original_text="旧文本", revised_text="新文本")
        result.add_line(DiffLine(text="左侧颞叶可见低密度影", line_type="added"))
        classified = classifier.classify_diff_result(result)
        assert classified.lines[0].change_type == ChangeType.NEW_FINDING

    def test_classify_deleted_finding(self):
        """Test classifying deleted finding."""
        from src.diff_engine import ChangeClassifier, DiffResult, DiffLine, ChangeType
        classifier = ChangeClassifier()
        result = DiffResult(report_id="RPT001", original_text="旧文本", revised_text="新文本")
        result.add_line(DiffLine(text="左侧颞叶可见低密度影", line_type="removed"))
        classified = classifier.classify_diff_result(result)
        assert classified.lines[0].change_type == ChangeType.DELETED_FINDING

    def test_classify_data_fix(self):
        """Test classifying data/measurement fix."""
        from src.diff_engine import ChangeClassifier, DiffResult, DiffLine, ChangeType
        classifier = ChangeClassifier()
        result = DiffResult(report_id="RPT001", original_text="旧文本", revised_text="新文本")
        result.add_line(DiffLine(text="直径约30mm", line_type="added"))
        classified = classifier.classify_diff_result(result)
        assert classified.lines[0].change_type == ChangeType.DATA_FIX

    def test_classify_conclusion_fix(self):
        """Test classifying conclusion fix."""
        from src.diff_engine import ChangeClassifier, DiffResult, DiffLine, ChangeType
        classifier = ChangeClassifier()
        result = DiffResult(report_id="RPT001", original_text="旧文本", revised_text="新文本")
        result.add_line(DiffLine(text="未见异常", line_type="added"))
        classified = classifier.classify_diff_result(result)
        assert classified.lines[0].change_type == ChangeType.CONCLUSION_FIX

    def test_detect_conclusion_fixes(self):
        """Test detecting conclusion-only fixes."""
        from src.diff_engine.change_classifier import detect_conclusion_fixes
        original = "CT平扫显示：脑实质未见异常。结论：未见明确异常。"
        revised = "CT平扫显示：脑实质未见异常。结论：考虑脑梗死，建议MRI检查。"
        assert detect_conclusion_fixes(original, revised) is True

    def test_detect_conclusion_fixes_same_description(self):
        """Test that description change returns False."""
        from src.diff_engine.change_classifier import detect_conclusion_fixes
        original = "CT平扫显示：脑实质未见异常。结论：未见明确异常。"
        revised = "CT平扫显示：脑实质可见新发低密度影。结论：考虑脑梗死，建议MRI检查。"
        # Description changed significantly, so should return False
        assert detect_conclusion_fixes(original, revised) is False

    def test_detect_data_fixes(self):
        """Test detecting data/measurement fixes."""
        from src.diff_engine.change_classifier import detect_data_fixes
        original = "CT平扫显示：病灶直径约30mm。"
        revised = "CT平扫显示：病灶直径约35mm。"
        fixes = detect_data_fixes(original, revised)
        assert len(fixes) >= 1

    def test_no_conclusion_fix_when_identical(self):
        """Test no conclusion fix detected when conclusions are identical."""
        from src.diff_engine.change_classifier import detect_conclusion_fixes
        original = "CT平扫显示：脑实质未见异常。结论：未见明确异常。"
        revised = "CT平扫显示：脑实质未见异常。结论：未见明确异常。"
        assert detect_conclusion_fixes(original, revised) is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])