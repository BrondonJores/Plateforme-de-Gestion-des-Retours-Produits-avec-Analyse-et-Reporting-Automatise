"""Générateurs d'exports CSV, Excel (.xlsx) et PDF des coûts et analyses."""

from io import BytesIO
from pathlib import Path

import pandas as pd
from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from retours_platform.analytics import (
    GlobalKPIs,
    PeriodComparison,
    ProductReturnStats,
    ReasonReturnStats,
)
from retours_platform.analytics.metrics import DEFAULT_LOGISTICS_COST_PER_RETURN
from retours_platform.domain import Product, ReturnRequest, ReturnStatus


def _returns_cost_rows(
    returns: list[ReturnRequest],
    products_by_id: dict[str, Product],
    logistics_cost_per_return: float = DEFAULT_LOGISTICS_COST_PER_RETURN,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for ret in returns:
        prod = products_by_id.get(ret.product_id)
        is_active = ret.status != ReturnStatus.REFUSE
        logistics = logistics_cost_per_return if is_active else 0.0
        committed_refund = (
            ret.refund_amount
            if ret.status in {ReturnStatus.ACCEPTE, ReturnStatus.REMBOURSE}
            else 0.0
        )
        rows.append(
            {
                "ID Retour": ret.id,
                "ID Vente": ret.sale_id,
                "ID Ligne": ret.sale_line_id,
                "ID Produit": ret.product_id,
                "Produit": prod.name if prod else ret.product_id,
                "Quantité": ret.quantity,
                "Date Demande": ret.request_date.isoformat(),
                "Motif": ret.reason.value,
                "Statut": ret.status.value,
                "Remboursement Net (EUR)": round(committed_refund, 2),
                "Frais Restockage (EUR)": round(ret.restocking_fee, 2),
                "Coût Logistique Estimé (EUR)": round(logistics, 2),
                "Coût Total Retour (EUR)": round(committed_refund + logistics, 2),
                "Motif de Refus": ret.rejection_reason or "",
            }
        )
    return rows


def export_returns_costs_csv(
    returns: list[ReturnRequest],
    products_by_id: dict[str, Product],
    *,
    logistics_cost_per_return: float = DEFAULT_LOGISTICS_COST_PER_RETURN,
    output_path: Path | None = None,
) -> bytes:
    """Exporte le détail des coûts des retours au format CSV UTF-8."""
    rows = _returns_cost_rows(
        returns, products_by_id, logistics_cost_per_return=logistics_cost_per_return
    )
    df = pd.DataFrame(rows)
    csv_bytes = df.to_csv(index=False, sep=";").encode("utf-8-sig")
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(csv_bytes)
    return csv_bytes


def _write_df_to_sheet(
    wb: Workbook,
    title: str,
    df: pd.DataFrame,
) -> None:
    ws = wb.create_sheet(title=title)
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    headers = list(df.columns)
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in df.itertuples(index=False, name=None):
        ws.append(list(row))

    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 42)


def export_report_excel(
    kpis: GlobalKPIs,
    product_stats: list[ProductReturnStats],
    reason_stats: list[ReasonReturnStats],
    returns: list[ReturnRequest],
    products_by_id: dict[str, Product],
    *,
    comparison: PeriodComparison | None = None,
    logistics_cost_per_return: float = DEFAULT_LOGISTICS_COST_PER_RETURN,
    output_path: Path | None = None,
) -> bytes:
    """Génère un classeur Excel multi-onglets formaté (KPI, coûts, produits, motifs)."""
    wb = Workbook()
    # Supprimer la feuille vide par défaut après ajout des onglets
    default_ws = wb.active

    kpi_rows = [
        {"Indicateur": "Total ventes", "Valeur": kpis.total_sales_count, "Portée": "Commandes"},
        {"Indicateur": "Unités vendues", "Valeur": kpis.total_sold_units, "Portée": "Unités"},
        {"Indicateur": "Chiffre d'affaires (EUR)", "Valeur": kpis.total_revenue, "Portée": "EUR"},
        {"Indicateur": "Demandes de retour", "Valeur": kpis.total_returns_count, "Portée": "Total"},
        {
            "Indicateur": "Unités retournées (hors refusés)",
            "Valeur": kpis.active_returned_units,
            "Portée": "Unités",
        },
        {
            "Indicateur": "Taux de retour sur Unités (%)",
            "Valeur": kpis.unit_return_rate_pct,
            "Portée": "Unités",
        },
        {
            "Indicateur": "Taux de retour sur Commandes (%)",
            "Valeur": kpis.order_return_rate_pct,
            "Portée": "Commandes",
        },
        {
            "Indicateur": "Remboursements versés (remboursé)",
            "Valeur": kpis.disbursed_refunds,
            "Portée": "EUR",
        },
        {
            "Indicateur": "Remboursements engagés (accepté + remboursé)",
            "Valeur": kpis.committed_refunds,
            "Portée": "EUR",
        },
        {
            "Indicateur": "Coût logistique estimé (EUR)",
            "Valeur": kpis.logistics_cost_estimate,
            "Portée": "EUR",
        },
        {
            "Indicateur": "Coût total des retours (EUR)",
            "Valeur": kpis.total_return_cost,
            "Portée": "EUR",
        },
    ]
    _write_df_to_sheet(wb, "Synthèse KPI", pd.DataFrame(kpi_rows))

    cost_rows = _returns_cost_rows(
        returns, products_by_id, logistics_cost_per_return=logistics_cost_per_return
    )
    _write_df_to_sheet(wb, "Coûts & Retours", pd.DataFrame(cost_rows))

    prod_df = pd.DataFrame(
        [
            {
                "ID Produit": p.product_id,
                "Produit": p.product_name,
                "Catégorie": p.category,
                "Unités Vendues": p.sold_units,
                "Unités Retournées": p.returned_units,
                "Taux Retour Unités (%)": p.unit_return_rate_pct,
                "Commandes Produit": p.orders_containing_product,
                "Commandes avec Retour": p.orders_with_return,
                "Taux Retour Commandes (%)": p.order_return_rate_pct,
                "Remboursements (EUR)": p.refund_amount_total,
                "Coût Total (EUR)": p.return_cost_total,
            }
            for p in product_stats
        ]
    )
    _write_df_to_sheet(wb, "Par Produit", prod_df)

    reason_df = pd.DataFrame(
        [
            {
                "Motif": r.reason,
                "Nb Demandes": r.return_requests_count,
                "Acceptés/Remboursés": r.accepted_or_refunded_count,
                "Refusés": r.rejected_count,
                "Unités Retournées": r.returned_units,
                "Part Unités Retournées (%)": r.share_of_returned_units_pct,
                "Taux Unités Global (%)": r.unit_return_rate_pct,
                "Taux Commandes Global (%)": r.order_return_rate_pct,
                "Remboursements (EUR)": r.refund_amount_total,
            }
            for r in reason_stats
        ]
    )
    _write_df_to_sheet(wb, "Par Motif", reason_df)

    if comparison is not None:
        comp_df = pd.DataFrame(
            [
                {
                    "Métrique": "Ventes (commandes)",
                    f"Période 1 ({comparison.period_1.label})": (
                        comparison.period_1.kpis.total_sales_count
                    ),
                    f"Période 2 ({comparison.period_2.label})": (
                        comparison.period_2.kpis.total_sales_count
                    ),
                    "Écart (P2 - P1)": comparison.sales_delta,
                },
                {
                    "Métrique": "Unités retournées",
                    f"Période 1 ({comparison.period_1.label})": (
                        comparison.period_1.kpis.active_returned_units
                    ),
                    f"Période 2 ({comparison.period_2.label})": (
                        comparison.period_2.kpis.active_returned_units
                    ),
                    "Écart (P2 - P1)": comparison.returned_units_delta,
                },
                {
                    "Métrique": "Taux de retour Unités (%)",
                    f"Période 1 ({comparison.period_1.label})": (
                        comparison.period_1.kpis.unit_return_rate_pct
                    ),
                    f"Période 2 ({comparison.period_2.label})": (
                        comparison.period_2.kpis.unit_return_rate_pct
                    ),
                    "Écart (P2 - P1)": comparison.unit_return_rate_delta_pts,
                },
                {
                    "Métrique": "Taux de retour Commandes (%)",
                    f"Période 1 ({comparison.period_1.label})": (
                        comparison.period_1.kpis.order_return_rate_pct
                    ),
                    f"Période 2 ({comparison.period_2.label})": (
                        comparison.period_2.kpis.order_return_rate_pct
                    ),
                    "Écart (P2 - P1)": comparison.order_return_rate_delta_pts,
                },
                {
                    "Métrique": "Remboursements engagés (EUR)",
                    f"Période 1 ({comparison.period_1.label})": (
                        comparison.period_1.kpis.committed_refunds
                    ),
                    f"Période 2 ({comparison.period_2.label})": (
                        comparison.period_2.kpis.committed_refunds
                    ),
                    "Écart (P2 - P1)": comparison.committed_refunds_delta,
                },
                {
                    "Métrique": "Coût total des retours (EUR)",
                    f"Période 1 ({comparison.period_1.label})": (
                        comparison.period_1.kpis.total_return_cost
                    ),
                    f"Période 2 ({comparison.period_2.label})": (
                        comparison.period_2.kpis.total_return_cost
                    ),
                    "Écart (P2 - P1)": comparison.total_return_cost_delta,
                },
            ]
        )
        _write_df_to_sheet(wb, "Comparaison Périodes", comp_df)

    if default_ws is not None:
        wb.remove(default_ws)

    buffer = BytesIO()
    wb.save(buffer)
    xlsx_bytes = buffer.getvalue()
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(xlsx_bytes)
    return xlsx_bytes


def _pdf_safe(text: str) -> str:
    """Normalise les caractères hors Latin-1 pour les polices PDF standard."""
    cleaned = (
        text.replace("€", "EUR")
        .replace("→", "->")
        .replace("’", "'")
        .replace("–", "-")
        .replace("—", "-")
    )
    return cleaned.encode("latin-1", errors="replace").decode("latin-1")


def export_report_pdf(
    kpis: GlobalKPIs,
    product_stats: list[ProductReturnStats],
    reason_stats: list[ReasonReturnStats],
    *,
    comparison: PeriodComparison | None = None,
    output_path: Path | None = None,
) -> bytes:
    """Génère un rapport PDF synthétique des coûts, taux et comparaisons."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        0,
        10,
        _pdf_safe("Rapport Automatisé - Gestion des Retours Produits"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, _pdf_safe("1. Synthèse Globale & Coûts"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    summary_lines = [
        f"- Ventes totales : {kpis.total_sales_count} commandes ({kpis.total_sold_units} unités)",
        f"- Demandes de retour : {kpis.total_returns_count} "
        f"(dont {kpis.active_returned_units} unités actives hors refusés)",
        f"- Taux de retour sur UNITÉS : {kpis.unit_return_rate_pct:.2f} %",
        f"- Taux de retour sur COMMANDES : {kpis.order_return_rate_pct:.2f} %",
        f"- Remboursements engagés : {kpis.committed_refunds:.2f} EUR "
        f"(versés : {kpis.disbursed_refunds:.2f} EUR)",
        f"- Coût logistique estimé : {kpis.logistics_cost_estimate:.2f} EUR",
        f"- Coût total des retours : {kpis.total_return_cost:.2f} EUR",
        "- Répartition statuts : "
        + ", ".join(f"{k}: {v}" for k, v in kpis.status_counts.items()),
    ]
    for line in summary_lines:
        pdf.cell(0, 6, _pdf_safe(line), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, _pdf_safe("2. Top Produits par Taux de Retour"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for prod in product_stats[:6]:
        line = (
            f"{prod.product_id} | {prod.product_name}: "
            f"{prod.returned_units}/{prod.sold_units} unités ({prod.unit_return_rate_pct:.2f}% u., "
            f"{prod.order_return_rate_pct:.2f}% cmd.) - Coût: {prod.return_cost_total:.2f} EUR"
        )
        pdf.cell(0, 6, _pdf_safe(line), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, _pdf_safe("3. Analyse par Motif de Retour"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for reason in reason_stats:
        line = (
            f"{reason.reason}: {reason.return_requests_count} demandes, "
            f"{reason.returned_units} unités ({reason.unit_return_rate_pct:.2f}% u. / "
            f"{reason.order_return_rate_pct:.2f}% cmd.) - "
            f"Remb: {reason.refund_amount_total:.2f} EUR"
        )
        pdf.cell(0, 6, _pdf_safe(line), new_x="LMARGIN", new_y="NEXT")

    if comparison is not None:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(
            0,
            8,
            _pdf_safe(f"4. Comparaison de Deux Périodes ({comparison.duration_days} jours)"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_font("Helvetica", "", 9)
        comp_lines = [
            f"Période 1 : {comparison.period_1.label} | "
            f"Période 2 : {comparison.period_2.label}",
            f"- Taux Unités : {comparison.period_1.kpis.unit_return_rate_pct:.2f}% -> "
            f"{comparison.period_2.kpis.unit_return_rate_pct:.2f}% "
            f"({comparison.unit_return_rate_delta_pts:+.2f} pts)",
            f"- Taux Commandes : {comparison.period_1.kpis.order_return_rate_pct:.2f}% -> "
            f"{comparison.period_2.kpis.order_return_rate_pct:.2f}% "
            f"({comparison.order_return_rate_delta_pts:+.2f} pts)",
            f"- Coût total retours : {comparison.period_1.kpis.total_return_cost:.2f} EUR -> "
            f"{comparison.period_2.kpis.total_return_cost:.2f} EUR "
            f"({comparison.total_return_cost_delta:+.2f} EUR)",
        ]
        for line in comp_lines:
            pdf.cell(0, 6, _pdf_safe(line), new_x="LMARGIN", new_y="NEXT")

    pdf_bytes = bytes(pdf.output())
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(pdf_bytes)
    return pdf_bytes
