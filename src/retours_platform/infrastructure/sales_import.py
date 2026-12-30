"""Import contrôlé des ventes depuis CSV ou Excel."""

from dataclasses import dataclass
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from typing import Any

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


def _clean_text(value: Any) -> str:
    """Convertit une cellule pandas en texte propre, en traitant NaN/None comme vide."""
    if pd.isna(value):
        return ""
    return str(value).strip()


def _parse_sale_date(value: Any) -> date | None:
    """Parse une date ISO (YYYY-MM-DD) ou un objet date/datetime/Timestamp Excel."""
    if pd.isna(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = str(value).strip()
    if not raw:
        return None
    # Gère aussi les horodatages produits par Excel/pandas du type "2026-12-30 00:00:00".
    if " " in raw or "T" in raw:
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
        except ValueError:
            pass
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def _parse_positive_int(value: Any) -> int | None:
    """Parse un entier strictement positif sans tronquer silencieusement les décimaux."""
    if pd.isna(value) or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, float):
        if not value.is_integer():
            return None
        parsed = int(value)
        return parsed if parsed > 0 else None
    raw = str(value).strip().replace(",", ".")
    if not raw:
        return None
    try:
        as_float = float(raw)
    except ValueError:
        return None
    if not as_float.is_integer():
        return None
    parsed = int(as_float)
    return parsed if parsed > 0 else None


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
        sale_id = _clean_text(row["sale_id"])
        customer_name = _clean_text(row["customer_name"])
        customer_email = _clean_text(row["customer_email"])
        product_id = _clean_text(row["product_id"])

        if not all((sale_id, customer_name, customer_email, product_id)):
            errors.append(f"Ligne {line_number} : champs obligatoires vides.")
            continue
        if sale_id in existing_sales:
            if sale_id not in duplicate_ids:
                duplicate_ids.append(sale_id)
            continue
        if product_id not in products:
            errors.append(f"Ligne {line_number} : produit inconnu '{product_id}'.")
            continue

        sale_date = _parse_sale_date(row["sale_date"])
        if sale_date is None:
            errors.append(f"Ligne {line_number} : date de vente invalide.")
            continue

        quantity = _parse_positive_int(row["quantity"])
        if quantity is None:
            errors.append(
                f"Ligne {line_number} : quantité invalide (entier strictement positif requis)."
            )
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
            existing = sales_by_id[sale_id]
            if (
                existing.customer_name != customer_name
                or existing.customer_email != customer_email
                or existing.sale_date != sale_date
            ):
                errors.append(
                    f"Ligne {line_number} : métadonnées incohérentes pour la vente '{sale_id}'."
                )
                continue
            existing.lines.append(line)

    sales = list(sales_by_id.values())
    for sale in sales:
        for index, line in enumerate(sale.lines, start=1):
            line.id = f"SL-{sale.id}-{index}"

    return SaleImportPreview(sales=sales, errors=errors, duplicate_sale_ids=duplicate_ids)


def import_sales_preview(repo: RetoursRepository, preview: SaleImportPreview) -> tuple[int, int]:
    """Importe les ventes validées d'un aperçu sans erreur."""
    if preview.errors:
        raise ValueError("Corrigez les erreurs du fichier avant l'import.")
    imported = 0
    for sale in preview.sales:
        repo.save_sale(sale)
        imported += 1
    return imported, len(preview.duplicate_sale_ids)
