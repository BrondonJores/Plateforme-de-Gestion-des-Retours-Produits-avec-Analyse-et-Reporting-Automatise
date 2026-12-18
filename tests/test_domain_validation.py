"""Tests unitaires de la validation métier et du scénario de validation."""

from datetime import date, timedelta

import pytest

from retours_platform.domain import (
    InvalidReturnDateError,
    QuantityExceededError,
    ReferenceMismatchError,
    ReturnReason,
    ReturnStatus,
    ReturnWindowExceededError,
    Sale,
    SaleLine,
    create_validated_return,
    remaining_returnable_quantity,
)


def _sample_sale(quantity: int = 3, sale_date: date = date(2026, 1, 10)) -> tuple[Sale, SaleLine]:
    line = SaleLine(
        id="SL-0001",
        sale_id="CMD-0001",
        product_id="PRD-001",
        product_name="Casque Audio Pro",
        quantity=quantity,
        unit_price=120.0,
    )
    sale = Sale(
        id="CMD-0001",
        customer_name="Camille Dupont",
        customer_email="camille@example.com",
        sale_date=sale_date,
        lines=[line],
    )
    return sale, line


def test_validation_scenario_partial_two_of_three_then_one_and_out_of_window() -> None:
    """Scénario de validation : 2/3 retournées -> max 1 restante ; hors délai refusé avec motif."""
    sale, line = _sample_sale(quantity=3, sale_date=date(2026, 1, 10))
    existing = []

    # 1. Retour partiel de 2 unités sur 3 dans le délai configuré (30j)
    ret_1 = create_validated_return(
        return_id="RET-0001",
        sale=sale,
        sale_line=line,
        quantity=2,
        request_date=sale.sale_date + timedelta(days=5),
        reason=ReturnReason.DEFECTUEUX,
        existing_returns=existing,
        return_window_days=30,
        initial_status=ReturnStatus.ACCEPTE,
    )
    existing.append(ret_1)

    assert remaining_returnable_quantity(line, existing) == 1
    assert ret_1.refund_amount == 240.0

    # 2. Tentative de retour de 2 unités alors qu'il n'en reste qu'une -> bloquée
    with pytest.raises(QuantityExceededError, match="1 sur 3"):
        create_validated_return(
            return_id="RET-0002",
            sale=sale,
            sale_line=line,
            quantity=2,
            request_date=sale.sale_date + timedelta(days=10),
            reason=ReturnReason.INSATISFACTION,
            existing_returns=existing,
            return_window_days=30,
        )

    # 3. Retour de la dernière unité restante (1) dans le délai -> autorisé
    ret_2 = create_validated_return(
        return_id="RET-0003",
        sale=sale,
        sale_line=line,
        quantity=1,
        request_date=sale.sale_date + timedelta(days=12),
        reason=ReturnReason.NON_CONFORME,
        existing_returns=existing,
        return_window_days=30,
        initial_status=ReturnStatus.ACCEPTE,
    )
    existing.append(ret_2)
    assert remaining_returnable_quantity(line, existing) == 0

    # 4. Un retour hors délai sur une autre vente est refusé avec motif explicite
    sale_late, line_late = _sample_sale(quantity=2, sale_date=date(2026, 1, 1))
    ret_late = create_validated_return(
        return_id="RET-0004",
        sale=sale_late,
        sale_line=line_late,
        quantity=1,
        request_date=sale_late.sale_date + timedelta(days=45),
        reason=ReturnReason.HORS_DELAI,
        existing_returns=[],
        return_window_days=30,
        auto_reject_out_of_window=True,
    )
    assert ret_late.status == ReturnStatus.REFUSE
    assert ret_late.refund_amount == 0.0
    assert ret_late.rejection_reason is not None
    assert "45 jours" in ret_late.rejection_reason
    assert "30 jours" in ret_late.rejection_reason


def test_configurable_window_and_strict_mode() -> None:
    """Le délai configurable modifie dynamiquement l'éligibilité."""
    sale, line = _sample_sale(quantity=2, sale_date=date(2026, 2, 1))

    # Avec fenêtre de 14 jours, 20 jours est hors délai
    with pytest.raises(ReturnWindowExceededError):
        create_validated_return(
            return_id="RET-0010",
            sale=sale,
            sale_line=line,
            quantity=1,
            request_date=date(2026, 2, 21),
            reason=ReturnReason.INSATISFACTION,
            existing_returns=[],
            return_window_days=14,
            auto_reject_out_of_window=False,
        )

    # Avec fenêtre étendue à 30 jours, 20 jours devient valide
    ret = create_validated_return(
        return_id="RET-0011",
        sale=sale,
        sale_line=line,
        quantity=1,
        request_date=date(2026, 2, 21),
        reason=ReturnReason.INSATISFACTION,
        existing_returns=[],
        return_window_days=30,
    )
    assert ret.status == ReturnStatus.DEMANDE


def test_rejected_return_does_not_consume_quota() -> None:
    """Un retour refusé ne bloque pas la quantité restante."""
    sale, line = _sample_sale(quantity=2, sale_date=date(2026, 3, 1))
    rejected = create_validated_return(
        return_id="RET-0020",
        sale=sale,
        sale_line=line,
        quantity=1,
        request_date=date(2026, 4, 15),
        reason=ReturnReason.HORS_DELAI,
        existing_returns=[],
        return_window_days=30,
        auto_reject_out_of_window=True,
    )
    assert rejected.status == ReturnStatus.REFUSE
    assert remaining_returnable_quantity(line, [rejected]) == 2


def test_reference_and_date_integrity_checks() -> None:
    """Vérifie le contrôle des références produit/ligne et des dates."""
    sale, line = _sample_sale(quantity=2, sale_date=date(2026, 3, 10))

    with pytest.raises(ReferenceMismatchError):
        create_validated_return(
            return_id="RET-0030",
            sale=sale,
            sale_line=line,
            product_id="PRD-999",
            quantity=1,
            request_date=date(2026, 3, 12),
            reason=ReturnReason.ERREUR_COMMANDE,
            existing_returns=[],
        )

    with pytest.raises(InvalidReturnDateError):
        create_validated_return(
            return_id="RET-0031",
            sale=sale,
            sale_line=line,
            quantity=1,
            request_date=date(2026, 3, 5),
            reason=ReturnReason.ERREUR_COMMANDE,
            existing_returns=[],
        )
