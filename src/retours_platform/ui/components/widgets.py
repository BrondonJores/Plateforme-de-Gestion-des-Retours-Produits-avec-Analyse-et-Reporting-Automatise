"""Widgets HTML/Streamlit stylés façon Filament (Laravel) avec icônes Font Awesome."""

import html

import streamlit as st

from retours_platform.ui.theme import STATUS_META


def render_sidebar_brand(
    app_name: str,
    tagline: str,
    icon: str = "fa-solid fa-boxes-stacked",
) -> None:
    """Affiche le bloc marque en haut de la barre latérale."""
    st.markdown(
        f"""
        <div class="sidebar-brand">
            <span class="sidebar-logo"><i class="{html.escape(icon)}" aria-hidden="true"></i></span>
            <div>
                <div class="sidebar-brand-title">{html.escape(app_name)}</div>
                <div class="sidebar-brand-sub">{html.escape(tagline)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_section(label: str) -> None:
    """Affiche un intitulé de groupe dans la barre latérale."""
    st.markdown(
        f'<div class="sidebar-section-label">{html.escape(label)}</div>',
        unsafe_allow_html=True,
    )


def render_topbar(
    section: str,
    page_label: str,
    meta_items: list[tuple[str, str]],
) -> None:
    """Affiche la barre supérieure avec fil d'Ariane et indicateurs de contexte."""
    pills_html = "".join(
        f'<span class="fi-meta-pill">'
        f'<i class="{html.escape(icon)}" aria-hidden="true"></i>'
        f"{html.escape(text)}</span>"
        for icon, text in meta_items
    )
    st.markdown(
        f"""
        <div class="fi-topbar">
            <div class="fi-breadcrumbs">
                <i class="fa-solid fa-house" style="font-size:0.75rem;" aria-hidden="true"></i>
                <span>{html.escape(section)}</span>
                <i class="fa-solid fa-chevron-right" style="font-size:0.62rem;"
                   aria-hidden="true"></i>
                <span class="current">{html.escape(page_label)}</span>
            </div>
            <div class="fi-meta-group">{pills_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(
    title: str,
    subtitle: str,
    icon: str = "fa-solid fa-chart-column",
) -> None:
    """Affiche l'en-tête sobre de page façon Filament."""
    st.markdown(
        f"""
        <div class="fi-page-header">
            <h1 class="fi-page-title">
                <i class="{html.escape(icon)}" aria-hidden="true"></i>
                <span>{html.escape(title)}</span>
            </h1>
            <p class="fi-page-subtitle">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_title(title: str, icon: str = "fa-solid fa-layer-group") -> None:
    """Affiche un titre de section avec icône Font Awesome."""
    st.markdown(
        f"""
        <div class="fi-section-title">
            <i class="{html.escape(icon)}" aria-hidden="true"></i>
            <span>{html.escape(title)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_card(
    label: str,
    value: str,
    subtitle: str = "",
    *,
    icon: str = "fa-solid fa-chart-line",
    icon_bg: str = "#EFF6FF",
    icon_fg: str = "#2563EB",
    scope_tag: str | None = None,
) -> None:
    """Affiche une carte statistique façon Filament StatsOverviewWidget."""
    scope_html = (
        f'<span class="scope-pill">{html.escape(scope_tag)}</span>' if scope_tag else ""
    )
    st.markdown(
        f"""
        <div class="kpi-card" style="--accent-bg:{icon_bg};--accent-fg:{icon_fg};">
            <div class="kpi-top">
                <div class="kpi-label">{html.escape(label)}{scope_html}</div>
                <span class="kpi-icon-box">
                    <i class="{html.escape(icon)}" aria-hidden="true"></i>
                </span>
            </div>
            <div class="kpi-value">{html.escape(value)}</div>
            <div class="kpi-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_badge(status_value: str) -> str:
    """Retourne le HTML d'un badge de statut avec icône Font Awesome."""
    meta = STATUS_META.get(
        status_value,
        {
            "bg": "#F8FAFC",
            "fg": "#475569",
            "border": "#E2E8F0",
            "icon": "fa-solid fa-circle",
        },
    )
    return (
        f'<span class="status-badge" '
        f'style="background:{meta["bg"]};color:{meta["fg"]};border:1px solid {meta["border"]};">'
        f'<i class="{meta["icon"]}" aria-hidden="true"></i>'
        f"{html.escape(status_value)}</span>"
    )
