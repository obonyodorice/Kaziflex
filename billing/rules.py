"""The posting-fee rule without Django in it, so it is easy to read and test."""
from decimal import Decimal


def decide_fee(first_posting, plan_covers, standard_fee):
    """Returns (amount, reason). A new employer's first job is free; a subscription can cover the rest."""
    if first_posting:
        return Decimal("0"), "intro_free"
    if plan_covers:
        return Decimal("0"), "plan_included"
    return Decimal(standard_fee), "standard"
