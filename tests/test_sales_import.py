"""Tests d'import et de création des ventes."""

from datetime import date
from io import BytesIO
from pathlib import Path

import pandas as pd

from retours_platform.domain import Product, Sale, SaleLine
from retours_platform.infrastructure import (
    RetoursRepository,
    import_sales_preview,
    preview_sales_import,
    sales_import_template_csv,
)


def _make_repo_with_product(tmp_path: Path) -> RetoursRepository:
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
    repo.save_product(
        Product(
            id="PRD-2",
            sku="SKU-2",
            name="Produit secondaire",
            category="Test",
            unit_price=40.0,
        )
    )
    return repo


def test_sales_import_preview_validates_rows(tmp_path: Path) -> None:
    repo = _make_repo_with_product(tmp_path)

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


def test_sales_import_rejects_blank_decimal_and_conflicting_rows(tmp_path: Path) -> None:
    repo = _make_repo_with_product(tmp_path)

    csv = (
        b"sale_id;customer_name;customer_email;sale_date;product_id;quantity\n"
        b";Camille Dupont;camille@example.fr;2026-12-30;PRD-NEW;1\n"
        b"CMD-2001;Lucas Martin;lucas@example.fr;2026-12-30;PRD-NEW;2.5\n"
        b"CMD-2002;Sara Ali;sara@example.fr;2026-12-30;PRD-NEW;1\n"
        b"CMD-2002;Autre Client;sara@example.fr;2026-12-30;PRD-2;1\n"
    )
    preview = preview_sales_import(repo, csv, "ventes.csv")

    assert any("vides" in e.lower() for e in preview.errors)
    assert any("quantité invalide" in e.lower() for e in preview.errors)
    assert any("incohérentes" in e.lower() for e in preview.errors)


def test_sales_import_excel_timestamp_and_duplicates(tmp_path: Path) -> None:
    repo = _make_repo_with_product(tmp_path)
    repo.save_sale(
        Sale(
            id="CMD-EXISTING",
            customer_name="Deja La",
            customer_email="deja@example.fr",
            sale_date=date(2026, 12, 1),
            lines=[
                SaleLine(
                    id="SL-EXISTING-1",
                    sale_id="CMD-EXISTING",
                    product_id="PRD-NEW",
                    product_name="Produit test",
                    quantity=1,
                    unit_price=25.0,
                )
            ],
        )
    )

    df = pd.DataFrame(
        [
            {
                "sale_id": "CMD-EXISTING",
                "customer_name": "Deja La",
                "customer_email": "deja@example.fr",
                "sale_date": pd.Timestamp("2026-12-01"),
                "product_id": "PRD-NEW",
                "quantity": 1,
            },
            {
                "sale_id": "CMD-XLSX",
                "customer_name": "Nadia Benali",
                "customer_email": "nadia@example.fr",
                "sale_date": pd.Timestamp("2026-12-28 00:00:00"),
                "product_id": "PRD-NEW",
                "quantity": 1.0,
            },
            {
                "sale_id": "CMD-XLSX",
                "customer_name": "Nadia Benali",
                "customer_email": "nadia@example.fr",
                "sale_date": pd.Timestamp("2026-12-28 00:00:00"),
                "product_id": "PRD-2",
                "quantity": 2.0,
            },
        ]
    )
    buf = BytesIO()
    df.to_excel(buf, index=False)

    preview = preview_sales_import(repo, buf.getvalue(), "ventes.xlsx")
    assert not preview.errors
    assert preview.duplicate_sale_ids == ["CMD-EXISTING"]
    assert len(preview.sales) == 1
    assert preview.sales[0].total_units == 3

    imported, duplicates = import_sales_preview(repo, preview)
    assert (imported, duplicates) == (1, 1)
    saved = repo.get_sale("CMD-XLSX")
    assert saved is not None
    assert len(saved.lines) == 2


def test_sales_import_template_contains_required_columns() -> None:
    template = sales_import_template_csv().decode("utf-8-sig")
    assert "sale_id" in template
    assert "customer_email" in template
    assert "product_id" in template
    assert "quantity" in template
