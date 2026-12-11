import re

PHONE_PATTERN = re.compile(r"^0[17]\d{8}$")


def looks_like_phone(raw):
    return bool(re.fullmatch(r"[\d\s+\-()]+", (raw or "").strip()))


def normalize_phone(raw):
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("254") and len(digits) == 12:
        digits = "0" + digits[3:]
    elif len(digits) == 9 and digits[0] in "17":
        digits = "0" + digits
    return digits
