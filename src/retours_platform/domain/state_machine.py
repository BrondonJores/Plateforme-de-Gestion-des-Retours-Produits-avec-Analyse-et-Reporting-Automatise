"""Machine à états pour le cycle de vie d'un retour produit."""

from datetime import date

from retours_platform.domain.models import ReturnRequest, ReturnStatus


class InvalidTransitionError(ValueError):
    """Erreur levée lors d'une transition de statut non autorisée."""


ALLOWED_TRANSITIONS: dict[ReturnStatus, set[ReturnStatus]] = {
    ReturnStatus.DEMANDE: {ReturnStatus.ACCEPTE, ReturnStatus.REFUSE},
    ReturnStatus.ACCEPTE: {ReturnStatus.REMBOURSE},
    ReturnStatus.REFUSE: set(),
    ReturnStatus.REMBOURSE: set(),
}


def compute_refund_amounts(
    quantity: int,
    unit_price: float,
    restocking_fee_rate: float = 0.0,
) -> tuple[float, float]:
    """Calcule (remboursement_net, frais_restockage) arrondis à 2 décimales."""
    gross = quantity * unit_price
    fee = round(gross * restocking_fee_rate, 2)
    net = round(max(0.0, gross - fee), 2)
    return net, fee


def transition_return_status(
    ret: ReturnRequest,
    target_status: ReturnStatus,
    *,
    rejection_reason: str | None = None,
    transition_date: date | None = None,
    unit_price: float | None = None,
    restocking_fee_rate: float = 0.0,
) -> ReturnRequest:
    """Applique une transition d'état validée et retourne une nouvelle instance."""
    allowed = ALLOWED_TRANSITIONS.get(ret.status, set())
    if target_status not in allowed:
        raise InvalidTransitionError(
            f"Transition interdite de '{ret.status.value}' vers '{target_status.value}'."
        )

    updates: dict[str, object] = {
        "status": target_status,
        "updated_at": transition_date or ret.updated_at or ret.request_date,
    }

    if target_status == ReturnStatus.REFUSE:
        if not rejection_reason or not rejection_reason.strip():
            raise InvalidTransitionError(
                "Un motif de refus explicite est obligatoire pour passer au statut 'refusé'."
            )
        updates["rejection_reason"] = rejection_reason.strip()
        updates["refund_amount"] = 0.0
        updates["restocking_fee"] = 0.0
    elif target_status == ReturnStatus.ACCEPTE:
        updates["rejection_reason"] = None
        if unit_price is not None:
            net_refund, fee = compute_refund_amounts(
                ret.quantity, unit_price, restocking_fee_rate
            )
            updates["refund_amount"] = net_refund
            updates["restocking_fee"] = fee
    elif (
        target_status == ReturnStatus.REMBOURSE
        and unit_price is not None
        and ret.refund_amount == 0
    ):
        net_refund, fee = compute_refund_amounts(ret.quantity, unit_price, restocking_fee_rate)
        updates["refund_amount"] = net_refund
        updates["restocking_fee"] = fee

    return ret.model_copy(update=updates)
