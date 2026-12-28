"""Système de design clair inspiré de Filament (Laravel) et du projet Agora."""

import streamlit as st

FONT_AWESOME_CDN = (
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css"
)

STATUS_META: dict[str, dict[str, str]] = {
    "demandé": {
        "bg": "#FFFBEB",
        "fg": "#B45309",
        "border": "#FDE68A",
        "icon": "fa-solid fa-clock",
    },
    "accepté": {
        "bg": "#F0F9FF",
        "fg": "#0284C7",
        "border": "#BAE6FD",
        "icon": "fa-solid fa-circle-check",
    },
    "refusé": {
        "bg": "#FEF2F2",
        "fg": "#DC2626",
        "border": "#FECACA",
        "icon": "fa-solid fa-circle-xmark",
    },
    "remboursé": {
        "bg": "#ECFDF5",
        "fg": "#059669",
        "border": "#A7F3D0",
        "icon": "fa-solid fa-coins",
    },
}

CHART_PALETTE = ["#2563EB", "#0284C7", "#059669", "#B45309", "#DC2626", "#64748B"]


def inject_modern_css() -> None:
    """Charge Font Awesome 6 et injecte le thème CSS clair de type Filament/Agora."""
    st.markdown(
        f'<link rel="stylesheet" href="{FONT_AWESOME_CDN}" '
        'crossorigin="anonymous" referrerpolicy="no-referrer" />',
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <style>
        :root {
            --fond: #f1f5f9;
            --surface: #ffffff;
            --surface-douce: #f8fafc;
            --texte: #0f172a;
            --muted: #64748b;
            --bordure: #e2e8f0;
            --bordure-forte: #cbd5e1;
            --accent: #2563eb;
            --accent-survol: #1d4ed8;
            --accent-doux: #eff6ff;
            --accent-doux-texte: #1d4ed8;
            --succes: #059669;
            --succes-doux: #ecfdf5;
            --danger: #dc2626;
            --danger-doux: #fef2f2;
            --alerte: #b45309;
            --alerte-doux: #fffbeb;
            --info: #0284c7;
            --info-doux: #f0f9ff;
            --rayon: 12px;
            --rayon-petit: 8px;
            --ombre: 0 1px 2px rgba(2, 6, 23, 0.05), 0 1px 3px rgba(2, 6, 23, 0.08);
        }

        html, body, [class*="css"] {
            font-family: "Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
        }

        .stApp {
            background-color: var(--fond);
            color: var(--texte);
        }

        .block-container {
            padding-top: 1.15rem;
            padding-bottom: 2.5rem;
            max-width: 1280px;
        }

        /* Barre latérale claire façon Filament / Agora */
        [data-testid="stSidebar"] {
            background-color: var(--surface);
            border-right: 1px solid var(--bordure);
        }

        [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
            padding-top: 1rem;
        }

        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 0.7rem;
            padding: 0.2rem 0.25rem 0.9rem;
            margin-bottom: 0.75rem;
            border-bottom: 1px solid var(--bordure);
        }

        .sidebar-logo {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 2.25rem;
            height: 2.25rem;
            border-radius: 9px;
            background: var(--accent);
            color: #ffffff;
            font-size: 1rem;
            box-shadow: var(--ombre);
            flex-shrink: 0;
        }

        .sidebar-brand-title {
            font-size: 0.96rem;
            font-weight: 700;
            color: var(--texte);
            line-height: 1.15;
            letter-spacing: -0.01em;
        }

        .sidebar-brand-sub {
            font-size: 0.68rem;
            font-weight: 600;
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        .sidebar-section-label {
            margin: 0.95rem 0 0.35rem;
            padding: 0 0.35rem;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--muted);
        }

        [data-testid="stSidebar"] .stButton > button {
            width: 100%;
            justify-content: flex-start;
            text-align: left;
            border-radius: var(--rayon-petit);
            font-size: 0.875rem;
            font-weight: 500;
            padding: 0.5rem 0.7rem;
            border: 1px solid transparent;
            box-shadow: none;
            transition: background 140ms ease, color 140ms ease;
        }

        [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background-color: transparent;
            color: #475569;
        }

        [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
            background-color: var(--surface-douce);
            color: var(--texte);
            border-color: var(--bordure);
        }

        [data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background-color: var(--accent-doux);
            color: var(--accent-doux-texte);
            border-color: #bfdbfe;
            font-weight: 600;
        }

        [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
            background-color: #dbeafe;
            color: #1e40af;
        }

        /* Barre supérieure & Fil d'Ariane */
        .fi-topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.75rem;
            background: var(--surface);
            border: 1px solid var(--bordure);
            border-radius: var(--rayon);
            padding: 0.65rem 1.1rem;
            margin-bottom: 1.15rem;
            box-shadow: var(--ombre);
        }

        .fi-breadcrumbs {
            display: flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.84rem;
            color: var(--muted);
            font-weight: 500;
        }

        .fi-breadcrumbs .current {
            color: var(--texte);
            font-weight: 600;
        }

        .fi-meta-group {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.45rem;
        }

        .fi-meta-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.22rem 0.6rem;
            border-radius: 6px;
            font-size: 0.75rem;
            font-weight: 600;
            background: var(--surface-douce);
            border: 1px solid var(--bordure);
            color: #334155;
        }

        .fi-meta-pill i {
            color: var(--accent);
            font-size: 0.72rem;
        }

        /* En-tête de page Filament */
        .fi-page-header {
            margin-bottom: 1.2rem;
        }

        .fi-page-title {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            font-size: 1.55rem;
            font-weight: 700;
            color: var(--texte);
            letter-spacing: -0.02em;
            margin: 0;
            line-height: 1.25;
        }

        .fi-page-title i {
            color: var(--accent);
            font-size: 1.25rem;
        }

        .fi-page-subtitle {
            margin: 0.3rem 0 0;
            font-size: 0.9rem;
            color: var(--muted);
        }

        /* Cartes statistiques StatsOverview */
        .kpi-card {
            background: var(--surface);
            border: 1px solid var(--bordure);
            border-radius: var(--rayon);
            padding: 1.05rem 1.15rem;
            box-shadow: var(--ombre);
            margin-bottom: 0.75rem;
            transition: border-color 140ms ease, box-shadow 140ms ease;
        }

        .kpi-card:hover {
            border-color: var(--bordure-forte);
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
        }

        .kpi-top {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 0.5rem;
            margin-bottom: 0.5rem;
        }

        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            color: var(--muted);
            letter-spacing: 0.02em;
        }

        .kpi-icon-box {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 2rem;
            height: 2rem;
            border-radius: 8px;
            background: var(--accent-bg, #eff6ff);
            color: var(--accent-fg, #2563eb);
            font-size: 0.9rem;
            flex-shrink: 0;
        }

        .kpi-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: var(--texte);
            line-height: 1.2;
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.02em;
        }

        .kpi-sub {
            font-size: 0.78rem;
            color: var(--muted);
            margin-top: 0.35rem;
        }

        /* Badges de portée & statuts */
        .scope-pill {
            display: inline-block;
            margin-left: 0.35rem;
            background: var(--accent-doux);
            color: var(--accent-doux-texte);
            border: 1px solid #bfdbfe;
            padding: 0.08rem 0.45rem;
            border-radius: 6px;
            font-size: 0.68rem;
            font-weight: 600;
            vertical-align: middle;
        }

        .status-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.22rem 0.6rem;
            border-radius: 6px;
            font-size: 0.76rem;
            font-weight: 600;
            white-space: nowrap;
        }

        /* En-tête de section Filament */
        .fi-section-title {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.98rem;
            font-weight: 600;
            color: var(--texte);
            margin: 0.25rem 0 0.65rem;
        }

        .fi-section-title i {
            color: var(--accent);
            font-size: 0.92rem;
        }

        /* Panneaux natifs Streamlit bordés façon carte Filament */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: var(--surface);
            border: 1px solid var(--bordure);
            border-radius: var(--rayon);
            box-shadow: var(--ombre);
        }

        /* Table HTML stylée façon Filament Table */
        .fi-table-wrap {
            background: var(--surface);
            border: 1px solid var(--bordure);
            border-radius: var(--rayon);
            box-shadow: var(--ombre);
            overflow-x: auto;
            margin-bottom: 1rem;
        }

        table.fi-table {
            width: 100%;
            border-collapse: separate;
            border-spacing: 0;
            font-size: 0.84rem;
        }

        table.fi-table th {
            background: var(--surface-douce);
            color: var(--muted);
            font-size: 0.71rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            text-align: left;
            padding: 0.65rem 0.85rem;
            border-bottom: 1px solid var(--bordure);
            white-space: nowrap;
        }

        table.fi-table td {
            padding: 0.62rem 0.85rem;
            border-bottom: 1px solid var(--bordure);
            color: var(--texte);
            vertical-align: middle;
        }

        table.fi-table tbody tr:last-child td {
            border-bottom: none;
        }

        table.fi-table tbody tr:hover td {
            background: var(--surface-douce);
        }

        table.fi-table td.num,
        table.fi-table th.num {
            text-align: right;
            font-variant-numeric: tabular-nums;
        }

        /* Boutons principaux dans le contenu */
        .main .stButton > button[kind="primary"] {
            background-color: var(--accent);
            border-color: var(--accent);
            border-radius: var(--rayon-petit);
            font-weight: 600;
        }

        .main .stButton > button[kind="primary"]:hover {
            background-color: var(--accent-survol);
            border-color: var(--accent-survol);
        }

        /* Onglets épurés façon Filament Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.35rem;
            border-bottom: 1px solid var(--bordure);
        }

        .stTabs [data-baseweb="tab"] {
            border-radius: 8px 8px 0 0;
            font-weight: 500;
            font-size: 0.88rem;
            padding: 0.5rem 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
