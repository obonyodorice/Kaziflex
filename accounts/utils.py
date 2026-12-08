import re

PHONE_PATTERN = re.compile(r"^0[17]\d{8}$")   # Kenyan mobile: 07xx xxx xxx or 01xx xxx xxx


def looks_like_phone(raw):
    """True if the text only contains digits, spaces, +, - and brackets."""
    return bool(re.fullmatch(r"[\d\s+\-()]+", (raw or "").strip()))


def normalize_phone(raw):
    """'+254 712 345 678', '254712345678', '712345678' and '0712 345 678' all become '0712345678'.

    Anything that is not a Kenyan mobile number is returned as plain digits so validation can reject it.
    """
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("254") and len(digits) == 12:
        digits = "0" + digits[3:]
    elif len(digits) == 9 and digits[0] in "17":
        digits = "0" + digits
    return digits
