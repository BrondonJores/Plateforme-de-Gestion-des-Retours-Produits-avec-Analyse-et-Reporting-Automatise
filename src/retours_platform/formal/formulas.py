"""Formules symboliques et numériques (SymPy) pour l'analyse des retours produits."""

from pydantic import BaseModel
from sympy import Rational, Symbol, latex, simplify


class FormalFormulaResult(BaseModel):
    """Résultat complet d'un calcul formel (expression symbolique, LaTeX et valeur)."""

    name: str
    scope: str
    description: str
    symbolic_expression: str
    latex_expression: str
    substituted_latex: str
    numeric_value: float
    unit: str


def _to_rational(value: int | float) -> Rational:
    """Convertit un entier ou flottant en rationnel SymPy exact."""
    if isinstance(value, int):
        return Rational(value)
    return Rational(str(value))


def formal_refund_amount(
    quantity: int,
    unit_price: float,
    restocking_fee_rate: float = 0.0,
) -> FormalFormulaResult:
    """Calcule formellement le montant de remboursement : R = q * p * (1 - f)."""
    q = Symbol("q")
    p = Symbol("p")
    f = Symbol("f")
    expr = simplify(q * p * (1 - f))

    evaluated = expr.subs(
        {
            q: _to_rational(quantity),
            p: _to_rational(unit_price),
            f: _to_rational(restocking_fee_rate),
        }
    )
    numeric_value = round(float(simplify(evaluated)), 2)

    substituted_latex = (
        rf"R = {quantity} \times {unit_price:.2f} \times "
        rf"(1 - {restocking_fee_rate:.2f}) = {numeric_value:.2f}\ \text{{EUR}}"
    )

    return FormalFormulaResult(
        name="Montant de remboursement",
        scope="Financier",
        description=(
            "Montant remboursé au client après déduction éventuelle des frais de restockage."
        ),
        symbolic_expression="R = q * p * (1 - f)",
        latex_expression=rf"R = {latex(expr)}",
        substituted_latex=substituted_latex,
        numeric_value=numeric_value,
        unit="EUR",
    )


def formal_unit_return_rate(returned_units: int, sold_units: int) -> FormalFormulaResult:
    """Calcule formellement le taux de retour sur unités : T_u = (U_r / U_v) * 100."""
    u_r = Symbol("U_r")
    u_v = Symbol("U_v")
    expr = simplify((u_r / u_v) * 100)

    if sold_units == 0:
        numeric_value = 0.0
        substituted_latex = (
            rf"T_u = \frac{{{returned_units}}}{{0}} \times 100 = 0.00\%\ "
            r"\text{(dénominateur nul)}"
        )
    else:
        evaluated = expr.subs(
            {
                u_r: _to_rational(returned_units),
                u_v: _to_rational(sold_units),
            }
        )
        numeric_value = round(float(simplify(evaluated)), 2)
        substituted_latex = (
            rf"T_u = \frac{{{returned_units}}}{{{sold_units}}} "
            rf"\times 100 = {numeric_value:.2f}\%"
        )

    return FormalFormulaResult(
        name="Taux de retour (Unités)",
        scope="Unités",
        description=(
            "Proportion des unités retournées par rapport au volume total d'unités vendues."
        ),
        symbolic_expression="T_u = (U_r / U_v) * 100",
        latex_expression=rf"T_u = {latex(expr)}",
        substituted_latex=substituted_latex,
        numeric_value=numeric_value,
        unit="%",
    )


def formal_order_return_rate(
    orders_with_return: int,
    total_orders: int,
) -> FormalFormulaResult:
    """Calcule formellement le taux de retour sur commandes : T_c = (C_r / C_t) * 100."""
    c_r = Symbol("C_r")
    c_t = Symbol("C_t")
    expr = simplify((c_r / c_t) * 100)

    if total_orders == 0:
        numeric_value = 0.0
        substituted_latex = (
            rf"T_c = \frac{{{orders_with_return}}}{{0}} \times 100 = 0.00\%\ "
            r"\text{(dénominateur nul)}"
        )
    else:
        evaluated = expr.subs(
            {
                c_r: _to_rational(orders_with_return),
                c_t: _to_rational(total_orders),
            }
        )
        numeric_value = round(float(simplify(evaluated)), 2)
        substituted_latex = (
            rf"T_c = \frac{{{orders_with_return}}}{{{total_orders}}} "
            rf"\times 100 = {numeric_value:.2f}\%"
        )

    return FormalFormulaResult(
        name="Taux de retour (Commandes)",
        scope="Commandes",
        description="Proportion des commandes ayant fait l'objet d'au moins un retour.",
        symbolic_expression="T_c = (C_r / C_t) * 100",
        latex_expression=rf"T_c = {latex(expr)}",
        substituted_latex=substituted_latex,
        numeric_value=numeric_value,
        unit="%",
    )


def formal_total_return_cost(
    refund_total: float,
    logistics_cost_per_return: float,
    return_count: int,
) -> FormalFormulaResult:
    """Calcule formellement le coût total des retours : C_total = R_total + N_ret * c_log."""
    r_total = Symbol("R_total")
    n_ret = Symbol("N_ret")
    c_log = Symbol("c_log")
    expr = simplify(r_total + n_ret * c_log)

    evaluated = expr.subs(
        {
            r_total: _to_rational(refund_total),
            n_ret: _to_rational(return_count),
            c_log: _to_rational(logistics_cost_per_return),
        }
    )
    numeric_value = round(float(simplify(evaluated)), 2)

    substituted_latex = (
        rf"C_{{total}} = {refund_total:.2f} + {return_count} \times "
        rf"{logistics_cost_per_return:.2f} = {numeric_value:.2f}\ \text{{EUR}}"
    )

    return FormalFormulaResult(
        name="Coût total des retours",
        scope="Financier",
        description=(
            "Somme des remboursements effectués et des coûts logistiques de traitement des retours."
        ),
        symbolic_expression="C_total = R_total + N_ret * c_log",
        latex_expression=rf"C_{{total}} = {latex(expr)}",
        substituted_latex=substituted_latex,
        numeric_value=numeric_value,
        unit="EUR",
    )


def formal_period_variation(
    value_p1: float,
    value_p2: float,
    metric_name: str,
    unit: str = "%",
) -> FormalFormulaResult:
    """Calcule la variation relative entre deux périodes : Delta_rel = ((V_2 - V_1) / V_1) * 100.

    Convention lorsque V_1 == 0 : retourne 0.0 si V_2 == 0, 100.0 si V_2 > 0,
    ou -100.0 si V_2 < 0.
    """
    v_1 = Symbol("V_1")
    v_2 = Symbol("V_2")
    expr = simplify(((v_2 - v_1) / v_1) * 100)

    if value_p1 == 0:
        if value_p2 == 0:
            numeric_value = 0.0
        elif value_p2 > 0:
            numeric_value = 100.0
        else:
            numeric_value = -100.0
        substituted_latex = (
            rf"\Delta_{{rel}} = \frac{{{value_p2:.2f} - 0.00}}{{0.00}} "
            rf"\times 100 = {numeric_value:.2f}\%\ \text{{(référence nulle)}}"
        )
    else:
        evaluated = expr.subs(
            {
                v_1: _to_rational(value_p1),
                v_2: _to_rational(value_p2),
            }
        )
        numeric_value = round(float(simplify(evaluated)), 2)
        substituted_latex = (
            rf"\Delta_{{rel}} = \frac{{{value_p2:.2f} - {value_p1:.2f}}}"
            rf"{{{value_p1:.2f}}} \times 100 = {numeric_value:.2f}\%"
        )

    return FormalFormulaResult(
        name=f"Variation ({metric_name})",
        scope="Comparatif Périodes",
        description=(
            f"Variation relative de « {metric_name} » entre la période 1 et la période 2 "
            "(retourne 0.0 si les deux périodes sont nulles, ou ±100.0 si V_1 vaut 0)."
        ),
        symbolic_expression="Delta_rel = ((V_2 - V_1) / V_1) * 100",
        latex_expression=rf"\Delta_{{rel}} = {latex(expr)}",
        substituted_latex=substituted_latex,
        numeric_value=numeric_value,
        unit=unit,
    )


def build_formal_summary(
    sold_units: int,
    returned_units: int,
    total_orders: int,
    orders_with_return: int,
    total_refunds: float,
    active_return_count: int,
    logistics_cost_per_return: float = 8.5,
) -> list[FormalFormulaResult]:
    """Construit la synthèse des indicateurs formels globaux de la plateforme."""
    return [
        formal_unit_return_rate(
            returned_units=returned_units,
            sold_units=sold_units,
        ),
        formal_order_return_rate(
            orders_with_return=orders_with_return,
            total_orders=total_orders,
        ),
        formal_total_return_cost(
            refund_total=total_refunds,
            logistics_cost_per_return=logistics_cost_per_return,
            return_count=active_return_count,
        ),
    ]
