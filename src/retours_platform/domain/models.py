"""Modèles métier de la plateforme de gestion des retours."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class ReturnStatus(StrEnum):
    """États possibles d'une demande de retour."""

    DEMANDE = "demandé"
    ACCEPTE = "accepté"
    REFUSE = "refusé"
    REMBOURSE = "remboursé"


class ReturnReason(StrEnum):
    """Motifs normalisés de retour produit."""

    DEFECTUEUX = "Produit défectueux"
    ENDOMMAGE = "Endommagé à la livraison"
    NON_CONFORME = "Non conforme à la description"
    ERREUR_COMMANDE = "Erreur de commande / taille"
    INSATISFACTION = "Insatisfaction client"
    HORS_DELAI = "Hors délai"


class Product(BaseModel):
    """Produit du catalogue."""

    id: str = Field(min_length=1)
    sku: str = Field(min_length=1)
    name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    unit_price: float = Field(gt=0.0)


class SaleLine(BaseModel):
    """Ligne d'une commande client."""

    id: str = Field(min_length=1)
    sale_id: str = Field(min_length=1)
    product_id: str = Field(min_length=1)
    product_name: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0.0)

    @property
    def line_total(self) -> float:
        """Montant total de la ligne de vente."""
        return round(self.quantity * self.unit_price, 2)


class Sale(BaseModel):
    """Vente / commande client contenant au moins une ligne."""

    id: str = Field(min_length=1)
    customer_name: str = Field(min_length=1)
    customer_email: str = Field(min_length=3)
    sale_date: date
    lines: list[SaleLine] = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_lines_belong_to_sale(self) -> "Sale":
        for line in self.lines:
            if line.sale_id != self.id:
                raise ValueError(
                    f"La ligne {line.id} référence la vente {line.sale_id} au lieu de {self.id}."
                )
        return self

    @property
    def total_amount(self) -> float:
        """Montant total de la commande."""
        return round(sum(line.line_total for line in self.lines), 2)

    @property
    def total_units(self) -> int:
        """Nombre total d'unités vendues sur la commande."""
        return sum(line.quantity for line in self.lines)


class ReturnRequest(BaseModel):
    """Demande de retour associée à une ligne de commande."""

    id: str = Field(min_length=1)
    sale_id: str = Field(min_length=1)
    sale_line_id: str = Field(min_length=1)
    product_id: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    request_date: date
    reason: ReturnReason
    status: ReturnStatus = ReturnStatus.DEMANDE
    rejection_reason: str | None = None
    refund_amount: float = Field(default=0.0, ge=0.0)
    restocking_fee: float = Field(default=0.0, ge=0.0)
    notes: str = ""
    updated_at: date | None = None

    @model_validator(mode="after")
    def _validate_rejection_reason(self) -> "ReturnRequest":
        if self.status == ReturnStatus.REFUSE and not (
            self.rejection_reason and self.rejection_reason.strip()
        ):
            raise ValueError("Un retour au statut 'refusé' doit comporter un motif de refus.")
        return self
