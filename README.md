# Python Automation Toolkit

[![Tests](https://github.com/GeoCeff/Python-Automation-Toolkit/actions/workflows/tests.yml/badge.svg)](https://github.com/GeoCeff/Python-Automation-Toolkit/actions/workflows/tests.yml)

A beginner-friendly Python automation portfolio project with file organization, CSV reporting, folder backups, tests, and step-by-step learning notes.

## Repository Description

Practical Python automation examples for organizing files, generating sales reports, and creating folder backups from the command line.

## What This Automation Does

This toolkit includes three practical automations:

- File organizer: scans a folder and sorts files into `Documents`, `Images`, `Data`, `Archives`, or `Other`. Dry runs by default; supports a read-only standalone HTML preview via `--format html` (stdout only, rejected with `--apply`). Validates custom category names, refuses symlink/reparse category folders and destinations outside the source root, and refuses to overwrite existing destination files.
- CSV report generator: reads sales data and creates a Markdown summary report.
- Folder backup tool: creates timestamped `.zip` backups of a folder from a synced temporary file without overwriting existing archives (`_1`, `_2`, ... suffixes on collisions). Uses hard links (`os.link`) by default; if hard links are unavailable, Windows falls back to atomic same-directory `os.rename` (no overwrite or incomplete placeholder), while POSIX fails explicitly without publishing.

The repository also includes automated tests and a GitHub Actions workflow so the project can validate itself when pushed to GitHub.

## Tech Stack

- Python 3.10+
- Standard library only
- `argparse` for the command-line interface
- `unittest` for testing
- GitHub Actions for continuous integration

## Project Structure

```text
.
|-- data/
|   `-- sample_sales.csv
|-- lessons/
|   |-- 01_automate_files.md
|   |-- 02_automate_data_reports.md
|   `-- 03_prepare_for_github.md
|-- sample_files/
|   |-- archive.zip
|   |-- invoice.pdf
|   |-- notes.txt
|   `-- photo.jpg
|-- src/
|   `-- autotutor/
|       |-- __init__.py
|       |-- __main__.py
|       |-- backup.py
|       |-- cli.py
|       |-- csv_reporter.py
|       |-- file_organizer.py
|       `-- html_report.py
|-- tests/
|   |-- test_csv_reporter.py
|   |-- test_file_organizer.py
|   `-- test_html_report.py
|-- LICENSE
|-- PORTFOLIO.md
|-- pyproject.toml
`-- README.md
```

## Quick Start

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Run the tests:

```powershell
python -m unittest discover -s tests
```

Generate a sales report:

```powershell
autotutor report data\sample_sales.csv reports\sales_report.md
```

Preview file organization without moving anything:

```powershell
autotutor organize sample_files
```

Generate a standalone, read-only HTML dry-run report on stdout (cannot be combined with `--apply`):

```powershell
autotutor organize sample_files --format html > organizer_preview.html
```

The report's **Sort preview** control orders rows by plan order (default), conflict-renamed first, source filename (A to Z), or category (A to Z). Filename and category sorting ignore letter case, and tied rows keep their plan order. Search and category filters stay applied, and **Clear filters** leaves the chosen sort in place. Sorting only changes what the page displays: it never moves files or changes the plan. Without JavaScript, the sort control is hidden and rows appear in plan order.

Create a backup:

```powershell
autotutor backup sample_files backups
```

## Learning Path

Start with the lessons in order:

1. [Automate Files](lessons/01_automate_files.md)
2. [Automate Data Reports](lessons/02_automate_data_reports.md)
3. [Prepare for GitHub](lessons/03_prepare_for_github.md)

Each lesson explains the goal, the code idea, the command to run, and a small challenge to extend the project.

## Example Output

The file organizer dry run shows the moves before changing anything:

```text
Would move: sample_files\archive.zip -> sample_files\Archives\archive.zip
Would move: sample_files\invoice.pdf -> sample_files\Documents\invoice.pdf
Would move: sample_files\notes.txt -> sample_files\Documents\notes.txt
Would move: sample_files\photo.jpg -> sample_files\Images\photo.jpg
```

The CSV reporter creates a Markdown report with total revenue, units sold, revenue by region, and product quantities.

## Portfolio Angle

This repo shows that I can:

- Break real-world tasks into reusable Python functions.
- Build a command-line interface.
- Write tests for automation logic.
- Document how to run and extend a project.
- Prepare a repository for GitHub.

Use [PORTFOLIO.md](PORTFOLIO.md) as a short case study when sharing this project.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
