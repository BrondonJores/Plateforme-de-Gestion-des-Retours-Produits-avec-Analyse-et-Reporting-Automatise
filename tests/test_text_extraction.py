"""Tests unitaires du module d'extraction de texte SAV."""

from datetime import date
from pathlib import Path

from retours_platform.domain import ReturnReason
from retours_platform.extraction import parse_batch_texts, parse_return_text


def test_parse_structured_sav_ticket() -> None:
    """Extrait référence commande, produit, quantité, date ISO et motif défectueux."""
    text = (
        "Date: 2026-12-08\n"
        "Bonjour, pour la commande CMD-0080 (PRD-001), je veux retourner 2 unités.\n"
        "Le produit est défectueux et ne s'allume plus."
    )
    info = parse_return_text(text)

    assert info.order_ref == "CMD-0080"
    assert info.product_ref == "PRD-001"
    assert info.quantity == 2
    assert info.request_date == date(2026, 12, 8)
    assert info.suggested_reason == ReturnReason.DEFECTUEUX
    assert info.confidence == 1.0


def test_parse_french_words_and_fr_date_formats() -> None:
    """Gère les nombres en toutes lettres et les dates JJ/MM/AAAA ou mois français."""
    text_damaged = (
        "Reçu le 14/11/2026 - Commande #12 - SKU-PERIPH-02 : "
        "colis écrasé et produit abîmé, merci de renvoyer deux pièces."
    )
    res_1 = parse_return_text(text_damaged)
    assert res_1.order_ref == "CMD-0012"
    assert res_1.product_ref == "SKU-PERIPH-02"
    assert res_1.quantity == 2
    assert res_1.request_date == date(2026, 11, 14)
    assert res_1.suggested_reason == ReturnReason.ENDOMMAGE

    text_non_conforme = (
        "Le 22 novembre 2026, commande CMD-0025, PRD-004, 1x : "
        "article non conforme à la description."
    )
    res_2 = parse_return_text(text_non_conforme)
    assert res_2.request_date == date(2026, 11, 22)
    assert res_2.quantity == 1
    assert res_2.suggested_reason == ReturnReason.NON_CONFORME


def test_parse_order_error_and_out_of_window_reasons() -> None:
    """Détecte erreur de commande et hors délai."""
    res_err = parse_return_text("Erreur de commande sur CMD-0030, mauvais modèle, 3 unités.")
    assert res_err.suggested_reason == ReturnReason.ERREUR_COMMANDE
    assert res_err.quantity == 3

    res_late = parse_return_text("Demande trop tard et hors délai pour CMD-0002.")
    assert res_late.suggested_reason == ReturnReason.HORS_DELAI


def test_parse_batch_samples_file() -> None:
    """Parse correctement le fichier d'échantillons tickets_sav.txt."""
    samples_path = Path(__file__).resolve().parents[1] / "data" / "samples" / "tickets_sav.txt"
    items = parse_batch_texts(samples_path.read_text(encoding="utf-8"))

    assert len(items) == 5
    assert items[0].order_ref == "CMD-0080"
    assert items[0].quantity == 2
    assert items[1].suggested_reason == ReturnReason.ENDOMMAGE
    assert items[2].order_ref == "CMD-0025"
    assert items[3].quantity == 3
    assert items[4].suggested_reason == ReturnReason.INSATISFACTION
