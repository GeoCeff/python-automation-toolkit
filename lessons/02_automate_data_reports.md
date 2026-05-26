# Lesson 2: Automate Data Reports

## Goal

Build a script that reads CSV sales data and generates a Markdown report.

This is useful when you need to turn raw data into a repeatable summary.

## Automation Idea

The report automation has three steps:

1. Load rows from a CSV file.
2. Calculate useful summary numbers.
3. Render the result as Markdown.

## Run It

```powershell
autotutor report data\sample_sales.csv reports\sales_report.md
```

After running the command, open `reports/sales_report.md`.

## Read the Code

Open `src/autotutor/csv_reporter.py`.

The important functions are:

- `load_sales_rows(...)`
- `summarize_sales(...)`
- `render_markdown_report(...)`
- `write_sales_report(...)`

The CLI command calls these functions, but the functions do the real work.

## Challenge

Add a new section to the report:

- Average order value.
- Best-selling product by quantity.
- Total revenue by month.

Pick one and update both the code and tests.

