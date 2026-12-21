# Plateforme de Gestion des Retours Produits avec Analyse et Reporting Automatisé

Application Python modulaire dédiée au suivi des retours produits, à l'analyse des motifs, au calcul formel des indicateurs, à l'extraction de texte SAV, à la visualisation interactive des tendances et à l'exportation automatisée des rapports.

## Thèmes & fonctionnalités couvertes

- **Extraction de texte** (`retours_platform.extraction`) : analyse automatique de tickets et emails SAV bruts (`CMD-XXXX`, `PRD-XXX` / `SKU-...`, quantités en chiffres ou en toutes lettres, formats de dates ISO/FR, classification du motif avec score de confiance).
- **Calcul formel** (`retours_platform.formal`) : modélisation symbolique `SymPy` des taux de retour (**Unités** vs **Commandes**), du remboursement net (avec frais de restockage configurables), du coût total des retours et de la variation relative inter-périodes, avec rendu LaTeX.
- **Tableaux de bord** (`retours_platform.ui`) : interface web moderne **Streamlit + Plotly** comprenant indicateurs KPI, tendances hebdomadaires/mensuelles, analyse par produit et par motif, gestion du workflow d'états et comparaison de deux périodes de même durée.
- **Exportation des données** (`retours_platform.exports`) : génération en un clic de fichiers **CSV**, classeurs **Excel multi-onglets (`.xlsx`)** et **rapports PDF** incluant coûts et comparaison de périodes.

## Exigences métier & scénario de validation

1. **Jeu de données 80 ventes / 25 retours** (`infrastructure/seed.py`) : persistance SQLite avec contrôle d'intégrité référentielle, cohérence des dates (`request_date >= sale_date`) et des quantités.
2. **Retours partiels & délai configurable** (`domain/validator.py`) : fenêtre de retour configurable (`return_window_days`, 30 jours par défaut), cumul des retours actifs sur chaque ligne de commande empêchant tout dépassement de la quantité vendue.
3. **Calculs distincts Unités vs Commandes** (`analytics/metrics.py` & `formal/formulas.py`) : chaque taux de retour par produit et motif précise explicitement s'il porte sur les **unités** ou sur les **commandes**.
4. **Workflow d'états & reporting** (`domain/state_machine.py`) : transitions validées `demandé -> accepté | refusé` (motif de refus obligatoire) et `accepté -> remboursé`, export des coûts et comparaison stricte de deux périodes de même durée.
5. **Scénario de validation** : après le retour de `2` unités sur `3`, seul un retour de `1` unité reste possible ; tout retour hors délai configuré est refusé avec motif explicite.

## Architecture du projet

```text
├── .streamlit/config.toml
├── pyproject.toml
├── data/samples/tickets_sav.txt
├── src/retours_platform/
│   ├── config.py
│   ├── domain/           # Modèles Pydantic, machine à états et validateurs
│   ├── infrastructure/   # Schéma SQLite, dépôt applicatif et seed 80/25
│   ├── extraction/       # Analyseur de texte SAV
│   ├── formal/           # Moteur de calcul formel SymPy
│   ├── analytics/        # KPI, ventilation produit/motif, comparaison de périodes
│   ├── exports/          # Générateurs CSV, Excel (.xlsx) et PDF
│   └── ui/               # Application Streamlit moderne (dashboard + vues métier)
└── tests/                # Suite pytest (domaine, workflow, DB/seed, SymPy, extraction, exports, UI)
```

## Installation et exécution

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Lancer l'interface moderne Streamlit

```bash
.venv/bin/streamlit run src/retours_platform/ui/app.py
```

### Exécuter les tests et le linter

```bash
.venv/bin/ruff check src tests
.venv/bin/pytest -v
```
