"""Génère les diagrammes haute résolution (PNG) pour la soutenance RetoursPro."""

from pathlib import Path

import matplotlib
import matplotlib.patches as patches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

# Palette Agora / Filament
BG = "#FFFFFF"
SOFT = "#F8FAFC"
CANVAS = "#F1F5F9"
TEXT = "#0F172A"
MUTED = "#64748B"
BORDER = "#CBD5E1"
BLUE = "#2563EB"
BLUE_SOFT = "#EFF6FF"
BLUE_BORDER = "#93C5FD"
SKY = "#0284C7"
SKY_SOFT = "#F0F9FF"
GREEN = "#059669"
GREEN_SOFT = "#ECFDF5"
AMBER = "#B45309"
AMBER_SOFT = "#FFFBEB"
RED = "#DC2626"
RED_SOFT = "#FEF2F2"

plt.rcParams["font.family"] = "DejaVu Sans"


def _box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str = "",
    *,
    fc: str = BG,
    ec: str = BORDER,
    lw: float = 1.4,
    title_color: str = TEXT,
    sub_color: str = MUTED,
    title_size: float = 10.5,
    sub_size: float = 8.0,
    radius: float = 0.02,
    header_fc: str | None = None,
) -> None:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.008,rounding_size={radius}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        zorder=2,
    )
    ax.add_patch(patch)
    if header_fc:
        hdr = FancyBboxPatch(
            (x, y + h - 0.06),
            w,
            0.06,
            boxstyle=f"round,pad=0.008,rounding_size={radius}",
            facecolor=header_fc,
            edgecolor=ec,
            linewidth=lw,
            zorder=3,
        )
        ax.add_patch(hdr)
        ax.text(
            x + w / 2,
            y + h - 0.03,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color="#FFFFFF",
            zorder=4,
        )
        if subtitle:
            ax.text(
                x + 0.015,
                y + (h - 0.065) / 2,
                subtitle,
                ha="left",
                va="center",
                fontsize=sub_size,
                color=sub_color,
                linespacing=1.45,
                zorder=4,
            )
    else:
        if subtitle:
            ax.text(
                x + w / 2,
                y + h * 0.64,
                title,
                ha="center",
                va="center",
                fontsize=title_size,
                fontweight="bold",
                color=title_color,
                zorder=4,
            )
            ax.text(
                x + w / 2,
                y + h * 0.31,
                subtitle,
                ha="center",
                va="center",
                fontsize=sub_size,
                color=sub_color,
                linespacing=1.3,
                zorder=4,
            )
        else:
            ax.text(
                x + w / 2,
                y + h / 2,
                title,
                ha="center",
                va="center",
                fontsize=title_size,
                fontweight="bold",
                color=title_color,
                zorder=4,
            )


def _arrow(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    *,
    color: str = BLUE,
    label: str = "",
    lx: float | None = None,
    ly: float | None = None,
    lw: float = 1.8,
    rad: float = 0.0,
) -> None:
    arr = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle="-|>,head_length=6,head_width=4",
        color=color,
        linewidth=lw,
        connectionstyle=f"arc3,rad={rad}",
        zorder=3,
    )
    ax.add_patch(arr)
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 + 0.03 if ly is None else ly
        ax.text(
            tx,
            ty,
            label,
            ha="center",
            va="center",
            fontsize=8.0,
            fontweight="bold",
            color=color,
            bbox={"boxstyle": "round,pad=0.2", "facecolor": BG, "edgecolor": "none", "alpha": 0.9},
            zorder=5,
        )


def _new_canvas(w: float = 12, h: float = 5.4) -> tuple[plt.Figure, plt.Axes]:
    fig, ax = plt.subplots(figsize=(w, h), dpi=240)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def build_context_diagram() -> None:
    fig, ax = _new_canvas(12, 4.4)
    ax.text(
        0.5,
        0.91,
        "Chaîne de valeur de la gestion des retours produits",
        ha="center",
        fontsize=13,
        fontweight="bold",
        color=TEXT,
    )

    steps = [
        ("1. Ventes Clients", "80 commandes tracées\n(lignes, dates, réf.)", BLUE_SOFT, BLUE),
        ("2. Réclamation SAV", "Texte libre, ticket\nou saisie directe", SKY_SOFT, SKY),
        ("3. Contrôle Métier", "Délai configurable &\nreliquat cumulatif", AMBER_SOFT, AMBER),
        ("4. Décision & Suivi", "Demandé / Accepté /\nRefusé / Remboursé", GREEN_SOFT, GREEN),
        ("5. Pilotage & Export", "KPI Unités/Cmd,\nSymPy, CSV/XLSX/PDF", BLUE_SOFT, BLUE),
    ]
    w = 0.165
    gap = 0.025
    start_x = 0.035
    y = 0.45
    h = 0.30
    for idx, (title, sub, fc, ec) in enumerate(steps):
        x = start_x + idx * (w + gap)
        _box(ax, x, y, w, h, title, sub, fc=fc, ec=ec, title_color=ec, sub_color=TEXT, lw=1.6)
        if idx < len(steps) - 1:
            _arrow(ax, x + w + 0.008, y + h / 2, x + w + gap - 0.008, y + h / 2, color=MUTED)

    # Bandeau des 4 thèmes
    ax.add_patch(
        FancyBboxPatch(
            (0.035, 0.08),
            0.93,
            0.22,
            boxstyle="round,pad=0.01,rounding_size=0.02",
            facecolor=SOFT,
            edgecolor=BORDER,
            linewidth=1.2,
        )
    )
    ax.text(
        0.5,
        0.245,
        "4 Thèmes couverts par la plateforme RetoursPro",
        ha="center",
        fontsize=10.5,
        fontweight="bold",
        color=TEXT,
    )
    themes = [
        ("Extraction de texte", "Regex & Unicode SAV"),
        ("Calcul formel", "SymPy & rendu LaTeX"),
        ("Tableaux de bord", "Streamlit & Plotly"),
        ("Exportation", "CSV, Excel, PDF"),
    ]
    tw = 0.21
    tgap = 0.02
    tx0 = 0.055
    for idx, (t, s) in enumerate(themes):
        _box(
            ax,
            tx0 + idx * (tw + tgap),
            0.105,
            tw,
            0.10,
            t,
            s,
            fc=BG,
            ec=BLUE_BORDER,
            title_size=9.5,
            sub_size=7.8,
            title_color=BLUE,
        )

    fig.tight_layout(pad=0.2)
    fig.savefig(ASSETS_DIR / "01_contexte_enjeux.png", dpi=240, facecolor=BG)
    plt.close(fig)


def build_workflow_diagram() -> None:
    fig, ax = _new_canvas(12, 5.2)
    ax.text(
        0.5,
        0.92,
        "Cycle de vie des retours (Machine à états) & Scénario de validation",
        ha="center",
        fontsize=13,
        fontweight="bold",
        color=TEXT,
    )

    # Etats
    _box(
        ax,
        0.05,
        0.53,
        0.19,
        0.22,
        "DEMANDÉ",
        "Statut initial\nContrôle délai & qté",
        fc=AMBER_SOFT,
        ec=AMBER,
        title_color=AMBER,
        lw=2.0,
    )
    _box(
        ax,
        0.39,
        0.64,
        0.20,
        0.20,
        "ACCEPTÉ",
        "Remboursement calculé\nFrais éventuels déduits",
        fc=SKY_SOFT,
        ec=SKY,
        title_color=SKY,
        lw=2.0,
    )
    _box(
        ax,
        0.39,
        0.38,
        0.20,
        0.20,
        "REFUSÉ",
        "Motif obligatoire\nNe consomme pas le quota",
        fc=RED_SOFT,
        ec=RED,
        title_color=RED,
        lw=2.0,
    )
    _box(
        ax,
        0.74,
        0.64,
        0.20,
        0.20,
        "REMBOURSÉ",
        "État final\nCoût décaissé tracé",
        fc=GREEN_SOFT,
        ec=GREEN,
        title_color=GREEN,
        lw=2.0,
    )

    _arrow(ax, 0.245, 0.67, 0.385, 0.74, color=SKY, label="Validation", ly=0.75)
    _arrow(ax, 0.245, 0.59, 0.385, 0.48, color=RED, label="Refus / Hors délai", ly=0.47)
    _arrow(ax, 0.595, 0.74, 0.735, 0.74, color=GREEN, label="Paiement")

    # Bandeau scénario de validation
    _box(
        ax,
        0.04,
        0.06,
        0.92,
        0.25,
        "SCÉNARIO DE VALIDATION VÉRIFIÉ PAR PYTEST",
        "",
        fc=SOFT,
        ec=BLUE,
        lw=1.6,
        header_fc=BLUE,
        title_size=10,
    )
    sc_steps = [
        ("Étape 1", "Ligne de 3 unités\nRetour partiel : 2 unités", GREEN),
        ("Étape 2", "Reliquat disponible = 1\nDemande de 2 -> BLOQUÉE", RED),
        ("Étape 3", "Retour de la dernière\nunité (1/3) -> ACCEPTÉ", SKY),
        ("Étape 4", "Demande à J+42 (> 30j)\n-> REFUSÉ avec motif", AMBER),
    ]
    sw = 0.21
    sgap = 0.018
    sx0 = 0.056
    for i, (st_t, st_s, col) in enumerate(sc_steps):
        _box(
            ax,
            sx0 + i * (sw + sgap),
            0.09,
            sw,
            0.14,
            st_t,
            st_s,
            fc=BG,
            ec=col,
            title_color=col,
            sub_color=TEXT,
            title_size=9.5,
            sub_size=8.0,
        )

    fig.tight_layout(pad=0.2)
    fig.savefig(ASSETS_DIR / "02_workflow_retours.png", dpi=240, facecolor=BG)
    plt.close(fig)


def build_architecture_diagram() -> None:
    fig, ax = _new_canvas(12, 5.4)
    ax.text(
        0.5,
        0.93,
        "Architecture logicielle modulaire en couches (src/retours_platform/)",
        ha="center",
        fontsize=13,
        fontweight="bold",
        color=TEXT,
    )

    # Couche 1 : Presentation
    _box(
        ax,
        0.06,
        0.72,
        0.88,
        0.14,
        "COUCHE PRÉSENTATION  ·  ui/  (Streamlit + Plotly + Font Awesome 6)",
        "Tableau de bord   |   Ventes & Retours   |   Extraction SAV   |   Calcul Formel   |   Exports",
        fc=BLUE_SOFT,
        ec=BLUE,
        title_color=BLUE,
        sub_color=TEXT,
        lw=1.8,
        title_size=10.5,
        sub_size=9.0,
    )

    # Couche 2 : Services metiers
    services = [
        ("extraction/", "text_parser.py\nRegex & Unicode\nTickets SAV"),
        ("formal/", "formulas.py\nSymPy symbolique\nRendu LaTeX"),
        ("analytics/", "metrics.py\nKPI Unités vs Cmd\nComparaison 2 périodes"),
        ("exports/", "exporters.py\nCSV UTF-8, Excel\n(.xlsx) & PDF"),
    ]
    sw = 0.205
    sgap = 0.02
    for idx, (t, s) in enumerate(services):
        _box(
            ax,
            0.06 + idx * (sw + sgap),
            0.47,
            sw,
            0.18,
            t,
            s,
            fc=SKY_SOFT,
            ec=SKY,
            title_color=SKY,
            sub_color=TEXT,
            title_size=10.0,
            sub_size=8.2,
            lw=1.5,
        )
        _arrow(ax, 0.16 + idx * (sw + sgap), 0.71, 0.16 + idx * (sw + sgap), 0.66, color=BLUE)

    # Couche 3 : Domaine
    _box(
        ax,
        0.06,
        0.25,
        0.88,
        0.15,
        "COUCHE DOMAINE  ·  domain/  (Pydantic v2 — Règles métier pures)",
        "models.py (Product, Sale, SaleLine, ReturnRequest)   |   "
        "state_machine.py (4 statuts)   |   validator.py (délai, cumul, partiel)",
        fc=AMBER_SOFT,
        ec=AMBER,
        title_color=AMBER,
        sub_color=TEXT,
        lw=1.8,
        title_size=10.2,
        sub_size=8.4,
    )
    for idx in range(4):
        _arrow(ax, 0.16 + idx * (sw + sgap), 0.46, 0.16 + idx * (sw + sgap), 0.41, color=SKY)

    # Couche 4 : Infrastructure & SQLite
    _box(
        ax,
        0.06,
        0.05,
        0.58,
        0.14,
        "COUCHE INFRASTRUCTURE  ·  infrastructure/",
        "database.py (PRAGMA FK)  |  repositories.py (CRUD)  |  seed.py (80 / 25)",
        fc=GREEN_SOFT,
        ec=GREEN,
        title_color=GREEN,
        sub_color=TEXT,
        lw=1.8,
        title_size=9.8,
        sub_size=8.2,
    )
    _box(
        ax,
        0.70,
        0.05,
        0.24,
        0.14,
        "SQLite (data/retours.db)",
        "Persistance locale\n5 tables relationnelles",
        fc=SOFT,
        ec=TEXT,
        title_color=TEXT,
        sub_color=MUTED,
        lw=1.8,
        title_size=9.8,
        sub_size=8.2,
    )
    _arrow(ax, 0.35, 0.24, 0.35, 0.20, color=GREEN)
    _arrow(ax, 0.648, 0.12, 0.692, 0.12, color=TEXT)

    fig.tight_layout(pad=0.2)
    fig.savefig(ASSETS_DIR / "03_architecture_technique.png", dpi=240, facecolor=BG)
    plt.close(fig)


def build_erd_diagram() -> None:
    fig, ax = _new_canvas(12, 5.4)
    ax.text(
        0.5,
        0.93,
        "Modèle relationnel SQLite (PRAGMA foreign_keys = ON)",
        ha="center",
        fontsize=13,
        fontweight="bold",
        color=TEXT,
    )

    # Tables
    _box(
        ax,
        0.04,
        0.60,
        0.21,
        0.24,
        "settings",
        "PK  key : TEXT\n      value : TEXT\n\n(return_window_days,\n restocking_fee_rate)",
        fc=BG,
        ec=MUTED,
        header_fc=MUTED,
        sub_color=TEXT,
        title_size=10,
        sub_size=8.0,
    )
    _box(
        ax,
        0.04,
        0.14,
        0.24,
        0.31,
        "products  (10)",
        "PK  id : TEXT\nUK  sku : TEXT\n      name : TEXT\n      category : TEXT\n      unit_price : REAL",
        fc=BG,
        ec=BLUE,
        header_fc=BLUE,
        sub_color=TEXT,
        title_size=10,
        sub_size=8.2,
    )
    _box(
        ax,
        0.37,
        0.58,
        0.26,
        0.27,
        "sales  (80)",
        "PK  id : TEXT\n      customer_name : TEXT\n      customer_email : TEXT\n      sale_date : TEXT",
        fc=BG,
        ec=SKY,
        header_fc=SKY,
        sub_color=TEXT,
        title_size=10,
        sub_size=8.2,
    )
    _box(
        ax,
        0.37,
        0.14,
        0.26,
        0.34,
        "sale_lines",
        "PK  id : TEXT\nFK  sale_id -> sales.id\nFK  product_id -> products.id\n      product_name : TEXT\n      quantity : INTEGER\n      unit_price : REAL",
        fc=BG,
        ec=AMBER,
        header_fc=AMBER,
        sub_color=TEXT,
        title_size=10,
        sub_size=8.0,
    )
    _box(
        ax,
        0.71,
        0.14,
        0.26,
        0.52,
        "returns  (25)",
        "PK  id : TEXT\nFK  sale_id -> sales.id\nFK  sale_line_id -> sale_lines.id\nFK  product_id -> products.id\n      quantity : INTEGER\n      request_date : TEXT\n      reason : TEXT\n      status : TEXT\n      rejection_reason : TEXT\n      refund_amount : REAL\n      restocking_fee : REAL\n      updated_at : TEXT",
        fc=BG,
        ec=GREEN,
        header_fc=GREEN,
        sub_color=TEXT,
        title_size=10,
        sub_size=7.6,
    )

    _arrow(ax, 0.50, 0.57, 0.50, 0.49, color=SKY, label="1 : N", lx=0.535, ly=0.53)
    _arrow(ax, 0.288, 0.29, 0.362, 0.29, color=BLUE, label="1 : N", ly=0.33)
    _arrow(ax, 0.638, 0.31, 0.702, 0.31, color=AMBER, label="1 : N", ly=0.35)
    _arrow(ax, 0.638, 0.71, 0.77, 0.668, color=SKY, label="1 : N", lx=0.71, ly=0.73, rad=-0.12)

    fig.tight_layout(pad=0.2)
    fig.savefig(ASSETS_DIR / "04_schema_donnees.png", dpi=240, facecolor=BG)
    plt.close(fig)


def build_timeline_diagram() -> None:
    fig, ax = plt.subplots(figsize=(12, 4.8), dpi=240)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)

    phases = [
        ("1. Socle & venv (C1)", 0, 1.0, BLUE),
        ("2. Domaine & Tests (C2-C3)", 1.0, 2.0, SKY),
        ("3. SQLite & Seed 80/25 (C4)", 3.0, 1.2, GREEN),
        ("4. SymPy & Extraction SAV (C5-C6)", 4.2, 2.0, AMBER),
        ("5. Analytics & Exports (C7-C8)", 6.2, 2.0, "#6366F1"),
        ("6. UI Streamlit initiale (C9-C10)", 8.2, 2.0, "#0EA5E9"),
        ("7. Docs README (C11)", 10.2, 1.0, MUTED),
        ("8. Refonte Filament/Agora (C12-C14)", 11.2, 2.8, BLUE),
    ]

    for i, (label, start, dur, color) in enumerate(phases):
        y = len(phases) - 1 - i
        ax.barh(y, dur, left=start, height=0.58, color=color, alpha=0.92, edgecolor="none")
        ax.text(
            start + dur / 2,
            y,
            f"{label}",
            ha="center",
            va="center",
            fontsize=8.2,
            fontweight="bold",
            color="#FFFFFF" if dur >= 1.8 else TEXT,
            visible=False,
        )
        ax.text(-0.25, y, label, ha="right", va="center", fontsize=9.2, color=TEXT, fontweight="bold")

    ax.set_xlim(0, 14.3)
    ax.set_ylim(-0.7, len(phases) - 0.1)
    ax.set_xticks([1, 3, 5, 7, 9, 11, 14])
    ax.set_xticklabels(["C1", "C3", "C5", "C7", "C9", "C11", "C14"], fontsize=9, color=MUTED)
    ax.set_yticks([])
    ax.set_xlabel("Progression par commits Git atomiques (14 commits vérifiés)", fontsize=9.5, color=MUTED)
    ax.set_title(
        "Déroulement du projet — 1 action = 1 commit",
        fontsize=13,
        fontweight="bold",
        color=TEXT,
        pad=14,
    )
    ax.grid(axis="x", color="#E2E8F0", linestyle="--", linewidth=0.9)
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(BORDER)

    fig.tight_layout()
    fig.savefig(ASSETS_DIR / "05_timeline_commits.png", dpi=240, facecolor=BG)
    plt.close(fig)


def build_perspectives_diagram() -> None:
    fig, ax = _new_canvas(12, 5.0)

    # Architecture actuelle
    ax.add_patch(
        FancyBboxPatch(
            (0.04, 0.56),
            0.92,
            0.34,
            boxstyle="round,pad=0.01,rounding_size=0.02",
            facecolor=SOFT,
            edgecolor=BORDER,
            linewidth=1.4,
        )
    )
    ax.text(
        0.5,
        0.85,
        "ARCHITECTURE ACTUELLE  (Prototype local opérationnel)",
        ha="center",
        fontsize=10.5,
        fontweight="bold",
        color=MUTED,
    )
    _box(ax, 0.08, 0.62, 0.24, 0.16, "Streamlit + Plotly", "Interface mono-poste", fc=BG, ec=BLUE, title_color=BLUE)
    _box(ax, 0.39, 0.62, 0.23, 0.16, "Moteur Python", "Regex · SymPy · FPDF2", fc=BG, ec=SKY, title_color=SKY)
    _box(ax, 0.69, 0.62, 0.23, 0.16, "SQLite Local", "data/retours.db (80/25)", fc=BG, ec=GREEN, title_color=GREEN)
    _arrow(ax, 0.328, 0.70, 0.382, 0.70, color=BLUE)
    _arrow(ax, 0.628, 0.70, 0.682, 0.70, color=SKY)

    # Fleche evolution
    _arrow(ax, 0.5, 0.54, 0.5, 0.44, color=BLUE, label="Évolution cible", lx=0.60, ly=0.49, lw=2.2)

    # Architecture cible
    ax.add_patch(
        FancyBboxPatch(
            (0.04, 0.07),
            0.92,
            0.35,
            boxstyle="round,pad=0.01,rounding_size=0.02",
            facecolor=BLUE_SOFT,
            edgecolor=BLUE,
            linewidth=1.6,
        )
    )
    ax.text(
        0.5,
        0.37,
        "ARCHITECTURE CIBLE  (Passage à l'échelle & IA)",
        ha="center",
        fontsize=10.5,
        fontweight="bold",
        color=BLUE,
    )
    _box(
        ax,
        0.07,
        0.13,
        0.20,
        0.18,
        "Frontend Web / Mobile",
        "Authentification & RBAC\nMulti-utilisateurs",
        fc=BG,
        ec=BLUE,
        title_color=BLUE,
        title_size=9.5,
        sub_size=7.8,
    )
    _box(
        ax,
        0.30,
        0.13,
        0.20,
        0.18,
        "API FastAPI",
        "Connecteurs ERP /\nE-commerce temps réel",
        fc=BG,
        ec=SKY,
        title_color=SKY,
        title_size=9.5,
        sub_size=7.8,
    )
    _box(
        ax,
        0.53,
        0.13,
        0.20,
        0.18,
        "NLP / LLM Local & ML",
        "Extraction intelligente\nPrédiction des retours",
        fc=BG,
        ec=AMBER,
        title_color=AMBER,
        title_size=9.5,
        sub_size=7.8,
    )
    _box(
        ax,
        0.76,
        0.13,
        0.17,
        0.18,
        "PostgreSQL",
        "Haute concurrence\nSauvegardes cloud",
        fc=BG,
        ec=GREEN,
        title_color=GREEN,
        title_size=9.5,
        sub_size=7.8,
    )
    _arrow(ax, 0.275, 0.22, 0.295, 0.22, color=BLUE)
    _arrow(ax, 0.505, 0.22, 0.525, 0.22, color=SKY)
    _arrow(ax, 0.735, 0.22, 0.755, 0.22, color=AMBER)

    fig.tight_layout(pad=0.2)
    fig.savefig(ASSETS_DIR / "06_perspectives_evolution.png", dpi=240, facecolor=BG)
    plt.close(fig)


def main() -> None:
    build_context_diagram()
    build_workflow_diagram()
    build_architecture_diagram()
    build_erd_diagram()
    build_timeline_diagram()
    build_perspectives_diagram()
    print(f"6 visuels générés dans {ASSETS_DIR}")


if __name__ == "__main__":
    main()
