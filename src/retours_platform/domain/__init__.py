"""Couche domaine : modèles métier, machine à états et validation des retours."""

from retours_platform.domain.models import (
    Product,
    ReturnReason,
    ReturnRequest,
    ReturnStatus,
    Sale,
    SaleLine,
)
from retours_platform.domain.state_machine import (
    ALLOWED_TRANSITIONS,
    InvalidTransitionError,
    transition_return_status,
)
from retours_platform.domain.validator import (
    DomainValidationError,
    InvalidReturnDateError,
    QuantityExceededError,
    ReferenceMismatchError,
    ReturnEligibility,
    ReturnWindowExceededError,
    check_return_eligibility,
    compute_refund,
    create_validated_return,
    remaining_returnable_quantity,
)

__all__ = [
    "ALLOWED_TRANSITIONS",
    "DomainValidationError",
    "InvalidReturnDateError",
    "InvalidTransitionError",
    "Product",
    "QuantityExceededError",
    "ReferenceMismatchError",
    "ReturnEligibility",
    "ReturnReason",
    "ReturnRequest",
    "ReturnStatus",
    "ReturnWindowExceededError",
    "Sale",
    "SaleLine",
    "check_return_eligibility",
    "compute_refund",
    "create_validated_return",
    "remaining_returnable_quantity",
    "transition_return_status",
]
