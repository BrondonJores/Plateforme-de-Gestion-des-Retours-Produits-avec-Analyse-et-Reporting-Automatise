"""Point d'entrée principal de l'application Streamlit."""

import streamlit as st

from retours_platform.config import DEFAULT_DB_PATH
from retours_platform.infrastructure import RetoursRepository, seed_database
from retours_platform.ui.theme import inject_modern_css
from retours_platform.ui.views.dashboard import render_dashboard


def _get_repository() -> RetoursRepository:
    repo = RetoursRepository(DEFAULT_DB_PATH)
    seed_database(repo)
    return repo


def main() -> None:
    """Configure et exécute l'interface moderne Streamlit."""
    st.set_page_config(
        page_title="RetoursAI — Gestion & Analyse des Retours",
        page_icon="📦",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_modern_css()
    repo = _get_repository()
    config = repo.get_config()

    with st.sidebar:
        st.markdown("## 📦 RetoursAI")
        st.caption("Plateforme Retours, Analyse & Reporting")
        page = st.radio(
            "Navigation",
            options=[
                "📊 Tableau de bord",
                "📦 Ventes & Retours",
                "📝 Extraction SAV",
                "🧮 Calcul Formel",
                "📤 Exportation & Rapports",
            ],
        )
        st.divider()
        st.markdown("### ⚙️ Politique de retour")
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
        if st.button("Appliquer les paramètres", use_container_width=True):
            repo.update_return_window_days(int(new_window))
            repo.update_restocking_fee_rate(round(float(new_fee_pct) / 100.0, 4))
            st.success("Paramètres enregistrés.")
            st.rerun()

        st.divider()
        if st.button("🔄 Réinitialiser (80 ventes / 25 retours)", use_container_width=True):
            seed_database(repo, force=True)
            st.success("Jeu de données réinitialisé.")
            st.rerun()

    products = repo.list_products()
    sales = repo.list_sales()
    returns = repo.list_returns()

    if page == "📊 Tableau de bord":
        render_dashboard(products, sales, returns)
    else:
        st.info(f"Vue '{page}' prête pour le Commit 10.")


if __name__ == "__main__":
    main()
