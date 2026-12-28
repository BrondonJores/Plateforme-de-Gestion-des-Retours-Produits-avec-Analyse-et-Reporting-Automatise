"""Construit la présentation PowerPoint RetoursPro (16:9) avec visuels et notes."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT_PATH = ROOT / "soutenance_retours_pro.pptx"

# Palette Agora / Filament
C_CANVAS = RGBColor(0xF8, 0xFA, 0xFC)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_TEXT = RGBColor(0x0F, 0x17, 0x2A)
C_MUTED = RGBColor(0x64, 0x74, 0x8B)
C_BORDER = RGBColor(0xE2, 0xE8, 0xF0)
C_BLUE = RGBColor(0x25, 0x63, 0xEB)
C_BLUE_SOFT = RGBColor(0xEF, 0xF6, 0xFF)
C_SKY = RGBColor(0x02, 0x84, 0xC7)
C_GREEN = RGBColor(0x05, 0x96, 0x69)
C_GREEN_SOFT = RGBColor(0xEC, 0xFD, 0xF5)
C_AMBER = RGBColor(0xB4, 0x53, 0x09)
C_AMBER_SOFT = RGBColor(0xFF, 0xFB, 0xEB)
C_RED = RGBColor(0xDC, 0x26, 0x26)
C_RED_SOFT = RGBColor(0xFE, 0xF2, 0xF2)

FONT_NAME = "Calibri"


def _set_bg(slide, color: RGBColor = C_CANVAS) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    *,
    fill: RGBColor = C_WHITE,
    line: RGBColor | None = C_BORDER,
    line_pt: float = 1.0,
    rounded: bool = True,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    if rounded and shape.adjustments:
        shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is not None:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_pt)
    else:
        shape.line.fill.background()
    return shape


def _add_text(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    *,
    size: int = 13,
    color: RGBColor = C_TEXT,
    bold: bool = False,
    italic: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.2,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = FONT_NAME
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return tb


def _add_header(slide, section: str, title: str, page_num: int, total: int = 17) -> None:
    _set_bg(slide, C_CANVAS)
    # Barre bleue fine en haut
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_BLUE
    bar.line.fill.background()

    _add_text(slide, 0.55, 0.28, 9.0, 0.3, section.upper(), size=10, color=C_BLUE, bold=True)
    _add_text(slide, 0.55, 0.54, 11.8, 0.55, title, size=26, color=C_TEXT, bold=True)

    # Ligne de séparation
    sep = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.16), Inches(12.23), Inches(0.015)
    )
    sep.fill.solid()
    sep.fill.fore_color.rgb = C_BORDER
    sep.line.fill.background()

    # Pied de page discret
    _add_text(
        slide,
        0.55,
        7.05,
        8.5,
        0.3,
        "RetoursPro  |  Plateforme de Gestion des Retours Produits  |  Digital Skills Python",
        size=9,
        color=C_MUTED,
    )
    _add_text(
        slide,
        11.8,
        7.05,
        1.0,
        0.3,
        f"{page_num} / {total}",
        size=9,
        color=C_MUTED,
        bold=True,
        align=PP_ALIGN.RIGHT,
    )


def _add_notes(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    body: str,
    *,
    accent: RGBColor = C_BLUE,
    soft: RGBColor = C_BLUE_SOFT,
) -> None:
    _add_rect(slide, left, top, width, height, fill=C_WHITE, line=C_BORDER, line_pt=1.0)
    # Bandeau gauche accentué
    strip = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(left), Inches(top + 0.12), Inches(0.08), Inches(height - 0.24)
    )
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    _add_rect(
        slide,
        left + 0.25,
        top + 0.22,
        width - 0.45,
        0.40,
        fill=soft,
        line=None,
        rounded=True,
    )
    _add_text(
        slide,
        left + 0.35,
        top + 0.25,
        width - 0.65,
        0.34,
        title,
        size=13,
        color=accent,
        bold=True,
        valign=MSO_ANCHOR.MIDDLE,
    )
    _add_text(
        slide,
        left + 0.25,
        top + 0.72,
        width - 0.45,
        height - 0.88,
        body,
        size=12,
        color=C_TEXT,
        line_spacing=1.32,
    )


def _add_screenshot_placeholder(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    hint: str,
) -> None:
    box = _add_rect(slide, left, top, width, height, fill=C_BLUE_SOFT, line=C_BLUE, line_pt=1.5)
    box.line.dash_style = 2  # dashed
    _add_text(
        slide,
        left + 0.25,
        top + height / 2 - 0.5,
        width - 0.5,
        0.45,
        title,
        size=16,
        color=C_BLUE,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    _add_text(
        slide,
        left + 0.25,
        top + height / 2,
        width - 0.5,
        0.6,
        hint,
        size=11.5,
        color=C_MUTED,
        align=PP_ALIGN.CENTER,
    )


def build_deck() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total_slides = 17

    # 1. Slide Titre
    s = prs.slides.add_slide(blank)
    _set_bg(s, RGBColor(0x0F, 0x17, 0x2A))
    accent_bar = s.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5)
    )
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = C_BLUE
    accent_bar.line.fill.background()

    _add_rect(s, 0.9, 1.35, 3.6, 0.42, fill=C_BLUE, line=None)
    _add_text(
        s,
        1.0,
        1.39,
        3.4,
        0.34,
        "PROJET N°20  ·  DIGITAL SKILLS PYTHON",
        size=11,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    _add_text(
        s,
        0.9,
        2.05,
        11.2,
        1.75,
        "Plateforme de Gestion des Retours Produits\navec Analyse et Reporting Automatisé",
        size=38,
        color=C_WHITE,
        bold=True,
        line_spacing=1.18,
    )
    _add_text(
        s,
        0.9,
        3.95,
        10.5,
        0.7,
        "RetoursPro — Extraction de texte, Calcul formel SymPy, "
        "Tableaux de bord interactifs et Exportation automatisée",
        size=17,
        color=RGBColor(0x94, 0xA3, 0xB8),
    )
    _add_rect(s, 0.9, 5.15, 11.4, 1.45, fill=RGBColor(0x1E, 0x29, 0x3B), line=None)
    _add_text(
        s,
        1.25,
        5.38,
        5.2,
        1.0,
        "RÉALISÉ PAR\nBrondon Jores HOUAKEU KAMGUIA\n& Binôme",
        size=14,
        color=C_WHITE,
        line_spacing=1.35,
    )
    _add_text(
        s,
        7.0,
        5.38,
        5.0,
        1.0,
        "STACK PRINCIPALE\nPython 3.12 · Pydantic · SQLite\nSymPy · Streamlit · Plotly · FPDF2",
        size=14,
        color=RGBColor(0xCB, 0xD5, 0xE1),
        line_spacing=1.35,
    )
    _add_notes(
        s,
        "Brondon : Bonjour à toutes et à tous. Avec mon binôme, nous présentons RetoursPro, "
        "notre Plateforme de Gestion des Retours Produits avec Analyse et Reporting Automatisé.\n"
        "Binôme : C'est une application développée en Python qui combine extraction de texte, "
        "calcul formel SymPy, tableaux de bord interactifs et exportation automatisée.",
    )

    # 2. Contexte & Enjeu
    s = prs.slides.add_slide(blank)
    _add_header(s, "Contexte & Enjeu", "Contexte métier de la gestion des retours produits", 2, total_slides)
    s.shapes.add_picture(str(ASSETS / "01_contexte_enjeux.png"), Inches(0.55), Inches(1.42), width=Inches(12.23))
    _add_text(
        s,
        0.65,
        6.08,
        12.0,
        0.8,
        "Enjeu clé : relier de façon fiable chaque commande client à ses éventuels retours, "
        "maîtriser les coûts de remboursement et réduire le taux de retour grâce à l'analyse des motifs.",
        size=14,
        color=C_TEXT,
        italic=True,
        align=PP_ALIGN.CENTER,
    )
    _add_notes(
        s,
        "Brondon : Dans le e-commerce et le retail, la gestion des retours représente un enjeu "
        "financier et logistique majeur. Il faut relier chaque vente à ses retours, analyser les "
        "motifs et maîtriser les coûts.",
    )

    # 3. Diagnostic de l'existant
    s = prs.slides.add_slide(blank)
    _add_header(s, "État des lieux", "Diagnostic de l'existant", 3, total_slides)
    _add_card(
        s,
        0.55,
        1.75,
        3.85,
        4.4,
        "Traitement manuel dispersé",
        "Les demandes de retour arrivent par emails ou messages libres sans structure commune.\n\n"
        "Ressaisie manuelle lente, sujette aux erreurs de référence commande ou produit et difficile "
        "à consolider pour le reporting.",
        accent=C_RED,
        soft=C_RED_SOFT,
    )
    _add_card(
        s,
        4.74,
        1.75,
        3.85,
        4.4,
        "Contrôle d'intégrité absent",
        "Risque de valider plusieurs retours partiels dépassant la quantité réellement vendue.\n\n"
        "Absence de vérification systématique des dates (retours antérieurs à l'achat ou hors délai "
        "légal/commercial).",
        accent=C_AMBER,
        soft=C_AMBER_SOFT,
    )
    _add_card(
        s,
        8.93,
        1.75,
        3.85,
        4.4,
        "Pilotage analytique limité",
        "Confusion fréquente entre taux de retour sur les unités et taux sur les commandes.\n\n"
        "Difficulté à comparer objectivement deux périodes de même durée et à chiffrer le coût "
        "global (remboursements + logistique).",
        accent=C_BLUE,
        soft=C_BLUE_SOFT,
    )
    _add_notes(
        s,
        "Binôme : Le diagnostic met en évidence trois freins majeurs : traitement manuel des "
        "réclamations, absence de contrôle d'intégrité sur quantités/délais et manque de visibilité "
        "analytique entre taux unités et taux commandes.",
    )

    # 4. Problématique
    s = prs.slides.add_slide(blank)
    _add_header(s, "Problématique", "Question centrale du projet", 4, total_slides)
    _add_rect(s, 1.1, 2.25, 11.1, 3.1, fill=C_BLUE_SOFT, line=C_BLUE, line_pt=2.0)
    _add_text(
        s,
        1.6,
        2.7,
        10.1,
        2.2,
        "« Comment concevoir une plateforme Python capable d'automatiser le suivi des retours "
        "produits, d'extraire des informations depuis des réclamations textuelles et de produire "
        "des indicateurs fiables et traçables, tout en garantissant l'intégrité des délais, "
        "des quantités et des états ? »",
        size=22,
        color=C_TEXT,
        bold=True,
        italic=True,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
        line_spacing=1.35,
    )
    _add_notes(
        s,
        "Brondon : D'où notre problématique centrale reliant automatisation, extraction de texte, "
        "fiabilité des indicateurs et intégrité stricte des règles métier.",
    )

    # 5. Objectifs & Règles de Gestion Métier
    s = prs.slides.add_slide(blank)
    _add_header(s, "Objectifs", "Les 4 exigences du cahier des charges", 5, total_slides)
    _add_card(
        s,
        0.55,
        1.55,
        5.9,
        2.35,
        "Exigence 1 · Jeu de données & Intégrité",
        "Gérer 80 ventes et 25 retours liés à leurs lignes de commande.\n"
        "Contrôler strictement les dates, les références produits/commandes et les quantités achetées.",
        accent=C_BLUE,
        soft=C_BLUE_SOFT,
    )
    _add_card(
        s,
        6.88,
        1.55,
        5.9,
        2.35,
        "Exigence 2 · Retours partiels & Délai",
        "Autoriser un retour partiel dans un délai configurable (30 j par défaut).\n"
        "Empêcher que plusieurs retours cumulés dépassent la quantité vendue.",
        accent=C_SKY,
        soft=RGBColor(0xF0, 0xF9, 0xFF),
    )
    _add_card(
        s,
        0.55,
        4.2,
        5.9,
        2.35,
        "Exigence 3 · Remboursements & Taux",
        "Calculer remboursements et taux de retour par produit et par motif.\n"
        "Préciser explicitement si le taux porte sur les UNITÉS ou sur les COMMANDES.",
        accent=C_AMBER,
        soft=C_AMBER_SOFT,
    )
    _add_card(
        s,
        6.88,
        4.2,
        5.9,
        2.35,
        "Exigence 4 · États, Coûts & Périodes",
        "Suivre les états : demandé, accepté, refusé et remboursé.\n"
        "Exporter les coûts (CSV, Excel, PDF) et comparer deux périodes de même durée.",
        accent=C_GREEN,
        soft=C_GREEN_SOFT,
    )
    _add_notes(
        s,
        "Binôme : Voici les quatre exigences métier que notre architecture couvre à 100%, "
        "vérifiées automatiquement par la suite de tests.",
    )

    # 6. Modélisation des processus & Scénario de validation
    s = prs.slides.add_slide(blank)
    _add_header(
        s,
        "Modélisation",
        "Machine à états des retours et scénario de validation",
        6,
        total_slides,
    )
    s.shapes.add_picture(str(ASSETS / "02_workflow_retours.png"), Inches(0.55), Inches(1.42), width=Inches(12.23))
    _add_notes(
        s,
        "Brondon : Chaque retour suit un cycle de vie contrôlé. Un retour refusé exige un motif "
        "et ne consomme pas le quota retournable. En bas, le scénario de validation : 2 unités "
        "sur 3 retournées laissent 1 unité maximale, et J+42 est refusé avec motif.",
    )

    # 7. Architecture Technique Globale
    s = prs.slides.add_slide(blank)
    _add_header(s, "Architecture", "Architecture logicielle modulaire en couches", 7, total_slides)
    s.shapes.add_picture(
        str(ASSETS / "03_architecture_technique.png"), Inches(0.55), Inches(1.38), width=Inches(12.23)
    )
    _add_notes(
        s,
        "Binôme : Architecture propre en couches : ui (Streamlit/Plotly), modules métiers "
        "(extraction, formal, analytics, exports), domaine pur (Pydantic) et infrastructure SQLite.",
    )

    # 8. Architecture des données
    s = prs.slides.add_slide(blank)
    _add_header(s, "Données", "Modèle relationnel SQLite (5 tables)", 8, total_slides)
    s.shapes.add_picture(str(ASSETS / "04_schema_donnees.png"), Inches(0.55), Inches(1.38), width=Inches(12.23))
    _add_notes(
        s,
        "Brondon : Cinq tables relationnelles avec clés étrangères activées (PRAGMA foreign_keys = ON). "
        "Seeding déterministe au premier démarrage : 10 produits, 80 ventes et 25 retours cohérents.",
    )

    # 9. Technologies utilisées
    s = prs.slides.add_slide(blank)
    _add_header(s, "Stack technique", "Technologies et bibliothèques Python utilisées", 9, total_slides)
    _add_card(
        s,
        0.55,
        1.65,
        3.85,
        4.7,
        "Backend & Calculs",
        "Python 3.12\n\n"
        "• Pydantic v2 : validation typée stricte\n"
        "• SQLite (sqlite3) : persistance locale ACID\n"
        "• SymPy : calcul formel & rendu LaTeX\n"
        "• Regex & Unicode : extraction SAV\n"
        "• Pandas : agrégations & séries temporelles",
        accent=C_BLUE,
        soft=C_BLUE_SOFT,
    )
    _add_card(
        s,
        4.74,
        1.65,
        3.85,
        4.7,
        "Interface & Visualisation",
        "Expérience utilisateur moderne\n\n"
        "• Streamlit : application web multi-vues\n"
        "• Plotly : graphiques interactifs\n"
        "• Font Awesome 6 : icônes vectorielles\n"
        "• Design clair inspiré de Filament / Agora\n"
        "• Zéro émoji Unicode (test automatisé)",
        accent=C_SKY,
        soft=RGBColor(0xF0, 0xF9, 0xFF),
    )
    _add_card(
        s,
        8.93,
        1.65,
        3.85,
        4.7,
        "Exports & Qualité",
        "Industrialisation & livrables\n\n"
        "• OpenPyXL : Excel multi-onglets (.xlsx)\n"
        "• FPDF2 : rapports PDF automatisés\n"
        "• CSV UTF-8-SIG : compatibilité Excel\n"
        "• Pytest : 24 tests automatisés\n"
        "• Ruff : lint & formatage Python 3.12",
        accent=C_GREEN,
        soft=C_GREEN_SOFT,
    )
    _add_notes(
        s,
        "Binôme : Présentation synthétique des trois piliers techniques : backend et calcul formel, "
        "interface moderne style Filament avec Font Awesome, et exports/qualité.",
    )

    # 10. Sécurité, Intégrité & QA
    s = prs.slides.add_slide(blank)
    _add_header(s, "Qualité & Fiabilité", "Sécurité applicative et assurance qualité (QA)", 10, total_slides)
    _add_card(
        s,
        0.55,
        1.65,
        3.85,
        4.45,
        "Validation & Intégrité",
        "Requêtes SQL paramétrées empêchant toute injection SQL.\n\n"
        "Contrôles Pydantic v2 + PRAGMA foreign_keys = ON garantissant la cohérence des ventes, "
        "lignes et retours.",
        accent=C_BLUE,
        soft=C_BLUE_SOFT,
    )
    _add_card(
        s,
        4.74,
        1.65,
        3.85,
        4.45,
        "Règles métier bloquantes",
        "Quantité demandée > reliquat retournable -> exception QuantityExceededError.\n\n"
        "Transition interdite -> InvalidTransitionError.\n\n"
        "Comparaison de durées inégales -> PeriodDateError.",
        accent=C_AMBER,
        soft=C_AMBER_SOFT,
    )
    _add_card(
        s,
        8.93,
        1.65,
        3.85,
        4.45,
        "Couverture Pytest & Ruff",
        "24 tests automatisés passants :\n"
        "• Domaine & scénario 2/3 -> 1 max\n"
        "• Machine à états & persistence SQLite\n"
        "• Calcul formel SymPy & extraction SAV\n"
        "• Exports CSV/XLSX/PDF\n"
        "• AppTest UI & test zéro-émoji",
        accent=C_GREEN,
        soft=C_GREEN_SOFT,
    )
    _add_notes(
        s,
        "Brondon : Tous les blocages métier et le rendu des 5 vues sont vérifiés automatiquement "
        "par pytest (24 tests passants) et ruff.",
    )

    # 11. Déroulement du projet (Timeline / Commits)
    s = prs.slides.add_slide(blank)
    _add_header(s, "Gestion de projet", "Déroulement incrémental — 14 commits atomiques", 11, total_slides)
    s.shapes.add_picture(str(ASSETS / "05_timeline_commits.png"), Inches(0.55), Inches(1.52), width=Inches(12.23))
    _add_notes(
        s,
        "Binôme : Chaque fonctionnalité a donné lieu à un commit Git atomique et vérifié, "
        "depuis la création du venv jusqu'à la refonte graphique Filament/Agora.",
    )

    # 12. Démonstration UI — Dashboard (Placeholder capture)
    s = prs.slides.add_slide(blank)
    _add_header(s, "Démonstration", "Interface — Tableau de bord & Comparaison de périodes", 12, total_slides)
    _add_screenshot_placeholder(
        s,
        0.75,
        1.55,
        11.83,
        4.95,
        "CAPTURE À INSÉRER : Tableau de bord RetoursPro",
        "Glissez ici la capture d'écran de la vue 'Tableau de bord' "
        "(KPI Unités vs Commandes, statuts, tendances Plotly et comparateur de périodes).",
    )
    _add_notes(
        s,
        "Brondon : [DÉMO VIDÉO] Montrer les KPI Unités vs Commandes, la répartition des 4 statuts, "
        "les tendances hebdo/mensuelles, motifs, produits et le comparateur de 2 périodes égales.",
    )

    # 13. Démonstration UI — Ventes & Retours + Extraction/Formel/Exports (Placeholder captures)
    s = prs.slides.add_slide(blank)
    _add_header(s, "Démonstration", "Interfaces — Retours, Extraction SAV, SymPy & Exports", 13, total_slides)
    _add_screenshot_placeholder(
        s,
        0.55,
        1.55,
        5.9,
        2.45,
        "CAPTURE : Ventes & Retours",
        "Enregistrement retour partiel + table HTML Filament",
    )
    _add_screenshot_placeholder(
        s,
        6.88,
        1.55,
        5.9,
        2.45,
        "CAPTURE : Extraction SAV",
        "Analyse ticket texte -> champs extraits + confiance",
    )
    _add_screenshot_placeholder(
        s,
        0.55,
        4.25,
        5.9,
        2.45,
        "CAPTURE : Calcul Formel (SymPy)",
        "Équations LaTeX + simulateur interactif",
    )
    _add_screenshot_placeholder(
        s,
        6.88,
        4.25,
        5.9,
        2.45,
        "CAPTURE : Exports & Rapports",
        "Téléchargements CSV, Excel (.xlsx) et PDF",
    )
    _add_notes(
        s,
        "Binôme : [DÉMO VIDÉO] Montrer le scénario de validation 2/3 -> 1 max et hors délai refusé.\n"
        "Brondon : Enchaîner sur Extraction SAV, Calcul Formel SymPy et téléchargement CSV/XLSX/PDF.",
    )

    # 14. Valeur ajoutée
    s = prs.slides.add_slide(blank)
    _add_header(s, "Bilan métier", "Valeur ajoutée du projet", 14, total_slides)
    items = [
        ("Automatisation", "Extraction immédiate des demandes SAV texte et génération de rapports.", C_BLUE, C_BLUE_SOFT),
        ("Fiabilité garantie", "Zéro dépassement de quantité vendue et respect strict du délai configurable.", C_GREEN, C_GREEN_SOFT),
        ("Transparence formelle", "Formules SymPy auditables et distinction claire Unités vs Commandes.", C_AMBER, C_AMBER_SOFT),
        ("Aide à la décision", "Tendances visuelles, suivi des coûts et comparaison de périodes égales.", C_SKY, RGBColor(0xF0, 0xF9, 0xFF)),
    ]
    positions = [(0.55, 1.6), (6.88, 1.6), (0.55, 4.15), (6.88, 4.15)]
    for (title, body, col, soft), (x, y) in zip(items, positions, strict=True):
        _add_card(s, x, y, 5.9, 2.2, title, body, accent=col, soft=soft)
    _add_notes(
        s,
        "Binôme : Quatre apports concrets : automatisation, fiabilité des contrôles, "
        "transparence mathématique via SymPy et aide à la décision.",
    )

    # 15. Limites du projet
    s = prs.slides.add_slide(blank)
    _add_header(s, "Analyse critique", "Limites actuelles du projet", 15, total_slides)
    _add_card(
        s,
        0.55,
        1.75,
        3.85,
        4.35,
        "Extraction par règles",
        "L'extracteur actuel repose sur des expressions régulières et mots-clés.\n\n"
        "Les formulations très ambiguës ou les fautes importantes peuvent réduire le score de confiance.",
        accent=C_AMBER,
        soft=C_AMBER_SOFT,
    )
    _add_card(
        s,
        4.74,
        1.75,
        3.85,
        4.35,
        "SQLite mono-poste",
        "SQLite est idéal pour le prototypage local mais n'est pas dimensionné pour de nombreuses "
        "écritures simultanées en production distribuée.",
        accent=C_RED,
        soft=C_RED_SOFT,
    )
    _add_card(
        s,
        8.93,
        1.75,
        3.85,
        4.35,
        "Pas d'authentification",
        "L'application n'intègre pas encore de gestion multi-utilisateurs (rôles Agent SAV, "
        "Manager, Administrateur) ni de connecteur ERP temps réel.",
        accent=C_BLUE,
        soft=C_BLUE_SOFT,
    )
    _add_notes(
        s,
        "Brondon : Par honnêteté technique, nous soulignons trois limites : regex vs NLP avancé, "
        "SQLite mono-poste et absence d'authentification multi-rôles.",
    )

    # 16. Perspectives d'évolution
    s = prs.slides.add_slide(blank)
    _add_header(s, "Perspectives", "Évolutions envisagées — Architecture cible", 16, total_slides)
    s.shapes.add_picture(
        str(ASSETS / "06_perspectives_evolution.png"), Inches(0.55), Inches(1.42), width=Inches(12.23)
    )
    _add_notes(
        s,
        "Binôme : Migration vers PostgreSQL + API FastAPI + RBAC, enrichissement par NLP/LLM local "
        "pour l'extraction de texte et machine learning pour anticiper les retours produits.",
    )

    # 17. Conclusion & Questions
    s = prs.slides.add_slide(blank)
    _set_bg(s, RGBColor(0x0F, 0x17, 0x2A))
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_BLUE
    bar.line.fill.background()

    _add_text(s, 0.95, 1.35, 11.4, 0.7, "Conclusion", size=34, color=C_WHITE, bold=True)
    _add_text(
        s,
        0.95,
        2.3,
        11.2,
        1.7,
        "• Cahier des charges intégralement couvert : 80 ventes, 25 retours, 4 états, exports & périodes.\n"
        "• Qualité logicielle démontrée : architecture modulaire, 24 tests pytest, ruff et 14 commits.\n"
        "• Compétences consolidées : ingénierie Python, calcul formel SymPy, NLP léger et BI moderne.",
        size=18,
        color=RGBColor(0xE2, 0xE8, 0xF0),
        line_spacing=1.55,
    )
    _add_rect(s, 0.95, 4.7, 11.4, 1.65, fill=RGBColor(0x1E, 0x29, 0x3B), line=C_BLUE, line_pt=1.2)
    _add_text(
        s,
        1.25,
        5.05,
        10.8,
        0.95,
        "Merci pour votre attention.\nAvez-vous des questions ?",
        size=28,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
        line_spacing=1.25,
    )
    _add_notes(
        s,
        "Brondon : Ce projet nous a permis de transformer un cahier des charges complet en une "
        "plateforme Python modulaire, testée et opérationnelle.\n"
        "Binôme : Merci pour votre attention. Avez-vous des questions ?",
    )

    prs.save(str(OUT_PATH))
    print(f"Présentation générée : {OUT_PATH} ({len(prs.slides)} diapositives)")


if __name__ == "__main__":
    build_deck()
