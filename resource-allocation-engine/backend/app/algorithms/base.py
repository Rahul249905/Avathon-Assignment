import math
from ..models import Location


def haversine(loc1: Location, loc2: Location) -> float:
    """
    Calculate great-circle distance in km between two lat/lng points
    using the Haversine formula.
    """
    R = 6371.0
    lat1, lon1 = math.radians(loc1.lat), math.radians(loc1.lng)
    lat2, lon2 = math.radians(loc2.lat), math.radians(loc2.lng)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))

    return R * c


def time_to_minutes(time_str: str) -> int:
    """Convert 'HH:MM' string to minutes since midnight."""
    h, m = map(int, time_str.split(":"))
    return h * 60 + m


def priority_weight(priority: str) -> float:
    """Map order priority to a numeric weight for scoring."""
    return {"high": 3.0, "medium": 2.0, "low": 1.0}.get(priority, 1.0)
