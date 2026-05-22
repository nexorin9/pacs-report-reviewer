"""CLI main entry point for PACS Report Reviewer.

Usage: python -m cli.main <command>
"""

import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from cli.main import cli

if __name__ == "__main__":
    cli()