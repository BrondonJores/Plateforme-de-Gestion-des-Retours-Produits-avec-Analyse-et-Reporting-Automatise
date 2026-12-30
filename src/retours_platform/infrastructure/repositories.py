"""Dépôt SQLite pour la persistance des paramètres, ventes et retours."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from retours_platform.config import PlatformConfig
from retours_platform.domain import (
    DomainValidationError,
    Product,
    ReturnReason,
    ReturnRequest,
    ReturnStatus,
    Sale,
    SaleLine,
    create_validated_return,
    transition_return_status,
)
from retours_platform.infrastructure.database import get_connection, init_db

_SETTING_RETURN_WINDOW = "return_window_days"
_SETTING_RESTOCKING_FEE = "restocking_fee_rate"
_SETTING_CURRENCY = "currency"


class RetoursRepository:
    """Dépôt applicatif centralisant l'accès SQLite aux données métier."""

    def __init__(self, db_path: Path) -> None:
        """Initialise le dépôt et garantit l'existence du schéma SQLite."""
        self.db_path = Path(db_path)
        init_db(self.db_path)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        conn = get_connection(self.db_path)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    @staticmethod
    def _row_to_product(row: sqlite3.Row) -> Product:
        return Product(
            id=row["id"],
            sku=row["sku"],
            name=row["name"],
            category=row["category"],
            unit_price=float(row["unit_price"]),
        )

    @staticmethod
    def _row_to_sale_line(row: sqlite3.Row) -> SaleLine:
        return SaleLine(
            id=row["id"],
            sale_id=row["sale_id"],
            product_id=row["product_id"],
            product_name=row["product_name"],
            quantity=int(row["quantity"]),
            unit_price=float(row["unit_price"]),
        )

    @staticmethod
    def _row_to_return(row: sqlite3.Row) -> ReturnRequest:
        updated_raw = row["updated_at"]
        return ReturnRequest(
            id=row["id"],
            sale_id=row["sale_id"],
            sale_line_id=row["sale_line_id"],
            product_id=row["product_id"],
            quantity=int(row["quantity"]),
            request_date=date.fromisoformat(row["request_date"]),
            reason=ReturnReason(row["reason"]),
            status=ReturnStatus(row["status"]),
            rejection_reason=row["rejection_reason"],
            refund_amount=float(row["refund_amount"]),
            restocking_fee=float(row["restocking_fee"]),
            notes=row["notes"],
            updated_at=date.fromisoformat(updated_raw) if updated_raw else None,
        )

    def _upsert_setting(self, key: str, value: str) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO settings (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def get_config(self) -> PlatformConfig:
        """Charge la configuration persistée en fusionnant avec les défauts."""
        defaults = PlatformConfig(db_path=self.db_path)
        with self._connection() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
        values = {row["key"]: row["value"] for row in rows}
        return PlatformConfig(
            return_window_days=int(
                values.get(_SETTING_RETURN_WINDOW, defaults.return_window_days)
            ),
            restocking_fee_rate=float(
                values.get(_SETTING_RESTOCKING_FEE, defaults.restocking_fee_rate)
            ),
            currency=values.get(_SETTING_CURRENCY, defaults.currency),
            db_path=self.db_path,
        )

    def update_return_window_days(self, days: int) -> PlatformConfig:
        """Met à jour le délai maximal de retour configurable."""
        current = self.get_config()
        updated = PlatformConfig(
            return_window_days=days,
            restocking_fee_rate=current.restocking_fee_rate,
            currency=current.currency,
            db_path=self.db_path,
        )
        self._upsert_setting(_SETTING_RETURN_WINDOW, str(updated.return_window_days))
        return updated

    def update_restocking_fee_rate(self, rate: float) -> PlatformConfig:
        """Met à jour le taux de frais de restockage configurable."""
        current = self.get_config()
        updated = PlatformConfig(
            return_window_days=current.return_window_days,
            restocking_fee_rate=rate,
            currency=current.currency,
            db_path=self.db_path,
        )
        self._upsert_setting(_SETTING_RESTOCKING_FEE, str(updated.restocking_fee_rate))
        return updated

    # ------------------------------------------------------------------
    # Produits
    # ------------------------------------------------------------------

    def upsert_products(self, products: list[Product]) -> None:
        """Insère ou met à jour une liste de produits dans le catalogue."""
        if not products:
            return
        with self._connection() as conn:
            conn.executemany(
                """
                INSERT INTO products (id, sku, name, category, unit_price)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    sku = excluded.sku,
                    name = excluded.name,
                    category = excluded.category,
                    unit_price = excluded.unit_price
                """,
                [
                    (p.id, p.sku, p.name, p.category, p.unit_price)
                    for p in products
                ],
            )

    def save_product(self, product: Product) -> Product:
        """Crée ou met à jour un produit du catalogue."""
        self.upsert_products([product])
        return product

    def list_products(self) -> list[Product]:
        """Retourne l'ensemble des produits triés par identifiant."""
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT id, sku, name, category, unit_price FROM products ORDER BY id"
            ).fetchall()
        return [self._row_to_product(row) for row in rows]

    def get_product(self, product_id: str) -> Product | None:
        """Retourne un produit par identifiant ou None s'il est absent."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT id, sku, name, category, unit_price FROM products WHERE id = ?",
                (product_id,),
            ).fetchone()
        return self._row_to_product(row) if row is not None else None

    # ------------------------------------------------------------------
    # Ventes et lignes de commande
    # ------------------------------------------------------------------

    def save_sale(self, sale: Sale) -> None:
        """Persiste une vente et ses lignes associées."""
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO sales (id, customer_name, customer_email, sale_date)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    customer_name = excluded.customer_name,
                    customer_email = excluded.customer_email,
                    sale_date = excluded.sale_date
                """,
                (sale.id, sale.customer_name, sale.customer_email, sale.sale_date.isoformat()),
            )
            conn.executemany(
                """
                INSERT INTO sale_lines (
                    id, sale_id, product_id, product_name, quantity, unit_price
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    sale_id = excluded.sale_id,
                    product_id = excluded.product_id,
                    product_name = excluded.product_name,
                    quantity = excluded.quantity,
                    unit_price = excluded.unit_price
                """,
                [
                    (
                        line.id,
                        line.sale_id,
                        line.product_id,
                        line.product_name,
                        line.quantity,
                        line.unit_price,
                    )
                    for line in sale.lines
                ],
            )

    def list_sales(self) -> list[Sale]:
        """Retourne toutes les ventes avec leurs lignes, triées par identifiant."""
        with self._connection() as conn:
            sale_rows = conn.execute(
                "SELECT id, customer_name, customer_email, sale_date FROM sales ORDER BY id"
            ).fetchall()
            line_rows = conn.execute(
                """
                SELECT id, sale_id, product_id, product_name, quantity, unit_price
                FROM sale_lines
                ORDER BY id
                """
            ).fetchall()

        lines_by_sale: dict[str, list[SaleLine]] = {}
        for row in line_rows:
            line = self._row_to_sale_line(row)
            lines_by_sale.setdefault(line.sale_id, []).append(line)

        return [
            Sale(
                id=row["id"],
                customer_name=row["customer_name"],
                customer_email=row["customer_email"],
                sale_date=date.fromisoformat(row["sale_date"]),
                lines=lines_by_sale.get(row["id"], []),
            )
            for row in sale_rows
        ]

    def next_sale_id(self) -> str:
        """Calcule le prochain identifiant séquentiel au format CMD-XXXX."""
        with self._connection() as conn:
            rows = conn.execute("SELECT id FROM sales").fetchall()
        max_num = 0
        for row in rows:
            raw_id: str = row["id"]
            if raw_id.startswith("CMD-"):
                suffix = raw_id[4:]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"CMD-{max_num + 1:04d}"

    def next_sale_line_id(self) -> str:
        """Calcule le prochain identifiant séquentiel au format SL-XXXX."""
        with self._connection() as conn:
            rows = conn.execute("SELECT id FROM sale_lines").fetchall()
        max_num = 0
        for row in rows:
            raw_id: str = row["id"]
            if raw_id.startswith("SL-"):
                suffix = raw_id[4:]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"SL-{max_num + 1:04d}"

    def get_sale(self, sale_id: str) -> Sale | None:
        """Retourne une vente complète par identifiant ou None."""
        with self._connection() as conn:
            sale_row = conn.execute(
                "SELECT id, customer_name, customer_email, sale_date FROM sales WHERE id = ?",
                (sale_id,),
            ).fetchone()
            if sale_row is None:
                return None
            line_rows = conn.execute(
                """
                SELECT id, sale_id, product_id, product_name, quantity, unit_price
                FROM sale_lines
                WHERE sale_id = ?
                ORDER BY id
                """,
                (sale_id,),
            ).fetchall()
        return Sale(
            id=sale_row["id"],
            customer_name=sale_row["customer_name"],
            customer_email=sale_row["customer_email"],
            sale_date=date.fromisoformat(sale_row["sale_date"]),
            lines=[self._row_to_sale_line(row) for row in line_rows],
        )

    def get_sale_line(self, sale_line_id: str) -> SaleLine | None:
        """Retourne une ligne de vente par identifiant ou None."""
        with self._connection() as conn:
            row = conn.execute(
                """
                SELECT id, sale_id, product_id, product_name, quantity, unit_price
                FROM sale_lines
                WHERE id = ?
                """,
                (sale_line_id,),
            ).fetchone()
        return self._row_to_sale_line(row) if row is not None else None

    # ------------------------------------------------------------------
    # Retours
    # ------------------------------------------------------------------

    def list_returns(self, sale_line_id: str | None = None) -> list[ReturnRequest]:
        """Liste les demandes de retour, filtrées optionnellement par ligne de vente."""
        with self._connection() as conn:
            if sale_line_id is not None:
                rows = conn.execute(
                    """
                    SELECT id, sale_id, sale_line_id, product_id, quantity, request_date,
                           reason, status, rejection_reason, refund_amount, restocking_fee,
                           notes, updated_at
                    FROM returns
                    WHERE sale_line_id = ?
                    ORDER BY id
                    """,
                    (sale_line_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, sale_id, sale_line_id, product_id, quantity, request_date,
                           reason, status, rejection_reason, refund_amount, restocking_fee,
                           notes, updated_at
                    FROM returns
                    ORDER BY id
                    """
                ).fetchall()
        return [self._row_to_return(row) for row in rows]

    def get_return(self, return_id: str) -> ReturnRequest | None:
        """Retourne une demande de retour par identifiant ou None."""
        with self._connection() as conn:
            row = conn.execute(
                """
                SELECT id, sale_id, sale_line_id, product_id, quantity, request_date,
                       reason, status, rejection_reason, refund_amount, restocking_fee,
                       notes, updated_at
                FROM returns
                WHERE id = ?
                """,
                (return_id,),
            ).fetchone()
        return self._row_to_return(row) if row is not None else None

    def next_return_id(self) -> str:
        """Calcule le prochain identifiant séquentiel au format RET-XXXX."""
        with self._connection() as conn:
            rows = conn.execute("SELECT id FROM returns").fetchall()
        max_num = 0
        for row in rows:
            raw_id: str = row["id"]
            if raw_id.startswith("RET-"):
                suffix = raw_id[4:]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"RET-{max_num + 1:04d}"

    def save_return(self, ret: ReturnRequest) -> ReturnRequest:
        """Persiste ou met à jour une demande de retour."""
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO returns (
                    id, sale_id, sale_line_id, product_id, quantity, request_date,
                    reason, status, rejection_reason, refund_amount, restocking_fee,
                    notes, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    sale_id = excluded.sale_id,
                    sale_line_id = excluded.sale_line_id,
                    product_id = excluded.product_id,
                    quantity = excluded.quantity,
                    request_date = excluded.request_date,
                    reason = excluded.reason,
                    status = excluded.status,
                    rejection_reason = excluded.rejection_reason,
                    refund_amount = excluded.refund_amount,
                    restocking_fee = excluded.restocking_fee,
                    notes = excluded.notes,
                    updated_at = excluded.updated_at
                """,
                (
                    ret.id,
                    ret.sale_id,
                    ret.sale_line_id,
                    ret.product_id,
                    ret.quantity,
                    ret.request_date.isoformat(),
                    ret.reason.value,
                    ret.status.value,
                    ret.rejection_reason,
                    ret.refund_amount,
                    ret.restocking_fee,
                    ret.notes,
                    ret.updated_at.isoformat() if ret.updated_at else None,
                ),
            )
        return ret

    def submit_return(
        self,
        sale_id: str,
        sale_line_id: str,
        quantity: int,
        request_date: date,
        reason: ReturnReason,
        *,
        product_id: str | None = None,
        notes: str = "",
        auto_reject_out_of_window: bool = True,
        initial_status: ReturnStatus = ReturnStatus.DEMANDE,
    ) -> ReturnRequest:
        """Valide métier puis enregistre une nouvelle demande de retour."""
        sale = self.get_sale(sale_id)
        if sale is None:
            raise DomainValidationError(f"Vente introuvable : '{sale_id}'.")

        sale_line = self.get_sale_line(sale_line_id)
        if sale_line is None:
            raise DomainValidationError(f"Ligne de vente introuvable : '{sale_line_id}'.")

        existing_returns = self.list_returns(sale_line_id=sale_line_id)
        config = self.get_config()
        return_id = self.next_return_id()

        ret = create_validated_return(
            return_id=return_id,
            sale=sale,
            sale_line=sale_line,
            quantity=quantity,
            request_date=request_date,
            reason=reason,
            existing_returns=existing_returns,
            product_id=product_id,
            return_window_days=config.return_window_days,
            restocking_fee_rate=config.restocking_fee_rate,
            notes=notes,
            auto_reject_out_of_window=auto_reject_out_of_window,
            initial_status=initial_status,
        )
        return self.save_return(ret)

    def update_return_status(
        self,
        return_id: str,
        target_status: ReturnStatus,
        *,
        rejection_reason: str | None = None,
        transition_date: date | None = None,
    ) -> ReturnRequest:
        """Applique une transition d'état validée et met à jour la base."""
        ret = self.get_return(return_id)
        if ret is None:
            raise DomainValidationError(f"Demande de retour introuvable : '{return_id}'.")

        sale_line = self.get_sale_line(ret.sale_line_id)
        if sale_line is None:
            raise DomainValidationError(
                f"Ligne de vente associée introuvable : '{ret.sale_line_id}'."
            )

        config = self.get_config()
        updated = transition_return_status(
            ret,
            target_status,
            rejection_reason=rejection_reason,
            transition_date=transition_date,
            unit_price=sale_line.unit_price,
            restocking_fee_rate=config.restocking_fee_rate,
        )
        return self.save_return(updated)

    def clear_all(self) -> None:
        """Vide toutes les tables de données dans l'ordre des clés étrangères."""
        with self._connection() as conn:
            conn.execute("DELETE FROM returns")
            conn.execute("DELETE FROM sale_lines")
            conn.execute("DELETE FROM sales")
            conn.execute("DELETE FROM products")
            conn.execute("DELETE FROM settings")
