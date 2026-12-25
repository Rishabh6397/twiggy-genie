"""Distance, travel time and delivery fee.

Users give a text address, not coordinates. We place them deterministically
near their city centre (the same address always lands on the same spot) and
measure the distance to the restaurant from there.
"""
import hashlib
import math

CITY_CENTERS = {
    "Bengaluru": (12.968, 77.587),
    "Mumbai": (19.059, 72.878),
    "Delhi": (28.622, 77.215),
    "Hyderabad": (17.389, 78.480),
    "Pune": (18.512, 73.874),
    "Chennai": (13.069, 80.275),
}

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "bombay": "Mumbai",
    "new delhi": "Delhi",
    "madras": "Chennai",
    "poona": "Pune",
}


def normalise_city(city: str) -> str | None:
    key = (city or "").strip().lower()
    if not key:
        return None
    if key in CITY_ALIASES:
        return CITY_ALIASES[key]
    for name in CITY_CENTERS:
        if name.lower() == key:
            return name
    return None


def user_location(address: str, city: str) -> tuple[float, float]:
    lat, lng = CITY_CENTERS[city]
    digest = hashlib.sha256(f"{address.strip().lower()}|{city}".encode()).digest()
    dx = (digest[0] / 255 - 0.5) * 0.10  # about +-5 km
    dy = (digest[1] / 255 - 0.5) * 0.10
    return lat + dy, lng + dx


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def travel_minutes(km: float) -> int:
    return round(5 + km * 3)  # about 20 km/h in city traffic, plus 5 min to hand over


def delivery_fee(km: float) -> int:
    return 15 + round(km * 3)
