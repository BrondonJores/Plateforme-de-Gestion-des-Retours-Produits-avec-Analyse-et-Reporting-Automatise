"""Tests unitaires du moteur analytique et de la comparaison de périodes."""

from datetime import date
from pathlib import Path

import pytest

from retours_platform.analytics import (
    PeriodDateError,
    build_trend_series,
    compare_periods,
    compute_global_kpis,
    compute_product_stats,
    compute_reason_stats,
)
from retours_platform.domain import ReturnStatus
from retours_platform.infrastructure import RetoursRepository, seed_database


def test_global_product_and_reason_stats_on_seeded_data(tmp_path: Path) -> None:
    """Vérifie KPI globaux, taux unités vs commandes par produit et par motif."""
    repo = RetoursRepository(tmp_path / "analytics.db")
    seed_database(repo)
    products = repo.list_products()
    sales = repo.list_sales()
    returns = repo.list_returns()

    kpis = compute_global_kpis(sales, returns)
    assert kpis.total_sales_count == 80
    assert kpis.total_returns_count == 25
    assert sum(kpis.status_counts.values()) == 25
    assert kpis.status_counts[ReturnStatus.REFUSE.value] >= 2
    assert kpis.unit_return_rate_pct != kpis.order_return_rate_pct or kpis.total_sold_units > 0
    assert kpis.total_return_cost >= kpis.committed_refunds

    prod_stats = compute_product_stats(products, sales, returns)
    assert len(prod_stats) == 10
    assert sum(p.sold_units for p in prod_stats) == kpis.total_sold_units
    assert sum(p.returned_units for p in prod_stats) == kpis.active_returned_units

    reason_stats = compute_reason_stats(sales, returns)
    assert sum(r.return_requests_count for r in reason_stats) == 25
    assert sum(r.returned_units for r in reason_stats) == kpis.active_returned_units

    trend = build_trend_series(sales, returns, granularity="month")
    assert len(trend) >= 3


def test_compare_periods_enforces_equal_duration(tmp_path: Path) -> None:
    """Compare deux périodes égales et refuse les durées différentes."""
    repo = RetoursRepository(tmp_path / "periods.db")
    seed_database(repo)
    sales = repo.list_sales()
    returns = repo.list_returns()

    with pytest.raises(PeriodDateError, match="même durée"):
        compare_periods(
            sales,
            returns,
            p1_start=date(2026, 9, 1),
            p1_end=date(2026, 9, 30),
            p2_start=date(2026, 10, 1),
            p2_end=date(2026, 10, 15),
        )

    with pytest.raises(PeriodDateError):
        compare_periods(
            sales,
            returns,
            p1_start=date(2026, 10, 15),
            p1_end=date(2026, 10, 1),
            p2_start=date(2026, 11, 1),
            p2_end=date(2026, 11, 15),
        )

    cmp_res = compare_periods(
        sales,
        returns,
        p1_start=date(2026, 9, 1),
        p1_end=date(2026, 10, 15),
        p2_start=date(2026, 10, 16),
        p2_end=date(2026, 11, 29),
    )
    assert cmp_res.duration_days == 45
    assert len(cmp_res.formal_variations) == 4
    assert cmp_res.period_1.kpis.total_sales_count > 0
    assert cmp_res.period_2.kpis.total_sales_count > 0
