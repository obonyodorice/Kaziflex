from decimal import Decimal


def decide_fee(first_posting, plan_covers, standard_fee):
    if first_posting:
        return Decimal("0"), "intro_free"
    if plan_covers:
        return Decimal("0"), "plan_included"
    return Decimal(standard_fee), "standard"
