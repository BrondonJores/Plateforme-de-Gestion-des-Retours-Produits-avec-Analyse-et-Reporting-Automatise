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
from retours_platform.ui.components import (
    render_page_header,
    render_section_title,
    render_stat_card,
)
from retours_platform.ui.theme import CHART_PALETTE


def _apply_clean_layout(fig: go.Figure, *, height: int = 360) -> go.Figure:
    """Applique un style épuré Filament/Agora aux graphiques Plotly."""
    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font={"family": "Inter, system-ui, sans-serif", "color": "#0F172A", "size": 12},
        title={"font": {"size": 14, "color": "#0F172A"}, "x": 0.01},
        margin={"t": 50, "b": 42, "l": 24, "r": 24},
        xaxis={"gridcolor": "#F1F5F9", "linecolor": "#E2E8F0"},
        yaxis={"gridcolor": "#F1F5F9", "linecolor": "#E2E8F0"},
    )
    return fig


def render_dashboard(
    products: list[Product],
    sales: list[Sale],
    returns: list[ReturnRequest],
) -> None:
    """Affiche le tableau de bord décisionnel complet façon Filament."""
    render_page_header(
        "Tableau de bord",
        "Suivi temps réel des ventes, taux de retour (Unités vs Commandes), "
        "motifs dominants, coûts et comparaison inter-périodes.",
        icon="fa-solid fa-chart-line",
    )

    kpis = compute_global_kpis(sales, returns)
    prod_stats = compute_product_stats(products, sales, returns)
    reason_stats = compute_reason_stats(sales, returns)

    # Rangée 1 : StatsOverviewWidget (style Filament / Agora)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_stat_card(
            "Volume de ventes",
            f"{kpis.total_sales_count} cmd",
            f"{kpis.total_sold_units} unités · CA {kpis.total_revenue:,.2f} EUR",
            icon="fa-solid fa-cart-shopping",
            icon_bg="#F0F9FF",
            icon_fg="#0284C7",
        )
    with c2:
        render_stat_card(
            "Taux de retour",
            f"{kpis.unit_return_rate_pct:.2f} %",
            f"{kpis.active_returned_units} / {kpis.total_sold_units} unités (hors refusés)",
            icon="fa-solid fa-cubes",
            icon_bg="#EFF6FF",
            icon_fg="#2563EB",
            scope_tag="Unités",
        )
    with c3:
        render_stat_card(
            "Taux de retour",
            f"{kpis.order_return_rate_pct:.2f} %",
            f"{kpis.orders_with_return_count} / {kpis.total_sales_count} commandes impactées",
            icon="fa-solid fa-receipt",
            icon_bg="#FFFBEB",
            icon_fg="#B45309",
            scope_tag="Commandes",
        )
    with c4:
        render_stat_card(
            "Coût total retours",
            f"{kpis.total_return_cost:,.2f} EUR",
            f"Remb. {kpis.committed_refunds:,.2f} + Log. {kpis.logistics_cost_estimate:,.2f} EUR",
            icon="fa-solid fa-euro-sign",
            icon_bg="#FEF2F2",
            icon_fg="#DC2626",
        )

    # Rangée 2 : Les 4 statuts du cycle de vie
    render_section_title("Répartition des demandes par statut", icon="fa-solid fa-diagram-project")
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_stat_card(
            "Demandé",
            str(kpis.status_counts.get("demandé", 0)),
            "En attente d'instruction",
            icon="fa-solid fa-clock",
            icon_bg="#FFFBEB",
            icon_fg="#B45309",
        )
    with s2:
        render_stat_card(
            "Accepté",
            str(kpis.status_counts.get("accepté", 0)),
            "Validé pour remboursement",
            icon="fa-solid fa-circle-check",
            icon_bg="#F0F9FF",
            icon_fg="#0284C7",
        )
    with s3:
        render_stat_card(
            "Refusé",
            str(kpis.status_counts.get("refusé", 0)),
            "Hors délai ou non conforme",
            icon="fa-solid fa-circle-xmark",
            icon_bg="#FEF2F2",
            icon_fg="#DC2626",
        )
    with s4:
        render_stat_card(
            "Remboursé",
            str(kpis.status_counts.get("remboursé", 0)),
            f"Versé : {kpis.disbursed_refunds:,.2f} EUR",
            icon="fa-solid fa-coins",
            icon_bg="#ECFDF5",
            icon_fg="#059669",
        )

    # Graphiques 1 & 2 : Tendances et Statuts
    col_trend, col_status = st.columns([2, 1])
    with col_trend:
        with st.container(border=True):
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
                        marker_color=CHART_PALETTE[0],
                    )
                )
                fig_trend.add_trace(
                    go.Scatter(
                        x=trend_df["period_label"],
                        y=trend_df["unit_return_rate_pct"],
                        name="Taux retour Unités (%)",
                        yaxis="y2",
                        mode="lines+markers",
                        line={"color": "#DC2626", "width": 2.2},
                    )
                )
                _apply_clean_layout(fig_trend, height=360)
                fig_trend.update_layout(
                    title="Tendances Ventes vs Retours (Taux sur Unités)",
                    barmode="group",
                    yaxis={"title": "Unités", "gridcolor": "#F1F5F9"},
                    yaxis2={
                        "title": "Taux (%)",
                        "overlaying": "y",
                        "side": "right",
                        "showgrid": False,
                    },
                    legend={"orientation": "h", "y": -0.22},
                )
                st.plotly_chart(fig_trend, use_container_width=True)

    with col_status:
        with st.container(border=True):
            status_df = pd.DataFrame(
                [{"Statut": k, "Nombre": v} for k, v in kpis.status_counts.items()]
            )
            fig_status = px.pie(
                status_df,
                names="Statut",
                values="Nombre",
                hole=0.58,
                title="Cycle de vie des retours",
                color="Statut",
                color_discrete_map={
                    "demandé": "#B45309",
                    "accepté": "#0284C7",
                    "refusé": "#DC2626",
                    "remboursé": "#059669",
                },
            )
            _apply_clean_layout(fig_status, height=405)
            fig_status.update_layout(legend={"orientation": "h", "y": -0.12})
            st.plotly_chart(fig_status, use_container_width=True)

    # Graphiques 3 & 4 : Motifs et Produits
    col_reason, col_prod = st.columns(2)
    with col_reason:
        with st.container(border=True):
            reason_df = pd.DataFrame([r.model_dump() for r in reason_stats])
            fig_reason = px.bar(
                reason_df.sort_values("returned_units", ascending=True),
                x="returned_units",
                y="reason",
                orientation="h",
                text="unit_return_rate_pct",
                color="refund_amount_total",
                color_continuous_scale=["#DBEAFE", "#2563EB", "#1E3A8A"],
                title="Motifs de retour (Unités & Remboursements)",
                labels={
                    "returned_units": "Unités retournées",
                    "reason": "Motif",
                    "refund_amount_total": "Remb. (EUR)",
                },
            )
            fig_reason.update_traces(texttemplate="%{text:.1f}% u.", textposition="outside")
            _apply_clean_layout(fig_reason, height=370)
            st.plotly_chart(fig_reason, use_container_width=True)

    with col_prod:
        with st.container(border=True):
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
            _apply_clean_layout(fig_prod, height=370)
            fig_prod.update_layout(
                title="Taux de retour par Produit : Unités vs Commandes",
                barmode="group",
                yaxis={"title": "Taux (%)", "gridcolor": "#F1F5F9"},
                legend={"orientation": "h", "y": -0.22},
            )
            st.plotly_chart(fig_prod, use_container_width=True)

    with st.expander("Tableaux détaillés Produits et Motifs", expanded=False):
        st.markdown("**Statistiques par produit (Unités vs Commandes)**")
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

    # Section Comparaison de deux périodes de même durée
    render_section_title(
        "Comparaison de deux périodes de même durée",
        icon="fa-solid fa-code-compare",
    )
    with st.container(border=True):
        min_sale_date = min((s.sale_date for s in sales), default=date(2026, 9, 1))
        max_sale_date = max((s.sale_date for s in sales), default=date(2026, 12, 15))
        default_p1_start = min_sale_date
        default_p1_end = min_sale_date + timedelta(days=44)
        default_p2_start = default_p1_end + timedelta(days=1)
        default_p2_end = min(max_sale_date, default_p2_start + timedelta(days=44))
        dur_default = min(
            (default_p1_end - default_p1_start).days,
            (default_p2_end - default_p2_start).days,
        )
        default_p1_end = default_p1_start + timedelta(days=dur_default)
        default_p2_end = default_p2_start + timedelta(days=dur_default)

        pc1, pc2, pc3, pc4 = st.columns(4)
        with pc1:
            p1_start = st.date_input("Période 1 - Début", value=default_p1_start, key="cmp_p1_s")
        with pc2:
            p1_end = st.date_input("Période 1 - Fin", value=default_p1_end, key="cmp_p1_e")
        with pc3:
            p2_start = st.date_input("Période 2 - Début", value=default_p2_start, key="cmp_p2_s")
        with pc4:
            p2_end = st.date_input("Période 2 - Fin", value=default_p2_end, key="cmp_p2_e")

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
                f"{cmp_res.period_2.kpis.total_return_cost:.2f} EUR",
                delta=f"{cmp_res.total_return_cost_delta:+.2f} EUR",
                delta_color="inverse",
            )
        except PeriodDateError as exc:
            st.error(str(exc))
