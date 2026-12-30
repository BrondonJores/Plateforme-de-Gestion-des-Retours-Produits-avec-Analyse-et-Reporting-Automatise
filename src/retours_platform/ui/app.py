"""Point d'entrée principal de l'application Streamlit (style Filament / Agora)."""

import streamlit as st

from retours_platform.config import DEFAULT_DB_PATH
from retours_platform.infrastructure import RetoursRepository, seed_database
from retours_platform.ui.components import (
    render_sidebar_brand,
    render_sidebar_section,
    render_topbar,
)
from retours_platform.ui.theme import inject_modern_css
from retours_platform.ui.views import (
    render_dashboard,
    render_exports_view,
    render_extraction_view,
    render_formal_view,
    render_management_view,
)

NAV_GROUPS: list[tuple[str, list[tuple[str, str, str]]]] = [
    (
        "Pilotage",
        [
            ("dashboard", "Tableau de bord", ":material/dashboard:"),
        ],
    ),
    (
        "Operations",
        [
            ("management", "Ventes & Retours", ":material/inventory_2:"),
            ("extraction", "Extraction SAV", ":material/description:"),
        ],
    ),
    (
        "Analyse & Reporting",
        [
            ("formal", "Calcul Formel", ":material/functions:"),
            ("exports", "Exports & Rapports", ":material/download:"),
        ],
    ),
]

PAGE_META: dict[str, tuple[str, str]] = {
    key: (group, label)
    for group, items in NAV_GROUPS
    for key, label, _icon in items
}


def _get_repository() -> RetoursRepository:
    repo = RetoursRepository(DEFAULT_DB_PATH)
    seed_database(repo)
    return repo


def main() -> None:
    """Configure et exécute l'interface claire inspirée de Filament / Agora."""
    st.set_page_config(
        page_title="RetoursPro - Gestion & Analyse des Retours",
        page_icon=":material/inventory_2:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_modern_css()
    repo = _get_repository()
    config = repo.get_config()

    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "dashboard"

    active_page: str = st.session_state["active_page"]

    with st.sidebar:
        render_sidebar_brand(
            "RetoursPro",
            "Gestion des retours",
            icon="fa-solid fa-rotate-left",
        )

        for group_label, items in NAV_GROUPS:
            render_sidebar_section(group_label)
            for page_key, page_label, material_icon in items:
                is_active = active_page == page_key
                if st.button(
                    page_label,
                    key=f"nav_{page_key}",
                    icon=material_icon,
                    type="primary" if is_active else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["active_page"] = page_key
                    st.rerun()

        render_sidebar_section("Politique de retour")
        new_window = st.number_input(
            "Délai maximal (jours)",
            min_value=1,
            max_value=365,
            value=config.return_window_days,
            step=1,
        )
        new_fee_pct = st.number_input(
            "Frais de restockage (%)",
            min_value=0.0,
            max_value=50.0,
            value=round(config.restocking_fee_rate * 100.0, 1),
            step=1.0,
        )
        if st.button(
            "Appliquer les paramètres",
            key="btn_save_config",
            icon=":material/save:",
            use_container_width=True,
        ):
            repo.update_return_window_days(int(new_window))
            repo.update_restocking_fee_rate(round(float(new_fee_pct) / 100.0, 4))
            st.success("Paramètres enregistrés.")
            st.rerun()

        render_sidebar_section("Jeu de données")
        confirm_reset = st.checkbox(
            "Je confirme l'effacement des données réelles",
            key="confirm_reset_seed",
        )
        if st.button(
            "Réinitialiser (80 / 25)",
            key="btn_reset_seed",
            icon=":material/refresh:",
            use_container_width=True,
            disabled=not confirm_reset,
        ):
            seed_database(repo, force=True)
            st.success("Jeu de données réinitialisé.")
            st.rerun()

    products = repo.list_products()
    sales = repo.list_sales()
    returns = repo.list_returns()

    section_label, page_label = PAGE_META.get(active_page, ("Pilotage", "Tableau de bord"))
    render_topbar(
        section=section_label,
        page_label=page_label,
        meta_items=[
            ("fa-solid fa-clock", f"Délai : {config.return_window_days} j"),
            ("fa-solid fa-percent", f"Restockage : {config.restocking_fee_rate * 100:.1f} %"),
            ("fa-solid fa-database", f"{len(sales)} ventes · {len(returns)} retours"),
        ],
    )

    if active_page == "dashboard":
        render_dashboard(products, sales, returns)
    elif active_page == "management":
        render_management_view(repo, config, sales, returns)
    elif active_page == "extraction":
        render_extraction_view(repo, sales)
    elif active_page == "formal":
        render_formal_view(sales, returns)
    elif active_page == "exports":
        render_exports_view(products, sales, returns)


if __name__ == "__main__":
    main()
