# Portfolio Case Study

## Project

Python Automation Toolkit

## Problem

Many repetitive computer tasks are small but time-consuming: cleaning folders, summarizing CSV files, and backing up work. This project turns those tasks into reusable command-line automations.

## Solution

I built a Python toolkit with three automations:

- A file organizer that groups files by extension.
- A CSV reporter that creates a Markdown sales summary.
- A folder backup command that creates timestamped zip archives.

## Technical Highlights

- Python standard library only.
- Command-line interface with `argparse`.
- Reusable functions separated from CLI code.
- Unit tests for the core automation behavior.
- Clear tutorial documentation for each feature.
- GitHub Actions workflow for automated test checks.

## What I Learned

- How to use `pathlib` for safer file handling.
- How to design dry-run behavior before changing files.
- How to parse CSV data and generate reports.
- How to test automation logic with temporary folders.
- How to prepare a project for GitHub as a portfolio piece.

## Demo Commands

```powershell
python -m pip install -e .
autotutor report data\sample_sales.csv reports\sales_report.md
autotutor organize sample_files
autotutor backup sample_files backups
python -m unittest discover -s tests
```

## Next Improvements

- Add a scheduler example.
- Add spreadsheet export with `.xlsx`.
- Add email notification for completed reports.
- Add screenshots or GIFs to the README.
