"""Vue Tableau de Bord : KPI, tendances, motifs, produits et comparaison de périodes."""

from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from retours_platform.analytics import (
    PeriodDateError,
    build_trend_series,
    compare_periods,
    compute_global_kpis,
    compute_product_stats,
    compute_reason_stats,
)
from retours_platform.domain import Product, ReturnRequest, Sale
from retours_platform.ui.components import render_hero, render_kpi_card
from retours_platform.ui.theme import CHART_PALETTE


def render_dashboard(
    products: list[Product],
    sales: list[Sale],
    returns: list[ReturnRequest],
) -> None:
    """Affiche le tableau de bord décisionnel complet."""
    render_hero(
        "Tableau de Bord — Retours Produits & Tendances",
        "Suivi temps réel des ventes, taux de retour (Unités vs Commandes), "
        "motifs dominants, coûts et comparaison inter-périodes.",
    )

    kpis = compute_global_kpis(sales, returns)
    prod_stats = compute_product_stats(products, sales, returns)
    reason_stats = compute_reason_stats(sales, returns)

    # Rangée 1 : KPI principaux avec distinction explicite Unités vs Commandes
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "Volume de Ventes",
            f"{kpis.total_sales_count} cmd",
            f"{kpis.total_sold_units} unités • CA {kpis.total_revenue:,.2f} €",
            accent="#0EA5E9",
        )
    with c2:
        render_kpi_card(
            "Taux de Retour",
            f"{kpis.unit_return_rate_pct:.2f} %",
            f"{kpis.active_returned_units} / {kpis.total_sold_units} unités (hors refusés)",
            accent="#4F46E5",
            scope_tag="Unités",
        )
    with c3:
        render_kpi_card(
            "Taux de Retour",
            f"{kpis.order_return_rate_pct:.2f} %",
            f"{kpis.orders_with_return_count} / {kpis.total_sales_count} commandes impactées",
            accent="#8B5CF6",
            scope_tag="Commandes",
        )
    with c4:
        render_kpi_card(
            "Coût Total Retours",
            f"{kpis.total_return_cost:,.2f} €",
            f"Remb. engagés {kpis.committed_refunds:,.2f} € + Logistique "
            f"{kpis.logistics_cost_estimate:,.2f} €",
            accent="#EF4444",
        )

    # Barre des 4 états exigés
    st.markdown("##### Répartition des demandes par statut")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Demandé", kpis.status_counts.get("demandé", 0))
    s2.metric("Accepté", kpis.status_counts.get("accepté", 0))
    s3.metric("Refusé", kpis.status_counts.get("refusé", 0))
    s4.metric("Remboursé", kpis.status_counts.get("remboursé", 0))

    st.divider()

    # Graphiques 1 & 2 : Tendances temporelles et Répartition des statuts
    col_trend, col_status = st.columns([2, 1])
    with col_trend:
        granularity = st.radio(
            "Granularité de tendance",
            options=["week", "month"],
            format_func=lambda x: "Hebdomadaire" if x == "week" else "Mensuelle",
            horizontal=True,
        )
        trend_points = build_trend_series(sales, returns, granularity=granularity)
        if trend_points:
            trend_df = pd.DataFrame([pt.model_dump() for pt in trend_points])
            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Bar(
                    x=trend_df["period_label"],
                    y=trend_df["sold_units"],
                    name="Unités vendues",
                    marker_color="#CBD5E1",
                )
            )
            fig_trend.add_trace(
                go.Bar(
                    x=trend_df["period_label"],
                    y=trend_df["returned_units"],
                    name="Unités retournées",
                    marker_color="#4F46E5",
                )
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=trend_df["period_label"],
                    y=trend_df["unit_return_rate_pct"],
                    name="Taux retour Unités (%)",
                    yaxis="y2",
                    mode="lines+markers",
                    line={"color": "#EF4444", "width": 2.5},
                )
            )
            fig_trend.update_layout(
                title="Tendances Ventes vs Retours (Taux sur Unités)",
                barmode="group",
                yaxis={"title": "Quantités (unités)"},
                yaxis2={"title": "Taux (%)", "overlaying": "y", "side": "right"},
                legend={"orientation": "h", "y": -0.22},
                height=380,
                margin={"t": 50, "b": 40, "l": 20, "r": 20},
            )
            st.plotly_chart(fig_trend, use_container_width=True)

    with col_status:
        status_df = pd.DataFrame(
            [{"Statut": k, "Nombre": v} for k, v in kpis.status_counts.items()]
        )
        fig_status = px.pie(
            status_df,
            names="Statut",
            values="Nombre",
            hole=0.52,
            title="Cycle de vie des retours",
            color="Statut",
            color_discrete_map={
                "demandé": "#F59E0B",
                "accepté": "#0EA5E9",
                "refusé": "#EF4444",
                "remboursé": "#10B981",
            },
        )
        fig_status.update_layout(height=380, margin={"t": 50, "b": 20, "l": 10, "r": 10})
        st.plotly_chart(fig_status, use_container_width=True)

    # Graphiques 3 & 4 : Analyse par Motif et par Produit (Unités vs Commandes)
    col_reason, col_prod = st.columns(2)
    with col_reason:
        reason_df = pd.DataFrame([r.model_dump() for r in reason_stats])
        fig_reason = px.bar(
            reason_df.sort_values("returned_units", ascending=True),
            x="returned_units",
            y="reason",
            orientation="h",
            text="unit_return_rate_pct",
            color="refund_amount_total",
            color_continuous_scale="Blues",
            title="Motifs de retour (Unités retournées & Remboursements)",
            labels={
                "returned_units": "Unités retournées",
                "reason": "Motif",
                "refund_amount_total": "Remb. (€)",
            },
        )
        fig_reason.update_traces(texttemplate="%{text:.1f}% u.", textposition="outside")
        fig_reason.update_layout(height=390, margin={"t": 50, "b": 20, "l": 10, "r": 30})
        st.plotly_chart(fig_reason, use_container_width=True)

    with col_prod:
        prod_df = pd.DataFrame([p.model_dump() for p in prod_stats])
        fig_prod = go.Figure()
        fig_prod.add_trace(
            go.Bar(
                x=prod_df["product_id"],
                y=prod_df["unit_return_rate_pct"],
                name="Taux sur Unités (%)",
                marker_color=CHART_PALETTE[0],
            )
        )
        fig_prod.add_trace(
            go.Bar(
                x=prod_df["product_id"],
                y=prod_df["order_return_rate_pct"],
                name="Taux sur Commandes (%)",
                marker_color=CHART_PALETTE[1],
            )
        )
        fig_prod.update_layout(
            title="Taux de retour par Produit : Unités vs Commandes",
            barmode="group",
            yaxis={"title": "Taux (%)"},
            legend={"orientation": "h", "y": -0.22},
            height=390,
            margin={"t": 50, "b": 40, "l": 10, "r": 10},
        )
        st.plotly_chart(fig_prod, use_container_width=True)

    with st.expander("Voir les tableaux détaillés Produits & Motifs", expanded=False):
        st.markdown("**Statistiques par produit (taux précisés : Unités vs Commandes)**")
        st.dataframe(
            prod_df[
                [
                    "product_id",
                    "product_name",
                    "sold_units",
                    "returned_units",
                    "unit_return_rate_pct",
                    "orders_containing_product",
                    "orders_with_return",
                    "order_return_rate_pct",
                    "refund_amount_total",
                    "return_cost_total",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.markdown("**Statistiques par motif**")
        st.dataframe(reason_df, use_container_width=True, hide_index=True)

    st.divider()

    # Section Comparaison de deux périodes de même durée
    st.subheader("Comparaison de deux périodes de même durée")
    min_sale_date = min((s.sale_date for s in sales), default=date(2026, 9, 1))
    max_sale_date = max((s.sale_date for s in sales), default=date(2026, 12, 15))
    default_p1_start = min_sale_date
    default_p1_end = min_sale_date + timedelta(days=44)
    default_p2_start = default_p1_end + timedelta(days=1)
    default_p2_end = min(max_sale_date, default_p2_start + timedelta(days=44))
    # Ajuster pour garantir même durée par défaut
    dur_default = min(
        (default_p1_end - default_p1_start).days,
        (default_p2_end - default_p2_start).days,
    )
    default_p1_end = default_p1_start + timedelta(days=dur_default)
    default_p2_end = default_p2_start + timedelta(days=dur_default)

    pc1, pc2, pc3, pc4 = st.columns(4)
    with pc1:
        p1_start = st.date_input("Période 1 — Début", value=default_p1_start, key="cmp_p1_s")
    with pc2:
        p1_end = st.date_input("Période 1 — Fin", value=default_p1_end, key="cmp_p1_e")
    with pc3:
        p2_start = st.date_input("Période 2 — Début", value=default_p2_start, key="cmp_p2_s")
    with pc4:
        p2_end = st.date_input("Période 2 — Fin", value=default_p2_end, key="cmp_p2_e")

    try:
        cmp_res = compare_periods(
            sales,
            returns,
            p1_start=p1_start,
            p1_end=p1_end,
            p2_start=p2_start,
            p2_end=p2_end,
        )
        st.success(f"Comparaison valide sur **{cmp_res.duration_days} jours** par période.")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(
            "Ventes P2 vs P1",
            f"{cmp_res.period_2.kpis.total_sales_count} cmd",
            delta=f"{cmp_res.sales_delta:+d} cmd",
        )
        m2.metric(
            "Taux Unités P2",
            f"{cmp_res.period_2.kpis.unit_return_rate_pct:.2f} %",
            delta=f"{cmp_res.unit_return_rate_delta_pts:+.2f} pts",
            delta_color="inverse",
        )
        m3.metric(
            "Taux Commandes P2",
            f"{cmp_res.period_2.kpis.order_return_rate_pct:.2f} %",
            delta=f"{cmp_res.order_return_rate_delta_pts:+.2f} pts",
            delta_color="inverse",
        )
        m4.metric(
            "Coût Total P2",
            f"{cmp_res.period_2.kpis.total_return_cost:.2f} €",
            delta=f"{cmp_res.total_return_cost_delta:+.2f} €",
            delta_color="inverse",
        )
    except PeriodDateError as exc:
        st.error(str(exc))
