"""Vue Gestion des Ventes, Retours Partiels et Cycle de Vie des États."""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from retours_platform.config import PlatformConfig
from retours_platform.domain import (
    DomainValidationError,
    InvalidTransitionError,
    QuantityExceededError,
    ReturnReason,
    ReturnRequest,
    ReturnStatus,
    Sale,
    SaleLine,
    check_return_eligibility,
    create_validated_return,
    remaining_returnable_quantity,
)
from retours_platform.infrastructure import RetoursRepository
from retours_platform.ui.components import render_hero, render_status_badge


def _run_validation_scenario_sandbox() -> list[str]:
    """Exécute le scénario de validation en mémoire sans modifier la base."""
    line = SaleLine(
        id="SL-SIM",
        sale_id="CMD-SIM",
        product_id="PRD-001",
        product_name="Casque Audio ANC Pro",
        quantity=3,
        unit_price=149.90,
    )
    sale = Sale(
        id="CMD-SIM",
        customer_name="Client Démo",
        customer_email="demo@exemple.fr",
        sale_date=date(2026, 11, 1),
        lines=[line],
    )
    logs: list[str] = []
    history: list[ReturnRequest] = []

    r1 = create_validated_return(
        return_id="SIM-1",
        sale=sale,
        sale_line=line,
        quantity=2,
        request_date=sale.sale_date + timedelta(days=5),
        reason=ReturnReason.DEFECTUEUX,
        existing_returns=history,
        return_window_days=30,
        initial_status=ReturnStatus.ACCEPTE,
    )
    history.append(r1)
    rem_1 = remaining_returnable_quantity(line, history)
    logs.append(f"1. Retour de 2/3 unités (J+5) -> {r1.status.value}. Reliquat = {rem_1}.")

    try:
        create_validated_return(
            return_id="SIM-2",
            sale=sale,
            sale_line=line,
            quantity=2,
            request_date=sale.sale_date + timedelta(days=8),
            reason=ReturnReason.INSATISFACTION,
            existing_returns=history,
            return_window_days=30,
        )
    except QuantityExceededError as exc:
        logs.append(f"2. Tentative de retour de 2 unités -> BLOQUÉE : {exc}")

    r3 = create_validated_return(
        return_id="SIM-3",
        sale=sale,
        sale_line=line,
        quantity=1,
        request_date=sale.sale_date + timedelta(days=10),
        reason=ReturnReason.NON_CONFORME,
        existing_returns=history,
        return_window_days=30,
        initial_status=ReturnStatus.ACCEPTE,
    )
    history.append(r3)
    rem_2 = remaining_returnable_quantity(line, history)
    logs.append(f"3. Retour de 1 unité (J+10) -> {r3.status.value}. Reliquat = {rem_2}.")

    r4 = create_validated_return(
        return_id="SIM-4",
        sale=sale,
        sale_line=line,
        quantity=1,
        request_date=sale.sale_date + timedelta(days=42),
        reason=ReturnReason.HORS_DELAI,
        existing_returns=[],
        return_window_days=30,
        auto_reject_out_of_window=True,
    )
    logs.append(
        f"4. Retour hors délai (J+42 > 30j) -> {r4.status.value} "
        f"(motif : {r4.rejection_reason})"
    )
    return logs


def render_management_view(
    repo: RetoursRepository,
    config: PlatformConfig,
    sales: list[Sale],
    returns: list[ReturnRequest],
) -> None:
    """Affiche les onglets de création de retour, transitions d'état et catalogue."""
    render_hero(
        "Gestion des Ventes, Retours Partiels & États",
        f"Délai configurable actif : {config.return_window_days} jours • "
        f"Contrôle cumulatif des quantités et suivi des états.",
    )

    tab_new, tab_workflow, tab_sales = st.tabs(
        [
            "➕ Enregistrer un retour",
            "🔁 Workflow & Transitions (25+ retours)",
            "🧾 Ventes & Lignes (80 ventes)",
        ]
    )

    with tab_new:
        col_form, col_sim = st.columns([3, 2])
        with col_form:
            sale_options = {
                f"{s.id} — {s.customer_name} ({s.sale_date.isoformat()})": s for s in sales
            }
            selected_sale_label = st.selectbox(
                "Sélectionner la commande",
                options=list(sale_options.keys()),
                index=max(0, len(sale_options) - 1),
            )
            sale = sale_options[selected_sale_label]

            line_options = {
                f"{line.id} | {line.product_id} — {line.product_name} "
                f"(qté achetée : {line.quantity}, PU : {line.unit_price:.2f} €)": line
                for line in sale.lines
            }
            selected_line_label = st.selectbox(
                "Sélectionner la ligne de commande",
                options=list(line_options.keys()),
            )
            sale_line = line_options[selected_line_label]
            line_returns = [r for r in returns if r.sale_line_id == sale_line.id]
            remaining = remaining_returnable_quantity(sale_line, line_returns)

            st.info(
                f"Quantité achetée : **{sale_line.quantity}** • "
                f"Déjà retournée (hors refusés) : **{sale_line.quantity - remaining}** • "
                f"**Reliquat retournable : {remaining}**"
            )

            req_date = st.date_input(
                "Date de la demande de retour",
                value=max(date.today(), sale.sale_date),
                min_value=sale.sale_date,
            )

            eligibility = check_return_eligibility(
                sale=sale,
                sale_line=sale_line,
                request_date=req_date,
                existing_returns=line_returns,
                return_window_days=config.return_window_days,
            )
            if not eligibility.within_window:
                st.warning(
                    f"⚠️ {eligibility.rejection_reason} "
                    "La soumission enregistrera automatiquement ce retour au statut **refusé**."
                )

            max_qty = max(1, remaining)
            qty = st.number_input(
                "Quantité à retourner",
                min_value=1,
                max_value=max(sale_line.quantity, max_qty),
                value=1,
                step=1,
            )
            reason = st.selectbox(
                "Motif de retour",
                options=list(ReturnReason),
                format_func=lambda r: r.value,
            )
            notes = st.text_input("Commentaire client / SAV (optionnel)", value="")

            if st.button("Valider la demande de retour", type="primary"):
                try:
                    created = repo.submit_return(
                        sale_id=sale.id,
                        sale_line_id=sale_line.id,
                        quantity=int(qty),
                        request_date=req_date,
                        reason=reason,
                        notes=notes,
                        auto_reject_out_of_window=True,
                    )
                    if created.status == ReturnStatus.REFUSE:
                        st.warning(
                            f"Retour **{created.id}** enregistré au statut **refusé** : "
                            f"{created.rejection_reason}"
                        )
                    else:
                        st.success(
                            f"Retour **{created.id}** enregistré au statut "
                            f"**{created.status.value}** ({created.quantity} unité(s))."
                        )
                    st.rerun()
                except DomainValidationError as exc:
                    st.error(f"Contrôle métier bloqué : {exc}")

        with col_sim:
            st.markdown("#### 🧪 Scénario de validation (Simulation)")
            st.caption(
                "Vérifie sans modifier la base : après 2 unités sur 3 retournées, "
                "seule 1 unité reste possible ; un retour hors délai est refusé avec motif."
            )
            if st.button("Exécuter le scénario de démonstration", use_container_width=True):
                for line_log in _run_validation_scenario_sandbox():
                    st.markdown(f"- {line_log}")

    with tab_workflow:
        f1, f2 = st.columns(2)
        with f1:
            status_filter = st.multiselect(
                "Filtrer par statut",
                options=[s.value for s in ReturnStatus],
                default=[s.value for s in ReturnStatus],
            )
        with f2:
            reason_filter = st.multiselect(
                "Filtrer par motif",
                options=[r.value for r in ReturnReason],
                default=[r.value for r in ReturnReason],
            )

        filtered = [
            r
            for r in returns
            if r.status.value in status_filter and r.reason.value in reason_filter
        ]
        st.caption(f"{len(filtered)} retour(s) affiché(s) sur {len(returns)} au total.")

        if filtered:
            df_ret = pd.DataFrame(
                [
                    {
                        "ID": r.id,
                        "Vente": r.sale_id,
                        "Ligne": r.sale_line_id,
                        "Produit": r.product_id,
                        "Qté": r.quantity,
                        "Date": r.request_date.isoformat(),
                        "Motif": r.reason.value,
                        "Statut": r.status.value,
                        "Remb. (€)": r.refund_amount,
                        "Motif Refus": r.rejection_reason or "",
                    }
                    for r in filtered
                ]
            )
            st.dataframe(df_ret, use_container_width=True, hide_index=True)

        st.divider()
        st.markdown("#### Mettre à jour le statut d'un retour")
        actionable = [
            r for r in returns if r.status in {ReturnStatus.DEMANDE, ReturnStatus.ACCEPTE}
        ]
        if not actionable:
            st.info("Aucun retour en attente de transition.")
        else:
            ret_map = {
                f"{r.id} ({r.sale_id} • {r.product_id} • qté {r.quantity} • {r.status.value})": r
                for r in actionable
            }
            chosen_label = st.selectbox("Retour à faire évoluer", options=list(ret_map.keys()))
            chosen = ret_map[chosen_label]
            st.markdown(
                f"Statut actuel : {render_status_badge(chosen.status.value)}",
                unsafe_allow_html=True,
            )

            allowed_targets = (
                [ReturnStatus.ACCEPTE, ReturnStatus.REFUSE]
                if chosen.status == ReturnStatus.DEMANDE
                else [ReturnStatus.REMBOURSE]
            )
            target = st.selectbox(
                "Nouveau statut",
                options=allowed_targets,
                format_func=lambda s: s.value,
            )
            rej_reason = ""
            if target == ReturnStatus.REFUSE:
                rej_reason = st.text_input(
                    "Motif de refus obligatoire",
                    placeholder="Ex. : Produit endommagé par mauvaise utilisation",
                )

            if st.button("Appliquer la transition", type="primary"):
                try:
                    updated = repo.update_return_status(
                        chosen.id,
                        target,
                        rejection_reason=rej_reason or None,
                        transition_date=date.today(),
                    )
                    st.success(
                        f"Retour **{updated.id}** passé à **{updated.status.value}** "
                        f"(remboursement : {updated.refund_amount:.2f} €)."
                    )
                    st.rerun()
                except (DomainValidationError, InvalidTransitionError) as exc:
                    st.error(str(exc))

    with tab_sales:
        rows = []
        for s in sales:
            for line in s.lines:
                line_rets = [r for r in returns if r.sale_line_id == line.id]
                rem = remaining_returnable_quantity(line, line_rets)
                rows.append(
                    {
                        "Vente": s.id,
                        "Date": s.sale_date.isoformat(),
                        "Client": s.customer_name,
                        "Ligne": line.id,
                        "Produit": f"{line.product_id} — {line.product_name}",
                        "Qté Achetée": line.quantity,
                        "Reliquat Retournable": rem,
                        "Montant Ligne (€)": line.line_total,
                    }
                )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
