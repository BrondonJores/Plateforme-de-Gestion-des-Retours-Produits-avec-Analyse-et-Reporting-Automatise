"""Feuille de style CSS moderne et palette de couleurs de l'interface."""

import streamlit as st

STATUS_COLORS: dict[str, tuple[str, str]] = {
    "demandé": ("#FEF3C7", "#92400E"),
    "accepté": ("#DBEAFE", "#1E40AF"),
    "refusé": ("#FEE2E2", "#991B1B"),
    "remboursé": ("#D1FAE5", "#065F46"),
}

CHART_PALETTE = ["#4F46E5", "#0EA5E9", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"]


def inject_modern_css() -> None:
    """Injecte le thème CSS personnalisé dans la page Streamlit."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1400px;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
            color: #F8FAFC;
        }
        [data-testid="stSidebar"] * {
            color: #E2E8F0;
        }
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] select,
        [data-testid="stSidebar"] .stNumberInput input {
            color: #0F172A !important;
            background-color: #F8FAFC !important;
        }
        [data-testid="stSidebar"] button {
            background-color: #4F46E5 !important;
            color: #FFFFFF !important;
            border: none !important;
        }
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 1rem 1.15rem;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
            border-left: 4px solid var(--accent, #4F46E5);
            margin-bottom: 0.75rem;
        }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 0.3rem;
        }
        .kpi-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.2;
        }
        .kpi-sub {
            font-size: 0.8rem;
            color: #475569;
            margin-top: 0.35rem;
        }
        .status-badge {
            display: inline-block;
            padding: 0.22rem 0.65rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
        }
        .hero-banner {
            background: linear-gradient(135deg, #312E81 0%, #4F46E5 55%, #0EA5E9 100%);
            border-radius: 16px;
            padding: 1.35rem 1.75rem;
            color: #FFFFFF;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 24px rgba(79, 70, 229, 0.18);
        }
        .hero-title {
            font-size: 1.55rem;
            font-weight: 700;
            margin: 0;
        }
        .hero-subtitle {
            font-size: 0.92rem;
            opacity: 0.92;
            margin-top: 0.35rem;
            margin-bottom: 0;
        }
        .scope-pill {
            display: inline-block;
            background: #EEF2FF;
            color: #3730A3;
            border: 1px solid #C7D2FE;
            padding: 0.15rem 0.55rem;
            border-radius: 6px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
