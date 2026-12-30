# Script de Soutenance Vidéo : RetoursPro

**Projet 20** : Plateforme de Gestion des Retours Produits avec Analyse et Reporting Automatisé
**Durée estimée** : 8 à 10 minutes (dont environ 5 minutes de démonstration)
**Intervenants** : Brondon et Binôme

## Slide 1 : Page de titre

* **Brondon** : Bonjour à toutes et à tous. Aujourd'hui, avec mon binôme, nous vous présentons notre projet intitulé **Plateforme de Gestion des Retours Produits avec Analyse et Reporting Automatisé**, baptisé **RetoursPro**.

* **Binôme** : C'est une application développée entièrement en **Python** qui réunit quatre axes majeurs : l'extraction de texte SAV, le calcul formel SymPy, les tableaux de bord interactifs et l'exportation automatisée des données.

## Slide 2 : Contexte et enjeu

* **Brondon** : Dans le e-commerce et le retail, la gestion des retours produits représente un enjeu financier et logistique direct. Pour piloter efficacement ces retours, l'entreprise a besoin d'une plateforme centralisée qui relie chaque vente à ses éventuels retours, analyse les motifs dominants et chiffre clairement les coûts afin d'améliorer la satisfaction client.

## Slide 3 : Diagnostic de l'existant

* **Binôme** : Le fonctionnement traditionnel présente trois limites principales : un traitement manuel et dispersé des réclamations reçues par email ou messages texte ; une absence de contrôle d'intégrité exposant à des retours dépassant la quantité vendue ou hors délai ; et un manque de visibilité analytique, notamment la confusion entre les taux de retour calculés sur les *unités* et ceux calculés sur les *commandes*.

## Slide 4 : Problématique

* **Brondon** : Ce constat nous mène à la problématique suivante : « Comment concevoir une plateforme Python capable d'automatiser le suivi des retours produits, d'extraire des informations depuis des réclamations textuelles et de produire des indicateurs fiables et traçables, tout en garantissant l'intégrité des délais, des quantités et des états ? »

## Slide 5 : Objectifs et règles de gestion métier

* **Binôme** : Pour y répondre, nous couvrons les quatre exigences du cahier des charges :

  * **Exigence 1** : gérer **80 ventes** (enrichies par saisie manuelle et import CSV/XLSX) et **25 retours** liés à leurs lignes de commande, en contrôlant les dates, les références et les quantités achetées.

  * **Exigence 2** : autoriser les retours partiels dans un délai configurable (30 jours par défaut), tout en empêchant que plusieurs retours cumulés dépassent la quantité vendue.

  * **Exigence 3** : calculer les remboursements et les taux de retour par produit et par motif, en précisant systématiquement si le taux porte sur les **unités** ou sur les **commandes**.

  * **Exigence 4** : suivre les états **demandé**, **accepté**, **refusé** et **remboursé**, exporter les coûts et comparer deux périodes de même durée.

## Slide 6 : Modélisation des processus et scénario de validation

* **Brondon** : Chaque retour suit une machine à états stricte : il démarre à l'état **demandé**, passe vers **accepté** ou **refusé** (motif obligatoire), puis un retour accepté évolue vers **remboursé**. Un retour refusé ne consomme pas le quota retournable, et une demande hors délai est automatiquement refusée avec un motif explicite.

## Slide 7 : Architecture technique globale

* **Binôme** : Nous avons adopté une architecture Python modulaire en couches : la couche **domaine** porte les modèles Pydantic, la machine à états et les règles de validation ; la couche **infrastructure** gère SQLite, le seeding et l'import contrôlé CSV/XLSX des ventes ; quatre modules spécialisés assurent l'extraction SAV, le calcul formel SymPy, l'analyse KPI et les exports ; l'ensemble est exposé via **Streamlit**.

## Slide 8 : Architecture des données

* **Brondon** : La persistance repose sur une base relationnelle **SQLite** avec cinq tables (`settings`, `products`, `sales`, `sale_lines` et `returns`), reliées par des clés étrangères strictes (`PRAGMA foreign_keys = ON`). Dès le premier lancement, un générateur déterministe peuple la base avec **10 produits, 80 ventes et 25 retours** cohérents.

## Slide 9 : Technologies utilisées

* **Binôme** : Notre stack repose sur **Python**, **Pydantic**, **SQLite**, **SymPy**, **Regex / Unicode**, **Pandas**, **Plotly**, **OpenPyXL**, **FPDF2**, **Pytest**, **Ruff**, et **Streamlit** habillé d'un thème clair inspiré de Filament avec des icônes Font Awesome.

## Slide 10 : Sécurité, intégrité et assurance qualité (QA)

* **Brondon** : Chaque règle métier est protégée dans le domaine et au niveau SQLite, avec des requêtes SQL paramétrées. L'ensemble est couvert par **28 tests automatisés `pytest`** et vérifié par **`ruff`** : validation métier, transitions d'états, intégrité des 80 ventes / 25 retours, import CSV/XLSX (cellules vides, dates Excel, quantités décimales, conflits multi-lignes), formules SymPy, extraction de texte, exports et rendu sans erreur des 5 vues sans émoji.

## Slide 11 : Déroulement du projet

* **Binôme** : Le développement a suivi une démarche incrémentale et traçable par commits Git atomiques (**18 commits** et la **PR #1** dédiée à la gestion et à l'import des ventes, suivis d'un durcissement QA).

## Slide 12 : Démonstration UI, Tableau de bord et comparaison de périodes

* **Brondon** : Sur le **Tableau de bord**, on retrouve les KPI globaux avec la distinction explicite entre **Unités** et **Commandes**, la répartition des 4 statuts, les tendances hebdomadaires et mensuelles, l'analyse par motif et par produit, ainsi que le comparateur de deux périodes de même durée.

## Slide 13 : Démonstration UI, Gestion, Extraction SAV, SymPy et Exports

* **Binôme** : Dans **Ventes & Retours**, nous gérons à la fois la création manuelle de ventes, l'import CSV/XLSX avec prévisualisation contrôlée, les retours partiels et le scénario de validation.

* **Brondon** : Nous enchaînons ensuite sur **Extraction SAV** (analyse d'un message client brut avec score de confiance et création directe), **Calcul Formel** (équations SymPy en LaTeX et simulateur) et **Exports & Rapports** (CSV, Excel multi-onglets et PDF).

## Slide 14 : Happy Path de démonstration (parcours fluide en 6 étapes)

* **Brondon** : Voici le parcours recommandé en 5 minutes pour montrer l'ensemble des fonctionnalités sans risque :

  1. **Tableau de bord (1 min)** : montrer les KPI Unités vs Commandes, basculer hebdo/mensuel, puis tester le comparateur de deux périodes égales.

  2. **Ventes et import CSV/XLSX (1 min)** : ouvrir *Ventes & Retours > Importer des ventes*, télécharger le modèle CSV, importer un fichier valide avec un doublon et une ligne en erreur pour prouver la détection, puis corriger et importer.

  3. **Retour partiel et hors délai (1 min)** : lancer la simulation sandbox (`2/3 -> reliquat 1 -> tentative de 2 bloquée -> J+42 refusé avec motif`).

  4. **Extraction SAV (45 s)** : charger un exemple de ticket brut, montrer la confiance et les champs détectés, puis illustrer le blocage si le produit ne figure pas dans la commande.

  5. **Calcul formel SymPy (45 s)** : présenter les formules LaTeX (taux Unités vs Commandes et remboursement net avec frais de restockage) et faire varier un paramètre.

  6. **Exports et rapports (30 s)** : générer et ouvrir rapidement les exports CSV, Excel (`.xlsx`) et PDF.

## Slide 15 : Valeur ajoutée du projet

* **Binôme** : La valeur ajoutée de **RetoursPro** tient en quatre points : automatisation du traitement des demandes SAV et des ventes entrantes, fiabilité garantie des quantités et des délais, transparence mathématique par le calcul formel, et aide à la décision immédiate via tableaux de bord et exports.

## Slide 16 : Limites actuelles du projet

* **Brondon** : Par honnêteté technique, nous identifions trois limites actuelles : extraction fondée sur des règles/regex, base SQLite mono-poste, et absence d'authentification multi-rôles.

## Slide 17 : Perspectives d'évolution

* **Binôme** : En perspective, nous envisageons la migration vers **PostgreSQL** avec une API **FastAPI** et gestion des rôles (RBAC), l'intégration d'un **NLP / LLM local** pour qualifier les messages libres, et du machine learning pour anticiper les produits à risque de retour.

## Slide 18 : Conclusion et questions

* **Brondon** : Ce projet nous a permis de transformer un cahier des charges métier complet en une plateforme Python modulaire, testée, documentée et opérationnelle.

* **Binôme** : Merci pour votre attention. Avez-vous des questions ?