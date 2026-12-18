"""Tests unitaires du moteur de calcul formel SymPy."""

from retours_platform.formal import (
    FormalFormulaResult,
    build_formal_summary,
    formal_order_return_rate,
    formal_period_variation,
    formal_refund_amount,
    formal_total_return_cost,
    formal_unit_return_rate,
)


def _assert_valid_latex_fields(result: FormalFormulaResult) -> None:
    """Vérifie que les champs symboliques et LaTeX sont renseignés."""
    assert isinstance(result, FormalFormulaResult)
    assert result.name.strip() != ""
    assert result.scope.strip() != ""
    assert result.description.strip() != ""
    assert result.symbolic_expression.strip() != ""
    assert result.latex_expression.strip() != ""
    assert result.substituted_latex.strip() != ""
    assert result.unit.strip() != ""


def test_formal_refund_amount_exact_values() -> None:
    """Vérifie le calcul formel du remboursement avec et sans frais de restockage."""
    full_refund = formal_refund_amount(quantity=3, unit_price=49.99)
    _assert_valid_latex_fields(full_refund)
    assert full_refund.numeric_value == 149.97
    assert full_refund.scope == "Financier"
    assert full_refund.unit == "EUR"
    assert full_refund.symbolic_expression == "R = q * p * (1 - f)"

    partial_refund = formal_refund_amount(
        quantity=2,
        unit_price=100.0,
        restocking_fee_rate=0.15,
    )
    _assert_valid_latex_fields(partial_refund)
    assert partial_refund.numeric_value == 170.0


def test_formal_unit_and_order_return_rates_distinct_scopes() -> None:
    """Vérifie les formules de taux sur unités et sur commandes et leurs portées distinctes."""
    unit_rate = formal_unit_return_rate(returned_units=5, sold_units=20)
    order_rate = formal_order_return_rate(orders_with_return=2, total_orders=10)

    _assert_valid_latex_fields(unit_rate)
    _assert_valid_latex_fields(order_rate)

    assert unit_rate.scope == "Unités"
    assert order_rate.scope == "Commandes"
    assert unit_rate.scope != order_rate.scope

    assert unit_rate.numeric_value == 25.0
    assert order_rate.numeric_value == 20.0
    assert unit_rate.unit == "%"
    assert order_rate.unit == "%"
    assert unit_rate.symbolic_expression == "T_u = (U_r / U_v) * 100"
    assert order_rate.symbolic_expression == "T_c = (C_r / C_t) * 100"


def test_formal_return_rates_zero_denominator() -> None:
    """Vérifie la gestion gracieuse d'un dénominateur nul pour les taux de retour."""
    unit_zero = formal_unit_return_rate(returned_units=0, sold_units=0)
    order_zero = formal_order_return_rate(orders_with_return=0, total_orders=0)

    _assert_valid_latex_fields(unit_zero)
    _assert_valid_latex_fields(order_zero)

    assert unit_zero.numeric_value == 0.0
    assert order_zero.numeric_value == 0.0
    assert unit_zero.scope == "Unités"
    assert order_zero.scope == "Commandes"


def test_formal_total_return_cost() -> None:
    """Vérifie le calcul du coût total des retours (remboursements + logistique)."""
    cost = formal_total_return_cost(
        refund_total=450.5,
        logistics_cost_per_return=8.5,
        return_count=4,
    )
    _assert_valid_latex_fields(cost)
    assert cost.numeric_value == 484.5
    assert cost.scope == "Financier"
    assert cost.unit == "EUR"
    assert cost.symbolic_expression == "C_total = R_total + N_ret * c_log"


def test_formal_period_variation_cases() -> None:
    """Vérifie la variation entre périodes y compris avec référence nulle."""
    increase = formal_period_variation(
        value_p1=80.0,
        value_p2=100.0,
        metric_name="Volume des retours",
    )
    _assert_valid_latex_fields(increase)
    assert increase.numeric_value == 25.0
    assert increase.scope == "Comparatif Périodes"
    assert increase.unit == "%"
    assert "Volume des retours" in increase.name

    decrease = formal_period_variation(
        value_p1=200.0,
        value_p2=150.0,
        metric_name="Coût des retours",
        unit="%",
    )
    assert decrease.numeric_value == -25.0

    both_zero = formal_period_variation(
        value_p1=0.0,
        value_p2=0.0,
        metric_name="Retours",
    )
    _assert_valid_latex_fields(both_zero)
    assert both_zero.numeric_value == 0.0

    from_zero_positive = formal_period_variation(
        value_p1=0.0,
        value_p2=12.0,
        metric_name="Retours",
    )
    _assert_valid_latex_fields(from_zero_positive)
    assert from_zero_positive.numeric_value == 100.0

    from_zero_negative = formal_period_variation(
        value_p1=0.0,
        value_p2=-5.0,
        metric_name="Écart",
    )
    _assert_valid_latex_fields(from_zero_negative)
    assert from_zero_negative.numeric_value == -100.0


def test_build_formal_summary() -> None:
    """Vérifie la synthèse formelle globale générée à partir des indicateurs agrégés."""
    summary = build_formal_summary(
        sold_units=200,
        returned_units=15,
        total_orders=100,
        orders_with_return=10,
        total_refunds=320.0,
        active_return_count=10,
    )

    assert len(summary) == 3
    for item in summary:
        _assert_valid_latex_fields(item)

    assert [item.scope for item in summary] == ["Unités", "Commandes", "Financier"]
    assert summary[0].numeric_value == 7.5
    assert summary[1].numeric_value == 10.0
    assert summary[2].numeric_value == 405.0

    custom_summary = build_formal_summary(
        sold_units=0,
        returned_units=0,
        total_orders=0,
        orders_with_return=0,
        total_refunds=0.0,
        active_return_count=0,
        logistics_cost_per_return=12.0,
    )
    assert [item.numeric_value for item in custom_summary] == [0.0, 0.0, 0.0]
