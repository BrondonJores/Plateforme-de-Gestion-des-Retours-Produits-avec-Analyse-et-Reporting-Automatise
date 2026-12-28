"""Vue Exportation : téléchargement CSV, Excel multi-onglets et Rapport PDF."""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from retours_platform.analytics import (
    PeriodDateError,
    compare_periods,
    compute_global_kpis,
    compute_product_stats,
    compute_reason_stats,
)
from retours_platform.domain import Product, ReturnRequest, ReturnStatus, Sale
from retours_platform.exports import (
    export_report_excel,
    export_report_pdf,
    export_returns_costs_csv,
)
from retours_platform.ui.components import render_page_header, render_section_title


def render_exports_view(
    products: list[Product],
    sales: list[Sale],
    returns: list[ReturnRequest],
) -> None:
    """Affiche l'aperçu des coûts et les boutons d'export CSV, Excel et PDF."""
    render_page_header(
        "Exports & Rapports",
        "Générez en un clic vos exports CSV, classeurs Excel multi-onglets (.xlsx) "
        "et rapports PDF incluant la comparaison de périodes de même durée.",
        icon="fa-solid fa-file-export",
    )

    products_by_id = {p.id: p for p in products}
    kpis = compute_global_kpis(sales, returns)
    prod_stats = compute_product_stats(products, sales, returns)
    reason_stats = compute_reason_stats(sales, returns)

    with st.container(border=True):
        render_section_title(
            "Périodes incluses dans les rapports Excel et PDF",
            icon="fa-solid fa-calendar-days",
        )
        min_d = min((s.sale_date for s in sales), default=date(2026, 9, 1))
        c1, c2, c3, c4 = st.columns(4)
        p1_s = c1.date_input("Période 1 - Début", value=min_d, key="exp_p1s")
        p1_e = c2.date_input("Période 1 - Fin", value=min_d + timedelta(days=44), key="exp_p1e")
        p2_s = c3.date_input("Période 2 - Début", value=min_d + timedelta(days=45), key="exp_p2s")
        p2_e = c4.date_input("Période 2 - Fin", value=min_d + timedelta(days=89), key="exp_p2e")

        comparison = None
        try:
            comparison = compare_periods(
                sales,
                returns,
                p1_start=p1_s,
                p1_end=p1_e,
                p2_start=p2_s,
                p2_end=p2_e,
            )
            st.success(f"Comparaison prête sur {comparison.duration_days} jours par période.")
        except PeriodDateError as exc:
            st.warning(f"Comparaison désactivée dans l'export : {exc}")

    csv_bytes = export_returns_costs_csv(returns, products_by_id)
    xlsx_bytes = export_report_excel(
        kpis,
        prod_stats,
        reason_stats,
        returns,
        products_by_id,
        comparison=comparison,
    )
    pdf_bytes = export_report_pdf(
        kpis,
        prod_stats,
        reason_stats,
        comparison=comparison,
    )

    with st.container(border=True):
        render_section_title("Téléchargements", icon="fa-solid fa-download")
        b1, b2, b3 = st.columns(3)
        with b1:
            st.download_button(
                "Télécharger CSV des coûts",
                data=csv_bytes,
                file_name="couts_retours.csv",
                mime="text/csv",
                icon=":material/table_view:",
                use_container_width=True,
            )
        with b2:
            st.download_button(
                "Télécharger Excel (.xlsx)",
                data=xlsx_bytes,
                file_name="rapport_retours.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                icon=":material/grid_on:",
                use_container_width=True,
            )
        with b3:
            st.download_button(
                "Télécharger Rapport PDF",
                data=pdf_bytes,
                file_name="rapport_retours.pdf",
                mime="application/pdf",
                icon=":material/picture_as_pdf:",
                use_container_width=True,
            )

    with st.container(border=True):
        render_section_title(
            "Aperçu du détail des coûts exportés",
            icon="fa-solid fa-table",
        )
        cost_preview = pd.DataFrame(
            [
                {
                    "Retour": r.id,
                    "Produit": products_by_id[r.product_id].name
                    if r.product_id in products_by_id
                    else r.product_id,
                    "Statut": r.status.value,
                    "Qté": r.quantity,
                    "Remboursement (EUR)": (
                        r.refund_amount
                        if r.status in {ReturnStatus.ACCEPTE, ReturnStatus.REMBOURSE}
                        else 0.0
                    ),
                    "Coût logistique (EUR)": 8.5 if r.status != ReturnStatus.REFUSE else 0.0,
                }
                for r in returns
            ]
        )
        st.dataframe(cost_preview, use_container_width=True, hide_index=True)
