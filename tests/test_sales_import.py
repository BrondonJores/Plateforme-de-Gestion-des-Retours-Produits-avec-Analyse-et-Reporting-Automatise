"""Tests d'import et de création des ventes."""

from pathlib import Path

from retours_platform.domain import Product
from retours_platform.infrastructure import (
    RetoursRepository,
    preview_sales_import,
    sales_import_template_csv,
)


def test_sales_import_preview_validates_rows(tmp_path: Path) -> None:
    repo = RetoursRepository(tmp_path / "imports.db")
    repo.save_product(
        Product(
            id="PRD-NEW",
            sku="SKU-NEW",
            name="Produit test",
            category="Test",
            unit_price=25.0,
        )
    )

    csv = (
        b"sale_id;customer_name;customer_email;sale_date;product_id;quantity\n"
        b"CMD-1001;Camille Dupont;camille@example.fr;2026-12-30;PRD-NEW;2\n"
        b"CMD-1002;Lucas Martin;lucas@example.fr;2026-12-30;PRD-X;1\n"
    )
    preview = preview_sales_import(repo, csv, "ventes.csv")

    assert len(preview.sales) == 1
    assert preview.sales[0].id == "CMD-1001"
    assert preview.sales[0].total_units == 2
    assert any("produit inconnu" in error.lower() for error in preview.errors)


def test_sales_import_template_contains_required_columns() -> None:
    template = sales_import_template_csv().decode("utf-8-sig")
    assert "sale_id" in template
    assert "customer_email" in template
    assert "product_id" in template
    assert "quantity" in template
