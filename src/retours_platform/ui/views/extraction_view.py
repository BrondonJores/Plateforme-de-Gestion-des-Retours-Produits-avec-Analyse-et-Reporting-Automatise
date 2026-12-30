"""Vue Extraction de Texte : analyse automatique de tickets SAV clients."""

from datetime import date

import streamlit as st

from retours_platform.config import DEFAULT_DATA_DIR
from retours_platform.domain import DomainValidationError, ReturnReason, Sale
from retours_platform.extraction import parse_batch_texts, parse_return_text
from retours_platform.infrastructure import RetoursRepository
from retours_platform.ui.components import render_page_header, render_section_title


def render_extraction_view(repo: RetoursRepository, sales: list[Sale]) -> None:
    """Affiche l'interface d'extraction structurée depuis du texte SAV libre."""
    render_page_header(
        "Extraction de texte SAV",
        "Analyse automatique des réclamations clients pour extraire commande, produit, "
        "quantité, date et motif probable de retour.",
        icon="fa-solid fa-file-lines",
    )

    samples_file = DEFAULT_DATA_DIR / "samples" / "tickets_sav.txt"
    sample_blocks: list[str] = []
    if samples_file.exists():
        sample_blocks = [
            b.strip()
            for b in samples_file.read_text(encoding="utf-8").split("---")
            if b.strip()
        ]

    col_in, col_out = st.columns([1, 1])
    with col_in:
        with st.container(border=True):
            render_section_title("Message source", icon="fa-solid fa-envelope-open-text")
            if sample_blocks:
                options = ["(Saisie libre)"] + [
                    f"Exemple #{i + 1}" for i in range(len(sample_blocks))
                ]
                choice = st.selectbox("Charger un exemple de ticket SAV", options=options)
                default_txt = (
                    sample_blocks[int(choice.split("#")[1]) - 1]
                    if choice != "(Saisie libre)"
                    else sample_blocks[0]
                )
            else:
                default_txt = (
                    "Bonjour, suite à la commande CMD-0080, je souhaite retourner 2 unités "
                    "du produit PRD-001 le 2026-12-18 car l'article est défectueux."
                )

            uploaded = st.file_uploader("Ou importer un fichier texte (.txt)", type=["txt"])
            if uploaded is not None:
                raw_text = uploaded.read().decode("utf-8", errors="replace")
            else:
                raw_text = st.text_area("Contenu du message SAV", value=default_txt, height=190)

    extracted = parse_return_text(raw_text) if raw_text.strip() else None

    with col_out:
        with st.container(border=True):
            render_section_title("Champs extraits", icon="fa-solid fa-wand-magic-sparkles")
            if extracted is None:
                st.info("Saisissez ou importez un message pour lancer l'extraction.")
            else:
                st.progress(
                    extracted.confidence,
                    text=f"Confiance : {int(extracted.confidence * 100)}%",
                )
                e1, e2 = st.columns(2)
                e1.text_input(
                    "Référence commande",
                    value=extracted.order_ref or "Non détectée",
                    disabled=True,
                )
                e2.text_input(
                    "Référence produit",
                    value=extracted.product_ref or "Non détectée",
                    disabled=True,
                )
                e3, e4 = st.columns(2)
                e3.text_input(
                    "Quantité détectée",
                    value=str(extracted.quantity) if extracted.quantity else "Non détectée",
                    disabled=True,
                )
                date_str = (
                    extracted.request_date.isoformat()
                    if extracted.request_date
                    else "Non détectée"
                )
                e4.text_input("Date détectée", value=date_str, disabled=True)
                st.success(f"Motif suggéré : **{extracted.suggested_reason.value}**")
                if extracted.matched_keywords:
                    st.caption("Mots-clés détectés : " + ", ".join(extracted.matched_keywords))

    if extracted and extracted.order_ref:
        with st.container(border=True):
            render_section_title(
                "Création directe depuis l'extraction",
                icon="fa-solid fa-bolt",
            )
            sales_by_id = {s.id: s for s in sales}
            matched_sale = sales_by_id.get(extracted.order_ref)
            if matched_sale is None:
                st.warning(f"La commande '{extracted.order_ref}' n'existe pas dans la base.")
            else:
                matching_lines = [
                    line
                    for line in matched_sale.lines
                    if extracted.product_ref is not None
                    and line.product_id == extracted.product_ref
                ]
                if extracted.product_ref is None:
                    st.warning(
                        "Produit non détecté dans le ticket. Sélectionnez explicitement "
                        "la ligne de commande avant l'enregistrement."
                    )
                    matched_line = st.selectbox(
                        "Ligne de commande à retourner",
                        options=matched_sale.lines,
                        format_func=lambda line: (
                            f"{line.id} | {line.product_id} - {line.product_name} "
                            f"(qté : {line.quantity})"
                        ),
                        key="extracted_sale_line",
                    )
                elif not matching_lines:
                    st.error(
                        f"Produit '{extracted.product_ref}' absent de la commande "
                        f"{matched_sale.id}. L'enregistrement est bloqué."
                    )
                    matched_line = None
                else:
                    matched_line = matching_lines[0]

                if matched_line is not None:
                    c_a, c_b, c_c = st.columns(3)
                    with c_a:
                        qty_val = st.number_input(
                            "Quantité confirmée",
                            min_value=1,
                            max_value=matched_line.quantity,
                            value=min(extracted.quantity or 1, matched_line.quantity),
                        )
                    with c_b:
                        date_val = st.date_input(
                            "Date confirmée",
                            value=max(
                                extracted.request_date or date.today(),
                                matched_sale.sale_date,
                            ),
                            min_value=matched_sale.sale_date,
                        )
                    with c_c:
                        reasons = list(ReturnReason)
                        default_idx = reasons.index(extracted.suggested_reason)
                        reason_val = st.selectbox(
                            "Motif confirmé",
                            options=reasons,
                            index=default_idx,
                            format_func=lambda r: r.value,
                        )

                    if st.button(
                        "Enregistrer ce retour extrait",
                        type="primary",
                        icon=":material/save:",
                    ):
                        try:
                            created = repo.submit_return(
                                sale_id=matched_sale.id,
                                sale_line_id=matched_line.id,
                                quantity=int(qty_val),
                                request_date=date_val,
                                reason=reason_val,
                                notes=f"Extrait automatiquement : {raw_text[:120]}",
                            )
                            st.success(
                                f"Retour **{created.id}** créé ({created.status.value}) sur "
                                f"{matched_sale.id} / {matched_line.id}."
                            )
                        except DomainValidationError as exc:
                            st.error(str(exc))

    if sample_blocks and "---" in raw_text:
        with st.container(border=True):
            render_section_title("Aperçu d'analyse par lot", icon="fa-solid fa-table-list")
            batch = parse_batch_texts(raw_text)
            st.dataframe(
                [item.model_dump(exclude={"raw_text"}) for item in batch],
                use_container_width=True,
                hide_index=True,
            )
