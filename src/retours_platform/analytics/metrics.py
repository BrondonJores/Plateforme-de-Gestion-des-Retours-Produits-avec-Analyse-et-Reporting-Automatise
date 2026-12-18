"""Calcul des indicateurs KPI, taux par produit/motif et comparaison de deux périodes."""

from collections import defaultdict
from datetime import date

from pydantic import BaseModel

from retours_platform.domain import Product, ReturnReason, ReturnRequest, ReturnStatus, Sale
from retours_platform.formal import FormalFormulaResult, formal_period_variation

DEFAULT_LOGISTICS_COST_PER_RETURN = 8.5


class PeriodDateError(ValueError):
    """Erreur levée lorsque les périodes comparées sont invalides ou de durées inégales."""


class GlobalKPIs(BaseModel):
    """Indicateurs globaux avec distinction explicite Unités vs Commandes."""

    total_sales_count: int
    total_sold_units: int
    total_revenue: float
    total_returns_count: int
    active_returns_count: int
    active_returned_units: int
    orders_with_return_count: int
    unit_return_rate_pct: float
    order_return_rate_pct: float
    disbursed_refunds: float
    committed_refunds: float
    total_restocking_fees: float
    logistics_cost_estimate: float
    total_return_cost: float
    status_counts: dict[str, int]


class ProductReturnStats(BaseModel):
    """Statistiques de retour par produit (taux sur unités et sur commandes)."""

    product_id: str
    product_name: str
    category: str
    unit_price: float
    sold_units: int
    orders_containing_product: int
    returned_units: int
    orders_with_return: int
    unit_return_rate_pct: float
    order_return_rate_pct: float
    refund_amount_total: float
    return_cost_total: float


class ReasonReturnStats(BaseModel):
    """Statistiques de retour par motif (taux sur unités et sur commandes)."""

    reason: str
    return_requests_count: int
    accepted_or_refunded_count: int
    rejected_count: int
    returned_units: int
    share_of_returned_units_pct: float
    unit_return_rate_pct: float
    order_return_rate_pct: float
    refund_amount_total: float


class TrendPoint(BaseModel):
    """Point temporel hebdomadaire ou mensuel pour les graphiques de tendance."""

    period_label: str
    sold_units: int
    returned_units: int
    unit_return_rate_pct: float
    refund_amount_total: float
    returns_count: int


class PeriodSnapshot(BaseModel):
    """Instantané des métriques sur une plage de dates fermée [start_date, end_date]."""

    label: str
    start_date: date
    end_date: date
    kpis: GlobalKPIs


class PeriodComparison(BaseModel):
    """Comparaison analytique de deux périodes de durée strictement identique."""

    duration_days: int
    period_1: PeriodSnapshot
    period_2: PeriodSnapshot
    sales_delta: int
    returned_units_delta: int
    unit_return_rate_delta_pts: float
    order_return_rate_delta_pts: float
    committed_refunds_delta: float
    total_return_cost_delta: float
    formal_variations: list[FormalFormulaResult]


def _safe_pct(numerator: int | float, denominator: int | float) -> float:
    if denominator <= 0:
        return 0.0
    return round((numerator / denominator) * 100.0, 2)


def compute_global_kpis(
    sales: list[Sale],
    returns: list[ReturnRequest],
    *,
    logistics_cost_per_return: float = DEFAULT_LOGISTICS_COST_PER_RETURN,
) -> GlobalKPIs:
    """Calcule les KPI globaux en séparant taux sur unités et taux sur commandes."""
    total_sales_count = len(sales)
    total_sold_units = sum(sale.total_units for sale in sales)
    total_revenue = round(sum(sale.total_amount for sale in sales), 2)

    status_counts = {status.value: 0 for status in ReturnStatus}
    for ret in returns:
        status_counts[ret.status.value] = status_counts.get(ret.status.value, 0) + 1

    active_returns = [ret for ret in returns if ret.status != ReturnStatus.REFUSE]
    active_returned_units = sum(ret.quantity for ret in active_returns)
    orders_with_return_ids = {ret.sale_id for ret in active_returns}

    disbursed_refunds = round(
        sum(ret.refund_amount for ret in returns if ret.status == ReturnStatus.REMBOURSE), 2
    )
    committed_refunds = round(
        sum(
            ret.refund_amount
            for ret in returns
            if ret.status in {ReturnStatus.ACCEPTE, ReturnStatus.REMBOURSE}
        ),
        2,
    )
    total_restocking_fees = round(
        sum(
            ret.restocking_fee
            for ret in returns
            if ret.status in {ReturnStatus.ACCEPTE, ReturnStatus.REMBOURSE}
        ),
        2,
    )
    logistics_cost = round(len(active_returns) * logistics_cost_per_return, 2)
    total_return_cost = round(committed_refunds + logistics_cost, 2)

    return GlobalKPIs(
        total_sales_count=total_sales_count,
        total_sold_units=total_sold_units,
        total_revenue=total_revenue,
        total_returns_count=len(returns),
        active_returns_count=len(active_returns),
        active_returned_units=active_returned_units,
        orders_with_return_count=len(orders_with_return_ids),
        unit_return_rate_pct=_safe_pct(active_returned_units, total_sold_units),
        order_return_rate_pct=_safe_pct(len(orders_with_return_ids), total_sales_count),
        disbursed_refunds=disbursed_refunds,
        committed_refunds=committed_refunds,
        total_restocking_fees=total_restocking_fees,
        logistics_cost_estimate=logistics_cost,
        total_return_cost=total_return_cost,
        status_counts=status_counts,
    )


def compute_product_stats(
    products: list[Product],
    sales: list[Sale],
    returns: list[ReturnRequest],
    *,
    logistics_cost_per_return: float = DEFAULT_LOGISTICS_COST_PER_RETURN,
) -> list[ProductReturnStats]:
    """Calcule remboursements et taux de retour (unités & commandes) par produit."""
    sold_units_by_prod: dict[str, int] = defaultdict(int)
    orders_by_prod: dict[str, set[str]] = defaultdict(set)

    for sale in sales:
        for line in sale.lines:
            sold_units_by_prod[line.product_id] += line.quantity
            orders_by_prod[line.product_id].add(sale.id)

    ret_units_by_prod: dict[str, int] = defaultdict(int)
    ret_orders_by_prod: dict[str, set[str]] = defaultdict(set)
    ret_count_by_prod: dict[str, int] = defaultdict(int)
    refunds_by_prod: dict[str, float] = defaultdict(float)

    for ret in returns:
        if ret.status == ReturnStatus.REFUSE:
            continue
        ret_units_by_prod[ret.product_id] += ret.quantity
        ret_orders_by_prod[ret.product_id].add(ret.sale_id)
        ret_count_by_prod[ret.product_id] += 1
        if ret.status in {ReturnStatus.ACCEPTE, ReturnStatus.REMBOURSE}:
            refunds_by_prod[ret.product_id] += ret.refund_amount

    stats: list[ProductReturnStats] = []
    for prod in products:
        sold_units = sold_units_by_prod[prod.id]
        orders_count = len(orders_by_prod[prod.id])
        ret_units = ret_units_by_prod[prod.id]
        ret_orders = len(ret_orders_by_prod[prod.id])
        refunds = round(refunds_by_prod[prod.id], 2)
        total_cost = round(refunds + ret_count_by_prod[prod.id] * logistics_cost_per_return, 2)

        stats.append(
            ProductReturnStats(
                product_id=prod.id,
                product_name=prod.name,
                category=prod.category,
                unit_price=prod.unit_price,
                sold_units=sold_units,
                orders_containing_product=orders_count,
                returned_units=ret_units,
                orders_with_return=ret_orders,
                unit_return_rate_pct=_safe_pct(ret_units, sold_units),
                order_return_rate_pct=_safe_pct(ret_orders, orders_count),
                refund_amount_total=refunds,
                return_cost_total=total_cost,
            )
        )

    return sorted(stats, key=lambda item: item.unit_return_rate_pct, reverse=True)


def compute_reason_stats(
    sales: list[Sale],
    returns: list[ReturnRequest],
) -> list[ReasonReturnStats]:
    """Calcule la répartition, les remboursements et les taux de retour par motif."""
    total_sold_units = sum(sale.total_units for sale in sales)
    total_orders = len(sales)

    all_active_units = sum(ret.quantity for ret in returns if ret.status != ReturnStatus.REFUSE)

    grouped: dict[str, list[ReturnRequest]] = {reason.value: [] for reason in ReturnReason}
    for ret in returns:
        grouped.setdefault(ret.reason.value, []).append(ret)

    stats: list[ReasonReturnStats] = []
    for reason_label, items in grouped.items():
        active = [r for r in items if r.status != ReturnStatus.REFUSE]
        accepted_or_refunded = [
            r for r in items if r.status in {ReturnStatus.ACCEPTE, ReturnStatus.REMBOURSE}
        ]
        rejected = [r for r in items if r.status == ReturnStatus.REFUSE]
        returned_units = sum(r.quantity for r in active)
        orders_set = {r.sale_id for r in active}
        refunds = round(sum(r.refund_amount for r in accepted_or_refunded), 2)

        stats.append(
            ReasonReturnStats(
                reason=reason_label,
                return_requests_count=len(items),
                accepted_or_refunded_count=len(accepted_or_refunded),
                rejected_count=len(rejected),
                returned_units=returned_units,
                share_of_returned_units_pct=_safe_pct(returned_units, all_active_units),
                unit_return_rate_pct=_safe_pct(returned_units, total_sold_units),
                order_return_rate_pct=_safe_pct(len(orders_set), total_orders),
                refund_amount_total=refunds,
            )
        )

    return sorted(stats, key=lambda item: item.return_requests_count, reverse=True)


def build_trend_series(
    sales: list[Sale],
    returns: list[ReturnRequest],
    *,
    granularity: str = "week",
) -> list[TrendPoint]:
    """Construit une série chronologique des ventes, retours et coûts."""

    def _bucket(d: date) -> str:
        if granularity == "month":
            return d.strftime("%Y-%m")
        iso = d.isocalendar()
        return f"{iso.year}-S{iso.week:02d}"

    sold_by_bucket: dict[str, int] = defaultdict(int)
    ret_units_by_bucket: dict[str, int] = defaultdict(int)
    ret_count_by_bucket: dict[str, int] = defaultdict(int)
    refund_by_bucket: dict[str, float] = defaultdict(float)

    for sale in sales:
        sold_by_bucket[_bucket(sale.sale_date)] += sale.total_units

    for ret in returns:
        bucket = _bucket(ret.request_date)
        ret_count_by_bucket[bucket] += 1
        if ret.status != ReturnStatus.REFUSE:
            ret_units_by_bucket[bucket] += ret.quantity
        if ret.status in {ReturnStatus.ACCEPTE, ReturnStatus.REMBOURSE}:
            refund_by_bucket[bucket] += ret.refund_amount

    all_buckets = sorted(
        set(sold_by_bucket.keys())
        | set(ret_units_by_bucket.keys())
        | set(ret_count_by_bucket.keys())
    )
    points: list[TrendPoint] = []
    for bucket in all_buckets:
        sold = sold_by_bucket[bucket]
        ret_u = ret_units_by_bucket[bucket]
        points.append(
            TrendPoint(
                period_label=bucket,
                sold_units=sold,
                returned_units=ret_u,
                unit_return_rate_pct=_safe_pct(ret_u, sold),
                refund_amount_total=round(refund_by_bucket[bucket], 2),
                returns_count=ret_count_by_bucket[bucket],
            )
        )
    return points


def compare_periods(
    sales: list[Sale],
    returns: list[ReturnRequest],
    *,
    p1_start: date,
    p1_end: date,
    p2_start: date,
    p2_end: date,
    logistics_cost_per_return: float = DEFAULT_LOGISTICS_COST_PER_RETURN,
) -> PeriodComparison:
    """Compare deux périodes de même durée (en jours inclus) sur tous les KPI."""
    if p1_end < p1_start or p2_end < p2_start:
        raise PeriodDateError(
            "La date de fin de chaque période doit être postérieure ou égale à la date de début."
        )

    dur_1 = (p1_end - p1_start).days + 1
    dur_2 = (p2_end - p2_start).days + 1
    if dur_1 != dur_2:
        raise PeriodDateError(
            f"Les deux périodes doivent avoir exactement la même durée : "
            f"Période 1 = {dur_1} jours vs Période 2 = {dur_2} jours."
        )

    p1_sales = [s for s in sales if p1_start <= s.sale_date <= p1_end]
    p1_returns = [r for r in returns if p1_start <= r.request_date <= p1_end]
    p2_sales = [s for s in sales if p2_start <= s.sale_date <= p2_end]
    p2_returns = [r for r in returns if p2_start <= r.request_date <= p2_end]

    kpi_1 = compute_global_kpis(
        p1_sales, p1_returns, logistics_cost_per_return=logistics_cost_per_return
    )
    kpi_2 = compute_global_kpis(
        p2_sales, p2_returns, logistics_cost_per_return=logistics_cost_per_return
    )

    formal_variations = [
        formal_period_variation(
            kpi_1.unit_return_rate_pct,
            kpi_2.unit_return_rate_pct,
            "Taux de retour (Unités)",
            unit="%",
        ),
        formal_period_variation(
            kpi_1.order_return_rate_pct,
            kpi_2.order_return_rate_pct,
            "Taux de retour (Commandes)",
            unit="%",
        ),
        formal_period_variation(
            kpi_1.committed_refunds,
            kpi_2.committed_refunds,
            "Remboursements engagés",
            unit="EUR",
        ),
        formal_period_variation(
            kpi_1.total_return_cost,
            kpi_2.total_return_cost,
            "Coût total des retours",
            unit="EUR",
        ),
    ]

    return PeriodComparison(
        duration_days=dur_1,
        period_1=PeriodSnapshot(
            label=f"{p1_start.isoformat()} → {p1_end.isoformat()}",
            start_date=p1_start,
            end_date=p1_end,
            kpis=kpi_1,
        ),
        period_2=PeriodSnapshot(
            label=f"{p2_start.isoformat()} → {p2_end.isoformat()}",
            start_date=p2_start,
            end_date=p2_end,
            kpis=kpi_2,
        ),
        sales_delta=kpi_2.total_sales_count - kpi_1.total_sales_count,
        returned_units_delta=kpi_2.active_returned_units - kpi_1.active_returned_units,
        unit_return_rate_delta_pts=round(
            kpi_2.unit_return_rate_pct - kpi_1.unit_return_rate_pct, 2
        ),
        order_return_rate_delta_pts=round(
            kpi_2.order_return_rate_pct - kpi_1.order_return_rate_pct, 2
        ),
        committed_refunds_delta=round(
            kpi_2.committed_refunds - kpi_1.committed_refunds, 2
        ),
        total_return_cost_delta=round(
            kpi_2.total_return_cost - kpi_1.total_return_cost, 2
        ),
        formal_variations=formal_variations,
    )
