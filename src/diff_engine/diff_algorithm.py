"""Word-level diff algorithm (Myers algorithm simplified)."""

from typing import List, Tuple, Optional
from .diff_result import DiffResult, DiffLine, DiffPosition, ChangeType


def word_level_diff(original: str, revised: str, report_id: str = "") -> DiffResult:
    """
    Perform word-level diff between two texts.

    Args:
        original: Original text
        revised: Revised text
        report_id: Report identifier

    Returns:
        DiffResult with line-by-line diff
    """
    original_words = _tokenize(original)
    revised_words = _tokenize(revised)

    # Build LCS (Longest Common Subsequence) matrix
    lcs = _build_lcs_matrix(original_words, revised_words)

    # Backtrack to find diff
    diff_lines = _backtrack(original_words, revised_words, lcs)

    result = DiffResult(
        report_id=report_id,
        original_text=original,
        revised_text=revised,
        lines=diff_lines,
    )

    # Calculate summary
    result.summary = _calculate_summary(diff_lines)

    return result


def _tokenize(text: str) -> List[str]:
    """Tokenize text into words, preserving Chinese characters."""
    import re
    # Split on whitespace and punctuation, keeping Chinese chars as individual tokens
    tokens = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z0-9]+|[^\s\u4e00-\u9fff]', text)
    return [t for t in tokens if t.strip()]


def _build_lcs_matrix(original: List[str], revised: List[str]) -> List[List[int]]:
    """Build LCS matrix for Myers diff algorithm."""
    m, n = len(original), len(revised)
    # Use a more space-efficient approach for large texts
    matrix = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if original[i - 1] == revised[j - 1]:
                matrix[i][j] = matrix[i - 1][j - 1] + 1
            else:
                matrix[i][j] = max(matrix[i - 1][j], matrix[i][j - 1])

    return matrix


def _backtrack(original: List[str], revised: List[str], lcs: List[List[int]]) -> List[DiffLine]:
    """Backtrack through LCS matrix to build diff lines."""
    diff_lines = []
    i, j = len(original), len(revised)
    position = DiffPosition()

    # Collect operations in reverse
    ops = []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and original[i - 1] == revised[j - 1]:
            # Common word
            ops.append(('equal', i - 1, j - 1))
            i -= 1
            j -= 1
        elif j > 0 and (i == 0 or lcs[i][j - 1] >= lcs[i - 1][j]):
            # Word added in revised
            ops.append(('add', i, j - 1))
            j -= 1
        elif i > 0:
            # Word removed from original
            ops.append(('remove', i - 1, j))
            i -= 1

    # Reverse operations and create diff lines
    ops.reverse()

    line_num_old = 0
    line_num_new = 0

    for op, idx_old, idx_new in ops:
        if op == 'equal':
            word = original[idx_old]
            line_num_old += 1
            line_num_new += 1
            diff_lines.append(DiffLine(
                text=word,
                line_type="unchanged",
                position=DiffPosition(
                    line_number_old=line_num_old,
                    line_number_new=line_num_new,
                    offset_old=idx_old,
                    offset_new=idx_new,
                ),
                change_type=ChangeType.NO_CHANGE,
            ))
        elif op == 'add':
            word = revised[idx_new]
            line_num_new += 1
            diff_lines.append(DiffLine(
                text=word,
                line_type="added",
                position=DiffPosition(
                    line_number_new=line_num_new,
                    offset_new=idx_new,
                ),
                change_type=ChangeType.NEW_FINDING,
            ))
        elif op == 'remove':
            word = original[idx_old]
            line_num_old += 1
            diff_lines.append(DiffLine(
                text=word,
                line_type="removed",
                position=DiffPosition(
                    line_number_old=line_num_old,
                    offset_old=idx_old,
                ),
                change_type=ChangeType.DELETED_FINDING,
            ))

    return diff_lines


def _calculate_summary(lines: List[DiffLine]) -> dict:
    """Calculate summary statistics from diff lines."""
    added = sum(1 for l in lines if l.line_type == "added")
    removed = sum(1 for l in lines if l.line_type == "removed")
    unchanged = sum(1 for l in lines if l.line_type == "unchanged")

    return {
        "total_changes": added + removed,
        "additions": added,
        "deletions": removed,
        "unchanged": unchanged,
    }