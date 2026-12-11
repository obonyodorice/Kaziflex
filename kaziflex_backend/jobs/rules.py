def capacity_status(required, recruited):
    remaining = required - recruited
    if remaining <= 0:
        return "full"
    if recruited > 0 and remaining <= max(1, required // 4):
        return "almost_full"
    return "open"
