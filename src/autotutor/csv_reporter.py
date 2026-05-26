from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True)
class SalesRow:
    date: str
    region: str
    product: str
    quantity: int
    unit_price: Decimal

    @property
    def revenue(self) -> Decimal:
        return self.quantity * self.unit_price


@dataclass(frozen=True)
class SalesSummary:
    order_count: int
    total_quantity: int
    total_revenue: Decimal
    revenue_by_region: dict[str, Decimal]
    quantity_by_product: dict[str, int]
    top_product: str | None


def load_sales_rows(csv_path: str | Path) -> list[SalesRow]:
    """Load sales rows from a CSV file."""
    path = Path(csv_path)
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return [
            SalesRow(
                date=row["date"],
                region=row["region"],
                product=row["product"],
                quantity=int(row["quantity"]),
                unit_price=Decimal(row["unit_price"]),
            )
            for row in reader
        ]


def summarize_sales(rows: list[SalesRow]) -> SalesSummary:
    """Create summary metrics from sales rows."""
    revenue_by_region: defaultdict[str, Decimal] = defaultdict(Decimal)
    quantity_by_product: Counter[str] = Counter()

    total_quantity = 0
    total_revenue = Decimal("0")

    for row in rows:
        total_quantity += row.quantity
        total_revenue += row.revenue
        revenue_by_region[row.region] += row.revenue
        quantity_by_product[row.product] += row.quantity

    top_product = quantity_by_product.most_common(1)[0][0] if quantity_by_product else None

    return SalesSummary(
        order_count=len(rows),
        total_quantity=total_quantity,
        total_revenue=total_revenue,
        revenue_by_region=dict(sorted(revenue_by_region.items())),
        quantity_by_product=dict(sorted(quantity_by_product.items())),
        top_product=top_product,
    )


def money(value: Decimal) -> str:
    return f"${value.quantize(Decimal('0.01'))}"


def render_markdown_report(summary: SalesSummary) -> str:
    """Render a sales summary as Markdown."""
    lines = [
        "# Sales Report",
        "",
        "## Summary",
        "",
        f"- Orders: {summary.order_count}",
        f"- Units sold: {summary.total_quantity}",
        f"- Total revenue: {money(summary.total_revenue)}",
        f"- Top product: {summary.top_product or 'N/A'}",
        "",
        "## Revenue by Region",
        "",
        "| Region | Revenue |",
        "| --- | ---: |",
    ]

    for region, revenue in summary.revenue_by_region.items():
        lines.append(f"| {region} | {money(revenue)} |")

    lines.extend(
        [
            "",
            "## Quantity by Product",
            "",
            "| Product | Units |",
            "| --- | ---: |",
        ]
    )

    for product, quantity in summary.quantity_by_product.items():
        lines.append(f"| {product} | {quantity} |")

    lines.append("")
    return "\n".join(lines)


def write_sales_report(csv_path: str | Path, output_path: str | Path) -> Path:
    """Generate a Markdown sales report from a CSV file."""
    rows = load_sales_rows(csv_path)
    summary = summarize_sales(rows)
    report = render_markdown_report(summary)

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(report, encoding="utf-8")
    return destination

