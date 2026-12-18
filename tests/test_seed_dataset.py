"""Tests d'intégration SQLite et du jeu de données 80 ventes / 25 retours."""

from datetime import date, timedelta
from pathlib import Path

import pytest

from retours_platform.domain import (
    QuantityExceededError,
    ReturnReason,
    ReturnStatus,
)
from retours_platform.infrastructure import RetoursRepository, seed_database


def test_seed_creates_80_sales_and_25_coherent_returns(tmp_path: Path) -> None:
    """Vérifie Exigence 1 : exactement 80 ventes et 25 retours liés et cohérents."""
    repo = RetoursRepository(tmp_path / "retours.db")
    nb_sales, nb_returns = seed_database(repo)

    assert nb_sales == 80
    assert nb_returns == 25

    sales = repo.list_sales()
    returns = repo.list_returns()
    assert len(sales) == 80
    assert len(returns) == 25

    # Idempotence sans force=True
    assert seed_database(repo) == (80, 25)

    sales_by_id = {s.id: s for s in sales}
    lines_by_id = {line.id: line for s in sales for line in s.lines}

    active_qty_by_line: dict[str, int] = {}
    statuses_seen: set[ReturnStatus] = set()

    for ret in returns:
        assert ret.sale_id in sales_by_id
        assert ret.sale_line_id in lines_by_id
        line = lines_by_id[ret.sale_line_id]
        sale = sales_by_id[ret.sale_id]

        assert line.sale_id == sale.id
        assert ret.product_id == line.product_id
        assert ret.request_date >= sale.sale_date
        statuses_seen.add(ret.status)

        if ret.status != ReturnStatus.REFUSE:
            active_qty_by_line[line.id] = active_qty_by_line.get(line.id, 0) + ret.quantity
            assert active_qty_by_line[line.id] <= line.quantity
        else:
            assert ret.rejection_reason is not None and ret.rejection_reason.strip() != ""

    # Les 4 statuts exigés sont bien représentés
    assert statuses_seen == {
        ReturnStatus.DEMANDE,
        ReturnStatus.ACCEPTE,
        ReturnStatus.REFUSE,
        ReturnStatus.REMBOURSE,
    }


def test_repository_submit_return_and_workflow_persistence(tmp_path: Path) -> None:
    """Vérifie le scénario de validation complet persisté en base SQLite."""
    repo = RetoursRepository(tmp_path / "workflow.db")
    seed_database(repo)

    # CMD-0080 a une première ligne avec quantity=3 et 0 retours initiaux
    sale_80 = repo.get_sale("CMD-0080")
    assert sale_80 is not None
    target_line = sale_80.lines[0]
    assert target_line.quantity == 3

    # Retour partiel 2/3
    ret_1 = repo.submit_return(
        sale_id=sale_80.id,
        sale_line_id=target_line.id,
        quantity=2,
        request_date=sale_80.sale_date + timedelta(days=3),
        reason=ReturnReason.DEFECTUEUX,
    )
    assert ret_1.status == ReturnStatus.DEMANDE

    # Transition demandé -> accepté -> remboursé
    accepted = repo.update_return_status(
        ret_1.id, ReturnStatus.ACCEPTE, transition_date=sale_80.sale_date + timedelta(days=4)
    )
    assert accepted.refund_amount == round(2 * target_line.unit_price, 2)

    refunded = repo.update_return_status(
        ret_1.id, ReturnStatus.REMBOURSE, transition_date=sale_80.sale_date + timedelta(days=5)
    )
    assert refunded.status == ReturnStatus.REMBOURSE

    # Tentative de retourner 2 unités supplémentaires -> rejetée (reliquat = 1)
    with pytest.raises(QuantityExceededError):
        repo.submit_return(
            sale_id=sale_80.id,
            sale_line_id=target_line.id,
            quantity=2,
            request_date=sale_80.sale_date + timedelta(days=6),
            reason=ReturnReason.INSATISFACTION,
        )

    # Retour de la dernière unité -> accepté
    ret_2 = repo.submit_return(
        sale_id=sale_80.id,
        sale_line_id=target_line.id,
        quantity=1,
        request_date=sale_80.sale_date + timedelta(days=6),
        reason=ReturnReason.INSATISFACTION,
    )
    assert ret_2.quantity == 1

    # Délai configurable modifié et persisté
    repo.update_return_window_days(10)
    assert repo.get_config().return_window_days == 10

    # Retour hors délai (> 10j) sur une autre commande -> refusé avec motif
    sale_79 = repo.get_sale("CMD-0079")
    assert sale_79 is not None
    late_ret = repo.submit_return(
        sale_id=sale_79.id,
        sale_line_id=sale_79.lines[0].id,
        quantity=1,
        request_date=date(2027, 2, 1),
        reason=ReturnReason.HORS_DELAI,
    )
    assert late_ret.status == ReturnStatus.REFUSE
    assert "10 jours" in (late_ret.rejection_reason or "")
