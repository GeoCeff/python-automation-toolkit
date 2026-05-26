from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from autotutor.csv_reporter import (
    SalesRow,
    render_markdown_report,
    summarize_sales,
    write_sales_report,
)


class CsvReporterTests(TestCase):
    def test_summarize_sales_calculates_totals(self) -> None:
        rows = [
            SalesRow("2026-01-01", "North", "Keyboard", 2, Decimal("50.00")),
            SalesRow("2026-01-02", "North", "Mouse", 3, Decimal("20.00")),
            SalesRow("2026-01-03", "South", "Keyboard", 1, Decimal("50.00")),
        ]

        summary = summarize_sales(rows)

        self.assertEqual(summary.order_count, 3)
        self.assertEqual(summary.total_quantity, 6)
        self.assertEqual(summary.total_revenue, Decimal("210.00"))
        self.assertEqual(summary.revenue_by_region["North"], Decimal("160.00"))
        self.assertEqual(summary.top_product, "Keyboard")

    def test_render_markdown_report_contains_key_sections(self) -> None:
        summary = summarize_sales(
            [SalesRow("2026-01-01", "North", "Keyboard", 2, Decimal("50.00"))]
        )

        report = render_markdown_report(summary)

        self.assertIn("# Sales Report", report)
        self.assertIn("Total revenue: $100.00", report)
        self.assertIn("| North | $100.00 |", report)

    def test_write_sales_report_creates_output_file(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            csv_path = folder / "sales.csv"
            output_path = folder / "report.md"
            csv_path.write_text(
                "date,region,product,quantity,unit_price\n"
                "2026-01-01,North,Keyboard,2,50.00\n",
                encoding="utf-8",
            )

            result = write_sales_report(csv_path, output_path)

            self.assertEqual(result, output_path)
            self.assertTrue(output_path.exists())
            self.assertIn("Keyboard", output_path.read_text(encoding="utf-8"))

