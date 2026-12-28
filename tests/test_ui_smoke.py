"""Tests smoke de rendu de toutes les vues Streamlit et absence d'émojis."""

import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = str(PROJECT_ROOT / "src" / "retours_platform" / "ui" / "app.py")
UI_DIR = PROJECT_ROOT / "src" / "retours_platform" / "ui"

EMOJI_PATTERN = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def test_streamlit_all_pages_render_without_exceptions() -> None:
    """Vérifie que les 5 pages de la navigation latérale s'exécutent sans erreur."""
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()
    assert not at.exception

    for btn_key in [
        "nav_management",
        "nav_extraction",
        "nav_formal",
        "nav_exports",
        "nav_dashboard",
    ]:
        at.sidebar.button(key=btn_key).click().run()
        assert not at.exception, f"Exception sur la navigation {btn_key}: {at.exception}"


def test_ui_contains_no_emojis() -> None:
    """Garantit qu'aucun émoji Unicode ne subsiste dans le code UI."""
    offenders: list[str] = []
    for py_file in sorted(UI_DIR.rglob("*.py")):
        content = py_file.read_text(encoding="utf-8")
        for line_no, line in enumerate(content.splitlines(), start=1):
            hits = EMOJI_PATTERN.findall(line)
            if hits:
                offenders.append(f"{py_file.name}:{line_no} -> {hits}")
    assert not offenders, f"Émojis détectés dans l'UI : {offenders}"
