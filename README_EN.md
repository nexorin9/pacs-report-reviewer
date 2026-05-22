# PACS Image Report Code Review System

Introducing Git-style code review workflows to PACS image reporting. Senior radiologists review junior reports in a structured manner, detecting missed diagnosis patterns and quantifying review value.

## Project Overview

The PACS Image Report Code Review System is a tool for medical image report quality control. It simulates the Code Review process from software engineering, helping imaging departments implement structured report reviews, discover missed diagnosis patterns, and quantify review value.

## Core Features

- **Report Diff View**: Side-by-side comparison of initial and revised reports with highlighted differences
- **Missed Diagnosis Statistics**: Multi-dimensional analysis by physician, department, and examination type
- **Review Workflow**: Pending → InReview → Adopted/Rejected state machine
- **CLI + Web Dual Interface**: Command-line tool and web visualization interface

## Tech Stack

- **Python**: Core engine (data adapter, diff engine, review workflow, statistics reporting)
- **TypeScript/Node.js**: Web visualization service and frontend

## Core Modules

### 1. Data Adapter Layer (src/data_adapter/)
- Report data models (PACSReport, ReviewSession, ReviewAnnotation)
- JSON/CSV data loading
- Field standardization

### 2. Diff Engine (src/diff_engine/)
- Word-level diff algorithm
- Paragraph alignment (description, diagnostic conclusion)
- Difference classification (new finding, deleted finding, conclusion correction, data correction)

### 3. Review Workflow (src/review_workflow/)
- Review state machine
- ReviewSession management
- Structured review comments

### 4. Statistics Reporting (src/statistics/)
- Missed diagnosis rate statistics (RevisionRate)
- Adoption rate statistics (AdoptionRate)
- Review value quantification

### 5. CLI Tool (cli/)
- `pr list`: List pending review reports
- `pr diff <report_id>`: View diff
- `pr review <report_id>`: Submit review
- `pr stats`: View statistics report
- `pr export`: Export CSV/JSON

### 6. Web Service (web/)
- TypeScript/Express API service
- Report list and detail pages
- Statistics dashboard

## Directory Structure

```
pacs-report-reviewer/
├── src/                    # Python core modules
│   ├── data_adapter/       # Data adapter layer
│   ├── diff_engine/        # Diff engine
│   ├── review_workflow/    # Review workflow
│   ├── statistics/         # Statistics reporting
│   └── web/                # HTML generator
├── cli/                    # CLI commands
├── web/                    # TypeScript Web service
├── data/                   # Data and mock data generation
├── templates/              # Jinja2 templates
└── tests/                  # Unit tests
```

## Installation

```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies (Web service)
cd web && npm install
```

## Usage Examples

```bash
# Generate mock data
python data/cli.py generate --count 100 --scenario default

# List pending review reports
python -m cli.main list

# View report diff
python -m cli.main diff RPT001

# View statistics report
python -m cli.main stats

# Export HTML report
python -m cli.main export-html --type diff --output-dir output/
```

## Data Description

Mock data covers various missed diagnosis scenarios:
- Omitted descriptions (key findings missed in descriptions)
- Description and conclusion contradiction (description inconsistent with diagnostic conclusion)
- Measurement data deviation (numeric description errors)
- Normal variants incorrectly reported as abnormal

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
