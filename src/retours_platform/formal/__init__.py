"""Moteur de calcul formel basé sur SymPy pour les indicateurs de retours."""

from retours_platform.formal.formulas import (
    FormalFormulaResult,
    build_formal_summary,
    formal_order_return_rate,
    formal_period_variation,
    formal_refund_amount,
    formal_total_return_cost,
    formal_unit_return_rate,
)

__all__ = [
    "FormalFormulaResult",
    "build_formal_summary",
    "formal_order_return_rate",
    "formal_period_variation",
    "formal_refund_amount",
    "formal_total_return_cost",
    "formal_unit_return_rate",
]
