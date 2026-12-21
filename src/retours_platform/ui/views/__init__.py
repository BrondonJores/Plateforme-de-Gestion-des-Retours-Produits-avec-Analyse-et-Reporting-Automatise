"""Vues de l'application Streamlit."""

from retours_platform.ui.views.dashboard import render_dashboard
from retours_platform.ui.views.exports_view import render_exports_view
from retours_platform.ui.views.extraction_view import render_extraction_view
from retours_platform.ui.views.formal_view import render_formal_view
from retours_platform.ui.views.management import render_management_view

__all__ = [
    "render_dashboard",
    "render_exports_view",
    "render_extraction_view",
    "render_formal_view",
    "render_management_view",
]
