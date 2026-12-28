# Script de Soutenance Vidéo — RetoursPro

**Projet 20** : Plateforme de Gestion des Retours Produits avec Analyse et Reporting Automatisé
**Durée estimée** : 6 à 8 minutes
**Intervenants** : **Brondon** & **Binôme**

---

## Slide 1 — Page de titre
- **Brondon** : Bonjour à toutes et à tous. Aujourd'hui, avec mon binôme, nous avons le plaisir de vous présenter notre projet intitulé **Plateforme de Gestion des Retours Produits avec Analyse et Reporting Automatisé**, baptisé **RetoursPro**.
- **Binôme** : C'est une application développée entièrement en **Python** qui combine quatre axes majeurs du cours : l'**extraction de texte**, le **calcul formel**, les **tableaux de bord interactifs** et l'**exportation automatisée des données**.

## Slide 2 — Contexte & Enjeu
- **Brondon** : Dans un contexte e-commerce et retail, la gestion des retours produits représente un enjeu financier et logistique majeur. Pour piloter efficacement ces retours, l'entreprise a besoin d'une plateforme centralisée qui relie chaque vente à ses éventuels retours, analyse les motifs les plus fréquents et fournit une vision claire des coûts afin d'améliorer la satisfaction client.

## Slide 3 — Diagnostic de l'existant
- **Binôme** : Lorsque nous regardons le fonctionnement traditionnel, nous constatons trois limites principales : un **traitement manuel et dispersé** des réclamations reçues par email ou messages texte ; une **absence de contrôle d'intégrité** exposant à des retours dépassant la quantité vendue ou hors délai ; et un **manque de visibilité analytique**, notamment la confusion entre les taux de retour calculés sur les *unités* et ceux calculés sur les *commandes*.

## Slide 4 — Problématique
- **Brondon** : Ce constat nous amène à la problématique suivante : *« Comment concevoir une plateforme Python capable d'automatiser le suivi des retours produits, d'extraire des informations depuis des réclamations textuelles et de produire des indicateurs fiables et traçables, tout en garantissant l'intégrité des délais, des quantités et des états ? »*

## Slide 5 — Objectifs & Règles de Gestion Métier
- **Binôme** : Pour y répondre, nous avons respecté strictement les quatre exigences du cahier des charges :
  - **Exigence 1** : gérer **80 ventes** et **25 retours** liés à leurs lignes de commande, en contrôlant les dates, les références et les quantités achetées.
  - **Exigence 2** : autoriser les **retours partiels** dans un **délai configurable**, tout en empêchant que plusieurs retours cumulés dépassent la quantité vendue.
  - **Exigence 3** : calculer les remboursements et les taux de retour par produit et par motif, en précisant systématiquement si le taux porte sur les **unités** ou sur les **commandes**.
  - **Exigence 4** : suivre les états **demandé**, **accepté**, **refusé** et **remboursé**, exporter les coûts et comparer deux périodes de **même durée**.

## Slide 6 — Modélisation des processus & Scénario de validation
- **Brondon** : Côté métier, chaque retour suit une **machine à états stricte** : il démarre à l'état **demandé**, peut évoluer vers **accepté** ou **refusé** (motif obligatoire), puis un retour accepté passe à l'état **remboursé**. Un retour **refusé** ne consomme pas le quota retournable, et une demande **hors délai** est automatiquement refusée avec un motif explicite.

## Slide 7 — Architecture Technique Globale
- **Binôme** : Nous avons adopté une **architecture Python modulaire en couches** : la couche **domaine** porte les modèles Pydantic, la machine à états et les règles de validation ; la couche **infrastructure** gère SQLite et le seeding ; quatre modules spécialisés assurent l'**extraction SAV**, le **calcul formel SymPy**, l'**analyse KPI** et les **exports** ; le tout est exposé via une interface **Streamlit**.

## Slide 8 — Architecture des données
- **Brondon** : La persistance repose sur une base relationnelle **SQLite** avec cinq tables (`settings`, `products`, `sales`, `sale_lines` et `returns`), reliées par des **clés étrangères strictes**. Dès le premier lancement, un générateur déterministe peuple la base avec **10 produits, 80 ventes et 25 retours** cohérents.

## Slide 9 — Technologies utilisées
- **Binôme** : Notre stack repose sur **Python 3.12** avec **Pydantic**, **SQLite**, **SymPy**, **Regex / Unicode**, **Pandas**, **Plotly**, **OpenPyXL**, **FPDF2**, **Pytest**, **Ruff**, et **Streamlit** habillé d'un thème clair inspiré de **Filament** avec des icônes **Font Awesome**.

## Slide 10 — Sécurité, Intégrité & Assurance Qualité (QA)
- **Brondon** : Chaque règle métier est protégée dans le domaine et au niveau SQLite. L'ensemble est couvert par **24 tests automatisés `pytest`** et vérifié par le linter **`ruff`** : validation métier, transitions d'états, intégrité des 80 ventes / 25 retours, formules SymPy, extraction de texte, exports et rendu sans erreur des 5 vues.

## Slide 11 — Déroulement du projet
- **Binôme** : Le développement a suivi une démarche incrémentale et traçable : **chaque action technique a engendré un commit Git atomique**, soit **14 commits** propres sur la branche `main`.

## Slide 12 — Démonstration des interfaces (captures / vidéo)
- **Brondon** : Sur le **Tableau de bord**, on retrouve immédiatement les KPI globaux avec la distinction claire entre **Unités** et **Commandes**, la répartition des 4 statuts, les tendances, l'analyse par motif et par produit, ainsi que le **comparateur de deux périodes de même durée**.
- **Binôme** : Dans **Ventes & Retours**, nous gérons les retours partiels, le délai configurable et le **scénario de validation** : après le retour de **2 unités sur 3**, seul un retour de **1 unité** reste possible ; un retour hors délai est refusé avec motif.
- **Brondon** : Enfin, **Extraction SAV** analyse un message client brut, **Calcul Formel** affiche les équations **SymPy** en LaTeX, et **Exports & Rapports** génère les fichiers **CSV**, **Excel (`.xlsx`)** et **PDF**.

## Slide 13 — Valeur ajoutée du projet
- **Binôme** : La valeur ajoutée de **RetoursPro** tient en quatre points : automatisation du traitement des retours, fiabilité garantie des quantités et des délais, transparence mathématique par le calcul formel, et aide à la décision immédiate via tableaux de bord et exports.

## Slide 14 — Limites du projet
- **Brondon** : Par honnêteté technique, nous identifions trois limites actuelles : extraction par règles/regex, base SQLite mono-poste, et absence d'authentification multi-rôles.

## Slide 15 — Perspectives d'évolution
- **Binôme** : En perspective, nous envisageons la migration vers **PostgreSQL** avec une API **FastAPI** et RBAC, l'intégration d'un **NLP / LLM local** pour qualifier les messages libres, et du **machine learning** pour prédire les produits à risque de retour.

## Slide 16 — Conclusion & Questions
- **Brondon** : Ce projet nous a permis de transformer un cahier des charges métier complet en une plateforme Python modulaire, testée, documentée et opérationnelle.
- **Binôme** : Merci pour votre attention. Avez-vous des questions ?
