"""Validation métier des demandes de retour : références, délais et retours partiels."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from retours_platform.domain.models import (
    ReturnReason,
    ReturnRequest,
    ReturnStatus,
    Sale,
    SaleLine,
)
from retours_platform.domain.state_machine import compute_refund_amounts


class DomainValidationError(ValueError):
    """Classe de base des erreurs de validation métier."""


class ReferenceMismatchError(DomainValidationError):
    """La ligne de commande ou le produit ne correspond pas à la vente."""


class InvalidReturnDateError(DomainValidationError):
    """La date de retour est antérieure à la date de vente."""


class QuantityExceededError(DomainValidationError):
    """La quantité demandée dépasse le reliquat retournable sur la ligne."""


class ReturnWindowExceededError(DomainValidationError):
    """Le délai maximal de retour configurable est dépassé."""


@dataclass(frozen=True)
class ReturnEligibility:
    """Résultat détaillé d'éligibilité d'une ligne de commande au retour."""

    purchased_quantity: int
    already_returned_quantity: int
    remaining_quantity: int
    days_elapsed: int
    return_window_days: int
    within_window: bool
    rejection_reason: str | None = None


def remaining_returnable_quantity(
    sale_line: SaleLine,
    existing_returns: Iterable[ReturnRequest],
) -> int:
    """Calcule la quantité encore retournable en excluant les retours refusés."""
    consumed = sum(
        ret.quantity
        for ret in existing_returns
        if ret.sale_line_id == sale_line.id and ret.status != ReturnStatus.REFUSE
    )
    return max(0, sale_line.quantity - consumed)


def compute_refund(
    quantity: int,
    unit_price: float,
    restocking_fee_rate: float = 0.0,
) -> tuple[float, float]:
    """Alias public vers le calcul de remboursement net et frais de restockage."""
    return compute_refund_amounts(quantity, unit_price, restocking_fee_rate)


def check_return_eligibility(
    sale: Sale,
    sale_line: SaleLine,
    request_date: date,
    existing_returns: Iterable[ReturnRequest],
    return_window_days: int = 30,
) -> ReturnEligibility:
    """Évalue la quantité restante et la conformité au délai configurable."""
    if sale_line.sale_id != sale.id:
        raise ReferenceMismatchError(
            f"La ligne '{sale_line.id}' n'appartient pas à la vente '{sale.id}'."
        )
    if request_date < sale.sale_date:
        raise InvalidReturnDateError(
            f"Date de retour ({request_date}) antérieure à la vente ({sale.sale_date})."
        )

    consumed = sum(
        ret.quantity
        for ret in existing_returns
        if ret.sale_line_id == sale_line.id and ret.status != ReturnStatus.REFUSE
    )
    remaining = max(0, sale_line.quantity - consumed)
    days_elapsed = (request_date - sale.sale_date).days
    within_window = days_elapsed <= return_window_days

    reason: str | None = None
    if not within_window:
        reason = (
            f"Retour hors délai : {days_elapsed} jours écoulés "
            f"(délai maximum configuré : {return_window_days} jours)."
        )

    return ReturnEligibility(
        purchased_quantity=sale_line.quantity,
        already_returned_quantity=consumed,
        remaining_quantity=remaining,
        days_elapsed=days_elapsed,
        return_window_days=return_window_days,
        within_window=within_window,
        rejection_reason=reason,
    )


def create_validated_return(
    *,
    return_id: str,
    sale: Sale,
    sale_line: SaleLine,
    quantity: int,
    request_date: date,
    reason: ReturnReason,
    existing_returns: Iterable[ReturnRequest],
    product_id: str | None = None,
    return_window_days: int = 30,
    restocking_fee_rate: float = 0.0,
    notes: str = "",
    auto_reject_out_of_window: bool = True,
    initial_status: ReturnStatus = ReturnStatus.DEMANDE,
) -> ReturnRequest:
    """Valide une demande de retour partiel ou total et construit le ReturnRequest."""
    if product_id is not None and product_id != sale_line.product_id:
        raise ReferenceMismatchError(
            f"Le produit '{product_id}' ne correspond pas à la ligne "
            f"'{sale_line.id}' (produit attendu : '{sale_line.product_id}')."
        )

    if quantity <= 0:
        raise DomainValidationError("La quantité retournée doit être strictement positive.")

    eligibility = check_return_eligibility(
        sale=sale,
        sale_line=sale_line,
        request_date=request_date,
        existing_returns=existing_returns,
        return_window_days=return_window_days,
    )

    if quantity > eligibility.remaining_quantity:
        raise QuantityExceededError(
            f"Quantité demandée ({quantity}) supérieure au reliquat retournable "
            f"({eligibility.remaining_quantity} sur {eligibility.purchased_quantity} achetée(s))."
        )

    if not eligibility.within_window:
        if not auto_reject_out_of_window:
            raise ReturnWindowExceededError(eligibility.rejection_reason or "Hors délai.")
        return ReturnRequest(
            id=return_id,
            sale_id=sale.id,
            sale_line_id=sale_line.id,
            product_id=sale_line.product_id,
            quantity=quantity,
            request_date=request_date,
            reason=reason,
            status=ReturnStatus.REFUSE,
            rejection_reason=eligibility.rejection_reason,
            refund_amount=0.0,
            restocking_fee=0.0,
            notes=notes,
            updated_at=request_date,
        )

    if initial_status == ReturnStatus.REFUSE:
        raise DomainValidationError(
            "Utilisez transition_return_status ou un motif explicite pour un refus manuel."
        )

    net_refund, fee = (
        compute_refund(quantity, sale_line.unit_price, restocking_fee_rate)
        if initial_status in {ReturnStatus.ACCEPTE, ReturnStatus.REMBOURSE}
        else (0.0, 0.0)
    )

    return ReturnRequest(
        id=return_id,
        sale_id=sale.id,
        sale_line_id=sale_line.id,
        product_id=sale_line.product_id,
        quantity=quantity,
        request_date=request_date,
        reason=reason,
        status=initial_status,
        rejection_reason=None,
        refund_amount=net_refund,
        restocking_fee=fee,
        notes=notes,
        updated_at=request_date,
    )
