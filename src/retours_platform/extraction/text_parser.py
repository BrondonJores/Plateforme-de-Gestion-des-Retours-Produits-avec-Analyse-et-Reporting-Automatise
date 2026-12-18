"""Extraction structurée d'informations de retour depuis des textes SAV."""

import re
import unicodedata
from datetime import date

from pydantic import BaseModel, Field

from retours_platform.domain import ReturnReason

_FRENCH_MONTHS: dict[str, int] = {
    "janvier": 1,
    "fevrier": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "aout": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "decembre": 12,
}

_FRENCH_NUMBERS: dict[str, int] = {
    "un": 1,
    "une": 1,
    "deux": 2,
    "trois": 3,
    "quatre": 4,
    "cinq": 5,
    "six": 6,
    "sept": 7,
    "huit": 8,
    "neuf": 9,
    "dix": 10,
}

_REASON_KEYWORDS: list[tuple[ReturnReason, tuple[str, ...]]] = [
    (
        ReturnReason.HORS_DELAI,
        ("hors delai", "delai depasse", "trop tard", "expire", "apres 30 jours"),
    ),
    (
        ReturnReason.ENDOMMAGE,
        ("endommage", "casse", "abime", "fissure", "ecrase", "colis abime", "choc"),
    ),
    (
        ReturnReason.DEFECTUEUX,
        (
            "defectueux",
            "panne",
            "ne s'allume",
            "ne fonctionne",
            "marche pas",
            "bug",
            "hs",
            "gresille",
            "recharge plus",
        ),
    ),
    (
        ReturnReason.NON_CONFORME,
        ("non conforme", "pas conforme", "different", "description", "photo", "ne correspond pas"),
    ),
    (
        ReturnReason.ERREUR_COMMANDE,
        ("erreur de commande", "mauvais produit", "mauvaise reference", "taille", "trompe"),
    ),
    (
        ReturnReason.INSATISFACTION,
        ("decu", "insatisfait", "ne convient pas", "finalement", "changer d'avis", "regret"),
    ),
]


class ExtractedReturnInfo(BaseModel):
    """Résultat de l'extraction de texte appliquée à un ticket ou email SAV."""

    order_ref: str | None = None
    product_ref: str | None = None
    quantity: int | None = Field(default=None, ge=1)
    request_date: date | None = None
    suggested_reason: ReturnReason = ReturnReason.INSATISFACTION
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    matched_keywords: list[str] = Field(default_factory=list)
    raw_text: str


def _normalize_text(text: str) -> str:
    """Supprime les accents et passe en minuscules pour un appariement robuste."""
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return ascii_text.lower()


def _extract_order_ref(text: str) -> str | None:
    patterns = [
        r"\b(CMD-\d{3,5})\b",
        r"\bcommande\s*(?:n[°o]?|#|:)?\s*(CMD-\d{3,5}|\d{1,5})\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            val = match.group(1).upper()
            if val.isdigit():
                return f"CMD-{int(val):04d}"
            return val
    return None


def _extract_product_ref(text: str) -> str | None:
    match = re.search(r"\b(PRD-\d{3,5}|SKU-[A-Z0-9-]+)\b", text, flags=re.IGNORECASE)
    return match.group(1).upper() if match else None


def _extract_quantity(text: str, normalized: str) -> int | None:
    digit_patterns = [
        r"(?:quantit[eé]|qt[eé]|qte)\s*[:=]?\s*(\d+)",
        r"(?:retourner|retour de|renvoyer)\s+(\d+)",
        r"\b(\d+)\s*(?:unit[eé]s?|pi[eè]ces?|articles?|exemplaires?)\b",
        r"\b(\d+)\s*x\b",
    ]
    for pattern in digit_patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            qty = int(match.group(1))
            if qty > 0:
                return qty

    word_pattern = (
        r"(?:retourner|retour de|renvoyer)\s+("
        + "|".join(_FRENCH_NUMBERS.keys())
        + r")\b|\b("
        + "|".join(_FRENCH_NUMBERS.keys())
        + r")\s+(?:unites?|pieces?|articles?|exemplaires?)\b"
    )
    word_match = re.search(word_pattern, normalized)
    if word_match:
        token = word_match.group(1) or word_match.group(2)
        return _FRENCH_NUMBERS.get(token)
    return None


def _extract_date(text: str, normalized: str) -> date | None:
    iso_match = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", text)
    if iso_match:
        try:
            return date(int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3)))
        except ValueError:
            pass

    fr_match = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](20\d{2})\b", text)
    if fr_match:
        try:
            return date(int(fr_match.group(3)), int(fr_match.group(2)), int(fr_match.group(1)))
        except ValueError:
            pass

    months_rx = "|".join(_FRENCH_MONTHS.keys())
    text_match = re.search(rf"\b(\d{{1,2}})\s+({months_rx})\s+(20\d{{2}})\b", normalized)
    if text_match:
        day = int(text_match.group(1))
        month = _FRENCH_MONTHS[text_match.group(2)]
        year = int(text_match.group(3))
        try:
            return date(year, month, day)
        except ValueError:
            pass

    return None


def _classify_reason(normalized: str) -> tuple[ReturnReason, list[str]]:
    best_reason = ReturnReason.INSATISFACTION
    best_hits: list[str] = []

    for reason, keywords in _REASON_KEYWORDS:
        hits = [kw for kw in keywords if kw in normalized]
        if len(hits) > len(best_hits):
            best_reason = reason
            best_hits = hits

    return best_reason, best_hits


def parse_return_text(text: str) -> ExtractedReturnInfo:
    """Extrait les champs structurés et le motif probable d'une demande SAV brute."""
    normalized = _normalize_text(text)
    order_ref = _extract_order_ref(text)
    product_ref = _extract_product_ref(text)
    quantity = _extract_quantity(text, normalized)
    request_date = _extract_date(text, normalized)
    suggested_reason, matched_keywords = _classify_reason(normalized)

    score = 0.0
    if order_ref:
        score += 0.30
    if product_ref:
        score += 0.25
    if quantity is not None:
        score += 0.20
    if request_date is not None:
        score += 0.15
    if matched_keywords:
        score += 0.10

    return ExtractedReturnInfo(
        order_ref=order_ref,
        product_ref=product_ref,
        quantity=quantity,
        request_date=request_date,
        suggested_reason=suggested_reason,
        confidence=round(min(1.0, score), 2),
        matched_keywords=matched_keywords,
        raw_text=text.strip(),
    )


def parse_batch_texts(raw_batch: str, separator: str = "---") -> list[ExtractedReturnInfo]:
    """Analyse un lot de messages SAV séparés par un délimiteur."""
    blocks = [block.strip() for block in raw_batch.split(separator) if block.strip()]
    return [parse_return_text(block) for block in blocks]
