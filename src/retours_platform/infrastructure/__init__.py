"""Couche infrastructure : persistance SQLite, dépôts et génération de jeu de données."""

from retours_platform.infrastructure.database import get_connection, init_db
from retours_platform.infrastructure.repositories import RetoursRepository
from retours_platform.infrastructure.sales_import import (
    import_sales_preview,
    preview_sales_import,
    sales_import_template_csv,
)
from retours_platform.infrastructure.seed import seed_database

__all__ = [
    "RetoursRepository",
    "get_connection",
    "init_db",
    "seed_database",
    "preview_sales_import",
    "import_sales_preview",
    "sales_import_template_csv",
]
