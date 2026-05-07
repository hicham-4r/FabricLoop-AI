def get_decision(score: int) -> str:
    if score == 0:
        return "APPROUVER"
    elif score <= 20:
        return "REPARER"
    elif score <= 45:
        return "REPARER"
    elif score <= 65:
        return "REVENDRE"
    elif score <= 85:
        return "RECYCLER"
    else:
        return "REJETER"