"""Tests unitaires des exports CSV, Excel et PDF."""

from datetime import date
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

from retours_platform.analytics import (
    compare_periods,
    compute_global_kpis,
    compute_product_stats,
    compute_reason_stats,
)
from retours_platform.exports import (
    export_report_excel,
    export_report_pdf,
    export_returns_costs_csv,
)
from retours_platform.infrastructure import RetoursRepository, seed_database


def test_exports_csv_excel_and_pdf_generation(tmp_path: Path) -> None:
    """Vérifie la génération et la validité des exports CSV, XLSX et PDF."""
    repo = RetoursRepository(tmp_path / "exports.db")
    seed_database(repo)
    products = repo.list_products()
    products_by_id = {p.id: p for p in products}
    sales = repo.list_sales()
    returns = repo.list_returns()

    kpis = compute_global_kpis(sales, returns)
    prod_stats = compute_product_stats(products, sales, returns)
    reason_stats = compute_reason_stats(sales, returns)
    comparison = compare_periods(
        sales,
        returns,
        p1_start=date(2026, 9, 1),
        p1_end=date(2026, 10, 15),
        p2_start=date(2026, 10, 16),
        p2_end=date(2026, 11, 29),
    )

    csv_path = tmp_path / "couts.csv"
    csv_bytes = export_returns_costs_csv(returns, products_by_id, output_path=csv_path)
    assert csv_path.exists()
    csv_text = csv_bytes.decode("utf-8-sig")
    assert "Coût Total Retour (EUR)" in csv_text
    assert "RET-0001" in csv_text

    xlsx_path = tmp_path / "rapport.xlsx"
    xlsx_bytes = export_report_excel(
        kpis,
        prod_stats,
        reason_stats,
        returns,
        products_by_id,
        comparison=comparison,
        output_path=xlsx_path,
    )
    assert xlsx_path.exists()
    wb = load_workbook(BytesIO(xlsx_bytes))
    assert wb.sheetnames == [
        "Synthèse KPI",
        "Coûts & Retours",
        "Par Produit",
        "Par Motif",
        "Comparaison Périodes",
    ]

    pdf_path = tmp_path / "rapport.pdf"
    pdf_bytes = export_report_pdf(
        kpis,
        prod_stats,
        reason_stats,
        comparison=comparison,
        output_path=pdf_path,
    )
    assert pdf_path.exists()
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
