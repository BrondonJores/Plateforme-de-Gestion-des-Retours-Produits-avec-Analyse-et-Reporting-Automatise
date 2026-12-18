"""Tests unitaires de la machine à états des retours."""

from datetime import date

import pytest

from retours_platform.domain import (
    InvalidTransitionError,
    ReturnReason,
    ReturnRequest,
    ReturnStatus,
    transition_return_status,
)


def _pending_return() -> ReturnRequest:
    return ReturnRequest(
        id="RET-1000",
        sale_id="CMD-0010",
        sale_line_id="SL-0010",
        product_id="PRD-002",
        quantity=2,
        request_date=date(2026, 3, 15),
        reason=ReturnReason.ENDOMMAGE,
        status=ReturnStatus.DEMANDE,
    )


def test_lifecycle_demande_to_accepte_to_rembourse() -> None:
    """Parcours Nominal : demandé -> accepté -> remboursé."""
    ret = _pending_return()
    accepted = transition_return_status(
        ret,
        ReturnStatus.ACCEPTE,
        transition_date=date(2026, 3, 16),
        unit_price=50.0,
        restocking_fee_rate=0.1,
    )
    assert accepted.status == ReturnStatus.ACCEPTE
    assert accepted.refund_amount == 90.0
    assert accepted.restocking_fee == 10.0

    refunded = transition_return_status(
        accepted,
        ReturnStatus.REMBOURSE,
        transition_date=date(2026, 3, 18),
    )
    assert refunded.status == ReturnStatus.REMBOURSE
    assert refunded.refund_amount == 90.0


def test_transition_to_refuse_requires_reason() -> None:
    """Le passage à refusé exige un motif et met le remboursement à zéro."""
    ret = _pending_return()
    with pytest.raises(InvalidTransitionError):
        transition_return_status(ret, ReturnStatus.REFUSE, rejection_reason="   ")

    rejected = transition_return_status(
        ret,
        ReturnStatus.REFUSE,
        rejection_reason="Produit usagé sans emballage d'origine",
        transition_date=date(2026, 3, 16),
    )
    assert rejected.status == ReturnStatus.REFUSE
    assert rejected.refund_amount == 0.0
    assert "emballage" in (rejected.rejection_reason or "")


def test_terminal_and_invalid_transitions_are_blocked() -> None:
    """Les transitions interdites lèvent InvalidTransitionError."""
    ret = _pending_return()
    with pytest.raises(InvalidTransitionError):
        transition_return_status(ret, ReturnStatus.REMBOURSE)

    rejected = transition_return_status(
        ret, ReturnStatus.REFUSE, rejection_reason="Hors délai"
    )
    with pytest.raises(InvalidTransitionError):
        transition_return_status(rejected, ReturnStatus.ACCEPTE)
