"""Data loader for PACS reports and review sessions."""

import json
import csv
from pathlib import Path
from typing import List, Optional, Union

from .models import PACSReport, ReviewSession, ReviewAnnotation


class DataLoader:
    """Loads PACS report data from JSON or CSV files."""

    def __init__(self, data_dir: str = "data"):
        """Initialize the data loader.

        Args:
            data_dir: Base directory for data files
        """
        self.data_dir = Path(data_dir)

    def load_reports(self, filename: str) -> List[PACSReport]:
        """Load reports from a JSON file.

        Args:
            filename: Name of the file in data_dir

        Returns:
            List of PACSReport objects
        """
        filepath = self.data_dir / filename
        return load_from_json(filepath)

    def load_reviews(self, filename: str) -> List[ReviewSession]:
        """Load review sessions from a JSON file.

        Args:
            filename: Name of the file in data_dir

        Returns:
            List of ReviewSession objects
        """
        filepath = self.data_dir / filename
        return load_reviews_from_json(filepath)

    def load_reports_from_csv(self, filename: str) -> List[PACSReport]:
        """Load reports from a CSV file.

        Args:
            filename: Name of the file in data_dir

        Returns:
            List of PACSReport objects
        """
        filepath = self.data_dir / filename
        return load_from_csv(filepath)


def load_from_json(filepath: Union[str, Path]) -> List[PACSReport]:
    """Load reports from a JSON file.

    Args:
        filepath: Path to the JSON file

    Returns:
        List of PACSReport objects
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Data file not found: {filepath}")

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        return [PACSReport.from_dict(item) for item in data]
    elif isinstance(data, dict) and "reports" in data:
        return [PACSReport.from_dict(item) for item in data["reports"]]
    else:
        raise ValueError(f"Invalid JSON structure in {filepath}")


def load_reviews_from_json(filepath: Union[str, Path]) -> List[ReviewSession]:
    """Load review sessions from a JSON file.

    Args:
        filepath: Path to the JSON file

    Returns:
        List of ReviewSession objects
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Data file not found: {filepath}")

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        return [ReviewSession.from_dict(item) for item in data]
    elif isinstance(data, dict) and "reviews" in data:
        return [ReviewSession.from_dict(item) for item in data["reviews"]]
    else:
        raise ValueError(f"Invalid JSON structure in {filepath}")


def load_from_csv(filepath: Union[str, Path]) -> List[PACSReport]:
    """Load reports from a CSV file.

    Args:
        filepath: Path to the CSV file

    Returns:
        List of PACSReport objects
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Data file not found: {filepath}")

    reports = []
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            reports.append(PACSReport.from_dict(row))

    return reports