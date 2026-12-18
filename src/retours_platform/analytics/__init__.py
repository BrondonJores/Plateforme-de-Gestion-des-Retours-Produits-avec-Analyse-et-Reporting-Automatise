"""Module d'analyse KPI, ventilation produit/motif et comparaison de périodes."""

from retours_platform.analytics.metrics import (
    GlobalKPIs,
    PeriodComparison,
    PeriodDateError,
    PeriodSnapshot,
    ProductReturnStats,
    ReasonReturnStats,
    TrendPoint,
    build_trend_series,
    compare_periods,
    compute_global_kpis,
    compute_product_stats,
    compute_reason_stats,
)

__all__ = [
    "GlobalKPIs",
    "PeriodComparison",
    "PeriodDateError",
    "PeriodSnapshot",
    "ProductReturnStats",
    "ReasonReturnStats",
    "TrendPoint",
    "build_trend_series",
    "compare_periods",
    "compute_global_kpis",
    "compute_product_stats",
    "compute_reason_stats",
]
