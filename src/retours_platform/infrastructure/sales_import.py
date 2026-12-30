"""Import contrôlé des ventes depuis CSV ou Excel."""

from dataclasses import dataclass
from datetime import date
from io import BytesIO
from pathlib import Path

import pandas as pd

from retours_platform.domain import Sale, SaleLine
from retours_platform.infrastructure.repositories import RetoursRepository

REQUIRED_COLUMNS = (
    "sale_id",
    "customer_name",
    "customer_email",
    "sale_date",
    "product_id",
    "quantity",
)


@dataclass(frozen=True)
class SaleImportPreview:
    sales: list[Sale]
    errors: list[str]
    duplicate_sale_ids: list[str]


def sales_import_template_csv() -> bytes:
    """Retourne un modèle CSV UTF-8 prêt à être complété."""
    df = pd.DataFrame(
        [
            {
                "sale_id": "CMD-1001",
                "customer_name": "Camille Dupont",
                "customer_email": "camille.dupont@example.fr",
                "sale_date": "2026-12-30",
                "product_id": "PRD-001",
                "quantity": 1,
            }
        ]
    )
    return df.to_csv(index=False, sep=";").encode("utf-8-sig")


def preview_sales_import(
    repo: RetoursRepository,
    content: bytes,
    filename: str,
) -> SaleImportPreview:
    """Analyse un fichier CSV/XLSX sans écrire dans la base."""
    suffix = Path(filename).suffix.lower()
    try:
        if suffix == ".csv":
            frame = pd.read_csv(BytesIO(content), sep=None, engine="python")
        elif suffix in {".xlsx", ".xls"}:
            frame = pd.read_excel(BytesIO(content))
        else:
            return SaleImportPreview(
                [],
                [f"Format non pris en charge : {suffix or 'aucune extension'}"],
                [],
            )
    except Exception as exc:
        return SaleImportPreview([], [f"Impossible de lire le fichier : {exc}"], [])

    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        return SaleImportPreview(
            [],
            [f"Colonnes obligatoires manquantes : {', '.join(missing)}"],
            [],
        )

    products = {product.id: product for product in repo.list_products()}
    existing_sales = {sale.id for sale in repo.list_sales()}
    sales_by_id: dict[str, Sale] = {}
    errors: list[str] = []
    duplicate_ids: list[str] = []

    for row_number, row in frame.iterrows():
        line_number = int(row_number) + 2
        sale_id = str(row["sale_id"]).strip()
        customer_name = str(row["customer_name"]).strip()
        customer_email = str(row["customer_email"]).strip()
        product_id = str(row["product_id"]).strip()

        if not all((sale_id, customer_name, customer_email, product_id)):
            errors.append(f"Ligne {line_number} : champs obligatoires vides.")
            continue
        if sale_id in existing_sales or sale_id in duplicate_ids:
            if sale_id not in duplicate_ids:
                duplicate_ids.append(sale_id)
            continue
        if product_id not in products:
            errors.append(f"Ligne {line_number} : produit inconnu '{product_id}'.")
            continue

        try:
            sale_date = date.fromisoformat(str(row["sale_date"]).strip())
        except (TypeError, ValueError):
            errors.append(f"Ligne {line_number} : date de vente invalide.")
            continue

        try:
            quantity = int(row["quantity"])
        except (TypeError, ValueError):
            errors.append(f"Ligne {line_number} : quantité invalide.")
            continue
        if quantity <= 0:
            errors.append(f"Ligne {line_number} : quantité strictement positive requise.")
            continue

        product = products[product_id]
        line = SaleLine(
            id=f"{sale_id}-TEMP",
            sale_id=sale_id,
            product_id=product.id,
            product_name=product.name,
            quantity=quantity,
            unit_price=product.unit_price,
        )

        if sale_id not in sales_by_id:
            sales_by_id[sale_id] = Sale(
                id=sale_id,
                customer_name=customer_name,
                customer_email=customer_email,
                sale_date=sale_date,
                lines=[line],
            )
        else:
            sales_by_id[sale_id].lines.append(line)

    sales = list(sales_by_id.values())
    for sale in sales:
        for index, line in enumerate(sale.lines, start=1):
            line.id = f"SL-{sale.id}-{index}"

    return SaleImportPreview(sales=sales, errors=errors, duplicate_sale_ids=duplicate_ids)


def import_sales_preview(repo: RetoursRepository, preview: SaleImportPreview) -> tuple[int, int]:
    """Importe atomiquement les ventes validées d'un aperçu."""
    if preview.errors:
        raise ValueError("Corrigez les erreurs du fichier avant l'import.")
    imported = 0
    for sale in preview.sales:
        repo.save_sale(sale)
        imported += 1
    return imported, len(preview.duplicate_sale_ids)
