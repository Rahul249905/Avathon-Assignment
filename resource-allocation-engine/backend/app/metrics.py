from typing import List
from .models import Assignment, Truck, Order


def compute_metrics(
    assignments: List[Assignment],
    trucks: List[Truck],
    orders: List[Order],
    execution_time_ms: float,
) -> dict:
    n_orders = len(orders)
    n_trucks = len(trucks)
    n_assigned = len(assignments)

    if n_assigned == 0:
        return {
            "total_orders": n_orders,
            "total_trucks": n_trucks,
            "assigned_orders": 0,
            "unassigned_orders": n_orders,
            "fulfillment_rate_pct": 0.0,
            "total_distance_km": 0.0,
            "avg_distance_km": 0.0,
            "trucks_utilized": 0,
            "truck_utilization_pct": 0.0,
            "execution_time_ms": round(execution_time_ms, 3),
        }

    total_distance = sum(a.distance_km for a in assignments)
    avg_distance = total_distance / n_assigned
    trucks_used = len({a.truck_id for a in assignments})

    order_map = {o.id: o for o in orders}
    truck_map = {t.id: t for t in trucks}

    # Per-used-truck: total weight assigned vs. capacity
    truck_loads: dict = {}
    for a in assignments:
        if a.truck_id in truck_map and a.order_id in order_map:
            truck_loads[a.truck_id] = (
                truck_loads.get(a.truck_id, 0.0)
                + order_map[a.order_id].weight_kg
            )

    if truck_loads:
        util_pcts = [
            truck_loads[tid] / truck_map[tid].capacity_kg * 100
            for tid in truck_loads
            if tid in truck_map
        ]
        avg_util = sum(util_pcts) / len(util_pcts)
    else:
        avg_util = 0.0

    return {
        "total_orders": n_orders,
        "total_trucks": n_trucks,
        "assigned_orders": n_assigned,
        "unassigned_orders": n_orders - n_assigned,
        "fulfillment_rate_pct": round(n_assigned / n_orders * 100, 1),
        "total_distance_km": round(total_distance, 2),
        "avg_distance_km": round(avg_distance, 2),
        "trucks_utilized": trucks_used,
        "truck_utilization_pct": round(avg_util, 1),
        "execution_time_ms": round(execution_time_ms, 3),
    }
