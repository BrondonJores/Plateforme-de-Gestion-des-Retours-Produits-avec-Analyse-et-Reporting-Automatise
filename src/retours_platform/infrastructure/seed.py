"""Générateur déterministe du jeu de données initial (80 ventes, 25 retours)."""

import random
from datetime import date, timedelta

from retours_platform.domain import (
    Product,
    ReturnReason,
    ReturnRequest,
    ReturnStatus,
    Sale,
    SaleLine,
    create_validated_return,
    remaining_returnable_quantity,
    transition_return_status,
)
from retours_platform.infrastructure.repositories import RetoursRepository

CATALOG_PRODUCTS: list[Product] = [
    Product(
        id="PRD-001",
        sku="SKU-AUDIO-01",
        name="Casque Audio ANC Pro",
        category="Audio",
        unit_price=149.90,
    ),
    Product(
        id="PRD-002",
        sku="SKU-PERIPH-02",
        name="Clavier Mécanique Sans Fil",
        category="Périphériques",
        unit_price=119.00,
    ),
    Product(
        id="PRD-003",
        sku="SKU-PERIPH-03",
        name="Souris Ergonomique Précision",
        category="Périphériques",
        unit_price=69.50,
    ),
    Product(
        id="PRD-004",
        sku="SKU-VIDEO-04",
        name="Webcam 4K Studio",
        category="Vidéo",
        unit_price=135.00,
    ),
    Product(
        id="PRD-005",
        sku="SKU-CONNECT-05",
        name="Station d'Accueil USB-C 10-en-1",
        category="Connectique",
        unit_price=89.90,
    ),
    Product(
        id="PRD-006",
        sku="SKU-ECRAN-06",
        name="Écran Portable Full HD 15.6\"",
        category="Écrans",
        unit_price=229.00,
    ),
    Product(
        id="PRD-007",
        sku="SKU-BUREAU-07",
        name="Lampe LED Architecte Connectée",
        category="Bureautique",
        unit_price=54.00,
    ),
    Product(
        id="PRD-008",
        sku="SKU-AUDIO-08",
        name="Enceinte Bluetooth Nomade",
        category="Audio",
        unit_price=79.00,
    ),
    Product(
        id="PRD-009",
        sku="SKU-STOCK-09",
        name="SSD Externe NVMe 1 To",
        category="Stockage",
        unit_price=109.00,
    ),
    Product(
        id="PRD-010",
        sku="SKU-MOBIL-10",
        name="Support Ordinateur Aluminium",
        category="Bureautique",
        unit_price=39.90,
    ),
]

_FIRST_NAMES = [
    "Camille",
    "Lucas",
    "Inès",
    "Thomas",
    "Léa",
    "Hugo",
    "Chloé",
    "Nathan",
    "Manon",
    "Théo",
    "Sarah",
    "Maxime",
]
_LAST_NAMES = [
    "Dupont",
    "Martin",
    "Bernard",
    "Moreau",
    "Lefèvre",
    "Girard",
    "Roux",
    "Fournier",
    "Mercier",
    "Lambert",
]


def seed_database(
    repo: RetoursRepository,
    *,
    seed: int = 42,
    force: bool = False,
) -> tuple[int, int]:
    """Peuple la base SQLite avec 10 produits, 80 ventes et 25 retours liés."""
    existing_sales = repo.list_sales()
    existing_returns = repo.list_returns()
    if not force and len(existing_sales) > 0:
        return len(existing_sales), len(existing_returns)

    if force:
        repo.clear_all()

    rng = random.Random(seed)
    config = repo.update_return_window_days(30)
    repo.upsert_products(CATALOG_PRODUCTS)

    start_date = date(2026, 9, 1)
    sales: list[Sale] = []
    line_counter = 1

    # 80 ventes réparties du 2026-09-01 au 2026-12-15
    for idx in range(1, 81):
        sale_id = f"CMD-{idx:04d}"
        first = _FIRST_NAMES[(idx - 1) % len(_FIRST_NAMES)]
        last = _LAST_NAMES[((idx - 1) * 3) % len(_LAST_NAMES)]
        customer_name = f"{first} {last}"
        customer_email = f"{first.lower()}.{last.lower()}{idx}@client-demo.fr"
        # Répartition équilibrée sur ~105 jours pour comparaison de deux périodes
        day_offset = int((idx - 1) * 104 / 79)
        sale_date = start_date + timedelta(days=day_offset)

        num_lines = 1 if idx % 3 == 1 else (2 if idx % 3 == 2 else 3)
        chosen_products = rng.sample(CATALOG_PRODUCTS, k=num_lines)
        lines: list[SaleLine] = []
        for pos, prod in enumerate(chosen_products):
            # Garantir plusieurs lignes à quantité=3 (dont CMD-0080 réservée libre pour démo UI)
            if idx == 80 and pos == 0:
                qty = 3
            elif idx % 4 == 0 and pos == 0:
                qty = 3
            else:
                qty = rng.choice([1, 2, 2, 3, 4])

            lines.append(
                SaleLine(
                    id=f"SL-{line_counter:04d}",
                    sale_id=sale_id,
                    product_id=prod.id,
                    product_name=prod.name,
                    quantity=qty,
                    unit_price=prod.unit_price,
                )
            )
            line_counter += 1

        sale = Sale(
            id=sale_id,
            customer_name=customer_name,
            customer_email=customer_email,
            sale_date=sale_date,
            lines=lines,
        )
        repo.save_sale(sale)
        sales.append(sale)

    # Sélection déterministe de 25 retours liés aux 79 premières ventes
    returns_by_line: dict[str, list[ReturnRequest]] = {}
    candidate_pairs: list[tuple[Sale, SaleLine]] = [
        (sale, line) for sale in sales[:79] for line in sale.lines
    ]
    rng.shuffle(candidate_pairs)

    valid_reasons = [
        ReturnReason.DEFECTUEUX,
        ReturnReason.ENDOMMAGE,
        ReturnReason.NON_CONFORME,
        ReturnReason.ERREUR_COMMANDE,
        ReturnReason.INSATISFACTION,
    ]
    target_statuses = [
        ReturnStatus.REMBOURSE,
        ReturnStatus.REMBOURSE,
        ReturnStatus.ACCEPTE,
        ReturnStatus.DEMANDE,
        ReturnStatus.REFUSE,
    ]

    created_count = 0
    # 1. Créer 2 retours partiels consécutifs sur la première ligne avec quantité >= 3 (ex. 2/3)
    multi_unit_pair = next(
        ((s, line) for s, line in candidate_pairs if line.quantity >= 3),
        None,
    )
    if multi_unit_pair is not None:
        s_demo, l_demo = multi_unit_pair
        r1 = create_validated_return(
            return_id="RET-0001",
            sale=s_demo,
            sale_line=l_demo,
            quantity=1,
            request_date=s_demo.sale_date + timedelta(days=4),
            reason=ReturnReason.DEFECTUEUX,
            existing_returns=[],
            return_window_days=config.return_window_days,
            initial_status=ReturnStatus.REMBOURSE,
        )
        repo.save_return(r1)
        returns_by_line.setdefault(l_demo.id, []).append(r1)

        r2 = create_validated_return(
            return_id="RET-0002",
            sale=s_demo,
            sale_line=l_demo,
            quantity=1,
            request_date=s_demo.sale_date + timedelta(days=9),
            reason=ReturnReason.NON_CONFORME,
            existing_returns=returns_by_line[l_demo.id],
            return_window_days=config.return_window_days,
            initial_status=ReturnStatus.ACCEPTE,
        )
        repo.save_return(r2)
        returns_by_line[l_demo.id].append(r2)
        created_count = 2

    # 2. Compléter jusqu'à exactement 25 retours dont au moins 2 hors délai refusés
    pair_idx = 0
    while created_count < 25 and pair_idx < len(candidate_pairs):
        sale, line = candidate_pairs[pair_idx]
        pair_idx += 1

        line_history = returns_by_line.get(line.id, [])
        rem = remaining_returnable_quantity(line, line_history)
        if rem <= 0:
            continue

        ret_num = created_count + 1
        return_id = f"RET-{ret_num:04d}"

        # Retours 24 et 25 : hors délai explicite (> 30 jours) -> refusés automatiquement
        if ret_num in {24, 25}:
            delay_days = rng.randint(35, 52)
            req_date = sale.sale_date + timedelta(days=delay_days)
            ret = create_validated_return(
                return_id=return_id,
                sale=sale,
                sale_line=line,
                quantity=1,
                request_date=req_date,
                reason=ReturnReason.HORS_DELAI,
                existing_returns=line_history,
                return_window_days=config.return_window_days,
                auto_reject_out_of_window=True,
                notes="Demande reçue après expiration du délai standard.",
            )
        else:
            qty = 1 if rem == 1 else rng.randint(1, min(2, rem))
            delay_days = rng.randint(2, 24)
            req_date = sale.sale_date + timedelta(days=delay_days)
            reason = valid_reasons[(ret_num - 1) % len(valid_reasons)]
            status = target_statuses[(ret_num - 1) % len(target_statuses)]

            if status == ReturnStatus.REFUSE:
                draft = create_validated_return(
                    return_id=return_id,
                    sale=sale,
                    sale_line=line,
                    quantity=qty,
                    request_date=req_date,
                    reason=reason,
                    existing_returns=line_history,
                    return_window_days=config.return_window_days,
                    initial_status=ReturnStatus.DEMANDE,
                )
                ret = transition_return_status(
                    draft,
                    ReturnStatus.REFUSE,
                    rejection_reason="Produit retourné incomplet ou hors emballage scellé.",
                    transition_date=req_date + timedelta(days=2),
                )
            else:
                ret = create_validated_return(
                    return_id=return_id,
                    sale=sale,
                    sale_line=line,
                    quantity=qty,
                    request_date=req_date,
                    reason=reason,
                    existing_returns=line_history,
                    return_window_days=config.return_window_days,
                    restocking_fee_rate=config.restocking_fee_rate,
                    initial_status=status,
                )

        repo.save_return(ret)
        returns_by_line.setdefault(line.id, []).append(ret)
        created_count += 1

    return len(sales), created_count
