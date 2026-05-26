# Python Automation Tutorial Portfolio

Learn automation by building a small, useful Python toolkit that you can show on GitHub.

This project is designed for two goals:

1. Practice practical automation skills step by step.
2. Create a clean portfolio repository with runnable examples, tests, and documentation.

## What You Will Build

The toolkit includes three beginner-friendly automations:

- File organizer: sorts messy files into folders by file type.
- CSV reporter: reads sales data and generates a Markdown summary report.
- Folder backup: creates a timestamped `.zip` backup of a directory.

All examples use Python's standard library, so you can focus on automation logic before adding external packages.

## Project Structure

```text
.
├── data/
│   └── sample_sales.csv
├── lessons/
│   ├── 01_automate_files.md
│   ├── 02_automate_data_reports.md
│   └── 03_prepare_for_github.md
├── sample_files/
│   ├── archive.zip
│   ├── invoice.pdf
│   ├── notes.txt
│   └── photo.jpg
├── src/
│   └── autotutor/
│       ├── __init__.py
│       ├── __main__.py
│       ├── backup.py
│       ├── cli.py
│       ├── csv_reporter.py
│       └── file_organizer.py
├── tests/
│   ├── test_csv_reporter.py
│   └── test_file_organizer.py
├── PORTFOLIO.md
├── pyproject.toml
└── README.md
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

## Portfolio Angle

This repo shows that you can:

- Break a real-world task into reusable Python functions.
- Build a command-line interface.
- Write tests for automation logic.
- Document how to run and extend a project.
- Prepare a repository for GitHub.

Use [PORTFOLIO.md](PORTFOLIO.md) as a short case study when sharing this project.
