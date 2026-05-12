"""
Greedy Allocation Algorithm
============================
Strategy: Sort orders by urgency (priority desc, then earliest deadline).
For each order in sequence, find and assign the nearest available truck
that satisfies the hard capacity constraint.

Pros: Fast, intuitive, mirrors how a human dispatcher might work.
Cons: Myopic — early assignments can "waste" a well-positioned truck,
      leaving later high-priority orders with suboptimal options.
"""

import time
from typing import List
from ..models import Truck, Order, Assignment, AlgorithmResult
from .base import haversine, time_to_minutes, priority_weight


def greedy_allocate(trucks: List[Truck], orders: List[Order]) -> AlgorithmResult:
    start = time.perf_counter()

    # Sort orders: highest priority first, then by earliest deadline
    def order_key(o: Order):
        return (-priority_weight(o.priority), time_to_minutes(o.time_window_end))

    sorted_orders = sorted(orders, key=order_key)

    assigned_truck_ids: set = set()
    assignments: List[Assignment] = []

    for order in sorted_orders:
        best_truck = None
        best_dist = float("inf")

        for truck in trucks:
            # Hard constraint: truck must not already be assigned and have enough capacity
            if truck.id in assigned_truck_ids:
                continue
            if truck.capacity_kg < order.weight_kg:
                continue

            dist = haversine(truck.location, order.pickup_location)
            if dist < best_dist:
                best_dist = dist
                best_truck = truck

        if best_truck is not None:
            cap_pct = round(order.weight_kg / best_truck.capacity_kg * 100, 1)
            assignments.append(
                Assignment(
                    truck_id=best_truck.id,
                    order_id=order.id,
                    distance_km=round(best_dist, 3),
                    explanation=(
                        f"Nearest available truck ({best_dist:.1f} km). "
                        f"Load: {order.weight_kg} kg / {best_truck.capacity_kg} kg "
                        f"({cap_pct}% capacity). Priority: {order.priority}."
                    ),
                    score=round(priority_weight(order.priority) * 1000 / (best_dist + 1), 2),
                )
            )
            assigned_truck_ids.add(best_truck.id)

    assigned_order_ids = {a.order_id for a in assignments}
    unassigned = [o.id for o in orders if o.id not in assigned_order_ids]

    elapsed_ms = (time.perf_counter() - start) * 1000

    from ..metrics import compute_metrics
    metrics = compute_metrics(assignments, trucks, orders, elapsed_ms)

    return AlgorithmResult(
        assignments=assignments,
        unassigned_order_ids=unassigned,
        metrics=metrics,
        execution_time_ms=round(elapsed_ms, 3),
    )
