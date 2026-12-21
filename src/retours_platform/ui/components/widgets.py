"""Widgets HTML/Streamlit stylés pour cartes KPI, bannières et badges."""

import html

import streamlit as st

from retours_platform.ui.theme import STATUS_COLORS


def render_hero(title: str, subtitle: str) -> None:
    """Affiche une bannière d'en-tête moderne."""
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-title">{html.escape(title)}</div>
            <p class="hero-subtitle">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str = "",
    *,
    accent: str = "#4F46E5",
    scope_tag: str | None = None,
) -> None:
    """Affiche une carte KPI moderne avec badge optionnel de portée."""
    scope_html = (
        f' <span class="scope-pill">{html.escape(scope_tag)}</span>' if scope_tag else ""
    )
    st.markdown(
        f"""
        <div class="kpi-card" style="--accent: {accent};">
            <div class="kpi-label">{html.escape(label)}{scope_html}</div>
            <div class="kpi-value">{html.escape(value)}</div>
            <div class="kpi-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_badge(status_value: str) -> str:
    """Retourne le HTML d'un badge coloré pour un statut de retour."""
    bg, fg = STATUS_COLORS.get(status_value, ("#E2E8F0", "#334155"))
    return (
        f'<span class="status-badge" style="background:{bg};color:{fg};">'
        f"{html.escape(status_value)}</span>"
    )
