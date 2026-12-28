"""Vue Calcul Formel : formules SymPy symboliques et simulateur interactif."""

import streamlit as st

from retours_platform.analytics import compute_global_kpis
from retours_platform.domain import ReturnRequest, Sale
from retours_platform.formal import (
    build_formal_summary,
    formal_refund_amount,
    formal_total_return_cost,
)
from retours_platform.ui.components import render_page_header, render_section_title


def render_formal_view(sales: list[Sale], returns: list[ReturnRequest]) -> None:
    """Affiche les équations formelles SymPy sur les données réelles et un simulateur."""
    render_page_header(
        "Calcul formel (SymPy)",
        "Modélisation symbolique exacte distinguant les taux sur Unités et sur Commandes, "
        "avec évaluation rationnelle et traçabilité mathématique.",
        icon="fa-solid fa-square-root-variable",
    )

    kpis = compute_global_kpis(sales, returns)
    formulas = build_formal_summary(
        sold_units=kpis.total_sold_units,
        returned_units=kpis.active_returned_units,
        total_orders=kpis.total_sales_count,
        orders_with_return=kpis.orders_with_return_count,
        total_refunds=kpis.committed_refunds,
        active_return_count=kpis.active_returns_count,
    )

    for formula in formulas:
        with st.container(border=True):
            c_left, c_right = st.columns([3, 1])
            with c_left:
                st.markdown(f"**{formula.name}** — Portée : `{formula.scope}`")
                st.caption(formula.description)
                st.latex(formula.latex_expression)
                st.latex(formula.substituted_latex)
            with c_right:
                st.metric(
                    f"Résultat ({formula.scope})",
                    f"{formula.numeric_value:,.2f} {formula.unit}",
                )

    render_section_title(
        "Simulateur formel de remboursement et coût unitaire",
        icon="fa-solid fa-sliders",
    )
    with st.container(border=True):
        s1, s2, s3, s4 = st.columns(4)
        qty = s1.number_input("Quantité retournée (q)", min_value=1, max_value=100, value=2)
        unit_price = s2.number_input(
            "Prix unitaire (p EUR)", min_value=1.0, max_value=5000.0, value=149.9
        )
        fee_pct = s3.slider(
            "Frais de restockage (f %)", min_value=0.0, max_value=30.0, value=0.0, step=1.0
        )
        log_cost = s4.number_input(
            "Coût logistique / retour (EUR)", min_value=0.0, max_value=100.0, value=8.5
        )

        sim_refund = formal_refund_amount(int(qty), float(unit_price), float(fee_pct) / 100.0)
        sim_total = formal_total_return_cost(sim_refund.numeric_value, float(log_cost), 1)

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Équation de remboursement net**")
            st.latex(sim_refund.latex_expression)
            st.latex(sim_refund.substituted_latex)
            st.metric("Remboursement Net", f"{sim_refund.numeric_value:,.2f} EUR")
        with col_b:
            st.markdown("**Équation de coût total**")
            st.latex(sim_total.latex_expression)
            st.latex(sim_total.substituted_latex)
            st.metric("Coût Total Associé", f"{sim_total.numeric_value:,.2f} EUR")
