"""Vue Gestion des Ventes, Retours Partiels et Cycle de Vie façon Filament Resource."""

import html
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from retours_platform.config import PlatformConfig
from retours_platform.domain import (
    DomainValidationError,
    InvalidTransitionError,
    Product,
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
from retours_platform.infrastructure import (
    RetoursRepository,
    import_sales_preview,
    preview_sales_import,
    sales_import_template_csv,
)
from retours_platform.ui.components import (
    render_page_header,
    render_section_title,
    render_status_badge,
)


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


def _render_returns_table(returns: list[ReturnRequest]) -> None:
    """Affiche une table HTML épurée façon Filament avec badges Font Awesome."""
    rows_html = "".join(
        f"""
        <tr>
            <td><strong>{html.escape(r.id)}</strong></td>
            <td>{html.escape(r.sale_id)}</td>
            <td>{html.escape(r.sale_line_id)}</td>
            <td>{html.escape(r.product_id)}</td>
            <td class="num">{r.quantity}</td>
            <td>{r.request_date.isoformat()}</td>
            <td>{html.escape(r.reason.value)}</td>
            <td>{render_status_badge(r.status.value)}</td>
            <td class="num">{r.refund_amount:,.2f} EUR</td>
            <td>{html.escape(r.rejection_reason or "-")}</td>
        </tr>
        """
        for r in returns
    )
    st.markdown(
        f"""
        <div class="fi-table-wrap">
            <table class="fi-table">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Vente</th>
                        <th>Ligne</th>
                        <th>Produit</th>
                        <th class="num">Qté</th>
                        <th>Date</th>
                        <th>Motif</th>
                        <th>Statut</th>
                        <th class="num">Remboursement</th>
                        <th>Motif de refus</th>
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_management_view(
    repo: RetoursRepository,
    config: PlatformConfig,
    sales: list[Sale],
    returns: list[ReturnRequest],
) -> None:
    """Affiche les onglets de création de retour, transitions d'état et catalogue."""
    render_page_header(
        "Ventes & Retours",
        f"Délai configurable actif : {config.return_window_days} jours. "
        "Contrôle cumulatif des quantités et suivi des états.",
        icon="fa-solid fa-boxes-stacked",
    )

    tab_new, tab_workflow, tab_products, tab_sales, tab_import = st.tabs(
        [
            "Enregistrer un retour",
            "Workflow & Transitions",
            "Catalogue Produits",
            "Ajouter une vente",
            "Importer des ventes",
        ]
    )

    with tab_new:
        col_form, col_sim = st.columns([3, 2])
        with col_form:
            with st.container(border=True):
                render_section_title("Nouvelle demande de retour", icon="fa-solid fa-plus-circle")
                sale_options = {
                    f"{s.id} - {s.customer_name} ({s.sale_date.isoformat()})": s for s in sales
                }
                selected_sale_label = st.selectbox(
                    "Commande",
                    options=list(sale_options.keys()),
                    index=max(0, len(sale_options) - 1),
                )
                sale = sale_options[selected_sale_label]

                line_options = {
                    f"{line.id} | {line.product_id} - {line.product_name} "
                    f"(qté : {line.quantity}, PU : {line.unit_price:.2f} EUR)": line
                    for line in sale.lines
                }
                selected_line_label = st.selectbox(
                    "Ligne de commande",
                    options=list(line_options.keys()),
                )
                sale_line = line_options[selected_line_label]
                line_returns = [r for r in returns if r.sale_line_id == sale_line.id]
                remaining = remaining_returnable_quantity(sale_line, line_returns)

                st.info(
                    f"Quantité achetée : **{sale_line.quantity}** | "
                    f"Déjà retournée (hors refusés) : **{sale_line.quantity - remaining}** | "
                    f"**Reliquat retournable : {remaining}**"
                )

                req_date = st.date_input(
                    "Date de la demande",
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
                        f"{eligibility.rejection_reason} "
                        "La soumission enregistrera ce retour au statut **refusé**."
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

                if st.button(
                    "Valider la demande",
                    type="primary",
                    icon=":material/check:",
                ):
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
            with st.container(border=True):
                render_section_title("Scénario de validation", icon="fa-solid fa-vial")
                st.caption(
                    "Simulation sans écriture en base : après 2 unités sur 3 retournées, "
                    "seule 1 unité reste possible ; un retour hors délai est refusé avec motif."
                )
                if st.button(
                    "Exécuter le scénario",
                    icon=":material/play_arrow:",
                    use_container_width=True,
                ):
                    for line_log in _run_validation_scenario_sandbox():
                        st.markdown(f"- {line_log}")

    with tab_workflow:
        with st.container(border=True):
            render_section_title("Filtres", icon="fa-solid fa-filter")
            f1, f2, f3 = st.columns([2, 2, 2])
            with f1:
                search_q = st.text_input(
                    "Recherche (ID, vente, produit)",
                    placeholder="Ex. RET-0001 ou CMD-0080",
                ).strip().lower()
            with f2:
                status_filter = st.multiselect(
                    "Statuts",
                    options=[s.value for s in ReturnStatus],
                    default=[s.value for s in ReturnStatus],
                )
            with f3:
                reason_filter = st.multiselect(
                    "Motifs",
                    options=[r.value for r in ReturnReason],
                    default=[r.value for r in ReturnReason],
                )

        filtered = [
            r
            for r in returns
            if r.status.value in status_filter
            and r.reason.value in reason_filter
            and (
                not search_q
                or search_q in r.id.lower()
                or search_q in r.sale_id.lower()
                or search_q in r.product_id.lower()
            )
        ]
        st.caption(f"{len(filtered)} retour(s) affiché(s) sur {len(returns)} au total.")
        if filtered:
            _render_returns_table(filtered)
        else:
            st.info("Aucun retour ne correspond aux filtres actifs.")

        with st.container(border=True):
            render_section_title("Transition de statut", icon="fa-solid fa-right-left")
            actionable = [
                r for r in returns if r.status in {ReturnStatus.DEMANDE, ReturnStatus.ACCEPTE}
            ]
            if not actionable:
                st.info("Aucun retour en attente de transition.")
            else:
                ret_map = {
                    (
                        f"{r.id} ({r.sale_id} · {r.product_id} · "
                        f"qté {r.quantity} · {r.status.value})"
                    ): r
                    for r in actionable
                }
                chosen_label = st.selectbox("Retour à mettre à jour", options=list(ret_map.keys()))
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

                if st.button(
                    "Appliquer la transition",
                    type="primary",
                    icon=":material/sync:",
                ):
                    try:
                        updated = repo.update_return_status(
                            chosen.id,
                            target,
                            rejection_reason=rej_reason or None,
                            transition_date=date.today(),
                        )
                        st.success(
                            f"Retour **{updated.id}** passé à **{updated.status.value}** "
                            f"(remboursement : {updated.refund_amount:.2f} EUR)."
                        )
                        st.rerun()
                    except (DomainValidationError, InvalidTransitionError) as exc:
                        st.error(str(exc))

    with tab_products:
        with st.container(border=True):
            render_section_title("Créer ou mettre à jour un produit", icon="fa-solid fa-tag")
            products = repo.list_products()
            p1, p2 = st.columns(2)
            with p1:
                product_id = st.text_input("ID produit", value="PRD-011", key="new_product_id")
                sku = st.text_input("SKU", value="", key="new_product_sku")
                category = st.text_input("Catégorie", value="", key="new_product_category")
            with p2:
                name = st.text_input("Nom", value="", key="new_product_name")
                unit_price = st.number_input(
                    "Prix unitaire (EUR)",
                    min_value=0.01,
                    value=0.01,
                    step=1.0,
                    key="new_product_price",
                )
            if st.button("Enregistrer le produit", type="primary", icon=":material/save:"):
                try:
                    product = Product(
                        id=product_id.strip(),
                        sku=sku.strip(),
                        name=name.strip(),
                        category=category.strip(),
                        unit_price=float(unit_price),
                    )
                    repo.save_product(product)
                    st.success(f"Produit **{product.id}** enregistré.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Produit invalide : {exc}")

        if products:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "ID": p.id,
                            "SKU": p.sku,
                            "Nom": p.name,
                            "Catégorie": p.category,
                            "Prix (EUR)": p.unit_price,
                        }
                        for p in products
                    ]
                ),
                use_container_width=True,
                hide_index=True,
            )

    with tab_sales:
        with st.container(border=True):
            render_section_title("Nouvelle vente", icon="fa-solid fa-cart-plus")
            products = repo.list_products()
            if not products:
                st.warning("Ajoutez au moins un produit avant de créer une vente.")
            else:
                c1, c2, c3 = st.columns(3)
                with c1:
                    sale_id = st.text_input(
                        "Référence vente",
                        value=repo.next_sale_id(),
                        key="new_sale_id",
                    )
                with c2:
                    customer_name = st.text_input("Client", key="new_sale_customer")
                with c3:
                    customer_email = st.text_input("Email client", key="new_sale_email")
                sale_date = st.date_input("Date de vente", value=date.today(), key="new_sale_date")

                line_count = st.number_input(
                    "Nombre de lignes",
                    min_value=1,
                    max_value=20,
                    value=1,
                    step=1,
                    key="new_sale_line_count",
                )
                lines: list[SaleLine] = []
                for index in range(int(line_count)):
                    a, b, c = st.columns([3, 1, 2])
                    with a:
                        product = st.selectbox(
                            f"Produit de la ligne {index + 1}",
                            options=products,
                            format_func=lambda p: f"{p.id} - {p.name}",
                            key=f"new_sale_product_{index}",
                        )
                    with b:
                        quantity = st.number_input(
                            "Quantité",
                            min_value=1,
                            value=1,
                            step=1,
                            key=f"new_sale_quantity_{index}",
                        )
                    with c:
                        unit_price = st.number_input(
                            "Prix unitaire (EUR)",
                            min_value=0.01,
                            value=float(product.unit_price),
                            step=1.0,
                            key=f"new_sale_price_{index}",
                        )
                    lines.append(
                        SaleLine(
                            id=f"{sale_id.strip()}-L{index + 1}",
                            sale_id=sale_id.strip(),
                            product_id=product.id,
                            product_name=product.name,
                            quantity=int(quantity),
                            unit_price=float(unit_price),
                        )
                    )

                if st.button("Créer la vente", type="primary", icon=":material/add_shopping_cart:"):
                    if repo.get_sale(sale_id.strip()) is not None:
                        st.error("Cette référence de vente existe déjà.")
                    elif not customer_name.strip() or len(customer_email.strip()) < 3:
                        st.error("Le nom du client et son email sont obligatoires.")
                    else:
                        try:
                            sale = Sale(
                                id=sale_id.strip(),
                                customer_name=customer_name.strip(),
                                customer_email=customer_email.strip(),
                                sale_date=sale_date,
                                lines=lines,
                            )
                            repo.save_sale(sale)
                            st.success(f"Vente **{sale.id}** créée avec {len(lines)} ligne(s).")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Vente invalide : {exc}")

    with tab_import:
        with st.container(border=True):
            render_section_title("Importer un fichier de ventes", icon="fa-solid fa-file-import")
            st.download_button(
                "Télécharger le modèle CSV",
                data=sales_import_template_csv(),
                file_name="modele_import_ventes.csv",
                mime="text/csv",
                icon=":material/download:",
            )
            uploaded = st.file_uploader(
                "Fichier ventes (.csv, .xlsx)",
                type=["csv", "xlsx"],
                key="sales_import_file",
            )
            if uploaded is not None:
                preview = preview_sales_import(
                    repo,
                    uploaded.getvalue(),
                    uploaded.name,
                )
                st.session_state["sales_import_preview"] = preview

                if preview.errors:
                    st.error("Erreurs détectées :")
                    for error in preview.errors:
                        st.markdown(f"- {error}")
                if preview.duplicate_sale_ids:
                    st.warning(
                        "Ventes existantes ignorées : "
                        + ", ".join(preview.duplicate_sale_ids)
                    )
                if preview.sales:
                    preview_rows = []
                    for sale in preview.sales:
                        for line in sale.lines:
                            preview_rows.append(
                                {
                                    "Vente": sale.id,
                                    "Date": sale.sale_date.isoformat(),
                                    "Client": sale.customer_name,
                                    "Email": sale.customer_email,
                                    "Produit": line.product_id,
                                    "Qté": line.quantity,
                                    "Prix (EUR)": line.unit_price,
                                }
                            )
                    st.dataframe(
                        pd.DataFrame(preview_rows),
                        use_container_width=True,
                        hide_index=True,
                    )

                preview_ready = bool(preview.sales) and not preview.errors
                if st.button(
                    "Importer les ventes validées",
                    type="primary",
                    disabled=not preview_ready,
                    icon=":material/upload:",
                ):
                    try:
                        imported, duplicates = import_sales_preview(repo, preview)
                        st.success(
                            f"{imported} vente(s) importée(s) ; "
                            f"{duplicates} vente(s) existante(s) ignorée(s)."
                        )
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Import annulé : {exc}")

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
                        "Produit": f"{line.product_id} - {line.product_name}",
                        "Qté achetée": line.quantity,
                        "Reliquat retournable": rem,
                        "Montant ligne (EUR)": line.line_total,
                    }
                )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
