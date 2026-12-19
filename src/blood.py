"""Blood donor registry core logic: compatibility, eligibility, matching.

Fictional sample data only. Contact details must only be shared with a
donor's explicit consent (design point; this demo stores no real contacts).
"""
from datetime import date

GROUPS = ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]
# donor group -> recipient groups it can donate red cells to
COMPATIBILITY = {
    "O-": GROUPS[:],                                   # universal donor
    "O+": ["O+", "A+", "B+", "AB+"],
    "A-": ["A-", "A+", "AB-", "AB+"],
    "A+": ["A+", "AB+"],
    "B-": ["B-", "B+", "AB-", "AB+"],
    "B+": ["B+", "AB+"],
    "AB-": ["AB-", "AB+"],
    "AB+": ["AB+"],                                    # universal recipient (as recipient)
}
MIN_AGE, MAX_AGE, MIN_WEIGHT_KG, MIN_GAP_DAYS = 18, 65, 50, 90
REQUEST_STATUSES = ("open", "fulfilled", "expired")
TRANSITIONS = {"open": {"fulfilled", "expired"}, "fulfilled": set(), "expired": set()}


def can_donate(donor_group, recipient_group):
    if donor_group not in COMPATIBILITY or recipient_group not in GROUPS:
        raise ValueError(f"Invalid blood group: {donor_group!r} / {recipient_group!r}")
    return recipient_group in COMPATIBILITY[donor_group]


def compatible_donor_groups(recipient_group):
    if recipient_group not in GROUPS:
        raise ValueError(f"Invalid blood group: {recipient_group!r}")
    return [g for g in GROUPS if can_donate(g, recipient_group)]


def days_since(donor, today=None):
    last = donor.get("last_donation")
    if not last:
        return None  # never donated
    if isinstance(last, str):
        last = date.fromisoformat(last)
    return ((today or date.today()) - last).days


def eligibility(donor, today=None):
    """Return (eligible: bool, reasons: list[str])."""
    reasons = []
    if not (MIN_AGE <= donor.get("age", 0) <= MAX_AGE):
        reasons.append(f"age must be {MIN_AGE}-{MAX_AGE}")
    if donor.get("weight_kg", 0) < MIN_WEIGHT_KG:
        reasons.append(f"weight must be >= {MIN_WEIGHT_KG} kg")
    gap = days_since(donor, today)
    if gap is not None and gap < MIN_GAP_DAYS:
        reasons.append(f"last donation was {gap} days ago (< {MIN_GAP_DAYS})")
    if not donor.get("available", True):
        reasons.append("donor marked unavailable")
    return (not reasons, reasons)


def validate_donor(data):
    errors = []
    if not str(data.get("name", "")).strip():
        errors.append("name is required")
    if data.get("blood_group") not in GROUPS:
        errors.append(f"blood_group must be one of {GROUPS}")
    if not str(data.get("city", "")).strip():
        errors.append("city is required")
    age, weight = data.get("age"), data.get("weight_kg")
    if not isinstance(age, (int, float)) or not (MIN_AGE <= age <= MAX_AGE):
        errors.append(f"age must be {MIN_AGE}-{MAX_AGE}")
    if not isinstance(weight, (int, float)) or weight < MIN_WEIGHT_KG:
        errors.append(f"weight_kg must be >= {MIN_WEIGHT_KG}")
    last = data.get("last_donation")
    if last:
        try:
            if date.fromisoformat(str(last)) > date.today():
                errors.append("last_donation cannot be in the future")
        except ValueError:
            errors.append("last_donation must be YYYY-MM-DD")
    return errors


def match_donors(donors, recipient_group, city="", today=None, limit=20):
    """Rank eligible compatible donors: exact group first, same city first,
    longest since last donation (never-donated ranks longest)."""
    if recipient_group not in GROUPS:
        raise ValueError(f"Invalid blood group: {recipient_group!r}")
    city_l = str(city).strip().lower()
    ranked = []
    for d in donors:
        if not can_donate(d["blood_group"], recipient_group):
            continue
        ok, _ = eligibility(d, today)
        if not ok:
            continue
        gap = days_since(d, today)
        ranked.append({
            **d,
            "exact_match": d["blood_group"] == recipient_group,
            "same_city": bool(city_l) and d.get("city", "").lower() == city_l,
            "days_since_donation": gap,
            "_sort": (0 if d["blood_group"] == recipient_group else 1,
                      0 if city_l and d.get("city", "").lower() == city_l else 1,
                      -(gap if gap is not None else 10**6),
                      d.get("name", "")),
        })
    ranked.sort(key=lambda d: d["_sort"])
    for d in ranked:
        del d["_sort"]
    return ranked[:limit]


def transition_request(request, next_status):
    if next_status not in TRANSITIONS.get(request["status"], set()):
        raise ValueError(f"Invalid transition {request['status']} -> {next_status}")
    return {**request, "status": next_status}


SAMPLE_DONORS = [  # fictional demo data only
    {"id": 1, "name": "Demo Donor Aarav", "blood_group": "O-", "city": "Jaipur", "age": 28, "weight_kg": 68, "last_donation": "2025-01-10", "available": True},
    {"id": 2, "name": "Demo Donor Meera", "blood_group": "A+", "city": "Jaipur", "age": 31, "weight_kg": 59, "last_donation": None, "available": True},
    {"id": 3, "name": "Demo Donor Rohan", "blood_group": "A+", "city": "Jodhpur", "age": 24, "weight_kg": 72, "last_donation": "2025-06-01", "available": True},
    {"id": 4, "name": "Demo Donor Sara", "blood_group": "B+", "city": "Jaipur", "age": 35, "weight_kg": 64, "last_donation": "2024-11-20", "available": True},
    {"id": 5, "name": "Demo Donor Kabir", "blood_group": "AB+", "city": "Delhi", "age": 40, "weight_kg": 80, "last_donation": None, "available": True},
    {"id": 6, "name": "Demo Donor Isha", "blood_group": "O+", "city": "Jaipur", "age": 22, "weight_kg": 55, "last_donation": None, "available": False},
]
SAMPLE_REQUESTS = [
    {"id": 1, "blood_group": "A+", "city": "Jaipur", "units": 2, "status": "open", "hospital": "Demo Hospital Jaipur"},
    {"id": 2, "blood_group": "O-", "city": "Jodhpur", "units": 1, "status": "open", "hospital": "Demo Hospital Jodhpur"},
]
