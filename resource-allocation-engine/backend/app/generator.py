"""
Scenario Generator
==================
Generates realistic random delivery fleet scenarios within the Chicago
metropolitan area (bounding box: lat 41.78–41.97, lng -87.85 to -87.62).

Truck capacities are drawn from common freight classes: 500kg (sprinter),
750kg (small box truck), 1000kg, 1250kg, 1500kg, 2000kg (large truck).

Order weights range from 50–1200 kg to stress-test capacity constraints.
Some orders will be unserviceable by lower-capacity trucks, making the
regret-based algorithm's constraint awareness meaningful.
"""

import random
from .models import Truck, Order, Location, OrderPriority, TruckStatus

# Chicago metro bounding box
LAT_MIN, LAT_MAX = 41.78, 41.97
LNG_MIN, LNG_MAX = -87.85, -87.62

TRUCK_NAMES = [
    "Alpha", "Bravo", "Charlie", "Delta", "Echo",
    "Foxtrot", "Golf", "Hotel", "India", "Juliet",
    "Kilo", "Lima", "Mike", "November", "Oscar",
]

ORDER_DESCRIPTIONS = [
    "Electronics shipment", "Furniture delivery", "Medical supplies",
    "Restaurant supplies", "Office equipment", "Retail merchandise",
    "Construction materials", "Grocery delivery", "HVAC equipment",
    "Books & stationery", "Auto parts", "Packaged goods",
    "Industrial components", "Pharmaceutical supplies", "Athletic equipment",
    "Flooring materials", "Kitchen appliances", "Sporting goods",
    "Textiles & fabric", "Lab equipment",
]

TRUCK_CAPACITIES = [500.0, 750.0, 1000.0, 1000.0, 1250.0, 1500.0, 2000.0]


def _random_location(rng: random.Random) -> Location:
    return Location(
        lat=round(rng.uniform(LAT_MIN, LAT_MAX), 6),
        lng=round(rng.uniform(LNG_MIN, LNG_MAX), 6),
    )


def generate_scenario(
    n_trucks: int = 8,
    n_orders: int = 12,
    seed: int = None,
):
    rng = random.Random(seed)
    n_trucks = min(n_trucks, len(TRUCK_NAMES))

    trucks = []
    for i in range(n_trucks):
        trucks.append(
            Truck(
                id=f"truck_{i + 1:02d}",
                name=f"Truck {TRUCK_NAMES[i]}",
                location=_random_location(rng),
                capacity_kg=float(rng.choice(TRUCK_CAPACITIES)),
                current_load_kg=0.0,
                available_from="08:00",
                available_until="20:00",
                status=TruckStatus.AVAILABLE,
            )
        )

    orders = []
    for i in range(n_orders):
        priority = rng.choice(list(OrderPriority))
        start_h = rng.randint(7, 13)
        end_h = rng.randint(start_h + 3, 20)

        # Mix of light and heavy orders to stress capacity
        weight = round(rng.choice([
            rng.uniform(50, 400),    # light (any truck)
            rng.uniform(400, 900),   # medium (most trucks)
            rng.uniform(900, 1800),  # heavy (large trucks only)
        ]), 1)

        orders.append(
            Order(
                id=f"order_{i + 1:02d}",
                description=rng.choice(ORDER_DESCRIPTIONS),
                pickup_location=_random_location(rng),
                delivery_location=_random_location(rng),
                weight_kg=weight,
                priority=priority,
                time_window_start=f"{start_h:02d}:00",
                time_window_end=f"{end_h:02d}:00",
            )
        )

    return trucks, orders
