"""Tests smoke de rendu de toutes les vues Streamlit via AppTest."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(
    Path(__file__).resolve().parents[1] / "src" / "retours_platform" / "ui" / "app.py"
)


def test_streamlit_all_pages_render_without_exceptions() -> None:
    """Vérifie que les 5 pages Streamlit s'exécutent sans erreur."""
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()
    assert not at.exception

    for page_name in [
        "📦 Ventes & Retours",
        "📝 Extraction SAV",
        "🧮 Calcul Formel",
        "📤 Exportation & Rapports",
        "📊 Tableau de bord",
    ]:
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception, f"Exception sur la page {page_name}: {at.exception}"
