"""Small business rules with no Django in them, so they are easy to read and to test."""


def capacity_status(required, recruited):
    """Which recruiting status fits this many accepted workers?

    open        - plenty of places left (or nobody accepted yet)
    almost_full - at least one worker accepted and only a few places remain
    full        - every place is taken
    """
    remaining = required - recruited
    if remaining <= 0:
        return "full"
    if recruited > 0 and remaining <= max(1, required // 4):
        return "almost_full"
    return "open"
